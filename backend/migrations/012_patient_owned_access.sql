ALTER TABLE medtwin_users DROP CONSTRAINT medtwin_users_role_check;
ALTER TABLE medtwin_users ADD CONSTRAINT medtwin_users_role_check
    CHECK (role IN ('administrator', 'clinician_reviewer', 'researcher', 'patient', 'doctor'));

CREATE TABLE medtwin_patient_owners (
    patient_id text PRIMARY KEY REFERENCES medtwin_patients (patient_id) ON DELETE RESTRICT,
    username text NOT NULL UNIQUE REFERENCES medtwin_users (username) ON DELETE RESTRICT,
    public_id uuid NOT NULL UNIQUE,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE medtwin_doctor_verifications (
    username text PRIMARY KEY REFERENCES medtwin_users (username) ON DELETE CASCADE,
    status text NOT NULL CHECK (status IN ('pending', 'verified', 'suspended', 'rejected')),
    display_name text NOT NULL CHECK (length(display_name) BETWEEN 1 AND 120),
    jurisdiction text NOT NULL CHECK (length(jurisdiction) BETWEEN 1 AND 120),
    submitted_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    decided_by text REFERENCES medtwin_users (username),
    decided_at timestamptz,
    verification_reference text CHECK (verification_reference IS NULL OR length(verification_reference) <= 200),
    CHECK ((status = 'pending' AND decided_by IS NULL AND decided_at IS NULL)
        OR (status <> 'pending' AND decided_by IS NOT NULL AND decided_at IS NOT NULL))
);

CREATE TABLE medtwin_access_requests (
    request_id uuid PRIMARY KEY,
    patient_id text NOT NULL REFERENCES medtwin_patient_owners (patient_id) ON DELETE RESTRICT,
    doctor_username text NOT NULL REFERENCES medtwin_doctor_verifications (username) ON DELETE RESTRICT,
    requested_scopes text[] NOT NULL CHECK (
        cardinality(requested_scopes) BETWEEN 1 AND 5
        AND requested_scopes <@ ARRAY[
            'records:read', 'documents:review', 'clinical_notes:write',
            'clinical_records:amend', 'medications:manage'
        ]::text[]
    ),
    status text NOT NULL CHECK (status IN ('pending', 'approved', 'denied', 'cancelled')),
    requested_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    responded_at timestamptz,
    response_by text REFERENCES medtwin_users (username),
    CHECK ((status = 'pending' AND responded_at IS NULL AND response_by IS NULL)
        OR (status <> 'pending' AND responded_at IS NOT NULL AND response_by IS NOT NULL))
);

CREATE UNIQUE INDEX medtwin_access_requests_one_pending
    ON medtwin_access_requests (patient_id, doctor_username) WHERE status = 'pending';

CREATE TABLE medtwin_access_grants (
    grant_id uuid PRIMARY KEY,
    patient_id text NOT NULL REFERENCES medtwin_patient_owners (patient_id) ON DELETE RESTRICT,
    doctor_username text NOT NULL REFERENCES medtwin_doctor_verifications (username) ON DELETE RESTRICT,
    request_id uuid NOT NULL UNIQUE REFERENCES medtwin_access_requests (request_id) ON DELETE RESTRICT,
    scopes text[] NOT NULL CHECK (
        cardinality(scopes) BETWEEN 1 AND 5
        AND scopes <@ ARRAY[
            'records:read', 'documents:review', 'clinical_notes:write',
            'clinical_records:amend', 'medications:manage'
        ]::text[]
    ),
    status text NOT NULL CHECK (status IN ('active', 'revoked', 'expired')),
    granted_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    revoked_by text REFERENCES medtwin_users (username),
    CHECK (expires_at > granted_at),
    CHECK ((status = 'revoked') = (revoked_at IS NOT NULL)),
    CHECK ((status = 'revoked') = (revoked_by IS NOT NULL))
);

CREATE UNIQUE INDEX medtwin_access_grants_one_active
    ON medtwin_access_grants (patient_id, doctor_username) WHERE status = 'active';
CREATE INDEX medtwin_access_grants_doctor_active
    ON medtwin_access_grants (doctor_username, patient_id, expires_at) WHERE status = 'active';

CREATE TABLE medtwin_access_events (
    event_id uuid PRIMARY KEY,
    occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    actor_username text REFERENCES medtwin_users (username) ON DELETE SET NULL,
    patient_id text REFERENCES medtwin_patients (patient_id) ON DELETE SET NULL,
    grant_id uuid REFERENCES medtwin_access_grants (grant_id) ON DELETE SET NULL,
    action text NOT NULL CHECK (length(action) BETWEEN 1 AND 120),
    resource_category text NOT NULL CHECK (resource_category IN (
        'access_control', 'health_profile', 'medical_history', 'documents', 'digital_twin'
    )),
    outcome text NOT NULL CHECK (outcome IN ('allowed', 'denied', 'completed')),
    status_code integer NOT NULL CHECK (status_code BETWEEN 100 AND 599),
    details jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(details) = 'object')
);
CREATE INDEX medtwin_access_events_patient_time
    ON medtwin_access_events (patient_id, occurred_at DESC);
