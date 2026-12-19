"""Weekly niche sampling. Raw Actor payloads never reach storage."""

import re
import unicodedata
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from app.providers.apify import Client, Options
from app.providers.social import ACTORS, Item, inputs, minimize
from app.repositories import niche as repo
from app.repositories.collection import finish, launched
from app.services.collection import Transaction


def fold(text: str) -> str:
    return "".join(
        c
        for c in unicodedata.normalize("NFD", text.casefold())
        if not (unicodedata.combining(c) and ord(c) < 0x370)
    )


def lexical(
    names: repo.Vocabulary, tenures: list[repo.Tenure]
) -> Callable[[str], dict[UUID, list[str]]]:
    patterns = []
    for key, terms in names.items():
        for term, ref in terms:
            words = fold(term.strip().lstrip("#")).split()
            if not words:
                continue
            boundary = (
                r"[a-z0-9_]"
                if re.search(r"[\u3041-\u30ff\u4e00-\u9fff]", term)
                else r"\w"
            )
            phrase = r"\s+".join(map(re.escape, words))
            patterns.append(
                (
                    key,
                    ref,
                    re.compile(
                        rf"(?<!{boundary}){phrase}(?!{boundary})|#{re.escape(''.join(words))}(?!{boundary})"
                    ),
                )
            )

    def match(text: str) -> dict[UUID, list[str]]:
        text = fold(text)
        found: dict[UUID, list[str]] = {}
        for key, ref, pattern in patterns:
            if pattern.search(text):
                found.setdefault(key, []).append(ref)
        years = {int(y) for y in re.findall(r"(?<!\d)(?:19\d\d|20\d\d)(?!\d)", text)}
        # Credit a dated brand era only where a single tenure fits.
        for brand in list(found):
            candidates = [
                (person, claim)
                for person, target, start, end, claim in tenures
                if target == brand
                and len(years) == 1
                and start <= min(years) <= (end or datetime.now(UTC).year)
            ]
            if len(candidates) == 1 and not any(
                person in found
                for person, target, *_ in tenures
                if target == brand and person != candidates[0][0]
            ):
                person, claim = candidates[0]
                found.setdefault(person, []).append(claim)
        return found

    return match


def sample(
    kind: str,
    items: list[Item],
    end: datetime,
    match: Callable[[str], dict[UUID, list[str]]],
) -> repo.Matches:
    candidates = []
    for item in items:
        try:
            row = minimize(kind, item)
        except (ValueError, TypeError):
            continue
        if (
            not row
            or not (stamp := row["published_at"])
            or not end - timedelta(days=7) <= stamp < end
        ):
            continue
        body = item.get("text" if kind == "tiktok" else "caption")
        words = [body] if isinstance(body, str) else []
        for tag in item.get("hashtags") or []:
            name = tag.get("name") if isinstance(tag, dict) else tag
            if isinstance(name, str):
                words.append("#" + name.lstrip("#"))
        pid = row["external_id"]
        origin = str(item.get("originalPostId") or pid)
        candidates.append((stamp, pid, origin, " ".join(words)))
    seen: set[str] = set()
    posts: repo.Matches = {}
    for _, pid, origin, text in sorted(candidates, reverse=True):
        if not seen.intersection((pid, origin)):
            posts[pid] = match(text)
        seen.update((pid, origin))
    return posts


def cycle(transaction: Transaction, options: Options, now: datetime) -> dict[str, str]:
    """Collect the last closed UTC week, without paid ordering options."""
    end = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    end -= timedelta(days=end.weekday())
    tags = list(dict.fromkeys(t.lower().removeprefix("#") for t in options.niche_tags))
    if not 1 <= len(tags) <= 100 or not all(t.isalnum() for t in tags):
        raise ValueError("Invalid niche tags")

    estimate = Decimal(0)
    limits = [500 // len(tags) + int(i < 500 % len(tags)) for i in range(len(tags))]
    for actor in ("ig_posts", "tiktok"):
        for n in limits:
            cap = options.model_copy(update={"social_max_items": n}).ceiling(actor)
            if cap is None:
                return {
                    "gate": "pricing_required" if options.niche_enabled else "disabled"
                }
            estimate += cap
    result = {"cycle_ceiling_usd": str(estimate)}
    for kind, name in [("ig_posts", "apify_instagram"), ("tiktok", "apify_tiktok")]:
        items: list[Item] = []
        truncated = False
        for i, tag in enumerate(tags):
            limit = limits[i]
            config = options.model_copy(update={"social_max_items": limit})
            client = Client(config, kind)
            ceiling = config.ceiling(kind)
            if (
                not options.niche_enabled
                or client.health_check() != "ready"
                or not ceiling
            ):
                return {
                    "gate": client.health_check()
                    if options.niche_enabled
                    else "disabled"
                }
            with transaction() as db:
                decision = repo.admit(
                    db,
                    name,
                    kind,
                    tag,
                    end,
                    ceiling,
                    options.apify_monthly_budget_usd,
                    i == 0,
                )
            if isinstance(decision, str):
                result[kind] = decision
                if decision == "rate_limited":
                    return result
                break
            job = decision

            def remember(run: str, job: repo.Job = job) -> None:
                with transaction() as db:
                    launched(db, job, run)

            client.launched = remember
            try:
                _, batch, cost = client.run_items(
                    ACTORS[kind],
                    inputs(kind, tag if kind == "ig_posts" else "#" + tag, limit),
                )
                items.extend(batch)
                truncated |= len(batch) == limit
                with transaction() as db:
                    finish(db, job, cost, seen=len(batch))
                    if i == len(tags) - 1:
                        names, catalog, tenures = repo.vocabulary(db, job.workspace)
                        posts = sample(kind, items, end, lexical(names, tenures))
                        repo.persist(
                            db, job, end, names, catalog, posts, tags, truncated
                        )
                        result[kind] = f"recent={len(posts)}/500 popular=0/100"
            except Exception:  # noqa: BLE001 - suppress payloads and finalize reservations
                with transaction() as db:
                    finish(db, job, client.cost, error="collection_failed")
                raise RuntimeError("Niche collection failed") from None
    return result
