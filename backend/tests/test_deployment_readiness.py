import pytest
from sqlalchemy.exc import ProgrammingError

from app import deployment_readiness as readiness
from app import serve
from app.config import get_settings
from test_clinical_publication_postgres import publication
from test_document_postgres import postgres_docs


@pytest.mark.parametrize("capability", readiness.DISABLED_CAPABILITIES)
def test_startup_rejects_clinical_capabilities(capability, monkeypatch, capsys):
    monkeypatch.setenv(capability, "1")
    monkeypatch.setattr("sys.argv", ["serve", "--check"])
    assert serve.main() == 1
    assert capsys.readouterr().err.strip() == "clinical_capabilities_disabled"


def test_database_url_file_and_secret_error_are_sanitized(tmp_path, monkeypatch):
    secret = tmp_path / "database"
    expected = "postgresql+psycopg://synthetic:synthetic-secret@localhost/test"
    secret.write_text(expected + "\n", encoding="utf-8")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL_FILE", str(secret))
    assert get_settings().database_url == expected
    assert "synthetic-secret" not in repr(get_settings())
    monkeypatch.setenv("DATABASE_URL", expected)
    with pytest.raises(RuntimeError, match="^invalid_database_configuration$"):
        get_settings()


def test_foundation_preflight_stays_blocked(monkeypatch, capsys):
    for name in readiness.ROLE_DSNS + ("MEDTWIN_STORAGE_SCOPE_KEY", "MEDTWIN_CURSOR_SIGNING_KEY"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name + "_FILE", raising=False)
    monkeypatch.setattr("sys.argv", ["serve", "--check-clinical-foundation"])
    assert serve.main() == 1
    report = capsys.readouterr().err.splitlines()
    assert {"invalid_database_url_secret", "invalid_private_storage_configuration",
            "target_security_approval_required"} <= set(report)


def test_workspace_preflight_never_creates_schema(postgres_schema, monkeypatch):
    engine = postgres_schema
    monkeypatch.setenv("MEDTWIN_STORAGE", "postgres")
    monkeypatch.setattr(readiness, "create_engine", lambda *args, **kwargs: engine)
    with pytest.raises(readiness.ReadinessError, match="^workspace_migrations_required$"):
        readiness.check_workspace()
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT to_regclass('medtwin_schema_migrations')").scalar_one() is None
        conn.exec_driver_sql("CREATE TABLE medtwin_schema_migrations (version text PRIMARY KEY)")
        for migration in readiness.MIGRATIONS.glob("*.sql"):
            conn.exec_driver_sql("INSERT INTO medtwin_schema_migrations VALUES (%s)", (migration.stem,))
    readiness.check_workspace()


def test_disposable_ledger_has_typed_dates_and_scoped_integrity(publication):
    engine, _, _, _, _ = publication
    with engine.connect() as conn:
        columns = dict(conn.exec_driver_sql("""
            SELECT column_name, data_type FROM information_schema.columns
            WHERE table_schema = current_schema() AND table_name = 'medtwin_clinical_lab_events'
        """).all())
        assert columns["publication_seq"] == "bigint"
        assert columns["effective_day"] == "date"
        assert columns["effective_instant"] == "timestamp with time zone"
        constraints = set(conn.exec_driver_sql("""
            SELECT pg_get_constraintdef(oid) FROM pg_constraint
            WHERE conrelid IN ('medtwin_clinical_lab_events'::regclass,
                'medtwin_publication_receipts'::regclass, 'medtwin_clinical_lab_provenance'::regclass)
        """).scalars())
        assert "UNIQUE (patient_id, corrects_event_id)" in constraints
        assert any(item.startswith("FOREIGN KEY (patient_id, event_id, event_revision, published_at)")
                   for item in constraints)
        assert any(item.startswith("FOREIGN KEY (patient_id, document_id, run_id, candidate_id, review_id)")
                   for item in constraints)
        indexes = set(conn.exec_driver_sql("""
            SELECT indexname FROM pg_indexes WHERE schemaname = current_schema()
            AND tablename = 'medtwin_clinical_lab_events'
        """).scalars())
        assert {"medtwin_lab_publication_chronology", "medtwin_lab_publication_watermark"} <= indexes


@pytest.mark.parametrize(("grant", "allowed", "denied"), [
    ("SELECT ON medtwin_documents", "SELECT count(*) FROM medtwin_documents",
     "INSERT INTO medtwin_clinical_lab_events DEFAULT VALUES"),
    ("UPDATE (state) ON medtwin_documents", "UPDATE medtwin_documents SET state = 'queued' WHERE false",
     "UPDATE medtwin_document_reviews SET payload = '{}' WHERE false"),
    ("INSERT ON medtwin_access_audit", "INSERT INTO medtwin_access_audit (action, status) VALUES ('synthetic', 200)",
     "UPDATE medtwin_patients SET twin = '{}' WHERE false"),
    ("SELECT ON medtwin_publication_receipts", "SELECT count(*) FROM medtwin_publication_receipts",
     "DELETE FROM medtwin_clinical_lab_events WHERE false"),
], ids=["api", "worker", "publisher", "projection"])
def test_postgres_role_capability_boundaries(publication, grant, allowed, denied):
    engine, _, _, _, _ = publication
    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            # Role and grants exist only inside this disposable transaction.
            schema = conn.exec_driver_sql("SELECT current_schema()").scalar_one()
            role = schema + "_role"
            conn.exec_driver_sql(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOINHERIT")
            conn.exec_driver_sql(f"GRANT USAGE ON SCHEMA {schema} TO {role}")
            conn.exec_driver_sql(f"GRANT {grant} TO {role}")
            conn.exec_driver_sql(f"GRANT SELECT (username) ON medtwin_sessions TO {role}")
            conn.exec_driver_sql(f"SET LOCAL ROLE {role}")
            conn.exec_driver_sql(allowed)
            for statement in (denied, "CREATE TABLE synthetic_forbidden (id int)",
                              "SELECT password_digest FROM medtwin_users",
                              "SELECT username FROM medtwin_sessions FOR SHARE"):
                with pytest.raises(ProgrammingError) as error, conn.begin_nested():
                    conn.exec_driver_sql(statement)
                assert error.value.orig.sqlstate == "42501"
        finally:
            transaction.rollback()
