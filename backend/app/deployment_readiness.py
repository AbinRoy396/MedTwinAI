"""Non-mutating startup and operator preflight checks."""

import os
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from .config import get_settings, read_secret
from .clinical_grants import GRANTS, role_permissions_ok
from .document_storage import FixedDocumentRetention, PrivateFileStorage

MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"
DISABLED_CAPABILITIES = (
    "MEDTWIN_DOCUMENT_API", "MEDTWIN_DOCUMENT_WORKER", "MEDTWIN_CLINICAL_PUBLICATION",
    "MEDTWIN_AUTOMATIC_TWIN_UPDATES", "MEDTWIN_DOCUMENT_MEDICATION_MUTATIONS",
)
ROLE_DSNS = ("DATABASE_URL", "MEDTWIN_WORKER_DATABASE_URL",
             "MEDTWIN_PUBLICATION_DATABASE_URL", "MEDTWIN_PROJECTION_DATABASE_URL")
CLINICAL_TABLES = (
    "medtwin_documents", "medtwin_document_runs", "medtwin_document_candidates",
    "medtwin_document_reviews", "medtwin_document_replays", "medtwin_clinical_lab_events",
    "medtwin_clinical_lab_provenance", "medtwin_publication_receipts", "medtwin_access_audit",
    "medtwin_schema_migrations",
)
PROBE_CONNECT = {"connect_timeout": 5, "options": "-c statement_timeout=3000 -c lock_timeout=2000"}


class ReadinessError(RuntimeError):
    """Only fixed, sanitized codes cross the deployment boundary."""


def validate_runtime() -> str:
    if any(os.getenv(flag, "0") != "0" for flag in DISABLED_CAPABILITIES):
        raise ReadinessError("clinical_capabilities_disabled")
    storage = os.getenv("MEDTWIN_STORAGE", "postgres")
    auth = os.getenv("MEDTWIN_AUTH", "1")
    local = os.getenv("MEDTWIN_LOCAL_DEVELOPMENT", "0")
    if storage not in {"postgres", "json"} or auth not in {"0", "1"} or local not in {"0", "1"}:
        raise ReadinessError("invalid_runtime_configuration")
    if (auth == "0" and local != "1") or (auth == "1" and storage != "postgres"):
        raise ReadinessError("invalid_authentication_configuration")
    return storage


def check_workspace():
    """Check the existing workspace migration ledger without invoking its writer."""
    if validate_runtime() == "json":
        return
    try:
        target = make_url(get_settings().database_url)
        if target.drivername != "postgresql+psycopg":
            raise ReadinessError("invalid_database_configuration")
        engine = create_engine(target, hide_parameters=True, connect_args=PROBE_CONNECT)
    except (SQLAlchemyError, RuntimeError, ImportError) as error:
        if isinstance(error, ReadinessError):
            raise
        raise ReadinessError("invalid_database_configuration") from None
    try:
        with engine.connect() as connection:
            version = connection.execute(text("SHOW server_version_num")).scalar_one()
            if int(version) // 10_000 != 16:
                raise ReadinessError("workspace_database_version_unsupported")
            if connection.execute(text("SELECT to_regclass('medtwin_schema_migrations')")).scalar_one() is None:
                raise ReadinessError("workspace_migrations_required")
            installed = set(connection.execute(text("SELECT version FROM medtwin_schema_migrations")).scalars())
            if not {item.stem for item in MIGRATIONS.glob("*.sql")} <= installed:
                raise ReadinessError("workspace_migrations_required")
    except SQLAlchemyError:
        raise ReadinessError("workspace_database_unavailable") from None
    finally:
        engine.dispose()


