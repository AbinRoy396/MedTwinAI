CREATE TABLE medtwin_scan_report_reviews (
    patient_id text NOT NULL,
    document_id uuid NOT NULL,
    study_uid varchar(64) NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    review_id uuid NOT NULL,
    reviewer_id text NOT NULL REFERENCES medtwin_users,
    decision text NOT NULL CHECK (decision IN ('confirm','reject')),
    reviewed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    note varchar(1000) NOT NULL,
    evidence jsonb NOT NULL,
    PRIMARY KEY (patient_id, document_id, revision),
    UNIQUE (patient_id, review_id),
    FOREIGN KEY (patient_id, document_id) REFERENCES medtwin_documents,
    FOREIGN KEY (patient_id, study_uid) REFERENCES medtwin_imaging_studies (patient_id, study_uid)
);
CREATE INDEX medtwin_scan_report_review_studies
    ON medtwin_scan_report_reviews (patient_id, study_uid, document_id);
