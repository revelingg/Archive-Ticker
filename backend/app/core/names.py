import re
from unicodedata import normalize


def normalized(value: str) -> str:
    return normalize("NFC", " ".join(value.split()).casefold())


def slug(value: str) -> str:
    return re.sub(r"[\W_]+", "-", normalized(value)).strip("-") or "entity"
