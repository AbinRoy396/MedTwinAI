"""Provision a new synthetic patient with explicit account links in an academic workspace."""
import argparse
from uuid import uuid4

from sqlalchemy import text

from .postgres_store import workspace_transaction
from .safety_fixtures import fixture, SCENARIOS
from .safety_review import capture
from .safety_store import install_reference, insert_chart, read_chart


def seed(reviewer, owner, scenario="declining"):
    patient = "safety-" + uuid4().hex
    with workspace_transaction(True) as conn:
        for user, role in ((reviewer, "clinician_reviewer"), (owner, "patient")):
            if not conn.execute(text("SELECT 1 FROM medtwin_users WHERE username=:u AND role=:r"),
                                dict(u=user, r=role)).scalar():
                raise ValueError("Provision separate reviewer and patient demo accounts first.")
        args = dict(p=patient, reviewer=reviewer, owner=owner, title=f"Synthetic · {scenario}")
        conn.execute(text("""INSERT INTO medtwin_patients(patient_id,profile)
            VALUES (:p,jsonb_build_object('patient_id',CAST(:p AS text),'display_name',CAST(:title AS text),
            'age',56,'sex','not_recorded','created_at',now()))"""), args)
        conn.execute(text("INSERT INTO medtwin_patient_owners(patient_id,username,public_id) VALUES (:p,:owner,gen_random_uuid())"), args)
        conn.execute(text("INSERT INTO medtwin_assignments VALUES (:reviewer,:p)"), args)
        install_reference(conn)
        insert_chart(conn, patient, fixture(scenario))
        capture(conn, patient, read_chart(conn, patient))
    return patient


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reviewer")
    parser.add_argument("owner")
    parser.add_argument("--scenario", choices=SCENARIOS, default="declining")
    args = parser.parse_args()
    print(seed(args.reviewer, args.owner, args.scenario))
