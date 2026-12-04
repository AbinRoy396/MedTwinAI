-- Private image and DICOM attachments. PDFs continue to use the clinical document ledger.
CREATE TABLE medtwin_imaging_studies (
    study_uid varchar(64) PRIMARY KEY,
    patient_id text NOT NULL REFERENCES medtwin_patients,
    UNIQUE (patient_id, study_uid)
);

CREATE TABLE medtwin_imaging_series (
    series_uid varchar(64) PRIMARY KEY,
    patient_id text NOT NULL,
    study_uid varchar(64) NOT NULL,
    FOREIGN KEY (patient_id, study_uid) REFERENCES medtwin_imaging_studies (patient_id, study_uid),
    UNIQUE (patient_id, study_uid, series_uid)
);

CREATE TABLE medtwin_medical_files (
    patient_id text NOT NULL REFERENCES medtwin_patients,
    file_id uuid NOT NULL,
    display_name varchar(100) NOT NULL,
    mime text NOT NULL CHECK (mime IN ('image/jpeg', 'image/png', 'application/dicom')),
    category varchar(32) NOT NULL CHECK (category IN (
        'lab_report', 'prescription', 'radiology_report', 'chest_xray', 'echocardiography',
        'ecg_report', 'kidney_ultrasound', 'kidney_ct', 'liver_ultrasound', 'liver_ct',
        'cardiac_ct_mri', 'other_document', 'other_imaging'
    )),
    digest text NOT NULL CHECK (digest ~ '^[0-9a-f]{64}$'),
    blob_reference text NOT NULL UNIQUE,
    byte_count integer NOT NULL CHECK (byte_count BETWEEN 1 AND 6291456),
    uploaded_at timestamptz NOT NULL,
    expires_at timestamptz NOT NULL CHECK (expires_at > uploaded_at),
    uploader_id text NOT NULL REFERENCES medtwin_users,
    study_uid varchar(64),
    series_uid varchar(64),
    sop_uid varchar(64) UNIQUE,
    technical jsonb NOT NULL CHECK (jsonb_typeof(technical) = 'object'),
    processing_state text NOT NULL DEFAULT 'metadata_extracted'
        CHECK (processing_state = 'metadata_extracted'),
    review_state text NOT NULL DEFAULT 'awaiting_review'
        CHECK (review_state IN ('awaiting_review', 'metadata_conflict')),
    conflict_code text CHECK (conflict_code IN ('patient_identity_concern', 'study_identity_concern')),
    PRIMARY KEY (patient_id, file_id),
    UNIQUE (patient_id, digest),
    FOREIGN KEY (patient_id, study_uid, series_uid)
        REFERENCES medtwin_imaging_series (patient_id, study_uid, series_uid),
    CHECK ((mime = 'application/dicom') = (study_uid IS NOT NULL)),
    CHECK ((study_uid IS NULL) = (sop_uid IS NULL) AND (study_uid IS NULL) = (series_uid IS NULL)),
    CHECK ((review_state = 'metadata_conflict') = (conflict_code IS NOT NULL))
);

CREATE INDEX medtwin_medical_files_listing ON medtwin_medical_files (patient_id, uploaded_at DESC, file_id DESC);
CREATE INDEX medtwin_medical_files_series ON medtwin_medical_files (patient_id, study_uid, series_uid);
