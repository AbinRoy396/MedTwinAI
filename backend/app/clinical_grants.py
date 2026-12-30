"""Operator-controlled grants for an owner-provisioned schema and pre-created roles."""

import argparse
import re

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from .config import read_secret


LEDGER = ("SELECT", "medtwin_schema_migrations")
AUDIT = ("INSERT", "medtwin_access_audit")
DOCUMENT_READS = tuple(("SELECT", table) for table in (
    "medtwin_documents", "medtwin_document_runs", "medtwin_document_candidates", "medtwin_document_reviews",
))
PUBLICATION_READS = tuple(("SELECT", table) for table in (
    "medtwin_clinical_lab_events", "medtwin_clinical_lab_provenance", "medtwin_publication_receipts",
))
PROJECTION_READS = DOCUMENT_READS + PUBLICATION_READS + (("SELECT (patient_id, twin)", "medtwin_patients"),
    ("SELECT (patient_id, file_id, review_state, expires_at)", "medtwin_medical_files"),)
GRANTS = {
    "workspace": (
        LEDGER, ("SELECT", "medtwin_users"),
        ("SELECT, INSERT, DELETE", "medtwin_sessions"), ("SELECT, INSERT, DELETE", "medtwin_assignments"),
        ("SELECT, INSERT, UPDATE", "medtwin_research_consent"),
        ("SELECT, INSERT, UPDATE", "medtwin_login_sources"), ("SELECT, INSERT, UPDATE", "medtwin_login_accounts"),
        ("SELECT, INSERT, UPDATE", "medtwin_patients"), ("SELECT, INSERT, UPDATE", "medtwin_predictions"),
        ("SELECT (patient_id, username)", "medtwin_patient_owners"),
        *(("SELECT", table) for table in (
            "medtwin_safety_charts", "medtwin_patient_observations", "medtwin_patient_allergies",
            "medtwin_benchmark_permission",
            "medtwin_patient_conditions", "medtwin_medication_references", "medtwin_clinical_rule_versions",
            "medtwin_safety_sources", "medtwin_drug_interaction_rules", "medtwin_adverse_effect_references",
        )),
        *(("SELECT, INSERT", table) for table in (
            "medtwin_patient_symptoms", "medtwin_patient_medications", "medtwin_clinician_reviews",
            "medtwin_medication_safety_alerts", "medtwin_twin_simulations", "medtwin_ecg_analyses",
            "medtwin_medication_screens", "medtwin_ecg_reviews", "medtwin_twin_revisions",
            "medtwin_twin_encounters",
            "medtwin_benchmark_runs", "medtwin_benchmark_reviews",
        )),
        ("SELECT, INSERT", "medtwin_clinical_idempotency"), ("INSERT", "medtwin_review_revisions"), AUDIT,
        ("INSERT", "medtwin_access_events"),
        ("INSERT, UPDATE (state, revision)", "medtwin_documents"),
        ("UPDATE (revision, terminal, latest_review_id)", "medtwin_document_candidates"),
        ("INSERT", "medtwin_document_reviews"), ("SELECT, INSERT", "medtwin_document_replays"),
        ("SELECT, INSERT", "medtwin_scan_report_reviews"),
        ("SELECT, INSERT", "medtwin_imaging_studies"), ("SELECT, INSERT", "medtwin_imaging_series"),
        ("SELECT, INSERT, UPDATE (review_state, conflict_code)", "medtwin_medical_files"),
        *DOCUMENT_READS,
    ),
    "worker": (
        LEDGER, ("SELECT", "medtwin_documents"),
        ("UPDATE (state, revision, active_run, attempts, lease_until, failure_code, retryable)", "medtwin_documents"),
        ("SELECT, INSERT", "medtwin_document_runs"),
        ("UPDATE (result, failure_code, page_issues, extracted_pages, finished_at)", "medtwin_document_runs"),
        ("INSERT", "medtwin_document_candidates"), ("SELECT (blob_reference, patient_id, file_id, review_state, expires_at)", "medtwin_medical_files"), AUDIT,
    ),
    "publisher": (LEDGER, *PROJECTION_READS, AUDIT, *(("INSERT", table) for _, table in PUBLICATION_READS)),
    "projection": (LEDGER, *PROJECTION_READS, ("SELECT", "medtwin_scan_report_reviews"),
                   ("SELECT (study_uid, series_uid, category, technical)", "medtwin_medical_files")),
}
AUTH_LOCKS = ("medtwin_lock_session(text)", "medtwin_lock_assignment(text,text)")
LOCKS = {role: ("medtwin_lock_document(text,uuid)",) + (AUTH_LOCKS if role != "worker" else ()) for role in GRANTS}


