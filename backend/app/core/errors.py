from typing import Any
from uuid import UUID


class Problem(Exception):
    def __init__(self, status: int, message: str, *details: dict[str, Any]):
        self.status = status
        self.message = message
        self.details = details


def duplicate(field: str, ids: list[UUID]) -> Problem:
    return Problem(
        409,
        "Duplicate catalog entry",
        {"field": field, "issue": "duplicate", "matches": [str(i) for i in ids]},
    )
