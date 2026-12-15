"""Explicit offline upgrade for synthetic snapshots already provisioned by migration 013."""
import argparse

from sqlalchemy import text

from .postgres_store import workspace_transaction
from .safety_review import capture
from .safety_store import RULE, install_reference, read_chart


def refresh(conn):
    install_reference(conn)
    patients = conn.execute(text("SELECT patient_id FROM medtwin_safety_charts WHERE synthetic ORDER BY patient_id")).scalars().all()
    for patient in patients:
        capture(conn, patient, read_chart(conn, patient))
    return len(patients)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic-only", action="store_true", required=True)
    parser.parse_args()
    with workspace_transaction(True) as connection:
        count = refresh(connection)
    print(f"Checked {count} synthetic charts against {RULE}")