def apply_grants(connection, role_names, *, expected_schema=None):
    """Grant only to distinct pre-created roles. Use a dedicated owner-controlled schema."""
    if set(role_names) != set(GRANTS) or len(set(role_names.values())) != len(GRANTS):
        raise ValueError("invalid_clinical_role_configuration")
    attributes = connection.execute(text("""
        SELECT rolname, rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls OR rolreplication
        FROM pg_catalog.pg_roles WHERE rolname = ANY(:names)
    """), {"names": list(role_names.values())}).all()
    if len(attributes) != len(GRANTS) or any(privileged for _, privileged in attributes):
        raise ValueError("invalid_clinical_role_configuration")
    schema_name = connection.exec_driver_sql("SELECT current_schema()").scalar_one()
    if not schema_name or schema_name in {"public", "pg_catalog", "information_schema"} or schema_name.startswith("pg_"):
        raise ValueError("dedicated_clinical_schema_required")
    if expected_schema is not None and schema_name != expected_schema:
        raise ValueError("clinical_grant_schema_mismatch")
    quote = connection.dialect.identifier_preparer.quote_identifier
    schema = quote(schema_name)
    owns_schema = connection.execute(text("""
        SELECT pg_has_role(nspowner, 'USAGE') FROM pg_namespace WHERE nspname=:schema
    """), {"schema": schema_name}).scalar_one()
    if not owns_schema:
        raise ValueError("clinical_grant_owner_required")
    tables = sorted({table for privileges in GRANTS.values() for _, table in privileges})
    routines = sorted({routine for signatures in LOCKS.values() for routine in signatures})
    for objects, catalog, resolver, owner in (
        (tables, "pg_class", "to_regclass", "relowner"),
        (routines, "pg_proc", "to_regprocedure", "proowner"),
    ):
        qualified = [f"{schema}.{name}" for name in objects]
        rows = connection.execute(text(f"""
            SELECT name, object.oid IS NOT NULL, pg_has_role(object.{owner}, 'USAGE')
            FROM unnest(CAST(:objects AS text[])) AS target(name)
            LEFT JOIN pg_catalog.{catalog} AS object ON object.oid=pg_catalog.{resolver}(name)
        """), {"objects": qualified}).all()
        for name, exists, owned in rows:
            if not exists:
                raise ValueError(f"clinical_grant_object_missing: {name}")
            if not owned:
                raise ValueError("clinical_grant_owner_required")
    for role, name in role_names.items():
        if connection.execute(text("SELECT has_schema_privilege(:role, :schema, 'CREATE')"),
                              {"role": name, "schema": schema_name}).scalar_one():
            raise ValueError("clinical_runtime_schema_create_forbidden")
    for role, name in role_names.items():
        recipient = quote(name)
        connection.exec_driver_sql(f"GRANT USAGE ON SCHEMA {schema} TO {recipient}")
        for privileges, table in GRANTS[role]:
            connection.exec_driver_sql(f"GRANT {privileges} ON {schema}.{table} TO {recipient}")
        for signature in LOCKS[role]:
            connection.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {schema}.{signature} TO {recipient}")


def verify_grant_target(connection, *, expected_database, expected_schema):
    """Fail closed unless the owner connection matches its explicitly isolated target."""
    database, schema, loopback = connection.execute(text("""
        SELECT current_database(), current_schema(),
               inet_server_addr() <<= inet '127.0.0.0/8' OR inet_server_addr() = inet '::1'
    """)).one()
    if database != expected_database:
        raise ValueError("clinical_grant_database_mismatch")
    if schema != expected_schema:
        raise ValueError("clinical_grant_schema_mismatch")
    if not loopback:
        raise ValueError("clinical_grant_loopback_required")


