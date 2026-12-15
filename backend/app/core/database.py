from functools import cache
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import Engine, create_engine, make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        extra="ignore",
        hide_input_in_errors=True,
    )
    database_url: SecretStr
    database_host: str | None = None

    @field_validator("database_url")
    @classmethod
    def validate_url(cls, value: SecretStr) -> SecretStr:
        try:
            url = make_url(value.get_secret_value())
            if (
                url.drivername == "postgresql+psycopg"
                and url.host
                and url.database
                and url.username
                and url.password
                and url.password != "replace_me"
            ):
                return value
        except (ArgumentError, ValueError):
            pass
        raise ValueError(
            "Set DATABASE_URL to a complete PostgreSQL psycopg URL in .env"
        )


@cache
def engine() -> Engine:
    settings = Settings()  # type: ignore[call-arg]
    url = make_url(settings.database_url.get_secret_value())
    if settings.database_host:
        url = url.set(host=settings.database_host)
    return create_engine(
        url,
        hide_parameters=True,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3, "options": "-c timezone=UTC"},
    )
