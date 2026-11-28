"""Provision a local synthetic-workspace account without exposing its password."""

import argparse
from getpass import getpass

from app.postgres_store import migrate
from app.workspace import ROLES, create_account

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("role", choices=ROLES)
    args = parser.parse_args()
    password = getpass("New workspace password: ")
    if password != getpass("Confirm new workspace password: "):
        parser.error("Passwords do not match.")
    migrate()
    create_account(args.username, args.role, password)
