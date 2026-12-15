-- Immutable result snapshots keep original decisions reproducible as references change.
CREATE TABLE medtwin_medication_screens (
    analysis_id uuid PRIMARY KEY,
    patient_id text NOT NULL REFERENCES medtwin_patients(patient_id) ON DELETE CASCADE,
    requested_by text NOT NULL REFERENCES medtwin_users(username),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    result jsonb NOT NULL CHECK (
        jsonb_typeof(result)='object' AND
        result ?& ARRAY['version','rxnorm','medications','pairs','context','warnings','notice','as_of']
        AND jsonb_typeof(result->'medications')='array'
        AND jsonb_array_length(result->'medications') BETWEEN 1 AND 12
        AND jsonb_typeof(result->'pairs')='array'
        AND jsonb_array_length(result->'pairs') <= 66
    )
);
CREATE INDEX medtwin_medication_screen_history ON medtwin_medication_screens
    (patient_id, created_at DESC, analysis_id DESC);
