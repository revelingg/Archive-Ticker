import json
from base64 import b64decode, urlsafe_b64encode
from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID

from pydantic import BaseModel

from app.core.errors import Problem
from app.schemas.catalog import Filters


class Cursor(BaseModel):
    identity: str
    value: str
    id: UUID
    cutoff: None = None
    null_position: None = None


def identity(filters: Filters) -> str:
    params = filters.model_dump(mode="json", exclude={"cursor", "limit"})
    for key, value in params.items():
        if isinstance(value, list):
            params[key] = sorted(set(value))
    return sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()


def encode(filters: Filters, value: str | datetime, id: UUID) -> str:
    if isinstance(value, datetime):
        value = value.isoformat()
    payload = Cursor(identity=identity(filters), value=value, id=id)
    return urlsafe_b64encode(payload.model_dump_json().encode()).decode()


def decode(filters: Filters) -> tuple[str | datetime, UUID] | None:
    if filters.cursor is None:
        return None
    try:
        cursor = Cursor.model_validate_json(
            b64decode(filters.cursor, altchars=b"-_", validate=True)
        )
        if (
            cursor.identity != identity(filters)
            or not cursor.value
            or "\x00" in cursor.value
        ):
            raise ValueError
        if filters.sort.endswith("created_at"):
            time = datetime.fromisoformat(cursor.value)
            return time.replace(tzinfo=UTC) if time.tzinfo is None else time, cursor.id
        return cursor.value, cursor.id
    except ValueError:
        raise Problem(400, "Invalid or mismatched cursor") from None
