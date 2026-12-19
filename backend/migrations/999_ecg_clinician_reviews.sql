-- Immutable clinician annotations for experimental ECG measurements.
-- A review records a clinician's assessment; it never validates the AI classifier.
CREATE TABLE medtwin_ecg_reviews (
    review_id uuid PRIMARY KEY,
    patient_id text NOT NULL REFERENCES medtwin_patients(patient_id) ON DELETE CASCADE,
    analysis_id uuid NOT NULL REFERENCES medtwin_ecg_analyses(analysis_id) ON DELETE CASCADE,
    reviewed_by text NOT NULL REFERENCES medtwin_users(username),
    disposition text NOT NULL CHECK (disposition IN ('reviewed','needs_follow_up','uninterpretable')),
    notes text NOT NULL CHECK (char_length(notes) BETWEEN 1 AND 2000),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (analysis_id, review_id)
);
CREATE INDEX medtwin_ecg_reviews_history ON medtwin_ecg_reviews(patient_id,analysis_id,created_at DESC);
