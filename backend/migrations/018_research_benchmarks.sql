-- Only an operator provisions this synthetic scenario permission.
CREATE TABLE medtwin_benchmark_permission (
    patient_id text PRIMARY KEY REFERENCES medtwin_safety_charts(patient_id) ON DELETE CASCADE,
    allowed boolean NOT NULL DEFAULT false,
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE medtwin_benchmark_runs (
    run_id uuid PRIMARY KEY,
    patient_id text NOT NULL REFERENCES medtwin_benchmark_permission(patient_id) ON DELETE CASCADE,
    requested_by text NOT NULL REFERENCES medtwin_users(username),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    task text NOT NULL CHECK (task IN ('stroke','sepsis')),
    model_version text NOT NULL,
    scenario jsonb NOT NULL CHECK(jsonb_typeof(scenario)='object'),
    result jsonb NOT NULL CHECK(result->>'status'='research_prediction'),
    UNIQUE(patient_id,run_id)
);
CREATE INDEX benchmark_recent ON medtwin_benchmark_runs(patient_id,created_at DESC,run_id DESC);
CREATE TABLE medtwin_benchmark_reviews (
    run_id uuid PRIMARY KEY,
    patient_id text NOT NULL,
    reviewed_by text NOT NULL REFERENCES medtwin_users(username),
    reviewed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY(patient_id,run_id) REFERENCES medtwin_benchmark_runs(patient_id,run_id) ON DELETE CASCADE
);
