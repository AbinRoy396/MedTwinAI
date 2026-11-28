"""Apply PostgreSQL migrations and optionally import a local demo JSON file."""

import argparse
from pathlib import Path

from app import postgres_store
from app.state_store import _read_state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-json", type=Path)
    args = parser.parse_args()
    postgres_store.migrate()
    if args.import_json:
        if not args.import_json.is_file():
            parser.error(f"State file does not exist: {args.import_json}")
        state = _read_state(args.import_json)
        if not any(state.values()):
            parser.error("State file contains no demo records.")
        postgres_store.import_legacy_state(state)


if __name__ == "__main__":
    main()
