CREATE TABLE medtwin_twin_simulations (
    simulation_id uuid PRIMARY KEY,
    patient_id text NOT NULL REFERENCES medtwin_patients(patient_id) ON DELETE CASCADE,
    requested_by text NOT NULL REFERENCES medtwin_users(username),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    indicator text NOT NULL,
    status text NOT NULL CHECK (status IN ('experimental','insufficient_data')),
    fingerprint text NOT NULL,
    method_version text NOT NULL,
    configuration jsonb NOT NULL CHECK (jsonb_typeof(configuration)='object'),
    output jsonb NOT NULL CHECK (jsonb_typeof(output)='object' AND output ? 'disclaimer')
);
CREATE INDEX twin_runs_recent ON medtwin_twin_simulations(patient_id,created_at DESC,simulation_id DESC);
CREATE INDEX twin_runs_indicator ON medtwin_twin_simulations(patient_id,indicator,created_at DESC,simulation_id DESC);