def role_permissions_ok(connection, role):
    """Check effective grants in the login context, including inherited forbidden writes."""
    def table_privilege(table, privilege, *, any_column=False):
        function = "has_any_column_privilege" if any_column else "has_table_privilege"
        return connection.execute(text(f"SELECT {function}(:table, :privilege)"),
                                  {"table": table, "privilege": privilege}).scalar_one()

    for privileges, table in GRANTS[role]:
        for item in re.findall(r"[A-Z]+(?: \([^)]*\))?", privileges):
            privilege, _, columns = item.partition(" (")
            if columns:
                for column in columns[:-1].split(", "):
                    if not connection.execute(text("SELECT has_column_privilege(:table,:column,:privilege)"),
                                              {"table": table, "column": column, "privilege": privilege}).scalar_one():
                        return False
            elif not table_privilege(table, privilege):
                return False
    for signature in LOCKS[role]:
        if not connection.execute(text("SELECT has_function_privilege(:routine,'EXECUTE')"),
                                  {"routine": signature}).scalar_one():
            return False
    if connection.exec_driver_sql("""
        SELECT has_schema_privilege(current_schema(), 'CREATE') OR
               rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls OR rolreplication
        FROM pg_catalog.pg_roles WHERE rolname = current_user
    """).scalar_one():
        return False
    if connection.exec_driver_sql("""
        SELECT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname IN (
            'pg_read_all_data', 'pg_write_all_data', 'pg_read_server_files',
            'pg_write_server_files', 'pg_execute_server_program'
        ) AND pg_has_role(oid, 'MEMBER'))
    """).scalar_one():
        return False
    if role != "workspace" and any(table_privilege("medtwin_users", privilege, any_column=True)
                                   for privilege in ("SELECT", "UPDATE")):
        return False
    ledger_tables = [table for _, table in PUBLICATION_READS]
    if any(table_privilege(table, "UPDATE", any_column=True) or table_privilege(table, "DELETE")
           or table_privilege(table, "TRUNCATE") for table in ledger_tables):
        return False
    if role != "publisher" and any(table_privilege(table, "INSERT", any_column=True) for table in ledger_tables):
        return False
    if role == "worker" and any(connection.execute(text("SELECT has_function_privilege(:fn,'EXECUTE')"),
                                                   {"fn": signature}).scalar_one() for signature in AUTH_LOCKS):
        return False
    if any(table_privilege("medtwin_access_audit", privilege, any_column=True)
           for privilege in ("SELECT", "UPDATE")) or any(
        table_privilege("medtwin_access_audit", privilege) for privilege in ("DELETE", "TRUNCATE")
    ):
        return False
    if table_privilege("medtwin_access_events", "UPDATE", any_column=True) or any(
        table_privilege("medtwin_access_events", privilege) for privilege in ("DELETE", "TRUNCATE")
    ):
        return False
    if role == "projection":
        for table in (*ledger_tables, *(table for _, table in DOCUMENT_READS), "medtwin_patients",
                      "medtwin_sessions", "medtwin_assignments", "medtwin_document_replays", "medtwin_access_audit",
                      "medtwin_scan_report_reviews", "medtwin_medical_files"):
            if any(table_privilege(table, privilege, any_column=True) for privilege in ("INSERT", "UPDATE")):
                return False
            if any(table_privilege(table, privilege) for privilege in ("DELETE", "TRUNCATE")):
                return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-database", required=True,
                        help="Expected database name of the disposable isolated target")
    parser.add_argument("--schema", required=True, help="Expected dedicated schema on the isolated target")
    parser.add_argument("--confirm-isolated", action="store_true", required=True,
                        help="Confirm the explicitly named database and schema are isolated and disposable")
    for role in GRANTS:
        parser.add_argument(f"--{role}", required=True)
    roles = vars(parser.parse_args())
    expected_database = roles.pop("expected_database")
    expected_schema = roles.pop("schema")
    roles.pop("confirm_isolated")
    try:
        url = make_url(read_secret("DATABASE_URL") or "")
    except (ValueError, ArgumentError):
        parser.error("An explicit PostgreSQL DATABASE_URL or DATABASE_URL_FILE is required.")
    if (url.drivername != "postgresql+psycopg" or url.host not in {"localhost", "127.0.0.1", "::1"}
            or set(url.query) - {"options"}):
        parser.error("This command requires a loopback PostgreSQL database.")
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            verify_grant_target(connection, expected_database=expected_database,
                                expected_schema=expected_schema)
            apply_grants(connection, roles, expected_schema=expected_schema)
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
