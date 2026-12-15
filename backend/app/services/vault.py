"""Read curated scalar frontmatter and claim tables without following links on disk."""

import calendar
import json
import re
from datetime import date
from hashlib import sha256
from pathlib import Path
from uuid import UUID

from pydantic import HttpUrl
from sqlalchemy.exc import DataError, IntegrityError

from app.models.knowledge import KINDS, PREDICATES, RIGHTS, TERMS
from app.repositories.knowledge import Data, Knowledge
from app.repositories.seed import stable_id

LINK = re.compile(r"\[\[([^\[\]|]+)(?:\|[^\[\]]*)?\]\]")
HEADER = [
    "claim_id",
    "predicate",
    "object",
    "valid_from",
    "valid_to",
    "confidence",
    "verification",
    "sources",
    "note",
]


def frontmatter(lines: list[str]) -> dict[str, str]:
    if any("\x00" in line for line in lines) or not lines or lines[0] != "---":
        raise ValueError
    fields = {}
    for line in lines[1 : lines.index("---", 1)]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep or key in fields or not re.fullmatch(r"\w+", key):
            raise ValueError
        value = value.strip()
        if value.startswith('"'):
            parsed, end = json.JSONDecoder().raw_decode(value)
            if value[end:].strip() and not value[end:].strip().startswith("#"):
                raise ValueError
            if "\x00" in parsed:
                raise ValueError
            value = parsed
        elif value.startswith("'"):
            if not value.endswith("'"):
                raise ValueError
            value = value[1:-1].replace("''", "'")
        else:
            value = value.split(" #", 1)[0].strip()
        fields[key] = value
    return fields


def source_fields(f: dict[str, str]) -> Data:
    if f.get("access") != "public" or not all(
        f.get(k) for k in ("title", "url", "publisher", "source_type")
    ):
        raise ValueError
    url = HttpUrl(f["url"])
    if url.username or url.password:
        raise ValueError
    retention = f.get("retention_days") or f.get("retention", "")
    days = int(retention) if retention.isdecimal() else None
    rights = {
        k: f[k] if f.get(k) in RIGHTS.split() else "unverified"
        for k in ("commercial_use", "redistribution", "ai_processing")
    }
    return dict(
        access="public",
        publisher=f["publisher"],
        title=f["title"],
        url=f["url"],
        language=f.get("language") or None,
        source_type=f["source_type"],
        licence=f.get("licence") or f.get("license") or "unknown",
        published_at=date.fromisoformat(f["published_at"])
        if f.get("published_at")
        else None,
        accessed_at=date.fromisoformat(f["accessed_at"]),
        retention_days=days,
        retention="limited"
        if days is not None
        else "indefinite"
        if retention == "indefinite"
        else "unverified",
        **rights,
    )


def bound(value: str, last: bool) -> tuple[date | None, str | None]:
    if not value:
        return None, None
    if not re.fullmatch(r"[0-9]{4}(-[0-9]{2}){0,2}", value):
        raise ValueError
    parts = list(map(int, value.split("-")))
    year = parts[0]
    month = parts[1] if len(parts) > 1 else 12 if last else 1
    day = (
        parts[2]
        if len(parts) > 2
        else calendar.monthrange(year, month)[1]
        if last
        else 1
    )
    return date(year, month, day), ("year", "month", "day")[len(parts) - 1]


class Links:
    def __init__(self) -> None:
        self.paths: dict[str, list[str]] = {}
        self.ids: dict[str, UUID] = {}

    def index(self, path: str) -> None:
        for key in {path, path.split("/")[-1]}:
            self.paths.setdefault(key.casefold(), []).append(path)

    def resolve(self, name: str) -> UUID:
        matches = self.paths.get(name.strip().removesuffix(".md").casefold(), [])
        if len(matches) != 1 or matches[0] not in self.ids:
            raise LookupError
        return self.ids[matches[0]]


def cells(line: str) -> list[str]:
    protected = LINK.sub(
        lambda m: m[0].replace(r"\|", "|").replace("|", r"\|"),
        line.strip().removeprefix("|").removesuffix("|"),
    )
    return [c.strip().replace(r"\|", "|") for c in re.split(r"(?<!\\)\|", protected)]


