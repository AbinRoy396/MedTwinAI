CREATE TABLE medtwin_patients (
    patient_id text PRIMARY KEY,
    profile jsonb NOT NULL,
    twin jsonb
);

CREATE TABLE medtwin_predictions (
    prediction_id text PRIMARY KEY,
    patient_id text REFERENCES medtwin_patients (patient_id),
    generated_at timestamptz NOT NULL,
    payload jsonb NOT NULL
);

CREATE INDEX medtwin_predictions_patient_history
    ON medtwin_predictions (patient_id, generated_at, prediction_id);