def clinical_foundation_blockers() -> tuple[str, ...]:
    """Probe configuration and connectivity. External security approval is always required."""
    storage = validate_runtime()
    blockers = []
    if (storage != "postgres" or os.getenv("MEDTWIN_AUTH", "1") != "1"
            or os.getenv("MEDTWIN_AUTH_COOKIE_SECURE", "1") != "1"
            or os.getenv("MEDTWIN_LOCAL_DEVELOPMENT", "0") != "0"):
        blockers.append("secure_workspace_authentication_required")
    urls = []
    for name in ROLE_DSNS:
        try:
            url = make_url(read_secret(name, file_only=True) or "")
            # Disallow libpq service/host/user/credential overrides in this profile.
            if (url.drivername != "postgresql+psycopg" or not all((url.username, url.password, url.host, url.database))
                    or url.password == "change-me-for-local-development"
                    or url.query.get("sslmode") != "verify-full" or set(url.query) - {"sslmode", "sslrootcert"}):
                raise ValueError
            urls.append(url)
        except (SQLAlchemyError, ValueError):
            blockers.append("invalid_" + name.lower() + "_secret")
    if len(urls) == len(ROLE_DSNS):
        if (len({url.username for url in urls}) != len(urls)
                or len({(url.host, url.port or 5432, url.database) for url in urls}) != 1):
            blockers.append("database_role_separation_required")
        else:
            schemas = set()
            for role, url in zip(GRANTS, urls):
                engine = None
                try:
                    engine = create_engine(url, hide_parameters=True, connect_args=PROBE_CONNECT)
                    with engine.connect() as connection:
                        state = connection.execute(text("""
                            SELECT current_user, (SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()),
                                current_setting('server_version_num')::integer / 10000, current_schema()
                        """)).one()
                        schemas.add(state[3])
                        if state[0] != url.username or state[1] is not True or state[2] != 16:
                            blockers.append("database_identity_tls_or_version_unverified")
                        if not all(connection.execute(text("SELECT to_regclass(format('%I.%I', current_schema(), :table)) IS NOT NULL"),
                                                      {"table": table}).scalar_one() for table in CLINICAL_TABLES):
                            blockers.append("clinical_migrations_required")
                        else:
                            expected = {"006_clinical_documents", "007_clinical_publication",
                                        "008_clinical_lock_capabilities"}
                            installed = set(connection.exec_driver_sql(
                                "SELECT version FROM medtwin_schema_migrations"
                            ).scalars())
                            if not expected <= installed or not connection.exec_driver_sql("""
                                SELECT count(*) = 3 FROM pg_catalog.pg_constraint
                                WHERE (conrelid = 'medtwin_clinical_lab_events'::regclass
                                    AND pg_get_constraintdef(oid) IN ('UNIQUE (patient_id, corrects_event_id)'))
                                   OR (conrelid = 'medtwin_clinical_lab_provenance'::regclass
                                    AND pg_get_constraintdef(oid) = 'UNIQUE (patient_id, review_id)')
                                   OR (conrelid = 'medtwin_publication_receipts'::regclass
                                    AND pg_get_constraintdef(oid) = 'PRIMARY KEY (patient_id, event_id)')
                            """).scalar_one():
                                blockers.append("clinical_constraints_or_ledger_unverified")
                            other_roles = [entry.username for entry in urls if entry.username != url.username]
                            cross_role = connection.execute(text("""
                                SELECT EXISTS (SELECT 1 FROM pg_catalog.pg_roles
                                WHERE rolname = ANY(:roles) AND pg_has_role(oid, 'MEMBER'))
                            """), {"roles": other_roles}).scalar_one()
                            if cross_role or not role_permissions_ok(connection, role):
                                blockers.append("clinical_" + role + "_permissions_unverified")
                except (SQLAlchemyError, ImportError):
                    blockers.append("clinical_database_unavailable")
                finally:
                    if engine is not None:
                        engine.dispose()
            if len(schemas) != 1 or not next(iter(schemas), None) or "public" in schemas:
                blockers.append("dedicated_clinical_schema_unverified")
    try:
        storage_key = bytes.fromhex(read_secret("MEDTWIN_STORAGE_SCOPE_KEY", file_only=True) or "")
        cursor_key = bytes.fromhex(read_secret("MEDTWIN_CURSOR_SIGNING_KEY", file_only=True) or "")
        if min(len(storage_key), len(cursor_key)) < 32 or storage_key == cursor_key:
            raise ValueError
        FixedDocumentRetention(int(os.getenv("MEDTWIN_DOCUMENT_RETENTION_DAYS", "")))
        store = PrivateFileStorage(Path(os.getenv("MEDTWIN_PRIVATE_DOCUMENT_ROOT", "")), storage_key)
    except (OSError, ValueError):
        blockers.append("invalid_private_storage_configuration")
    else:
        store.close()
    blockers.append("target_security_approval_required")
    return tuple(dict.fromkeys(blockers))