def parse_claim(
    subject: UUID, row: list[str], entities: Links, sources: Links
) -> tuple[Data, set[UUID], Data | None]:
    key, predicate, obj, start, end, confidence, verification, refs, note = row
    if not re.fullmatch(r".+-c[0-9]{4}", key) or not obj:
        raise ValueError
    citations = {sources.resolve(m[1]) for m in LINK.finditer(refs)}
    if not citations or LINK.sub("", refs).strip(" ,;"):
        raise LookupError
    first, fp = bound(start, False)
    last, tp = bound(end, True)
    if first and last and first > last:
        raise ValueError
    target = None
    term = None
    match = LINK.match(obj)
    if match:
        target = entities.resolve(match[1])
        qualifier = obj[match.end() :].strip()
        if "[[" in qualifier:
            raise ValueError
        note = " ".join(filter(None, (qualifier, note)))
    elif "[[" in obj or "]]" in obj:
        raise LookupError
    if predicate == "has_creative_director":
        if not target:
            raise ValueError
        subject, target = target, subject
        predicate = "creative_director_of"
    if predicate not in PREDICATES.split():
        raise ValueError
    if predicate == "known_as":
        meta = {}
        for part in note.split(";"):
            field = re.fullmatch(r"(type|lang|script)=([^;\s]+)", part.strip())
            if not field:
                break
            meta[field[1]] = field[2]
        if target or meta.get("type") not in TERMS.split():
            raise ValueError
        term = {
            "term": obj,
            "term_type": meta["type"],
            "language": meta.get("lang"),
            "script": meta.get("script"),
        }
    return (
        {
            "claim_id": key,
            "subject_id": subject,
            "predicate": predicate,
            "object_entity_id": target,
            "value_type": None if target else "text",
            "value": None if target else obj,
            "valid_from": first,
            "valid_to": last,
            "from_precision": fp,
            "to_precision": tp,
            "confidence": confidence,
            "verification": verification,
            "note": note or None,
        },
        citations,
        term,
    )


def import_vault(
    repo: Knowledge, root: Path, dry_run: bool = False
) -> tuple[int, list[str]]:
    if not root.is_dir():
        raise ValueError("Missing vault")
    entities, sources = Links(), Links()
    errors: list[str] = []
    notes: dict[str, list[str]] = {}
    seen: set[UUID] = set()
    count = 0
    with repo.db.begin_nested() as batch:
        for file in sorted(root.rglob("*.md")):
            relative = file.relative_to(root)
            if relative.parts[0] in (
                "Templates",
                ".obsidian",
            ) or relative.as_posix() in (
                "Home.md",
                "Claim format.md",
                "Research guide.md",
            ):
                continue
            path = relative.with_suffix("").as_posix()
            links = sources if relative.parts[0] == "Sources" else entities
            if len(relative.parts) > 1:
                links.index(path)
            location = re.sub(r"[^\w/-]", "_", path)
            try:
                if not file.resolve().is_relative_to(root.resolve()):
                    raise ValueError
                lines = file.read_text(encoding="utf-8-sig").splitlines()
                meta = len(relative.parts) == 1 and "## Claims" not in lines
                if meta and lines[:1] != ["---"]:
                    continue
                fields = frontmatter(lines)
                if meta and not fields.get("kind") and not fields.get("entity_id"):
                    continue
                if len(relative.parts) == 1:
                    links.index(path)
                kind = fields.get("kind") or (
                    "designer" if relative.parts[0] == "Catalog" else ""
                )
                with repo.db.begin_nested():
                    if links is sources:
                        if kind != "source":
                            raise ValueError
                        key = repo.source(source_fields(fields))
                    else:
                        name = fields.get("canonical_name", "").strip()
                        explicit = fields.get("entity_id")
                        if (
                            kind not in KINDS.split()
                            or (kind == "designer" and not explicit)
                            or (kind != "designer" and not name)
                        ):
                            raise ValueError
                        key = (
                            UUID(explicit) if explicit else stable_id(f"{kind}:{name}")
                        )
                        if key in seen:
                            raise ValueError
                        repo.register(key, kind, name, bool(explicit))
                        seen.add(key)
                        notes[path] = lines
                links.ids[path] = key
            except (ValueError, KeyError, OSError, IntegrityError, DataError):
                errors.append(f"{location}: invalid, restricted or conflicting note")
        for path, lines in notes.items():
            if "## Claims" not in lines:
                continue
            location = re.sub(r"[^\w/-]", "_", path)
            header = False
            for number in range(lines.index("## Claims") + 1, len(lines)):
                line = lines[number].strip()
                if line.startswith("#"):
                    break
                if not line:
                    continue
                row = cells(line)
                if row == HEADER:
                    header = True
                    continue
                if all(re.fullmatch(":?-+:?", c) for c in row):
                    continue
                try:
                    if not header:
                        raise ValueError
                    origin = entities.ids[path]
                    data, refs, term = parse_claim(origin, row, entities, sources)
                    fingerprint = sha256(
                        json.dumps(data, default=str, sort_keys=True).encode()
                    ).hexdigest()
                    with repo.db.begin_nested():
                        count += repo.record(origin, data, fingerprint, refs, term)
                except LookupError:
                    errors.append(
                        f"{location}:{number + 1}: unresolved or ambiguous link or missing citation"
                    )
                except (ValueError, IntegrityError, DataError):
                    errors.append(
                        f"{location}:{number + 1}: invalid or conflicting claim"
                    )
        if dry_run:
            batch.rollback()
    return count, errors
