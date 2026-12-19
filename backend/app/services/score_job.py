from collections import defaultdict
from datetime import UTC, datetime
from itertools import zip_longest
from uuid import UUID

from sqlalchemy import Connection, RowMapping

from app.repositories import scores
from app.repositories.catalog import Catalog, resolve_context
from app.services.metrics import utc
from app.services.scoring import DAY, DRIVER_LIMIT, VERSION, analyze, calculate, niche


def drivers(
    repo: Catalog, entity: UUID | None, rows: list[RowMapping], end: datetime
) -> list[str]:
    start = end - 14 * DAY
    ids: set[UUID] = set()
    batches = set()
    for row in rows:
        if not start <= utc(row.collected_at) < end:
            continue
        if row.source_record_id:
            batches.add(row.source_record_id)
        ids.update(UUID(value) for value in row.metadata_json.get("record_ids", []))
    ranked = []
    for post in scores.posts(repo, ids) if ids else []:
        if not post.published_at or not start <= utc(post.published_at) < end:
            continue
        counts = post.raw_metadata_json
        count = counts.get(
            "playCount", counts.get("likesCount", counts.get("diggCount"))
        )
        if count is not None:
            age = max(1, (end - utc(post.published_at)) / DAY)
            ranked.append((-count / age, str(post.id)))
    posts = ["post:" + key for _, key in sorted(ranked)]
    queries: dict[UUID, str] = {}
    if entity and batches:
        for query in scores.queries(repo, entity, batches):
            if start <= utc(query.collected_at) < end:
                queries.setdefault(query.candidate, "query:" + str(query.id))
    return [
        item for pair in zip_longest(posts, queries.values()) for item in pair if item
    ][:DRIVER_LIMIT]


def score(db: Connection) -> int:
    """Serialize scoring with catalog writes for the active local workspace."""
    context = resolve_context(db)
    repo = Catalog(db, context.workspace_id, context.user_id, write=True)
    stamp = scores.cycle(repo)
    if not stamp:
        return 0
    end = utc(stamp)
    now = datetime.now(UTC)
    grouped: dict[tuple[bool, UUID], list[RowMapping]] = defaultdict(list)
    seen = set()
    for row in scores.inputs(repo, end):
        if row.metric_name == "niche_share":
            if row.entity_id and not row.keyword_id:
                grouped[False, row.entity_id].append(row)
            continue
        key = (
            row.keyword_id or row.entity_id,
            row.keyword_id is not None,
            row.data_source_id,
            row.metric_name,
            row.metric_unit,
            row.signal_family,
            row.geography,
            row.language,
            row.methodology_version,
            row.time_window_end - row.time_window_start
            if row.time_window_end
            else None,
            row.measured_at,
        )
        if key not in seen:
            seen.add(key)
            grouped[key[1], key[0]].append(row)
    written = 0
    for keyword in (False, True):
        subjects = scores.subjects(repo, keyword)
        results = {id: analyze(grouped[keyword, id], end) for id in subjects}
        history: dict[UUID, list[RowMapping]] = defaultdict(list)
        for row in scores.history(repo, VERSION, now, keyword):
            if row.time_window_end - row.time_window_start == 14 * DAY:
                history[row.keyword_id if keyword else row.entity_id].append(row)
        for id, data in results.items():
            previous = next(
                (
                    p.velocity_score
                    for p in history[id]
                    if utc(p.time_window_end) <= end - 14 * DAY
                ),
                None,
            )
            refs = drivers(repo, None if keyword else id, grouped[keyword, id], end)
            values = calculate(
                data,
                list(results.values()),
                float(previous) if previous is not None else None,
                refs,
                niche(grouped[keyword, id], end)
                if not keyword
                else {
                    "change": None,
                    "quality": "insufficient",
                    "reason": "not_applicable",
                },
            )
            latest = next(
                (p for p in history[id] if utc(p.time_window_end) == end), None
            )
            if latest and all(
                (
                    round(float(latest[k]), 10)
                    if isinstance(v, float) and latest[k] is not None
                    else latest[k]
                )
                == (round(v, 10) if isinstance(v, float) else v)
                for k, v in values.items()
            ):
                continue
            scores.append(
                repo,
                entity_id=None if keyword else id,
                keyword_id=id if keyword else None,
                time_window_start=end - 14 * DAY,
                time_window_end=end,
                calculated_at=now,
                score_version=VERSION,
                **values,
            )
            written += 1
    return written
