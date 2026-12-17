import json
from collections.abc import Callable
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy import Connection, Engine

from app.providers.planner import MAX_OUTPUT, Options, Refusal, Usage, request
from app.repositories import plans as repo
from app.repositories.catalog import resolve_context
from app.schemas.catalog import Page
from app.schemas.plans import Batch, Choice, Plans, Search, Tenure
from app.services.cursors import decode, encode

VERSION = "radar-v2"


def candidates(facts: list[dict[str, Any]]) -> list[Choice]:
    brand = facts[0]
    result = []
    for fact in facts:
        kind, term, ref = fact["kind"], fact["term"], fact["ref"]
        ids = [brand["ref"], ref]
        tenures = []
        family: Any
        if kind in ("name", "alias", "keyword"):
            family = "name"
            ids = [ref]
        elif kind == "known_as" and not fact["incoming"]:
            family = "language_variant"
            ids = [ref]
        elif (
            kind == "creative_director_of"
            and fact["incoming"]
            and fact["node"] == "person"
            and fact["start"]
            and fact["verification"] in ("single_source", "corroborated")
        ):
            family = "creator_brand"
            tenures.append(
                Tenure(
                    claim_id=ref,
                    tenure_from=fact["start"],
                    tenure_to=fact["end"],
                    from_precision=fact["precision"][0],
                    to_precision=fact["precision"][1],
                )
            )
            if brand["term"].casefold() not in term.casefold():
                term = f"{term} {brand['term']}"
        elif kind == "signature_item" or fact["node"] == "item":
            family = "named_item"
            term = f"{brand['term']} {term}"
        elif fact["node"] == "collection":
            family = "name_era"
            term = f"{brand['term']} {term}"
        else:
            continue
        result.append(
            Choice(
                query=term,
                family=family,
                tier="radar",
                claim_ids=ids,
                tenures=tenures,
                requires_evidence=kind not in ("name", "alias", "creative_director_of"),
            )
        )
    # Prefer first-cycle eligibility and preserve attribution on alias collisions.
    merged: dict[str, Choice] = {}
    for choice in sorted(
        result, key=lambda x: (x.requires_evidence, x.family != "creator_brand")
    ):
        key = " ".join(choice.query.casefold().split())
        if key in merged:
            prior = merged[key]
            prior.claim_ids = list(dict.fromkeys(prior.claim_ids + choice.claim_ids))
            prior.tenures.extend(choice.tenures)
        else:
            merged[key] = choice
    return list(merged.values())


def generate(
    engine: Engine,
    slug: str,
    dry_run: bool,
    options: Options,
    send: Callable[[Options, str], dict[str, Any]] = request,
) -> Batch:
    options.check()
    with engine.begin() as db:
        w = resolve_context(db).workspace_id
        seed, facts = repo.facts(db, w, slug)
        choices = candidates(facts)
        payload = json.dumps(
            {"facts": facts, "choices": [c.model_dump() for c in choices]},
            ensure_ascii=False,
        )
        uid = repo.reserve(
            db,
            options.openai_model,
            options.cost(options.openai_context_tokens, MAX_OUTPUT),
            options.openai_monthly_budget_usd,
        )
    try:
        data = send(options, payload)
        usage = Usage.model_validate(data["usage"])
    except Refusal as error:
        with engine.begin() as db:
            repo.release_refusal(db, uid)
        raise ValueError(str(error)) from None
    except (httpx.HTTPError, RuntimeError, ValueError, KeyError, TypeError):
        raise ValueError(
            "OpenAI call or usage unavailable, reservation retained"
        ) from None
    with engine.begin() as db:
        repo.settle(
            db,
            uid,
            usage.prompt_tokens,
            usage.completion_tokens,
            options.cost(usage.prompt_tokens, usage.completion_tokens),
        )
    try:
        answer = data["choices"][0]
        if answer["finish_reason"] != "stop":
            raise ValueError
        batch = Batch.model_validate_json(answer["message"]["content"])
    except (ValueError, KeyError, IndexError, TypeError):
        raise ValueError("Malformed OpenAI plan") from None
    if (
        not batch.queries
        or len({x.query for x in batch.queries}) != len(batch.queries)
        or any(x not in choices for x in batch.queries)
    ):
        raise ValueError("Empty, duplicate or untraceable plan")
    if not dry_run:
        with engine.begin() as db:
            repo.save(db, w, seed, batch.queries, options.openai_model, VERSION)
    return batch


def page(db: Connection, w: UUID, filters: Search) -> Plans:
    after, cutoff = decode(filters)
    items = repo.read(db, w, filters.seed, filters.limit + 1, cutoff, after)
    cursor = None
    if len(items) > filters.limit:
        items.pop()
        cursor = encode(filters, items[-1].created_at, items[-1].id, cutoff)
    return Plans(items=items, page=Page(limit=filters.limit, next_cursor=cursor))
