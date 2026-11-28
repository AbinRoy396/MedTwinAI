CREATE TABLE medtwin_users (
    username text PRIMARY KEY,
    role text NOT NULL CHECK (role IN ('administrator', 'clinician_reviewer', 'researcher')),
    password_salt text NOT NULL,
    password_digest text NOT NULL
);

CREATE TABLE medtwin_sessions (
    session_digest text PRIMARY KEY,
    username text NOT NULL REFERENCES medtwin_users (username) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);

CREATE TABLE medtwin_assignments (
    username text NOT NULL REFERENCES medtwin_users (username) ON DELETE CASCADE,
    patient_id text NOT NULL REFERENCES medtwin_patients (patient_id) ON DELETE CASCADE,
    PRIMARY KEY (username, patient_id)
);

CREATE TABLE medtwin_research_consent (
    patient_id text PRIMARY KEY REFERENCES medtwin_patients (patient_id) ON DELETE CASCADE,
    allowed boolean NOT NULL,
    recorded_by text NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE medtwin_access_audit (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    occurred_at timestamptz NOT NULL DEFAULT now(),
    username text,
    action text NOT NULL,
    patient_id text,
    status integer NOT NULL
);

CREATE INDEX medtwin_access_audit_login
    ON medtwin_access_audit (username, occurred_at) WHERE action = 'sign_in';
