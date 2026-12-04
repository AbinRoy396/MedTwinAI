from contextlib import contextmanager
from uuid import uuid4

import pytest
from sqlalchemy.exc import ProgrammingError

from app.clinical_history_projection import PostgresClinicalHistoryProjection
from app.clinical_grants import GRANTS, apply_grants, role_permissions_ok, verify_grant_target
from app.clinical_publication_postgres import PostgresClinicalPublication
from app.document_lifecycle import DocumentServiceError
from app.document_integration import DocumentIntegration, queue_extraction
from app.document_postgres import PostgresDocumentRepository, PostgresDocumentTransaction
from test_clinical_publication_postgres import accepted, publication
from test_document_postgres import PATIENT, SESSION, postgres_docs
from test_document_processing import pdf


class BoundRoleRepository(PostgresDocumentRepository):
    """Exercise real SQL with SET LOCAL ROLE in a rollback-only disposable transaction."""

    def __init__(self, connection, cursor_key):
        super().__init__(connection.engine, cursor_key)
        self.connection = connection

    @contextmanager
    def transaction(self):
        with self.connection.begin_nested():
            yield PostgresDocumentTransaction(self.connection, self.cursor_key)


def test_runtime_role_grants_publication_and_scope(publication, pdf, monkeypatch):
    engine, documents, service, _, _ = publication
    plan = accepted(publication, pdf)
    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            schema = conn.exec_driver_sql("SELECT current_schema()").scalar_one()
            names = {role: f"{schema}_{role}" for role in GRANTS}
            for name in names.values():
                conn.exec_driver_sql(f"CREATE ROLE {name} NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT")
            apply_grants(conn, names)
            apply_grants(conn, names)
            database = conn.exec_driver_sql("SELECT current_database()").scalar_one()
            verify_grant_target(conn, expected_database=database, expected_schema=schema)
            with pytest.raises(ValueError, match="clinical_grant_database_mismatch"):
                verify_grant_target(conn, expected_database="not_the_test_database", expected_schema=schema)
            with pytest.raises(ValueError, match="clinical_grant_schema_mismatch"):
                verify_grant_target(conn, expected_database=database, expected_schema="not_the_test_schema")
            with conn.begin_nested():
                conn.exec_driver_sql(f"SET LOCAL ROLE {names['workspace']}")
                with pytest.raises(ValueError, match="clinical_grant_owner_required"):
                    apply_grants(conn, names)
                conn.exec_driver_sql("RESET ROLE")

            original_workspace_grants = GRANTS["workspace"]
            monkeypatch.setitem(GRANTS, "workspace",
                                original_workspace_grants + (("SELECT", "medtwin_phase28_missing_object"),))
            with pytest.raises(ValueError, match="clinical_grant_object_missing"):
                apply_grants(conn, names)
            monkeypatch.setitem(GRANTS, "workspace", original_workspace_grants)

            for role, name in names.items():
                conn.exec_driver_sql(f"SET LOCAL ROLE {name}")
                assert role_permissions_ok(conn, role)
                conn.exec_driver_sql("RESET ROLE")

            repo = BoundRoleRepository(conn, documents.cursor_key)
            conn.exec_driver_sql(f"SET LOCAL ROLE {names['workspace']}")
            assert conn.exec_driver_sql("SELECT patient_id FROM medtwin_patient_owners").all() == []
            with pytest.raises(ProgrammingError) as error, conn.begin_nested():
                conn.exec_driver_sql("SELECT public_id FROM medtwin_patient_owners")
            assert error.value.orig.sqlstate == "42501"
            uploader = DocumentIntegration(repo, repo, storage=service.storage, retention=service.retention)
            record = uploader.upload(SESSION, PATIENT, uuid4(), pdf(["Glucose 120 mg/dL"]),
                                     "lab_report", "application/pdf", None).record
            conn.exec_driver_sql("RESET ROLE")
            conn.exec_driver_sql(f"SET LOCAL ROLE {names['worker']}")
            queue_extraction(repo, PATIENT, record.document.document_id, record.document.revision)
            assert repo.claim(PATIENT, record.document.document_id, uuid4()) is not None
            conn.exec_driver_sql("RESET ROLE")
            writer = PostgresClinicalPublication(repo)
            conn.exec_driver_sql(f"SET LOCAL ROLE {names['publisher']}")
            receipt = writer.publish(SESSION, plan)
            assert writer.publish(SESSION, plan) == receipt
            with pytest.raises(DocumentServiceError, match="forbidden"):
                writer.publish("research", plan)
            conn.exec_driver_sql("RESET ROLE")
            assert conn.exec_driver_sql("""
                SELECT count(*) FROM medtwin_access_audit WHERE split_part(action, ':', 1) = 'clinical_publication'
            """).scalar_one() == 1
            conn.exec_driver_sql(f"SET LOCAL ROLE {names['projection']}")
            reader = PostgresClinicalHistoryProjection(repo)
            assert reader.load_longitudinal_state(SESSION, PATIENT).timeline[0].event_id == str(receipt.event_id)
            with pytest.raises(DocumentServiceError, match="not_found"):
                reader.load_longitudinal_state(SESSION, "synthetic-b")
            for statement in (
                "UPDATE medtwin_patients SET twin = NULL",
                "DELETE FROM medtwin_clinical_lab_events",
                "INSERT INTO medtwin_access_audit (action,status) VALUES ('forbidden',200)",
                "SELECT password_digest FROM medtwin_users",
                "SELECT nextval('medtwin_clinical_lab_events_publication_seq_seq')",
            ):
                with pytest.raises(ProgrammingError) as error, conn.begin_nested():
                    conn.exec_driver_sql(statement)
                assert error.value.orig.sqlstate == "42501"
            conn.exec_driver_sql("RESET ROLE")
            conn.exec_driver_sql(f"GRANT UPDATE (twin) ON medtwin_patients TO {names['projection']}")
            conn.exec_driver_sql(f"SET LOCAL ROLE {names['projection']}")
            assert not role_permissions_ok(conn, "projection")
        finally:
            transaction.rollback()
