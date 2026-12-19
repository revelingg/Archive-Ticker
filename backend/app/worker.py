"""Run one bounded collection or schedule a recurring cycle."""

import argparse
from datetime import UTC, datetime
from importlib import import_module
from pathlib import Path
from uuid import UUID

from app.core.database import engine
from app.providers.apify import Options
from app.providers.social import SOURCES
from app.repositories.collection import collection_cadence, monitored, redact
from app.repositories.radar import radar, record_cycle
from app.services.collection import Cycle, collect, reconcile, scheduled
from app.services.score_job import score


def run_score() -> None:
    with engine().begin() as db:
        print(score(db))


def collection_cycle(options: Options) -> None:
    """Reconcile once, then refresh Trends for all monitored targets."""
    reconcile(engine().begin, options)
    with engine().begin() as db:
        targets = monitored(db)
        cycles = {target: Cycle(radar(db, target)) for target in targets}
    for target, cycle in cycles.items():
        scheduled(engine().begin, options, "apify_google_trends", target, cycle)
        if cycle.capped:
            run_score()
            return
    with engine().begin() as db:
        for cycle in cycles.values():
            record_cycle(
                db, cycle.plan, cycle.seen, cycle.failed, options.radar_empty_cycles
            )

    run_score()


def niche_cycle(options: Options) -> None:
    from app.services.niche import cycle

    print(cycle(engine().begin, options, datetime.now(UTC)))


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
    commands.add_parser("score")
    commands.add_parser("schedule")
    commands.add_parser("redact")
    commands.add_parser("reconcile")
    plan = commands.add_parser("plan")
    plan.add_argument("--seed", required=True)
    plan.add_argument("--dry-run", action="store_true")
    settlement = commands.add_parser(
        "settle-refusal", help="Settle the verified 2026-12-17 quota refusal"
    )
    settlement.add_argument("--id", required=True, type=UUID)
    settlement.add_argument("--model", required=True)
    args = parser.parse_args()
    if args.command == "settle-refusal":
        from app.repositories.plans import release_refusal

        try:
            with engine().begin() as db:
                release_refusal(db, args.id, historical_model=args.model)
        except ValueError as error:
            print(str(error))
            return 1
        print("Planner refusal settled at zero cost")
        return 0
    if args.command == "plan":
        from pydantic import ValidationError

        from app.providers.planner import Options as PlannerOptions
        from app.services.plans import generate

        try:
            options_plan = PlannerOptions()
            options_plan.check()
            print(
                generate(
                    engine(), args.seed, args.dry_run, options_plan
                ).model_dump_json(indent=2)
            )
        except ValidationError:
            print("Invalid planner configuration")
            return 1
        except ValueError as error:
            print(str(error))
            return 1
        return 0
    if args.command == "redact":
        expire()
        return 0
    if args.command == "score":
        run_score()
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
    days = {"biweekly": 14, "weekly": 7, "daily": 1}[options.social_schedule]
    with engine().begin() as db:
        collection_cadence(db, days * 24)
    scheduler = import_module("apscheduler.schedulers.blocking").BlockingScheduler(
        timezone="UTC"
    )
    scheduler.add_job(
        collection_cycle,
        "interval",
        days=days,
        start_date=datetime(1970, 1, 5, 4, tzinfo=UTC),
        args=[options],
        max_instances=1,
        coalesce=True,
    )
    if options.niche_enabled:
        scheduler.add_job(
            niche_cycle, "cron", day_of_week="mon", hour=1, args=[options]
        )
    scheduler.add_job(expire, "cron", hour=2)
    scheduler.start()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
