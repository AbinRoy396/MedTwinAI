-- Document lifecycle and verified review source ledger.
CREATE TABLE medtwin_documents (
    patient_id text NOT NULL REFERENCES medtwin_patients,
    document_id uuid NOT NULL,
    state text NOT NULL CHECK (state IN ('quarantined', 'queued', 'extracting', 'review_required',
                                        'reviewed', 'failed', 'rejected', 'expired')),
    revision integer NOT NULL CHECK (revision > 0),
    expires_at timestamptz,
    kind text NOT NULL CHECK (kind IN ('lab_report', 'prescription', 'discharge_summary')),
    media_type text NOT NULL CHECK (media_type = 'application/pdf'),
    received_at timestamptz NOT NULL,
    uploader_id text NOT NULL REFERENCES medtwin_users,
    digest text NOT NULL CHECK (digest ~ '^[0-9a-f]{64}$'),
    blob_reference text NOT NULL UNIQUE,
    byte_count integer NOT NULL CHECK (byte_count BETWEEN 0 AND 6291456),
    supersedes_document_id uuid,
    failure_code text,
    retryable boolean NOT NULL DEFAULT false,
    active_run uuid,
    attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    lease_until timestamptz,
    purged_at timestamptz,
    PRIMARY KEY (patient_id, document_id),
    UNIQUE NULLS NOT DISTINCT (patient_id, kind, digest, supersedes_document_id),
    UNIQUE (patient_id, supersedes_document_id),
    FOREIGN KEY (patient_id, supersedes_document_id) REFERENCES medtwin_documents,
    CHECK (supersedes_document_id IS DISTINCT FROM document_id),
    CHECK ((state = 'extracting') = (lease_until IS NOT NULL)),
    CHECK (purged_at IS NULL OR state = 'expired')
);

CREATE TABLE medtwin_document_runs (
    patient_id text NOT NULL,
    document_id uuid NOT NULL,
    run_id uuid NOT NULL,
    result text NOT NULL,
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    finished_at timestamptz,
    failure_code text,
    page_issues jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(page_issues) = 'array'),
    PRIMARY KEY (patient_id, document_id, run_id),
    FOREIGN KEY (patient_id, document_id) REFERENCES medtwin_documents
);
ALTER TABLE medtwin_documents ADD FOREIGN KEY (patient_id, document_id, active_run)
    REFERENCES medtwin_document_runs DEFERRABLE INITIALLY DEFERRED;

CREATE TABLE medtwin_document_candidates (
    patient_id text NOT NULL,
    document_id uuid NOT NULL,
    run_id uuid NOT NULL,
    candidate_id uuid NOT NULL,
    extraction_json text NOT NULL CHECK (jsonb_typeof(extraction_json::jsonb) = 'object'),
    revision integer NOT NULL CHECK (revision > 0),
    latest_review_id uuid,
    terminal boolean NOT NULL DEFAULT false,
    PRIMARY KEY (patient_id, document_id, run_id, candidate_id),
    FOREIGN KEY (patient_id, document_id, run_id) REFERENCES medtwin_document_runs,
    CHECK (NOT terminal OR latest_review_id IS NOT NULL)
);

CREATE TABLE medtwin_document_reviews (
    patient_id text NOT NULL,
    document_id uuid NOT NULL,
    run_id uuid NOT NULL,
    candidate_id uuid NOT NULL,
    reviewed_revision integer NOT NULL CHECK (reviewed_revision > 0),
    review_id uuid NOT NULL,
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    PRIMARY KEY (patient_id, document_id, review_id),
    UNIQUE (patient_id, document_id, run_id, candidate_id, reviewed_revision),
    UNIQUE (patient_id, document_id, run_id, candidate_id, review_id),
    FOREIGN KEY (patient_id, document_id, run_id, candidate_id) REFERENCES medtwin_document_candidates
);
ALTER TABLE medtwin_document_candidates ADD FOREIGN KEY
    (patient_id, document_id, run_id, candidate_id, latest_review_id)
    REFERENCES medtwin_document_reviews (patient_id, document_id, run_id, candidate_id, review_id)
    DEFERRABLE INITIALLY DEFERRED;

CREATE TABLE medtwin_document_replays (
    patient_id text NOT NULL,
    document_id uuid NOT NULL,
    actor_id text NOT NULL REFERENCES medtwin_users,
    operation text NOT NULL CHECK (operation IN ('upload', 'review')),
    replay_key uuid NOT NULL,
    fingerprint text NOT NULL CHECK (fingerprint ~ '^[0-9a-f]{64}$'),
    result_id uuid NOT NULL,
    receipt jsonb,
    PRIMARY KEY (patient_id, actor_id, operation, replay_key),
    FOREIGN KEY (patient_id, document_id) REFERENCES medtwin_documents,
    CHECK ((operation = 'upload') = (receipt IS NOT NULL))
);

-- Patient-scoped scheduling, recovery and retention scans.
CREATE INDEX medtwin_documents_pending
    ON medtwin_documents (patient_id, received_at, document_id)
    WHERE state IN ('quarantined', 'queued', 'extracting', 'failed');
CREATE INDEX medtwin_documents_retention
    ON medtwin_documents (expires_at, patient_id, document_id)
    WHERE expires_at IS NOT NULL AND purged_at IS NULL;
