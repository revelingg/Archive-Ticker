"""Bounded Actor client. Never include request details in a persisted error."""

import re
import time
from contextlib import suppress
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Options(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        extra="ignore",
        hide_input_in_errors=True,
    )
    apify_live: bool = False
    worker_schedule_enabled: bool = False
    apify_api_token: SecretStr = Field(default=SecretStr(""), repr=False)
    apify_monthly_budget_usd: Decimal = Field(default=Decimal("1.00"), ge=0)
    apify_price_per_item_usd: Decimal | None = Field(default=None, ge=0)
    apify_margin_usd: Decimal | None = Field(default=None, ge=0)
    max_items: int = Field(default=1, ge=1, le=1)

    def ceiling(self) -> Decimal | None:
        if self.apify_price_per_item_usd and self.apify_margin_usd:
            return (
                self.apify_price_per_item_usd * self.max_items + self.apify_margin_usd
            )
        return None


class Client:
    def __init__(self, options: Options):
        self.options = options
        self.cost: Decimal | None = None

    def health_check(self) -> str:
        if not self.options.apify_live:
            return "live_disabled"
        if not self.options.apify_api_token.get_secret_value().strip():
            return "auth_required"
        return "ready" if self.options.ceiling() else "pricing_required"

    def run(
        self, actor: str, inputs: dict[str, Any]
    ) -> tuple[str, dict[str, Any], Decimal | None]:
        if self.health_check() != "ready":
            raise PermissionError(self.health_check())

        def identifier(value: str) -> str:
            if not re.fullmatch("[A-Za-z0-9_~-]+", value):
                raise ValueError("Invalid identifier")
            return value

        self.cost = None
        with httpx.Client(
            base_url="https://api.apify.com/v2/",
            timeout=30,
            headers={
                "Authorization": "Bearer "
                + self.options.apify_api_token.get_secret_value()
            },
        ) as http:
            args: dict[str, str | int] = {
                "maxItems": self.options.max_items,
                "maxTotalChargeUsd": str(self.options.ceiling()),
            }
            state = (
                http.post(f"acts/{identifier(actor)}/runs", params=args, json=inputs)
                .raise_for_status()
                .json()["data"]
            )
            run = identifier(state["id"])
            for poll in range(61):
                if state["status"] in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
                    if state.get("usageTotalUsd") is not None:
                        cost = Decimal(str(state["usageTotalUsd"]))
                        if cost.is_finite() and cost >= 0:
                            self.cost = cost
                    if state["status"] != "SUCCEEDED":
                        raise RuntimeError("Actor failed")
                    dataset = identifier(state["defaultDatasetId"])
                    items = (
                        http.get(f"datasets/{dataset}/items", params={"limit": 2})
                        .raise_for_status()
                        .json()
                    )
                    if len(items) != 1:
                        raise ValueError("Expected one comparison group")
                    return run, items[0], self.cost
                if poll == 60:
                    break
                time.sleep(2)
                try:
                    state = (
                        http.get(f"actor-runs/{run}").raise_for_status().json()["data"]
                    )
                except httpx.TimeoutException:
                    break
            with suppress(httpx.HTTPError):
                http.post(f"actor-runs/{run}/abort")
            raise TimeoutError("Actor timeout")
