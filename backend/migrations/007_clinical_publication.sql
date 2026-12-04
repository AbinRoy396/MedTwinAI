-- Append-only clinical ledger, scoped review provenance and publication receipts.
CREATE TABLE medtwin_clinical_lab_events (
    patient_id text NOT NULL REFERENCES medtwin_patients,
    event_id uuid NOT NULL,
    event_revision integer NOT NULL CHECK (event_revision > 0),
    lab_code text NOT NULL CHECK (length(lab_code) > 0),
    corrects_event_id uuid,
    published_at timestamptz NOT NULL,
    publication_seq bigint GENERATED ALWAYS AS IDENTITY (NO CYCLE CACHE 1) UNIQUE,
    effective_day date,
    effective_instant timestamptz,
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    PRIMARY KEY (patient_id, event_id),
    UNIQUE (patient_id, event_id, event_revision, published_at),
    UNIQUE (patient_id, corrects_event_id),
    UNIQUE (patient_id, event_id, lab_code),
    FOREIGN KEY (patient_id, corrects_event_id, lab_code)
        REFERENCES medtwin_clinical_lab_events (patient_id, event_id, lab_code),
    CHECK (corrects_event_id IS DISTINCT FROM event_id),
    CHECK ((corrects_event_id IS NULL) = (event_revision = 1)),
    CHECK ((effective_day IS NULL) OR (effective_instant IS NULL))
);

CREATE INDEX medtwin_lab_publication_chronology ON medtwin_clinical_lab_events
    (patient_id, (COALESCE(effective_instant, effective_day::timestamp AT TIME ZONE 'UTC', 'infinity'::timestamptz)), event_id);
CREATE INDEX medtwin_lab_publication_watermark ON medtwin_clinical_lab_events (patient_id, publication_seq);

CREATE TABLE medtwin_clinical_lab_provenance (
    patient_id text NOT NULL,
    event_id uuid NOT NULL,
    document_id uuid NOT NULL,
    run_id uuid NOT NULL,
    candidate_id uuid NOT NULL,
    review_id uuid NOT NULL,
    PRIMARY KEY (patient_id, event_id),
    UNIQUE (patient_id, review_id),
    UNIQUE (patient_id, event_id, review_id),
    FOREIGN KEY (patient_id, event_id) REFERENCES medtwin_clinical_lab_events,
    FOREIGN KEY (patient_id, document_id, run_id, candidate_id, review_id)
        REFERENCES medtwin_document_reviews (patient_id, document_id, run_id, candidate_id, review_id)
);

CREATE TABLE medtwin_publication_receipts (
    patient_id text NOT NULL,
    event_id uuid NOT NULL,
    event_revision integer NOT NULL,
    published_at timestamptz NOT NULL,
    review_id uuid NOT NULL,
    fingerprint text NOT NULL CHECK (fingerprint ~ '^[0-9a-f]{64}$'),
    status text NOT NULL CHECK (status = 'committed'),
    PRIMARY KEY (patient_id, event_id),
    FOREIGN KEY (patient_id, event_id, event_revision, published_at)
        REFERENCES medtwin_clinical_lab_events (patient_id, event_id, event_revision, published_at),
    FOREIGN KEY (patient_id, event_id, review_id)
        REFERENCES medtwin_clinical_lab_provenance (patient_id, event_id, review_id)
);
