-- Local research streams, never evidence of a clinical encounter.
CREATE TABLE medtwin_twin_encounters (
    encounter_id uuid PRIMARY KEY,
    patient_id text NOT NULL REFERENCES medtwin_patients(patient_id) ON DELETE CASCADE,
    created_by text NOT NULL REFERENCES medtwin_users(username),
    request_id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (patient_id, created_by, request_id)
);

ALTER TABLE medtwin_twin_revisions ADD COLUMN request_id uuid;
CREATE UNIQUE INDEX twin_revision_retry ON medtwin_twin_revisions
    (patient_id, encounter, username, request_id) WHERE request_id IS NOT NULL;
