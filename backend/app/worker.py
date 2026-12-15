"""Run one bounded collection or schedule a daily refresh."""

import argparse
from importlib import import_module
from pathlib import Path

from app.core.database import engine
from app.providers.apify import Options
from app.providers.social import SOURCES
from app.repositories.collection import monitored, redact, social_cadence
from app.services.collection import collect, reconcile, settle


def daily(options: Options) -> None:
    settle(engine().begin, options)
    with engine().begin() as db:
        targets = monitored(db)
    for target in targets:
        print(
            collect(engine().begin, options, "apify_google_trends", target), flush=True
        )


def social(options: Options) -> None:
    settle(engine().begin, options)
    with engine().begin() as db:
        targets = monitored(db)
    for target in targets:
        for source in SOURCES:
            print(collect(engine().begin, options, source, target), flush=True)


def expire() -> None:
    with engine().begin() as db:
        print(redact(db))


def main() -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("collect")
    one.add_argument(
        "--source",
        choices=["apify_google_trends", "trends_csv", *SOURCES],
        required=True,
    )
    one.add_argument("--entity", required=True)
    one.add_argument("--file", type=Path)
    one.add_argument("--dry-run", action="store_true")
    commands.add_parser("schedule")
    commands.add_parser("redact")
    commands.add_parser("reconcile")
    args = parser.parse_args()
    if args.command == "redact":
        expire()
        return 0
    options = Options()
    if args.command == "reconcile":
        print(reconcile(engine().begin, options))
        return 0
    if args.command == "collect":
        result = collect(
            engine().begin, options, args.source, args.entity, args.dry_run, args.file
        )
        print(result)
        return int("failed:" in result)
    if not options.worker_schedule_enabled:
        print("Schedule disabled")
        return 0
    with engine().begin() as db:
        social_cadence(db, options.social_schedule == "daily")
    scheduler = import_module("apscheduler.schedulers.blocking").BlockingScheduler(
        timezone="UTC"
    )
    scheduler.add_job(
        daily, "cron", hour=3, args=[options], max_instances=1, coalesce=True
    )
    scheduler.add_job(
        social,
        "cron",
        hour=4,
        day_of_week="mon" if options.social_schedule == "weekly" else "*",
        args=[options],
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(expire, "cron", hour=2)
    scheduler.start()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
