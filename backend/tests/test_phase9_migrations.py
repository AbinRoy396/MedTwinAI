from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from shutil import copyfile

import pytest
from sqlalchemy.exc import ProgrammingError

from app.postgres_store import migrate


MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"


def ledger(connection):
    return set(connection.exec_driver_sql("SELECT version FROM medtwin_schema_migrations").scalars())


def test_fresh_concurrent_migration_and_replay(postgres_schema):
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(migrate, (postgres_schema, postgres_schema))) == [None, None]
    migrate(postgres_schema)
    with postgres_schema.connect() as conn:
        assert ledger(conn) == {path.stem for path in MIGRATIONS.glob("*.sql")}
        assert conn.exec_driver_sql("SELECT to_regclass('medtwin_publication_receipts')").scalar_one()


def test_workspace_upgrade_preserves_rows(postgres_schema, tmp_path):
    for path in sorted(MIGRATIONS.glob("*.sql"))[:5]:
        copyfile(path, tmp_path / path.name)
    migrate(postgres_schema, directory=tmp_path)
    with postgres_schema.begin() as conn:
        conn.exec_driver_sql("INSERT INTO medtwin_patients (patient_id, profile) VALUES ('synthetic-upgrade', '{}')")
    migrate(postgres_schema)
    with postgres_schema.connect() as conn:
        assert conn.exec_driver_sql("SELECT patient_id FROM medtwin_patients").scalar_one() == "synthetic-upgrade"
        assert {"006_clinical_documents", "007_clinical_publication"} <= ledger(conn)


@pytest.mark.parametrize("conflict", [False, True])
def test_failed_ddl_rolls_back_and_preserves_preexisting_objects(postgres_schema, tmp_path, conflict):
    if conflict:
        with postgres_schema.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE medtwin_documents (sentinel text)")
            conn.exec_driver_sql("INSERT INTO medtwin_documents VALUES ('synthetic-existing-object')")
        directory = None
    else:
        migration = MIGRATIONS / "006_clinical_documents.sql"
        copyfile(migration, tmp_path / migration.name)
        directory = tmp_path
    with pytest.raises(ProgrammingError) as exc:
        migrate(postgres_schema, directory=directory)
    assert exc.value.orig.sqlstate == ("42P07" if conflict else "42P01")
    with postgres_schema.connect() as conn:
        assert conn.exec_driver_sql("SELECT to_regclass('medtwin_schema_migrations')").scalar_one() is None
        if conflict:
            assert conn.exec_driver_sql("SELECT sentinel FROM medtwin_documents").scalar_one() == "synthetic-existing-object"

def test_migrated_scoped_keys_reject_invalid_corrections_and_provenance(postgres_schema):
    from sqlalchemy.exc import IntegrityError

    migrate(postgres_schema)
    event = "00000000-0000-0000-0000-000000000001"
    nonexistent = "00000000-0000-0000-0000-000000000002"
    with postgres_schema.begin() as conn:
        conn.exec_driver_sql("INSERT INTO medtwin_patients (patient_id, profile) VALUES ('a', '{}'), ('b', '{}')")
        conn.exec_driver_sql("""
            INSERT INTO medtwin_clinical_lab_events (patient_id,event_id,event_revision,lab_code,published_at,payload)
            VALUES ('a',%s,1,'glucose',now(),'{}')
        """, (event,))
        for sql, params, code in (
            ("""INSERT INTO medtwin_clinical_lab_events
                (patient_id,event_id,event_revision,lab_code,corrects_event_id,published_at,payload)
                VALUES ('b',%s,2,'glucose',%s,now(),'{}')""", (nonexistent, event), "23503"),
            ("""INSERT INTO medtwin_clinical_lab_provenance
                (patient_id,event_id,document_id,run_id,candidate_id,review_id)
                VALUES ('a',%s,%s,%s,%s,%s)""", (event, *(nonexistent,) * 4), "23503"),
            ("""INSERT INTO medtwin_clinical_lab_events
                (patient_id,event_id,event_revision,lab_code,published_at,payload)
                VALUES ('a',%s,1,'glucose',now(),'{}')""", (event,), "23505"),
        ):
            with pytest.raises(IntegrityError) as error, conn.begin_nested():
                conn.exec_driver_sql(sql, params)
            assert error.value.orig.sqlstate == code