CREATE INDEX medtwin_access_events_actor_time
    ON medtwin_access_events (actor_username, occurred_at DESC);

CREATE TABLE medtwin_notification_preferences (
    patient_username text PRIMARY KEY REFERENCES medtwin_users (username) ON DELETE CASCADE,
    access_notifications text NOT NULL DEFAULT 'every_access'
        CHECK (access_notifications IN ('every_access', 'daily_summary', 'off')),
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE medtwin_notification_outbox (
    notification_id uuid PRIMARY KEY,
    event_id uuid NOT NULL REFERENCES medtwin_access_events (event_id) ON DELETE RESTRICT,
    patient_username text NOT NULL REFERENCES medtwin_users (username) ON DELETE RESTRICT,
    dedupe_key text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (patient_username, dedupe_key),
    UNIQUE (event_id, patient_username)
);

CREATE TABLE medtwin_notification_receipts (
    notification_id uuid NOT NULL REFERENCES medtwin_notification_outbox (notification_id) ON DELETE RESTRICT,
    patient_username text NOT NULL REFERENCES medtwin_users (username) ON DELETE RESTRICT,
    read_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (notification_id, patient_username)
);

CREATE TABLE medtwin_sharing_challenges (
    challenge_digest text PRIMARY KEY CHECK (challenge_digest ~ '^[0-9a-f]{64}$'),
    patient_id text NOT NULL REFERENCES medtwin_patient_owners (patient_id) ON DELETE CASCADE,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    expires_at timestamptz NOT NULL,
    consumed_at timestamptz,
    CHECK (expires_at > created_at)
);

CREATE FUNCTION medtwin_reject_phase20_audit_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'This patient access record is immutable';
END;
$$;

CREATE TRIGGER medtwin_access_events_immutable
    BEFORE UPDATE OR DELETE OR TRUNCATE ON medtwin_access_events
    FOR EACH STATEMENT EXECUTE FUNCTION medtwin_reject_phase20_audit_mutation();
CREATE TRIGGER medtwin_notification_outbox_immutable
    BEFORE UPDATE OR DELETE OR TRUNCATE ON medtwin_notification_outbox
    FOR EACH STATEMENT EXECUTE FUNCTION medtwin_reject_phase20_audit_mutation();
CREATE TRIGGER medtwin_patient_owners_immutable
    BEFORE UPDATE OR DELETE ON medtwin_patient_owners
    FOR EACH ROW EXECUTE FUNCTION medtwin_reject_phase20_audit_mutation();

DO $migration$
DECLARE
    namespace text := current_schema();
BEGIN
    EXECUTE format($ddl$
        CREATE OR REPLACE FUNCTION %1$I.medtwin_lock_assignment(text, text)
        RETURNS boolean
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog
        AS $body$
        BEGIN
            PERFORM 1 FROM %1$I.medtwin_assignments
            WHERE username = $1 AND patient_id = $2 FOR SHARE;
            IF FOUND THEN RETURN true; END IF;
            PERFORM 1 FROM %1$I.medtwin_patient_owners
            WHERE username = $1 AND patient_id = $2 FOR SHARE;
            IF FOUND THEN RETURN true; END IF;
            PERFORM 1 FROM %1$I.medtwin_access_grants g
            JOIN %1$I.medtwin_doctor_verifications d ON d.username = g.doctor_username
            JOIN %1$I.medtwin_users u ON u.username = g.doctor_username AND u.role = 'doctor'
            WHERE g.doctor_username = $1 AND g.patient_id = $2
              AND g.status = 'active' AND g.expires_at > clock_timestamp()
              AND d.status = 'verified'
            FOR SHARE OF g, d;
            RETURN FOUND;
        END;
        $body$
    $ddl$, namespace);
    EXECUTE format('REVOKE ALL ON FUNCTION %I.medtwin_lock_assignment(text, text) FROM PUBLIC', namespace);
END
$migration$;
