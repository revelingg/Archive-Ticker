from base64 import b64decode, urlsafe_b64encode
from datetime import UTC, datetime
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, FiniteFloat
from sqlalchemy import RowMapping

from app.core.errors import Problem
from app.repositories import scores
from app.repositories.catalog import Catalog
from app.schemas.catalog import Freshness, Page, ScoreSet, Summary
from app.schemas.metrics import Source
from app.schemas.trends import (
    Evidence,
    EvidenceFilters,
    EvidenceItem,
    Overview,
    Report,
    ReportRow,
    TrendDetail,
    TrendFilters,
    TrendRow,
    Trends,
)
from app.services import catalog, cursors, metrics
from app.services.metrics import utc
from app.services.score_reads import freshness, histories, score_set
from app.services.scoring import DAY, SEARCH


class Position(BaseModel):
    identity: str
    cutoff: AwareDatetime
    key: tuple[bool, FiniteFloat, UUID] | None = None


def position(
    repo: Catalog, f: TrendFilters | EvidenceFilters, entity: UUID | None = None
) -> Position:
    identity = f"{repo.workspace_id}:{entity}:{cursors.identity(f)}"
    now = datetime.now(UTC)
    if f.cursor is None:
        return Position(identity=identity, cutoff=now)
    try:
        token = Position.model_validate_json(
            b64decode(f.cursor, altchars=b"-_", validate=True)
        )
        if token.identity == identity and token.key and token.cutoff <= now:
            return token
    except ValueError:
        pass
    raise Problem(400, "Invalid or mismatched cursor")


def paginate[T](
    rows: list[tuple[UUID, datetime | float | None, T]],
    pos: Position,
    f: TrendFilters | EvidenceFilters,
) -> tuple[list[T], Page]:
    def key(id: UUID, value: datetime | float | None) -> tuple[bool, float, UUID]:
        number = value.timestamp() if isinstance(value, datetime) else value or 0.0
        return value is None, -number if f.sort.startswith("-") else number, id

    ordered = sorted(
        ((key(id, v), item) for id, v, item in rows), key=lambda pair: pair[0]
    )
    page = [pair for pair in ordered if pos.key is None or pair[0] > pos.key]
    cursor = None
    if len(page) > f.limit:
        pos.key = page[f.limit - 1][0]
        cursor = urlsafe_b64encode(pos.model_dump_json().encode()).decode()
    return [item for _, item in page[: f.limit]], Page(
        next_cursor=cursor, limit=f.limit
    )


def related(repo: Catalog, entity: UUID) -> dict[UUID, Summary]:
    row = repo.get(entity)
    rows = repo.children(entity) + repo.relationships(entity)
    if row.visible_parent:
        rows.append(repo.get(row.visible_parent))
    return {r.id: catalog.summary(r) for r in rows}


def delta(group: list[RowMapping], score: ScoreSet, days: int) -> float | None:
    old = next(
        (
            r.velocity_score
            for r in group
            if r.score_version == score.score_version
            and utc(r.time_window_end) <= score.window_end - days * DAY
        ),
        None,
    )
    return (
        float(group[0].velocity_score - old)
        if old is not None and score.velocity is not None
        else None
    )


def rows(repo: Catalog, cutoff: datetime) -> list[tuple[TrendRow, RowMapping]]:
    history = histories(repo, cutoff)
    sources = scores.source_info(repo)
    result = []
    for entity in scores.entities(repo, list(history)):
        group = history[entity.id]
        current = group[0]
        score = score_set(current)
        data = current.component_scores_json
        search = data[SEARCH]
        ids = set()
        if SEARCH in data["weights"] or score.popularity is not None:
            ids.add(search["source_id"])
        if search["season"]:
            ids.add(search["season"]["source_id"])

        signals = [SEARCH] if ids else []
        if "social_discussion" in data["weights"]:
            signals.append("social_discussion")
            ids.update(data["social_discussion"]["platforms"])
        row = TrendRow(
            entity=catalog.summary(entity),
            scores=score,
            change_7d=delta(group, score, 7),
            change_14d=score.change_14d,
            change_30d=delta(group, score, 30),
            contributing_signals=signals,
            contributing_sources=[
                Source(id=sources[key].id, name=sources[key].name)
                for key in sorted(ids)
                if key in sources
            ],
            freshness=freshness(current, sources),
        )
        result.append((row, current))
    return result


def index(repo: Catalog, f: TrendFilters) -> Trends:
    pos = position(repo, f)
    linked = {id for ref in f.related_to for id in related(repo, ref)}
    field = f.sort.lstrip("-")
    matches = []
    for row, _ in rows(repo, pos.cutoff):
        if f.entity_type and row.entity.entity_type not in f.entity_type:
            continue
        if f.label and row.scores.label not in f.label:
            continue
        if f.confidence_band and row.scores.confidence_band not in f.confidence_band:
            continue
        if f.signal_family and not set(f.signal_family).intersection(
            row.contributing_signals
        ):
            continue
        if f.related_to and row.entity.id not in linked:
            continue
        value = row.change_7d if field == "change_7d" else getattr(row.scores, field)
        matches.append((row.entity.id, value, row))
    items, page = paginate(matches, pos, f)
    return Trends(items=items, page=page)


