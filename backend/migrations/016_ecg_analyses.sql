CREATE TABLE medtwin_ecg_analyses (
    analysis_id uuid PRIMARY KEY,
    patient_id text NOT NULL REFERENCES medtwin_patients(patient_id) ON DELETE CASCADE,
    requested_by text NOT NULL REFERENCES medtwin_users(username),
    recorded_at timestamptz NOT NULL,
    analyzed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    source_format text NOT NULL CHECK (source_format IN ('csv','wfdb','synthetic')),
    sampling_hz integer NOT NULL CHECK (sampling_hz BETWEEN 125 AND 500),
    sample_count integer NOT NULL CHECK (sample_count BETWEEN 10 * sampling_hz AND 120 * sampling_hz),
    lead text NOT NULL,
    input_unit text NOT NULL CHECK (input_unit IN ('mV','uV')),
    version text NOT NULL,
    result jsonb NOT NULL CHECK (jsonb_typeof(result)='object'
        AND result ?& ARRAY['quality','measurements','classification','method','limitations','preview']
        AND jsonb_array_length(result->'preview') <= 4100
        AND (result->>'quality'='usable' OR result->'measurements'='null'::jsonb))
);
CREATE INDEX medtwin_ecg_history ON medtwin_ecg_analyses(patient_id,recorded_at DESC,analysis_id DESC);
