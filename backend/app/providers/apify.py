"""Bounded Actor client. Never include request details in a persisted error."""

import re
import time
from contextlib import suppress
from decimal import Decimal, DecimalException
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


def _usd(value: Any) -> Decimal:
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0:
        raise ValueError("Invalid charge")
    return amount


def _observed(state: dict[str, Any]) -> Decimal:
    events = state.get("eventUsage") or {}
    return max(
        _usd(state.get("usageTotalUsd") or 0),
        sum((_usd(event["eventTotalUsd"]) for event in events.values()), Decimal(0)),
    )


def _settled_cost(
    state: dict[str, Any], items: int, observed: Decimal
) -> Decimal | None:
    events = state["pricingInfo"]["pricingPerEvent"]["actorChargeEvents"]
    starts = {
        name
        for name, event in events.items()
        if event.get("isOneTimeEvent") or name == "apify-actor-start"
    }
    primary = [name for name, event in events.items() if event.get("isPrimaryEvent")]
    if not primary:
        primary = [name for name in events if name not in starts]
    if len(primary) != 1 or primary[0] in starts:
        return None
    result = primary[0]
    price = _usd(events[result]["eventPriceUsd"])
    minimum = price * items

    # A start charge alone cannot demonstrate that result billing has caught up.
    counts = [
        state[key].get(result, 0)
        for key in ("chargedEventCounts", "accountedChargedEventCounts")
        if state.get(key) is not None
    ]
    if counts:
        if any(type(count) is not int or count < items for count in counts):
            return None
    elif not price or _usd(state["eventUsage"][result]["eventTotalUsd"]) < minimum:
        return None
    for name in starts:
        minimum += _usd(events[name]["eventPriceUsd"])
    return max(observed, _observed(state), minimum)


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
            observed = Decimal(0)
            for poll in range(61):
                observed = max(observed, _observed(state))
                if state["status"] in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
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
                    # Billing can lag success. Keep valid data and the reservation on failure.
                    with suppress(
                        httpx.HTTPError,
                        ValueError,
                        KeyError,
                        TypeError,
                        AttributeError,
                        DecimalException,
                    ):
                        final = (
                            http.get(f"actor-runs/{run}")
                            .raise_for_status()
                            .json()["data"]
                        )
                        self.cost = _settled_cost(final, len(items), observed)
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