def detail(repo: Catalog, entity: UUID, period: str) -> TrendDetail:
    summary = catalog.summary(repo.get(entity))
    now = datetime.now(UTC)
    group = histories(repo, now, [entity]).get(entity, [])
    row = group[0] if group else None
    return TrendDetail(
        entity=summary,
        current=score_set(row) if row else None,
        history=[
            score_set(r)
            for r in sorted(group, key=lambda r: (r.time_window_end, r.score_version))
            if utc(r.time_window_end) >= now - int(period[:-1]) * DAY
        ],
        components=row.component_scores_json if row else {},
        explanation_summary=row.explanation_summary if row else None,
        related=list(related(repo, entity).values()),
        freshness=freshness(row, scores.source_info(repo)) if row else Freshness(),
    )


def resolve(repo: Catalog, row: RowMapping) -> list[tuple[UUID, EvidenceItem]]:
    refs = row.component_scores_json["drivers"]
    posts = {UUID(ref[5:]) for ref in refs if ref.startswith("post:")}
    queries = {UUID(ref[6:]) for ref in refs if ref.startswith("query:")}
    found = {}
    for p in scores.posts(repo, posts) if posts else []:
        withheld = (
            p.excerpt_redacted_at is not None
            or p.text_excerpt is None
            or utc(p.collected_at) <= datetime.now(UTC) - 90 * DAY
        )
        found["post:" + str(p.id)] = (
            p.id,
            EvidenceItem(
                source=Source(id=p.data_source_id, name=p.name),
                title=None,
                excerpt=None if withheld else p.text_excerpt,
                excerpt_withheld=withheld,
                url=p.canonical_url,
                published_at=utc(p.published_at) if p.published_at else None,
                collected_at=utc(p.collected_at),
            ),
        )
    for q in (
        scores.queries(repo, row.entity_id, queries, by_link=True) if queries else []
    ):
        found["query:" + str(q.id)] = (
            q.id,
            EvidenceItem(
                source=Source(id=q.data_source_id, name=q.name),
                title=q.candidate_text,
                excerpt=None,
                excerpt_withheld=False,
                url=None,
                published_at=None,
                collected_at=utc(q.collected_at),
            ),
        )
    return [found[r] for r in refs if r in found]


def evidence(repo: Catalog, entity: UUID, f: EvidenceFilters) -> Evidence:
    repo.get(entity)
    pos = position(repo, f, entity)
    group = histories(repo, pos.cutoff, [entity]).get(entity, [])
    items = resolve(repo, group[0]) if group else []
    selected, page = paginate(
        [(id, getattr(item, f.sort[1:]), item) for id, item in items], pos, f
    )
    return Evidence(items=selected, page=page)


def overview(repo: Catalog) -> Overview:
    sources = metrics.sources(repo).items
    supported = [
        row
        for row, _ in rows(repo, datetime.now(UTC))
        if row.scores.velocity is not None
    ]
    accelerated = [row for row in supported if row.scores.acceleration is not None]
    return Overview(
        lead=max(supported, key=lambda row: row.scores.velocity or 0, default=None),
        most_accelerated=sorted(
            accelerated, key=lambda row: row.scores.acceleration or 0, reverse=True
        )[:10],
        sources=sources,
        data_as_of=max(
            (s.last_success_at for s in sources if s.last_success_at), default=None
        ),
    )


def bucket(row: TrendRow) -> str | None:
    score = row.scores
    if score.label == "rising":
        return (
            "buy_or_source" if score.confidence_band in ("medium", "high") else "watch"
        )
    if score.label == "stable" and (row.change_7d or 0) > 0:
        return "watch"
    if score.label in ("peaking", "fading"):
        return "peaking_or_fading"
    return None


def report(repo: Catalog) -> Report:
    all_rows = rows(repo, datetime.now(UTC))
    report = Report(
        cycle_end=max((r.scores.window_end for r, _ in all_rows), default=None)
    )
    for row, record in all_rows:
        name = bucket(row)
        if not name or row.scores.window_end != report.cycle_end:
            continue
        getattr(report, name).append(
            ReportRow(
                **row.model_dump(),
                drivers=[item for _, item in resolve(repo, record)[:3]],
            )
        )
    for group in (report.buy_or_source, report.watch, report.peaking_or_fading):
        direction = 1 if group is report.peaking_or_fading else -1
        group.sort(
            key=lambda r: (
                direction * (r.scores.velocity or 0),
                -(r.scores.confidence or 0),
                r.entity.id,
            )
        )
    return report
