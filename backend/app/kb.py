"""Import reviewed professional research into the local workspace."""

import argparse
from pathlib import Path

from app.core.database import engine
from app.repositories.catalog import Catalog, resolve_context
from app.repositories.knowledge import Knowledge
from app.services.vault import import_vault


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["import"])
    parser.add_argument("--vault", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not args.vault.is_dir():
        parser.error("Vault directory required")
    with engine().begin() as db:
        context = resolve_context(db)
        repo = Knowledge(Catalog(db, context.workspace_id, context.user_id, write=True))
        count, errors = import_vault(repo, args.vault, args.dry_run)
    for message in errors:
        print(message)
    print(
        f"{'Dry run' if args.dry_run else 'Import'}: {count} new claim origins, {len(errors)} errors"
    )


if __name__ == "__main__":
    main()
