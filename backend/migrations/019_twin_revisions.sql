CREATE TABLE medtwin_twin_revisions (
    patient_id text NOT NULL REFERENCES medtwin_patients(patient_id) ON DELETE CASCADE,
    encounter text NOT NULL CHECK (length(encounter) BETWEEN 1 AND 200),
    revision integer NOT NULL CHECK (revision > 0),
    accepted_at timestamptz NOT NULL,
    username text NOT NULL REFERENCES medtwin_users(username),
    payload text NOT NULL,
    PRIMARY KEY(patient_id, encounter, revision)
);
