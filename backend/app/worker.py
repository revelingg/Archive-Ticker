"""Run one bounded collection or schedule a daily refresh."""

import argparse
from importlib import import_module
from pathlib import Path

from app.core.database import engine
from app.providers.apify import Options
from app.repositories.collection import monitored
from app.services.collection import collect


def daily(options: Options) -> None:
    with engine().begin() as db:
        targets = monitored(db)
    for target in targets:
        print(
            collect(engine().begin, options, "apify_google_trends", target), flush=True
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("collect")
    one.add_argument(
        "--source", choices=["apify_google_trends", "trends_csv"], required=True
    )
    one.add_argument("--entity", required=True)
    one.add_argument("--file", type=Path)
    one.add_argument("--dry-run", action="store_true")
    commands.add_parser("schedule")
    args = parser.parse_args()
    options = Options()
    if args.command == "collect":
        result = collect(
            engine().begin, options, args.source, args.entity, args.dry_run, args.file
        )
        print(result)
        return int(result.startswith("failed"))
    if not options.worker_schedule_enabled:
        print("Schedule disabled")
        return 0
    scheduler = import_module("apscheduler.schedulers.blocking").BlockingScheduler(
        timezone="UTC"
    )
    scheduler.add_job(
        daily, "cron", hour=3, args=[options], max_instances=1, coalesce=True
    )
    scheduler.start()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
