CREATE TABLE medtwin_login_sources (
    source text PRIMARY KEY,
    window_started timestamptz NOT NULL,
    attempts integer NOT NULL
);

CREATE TABLE medtwin_login_accounts (
    username text PRIMARY KEY,
    failures integer NOT NULL,
    next_attempt timestamptz NOT NULL,
    updated_at timestamptz NOT NULL
);

CREATE TABLE medtwin_review_revisions (
    revision_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    prediction_id text NOT NULL REFERENCES medtwin_predictions (prediction_id),
    actor text REFERENCES medtwin_users (username),
    decision text NOT NULL CHECK (decision IN ('accepted', 'overridden', 'needs_more_information')),
    note text,
    reviewed_at timestamptz NOT NULL
);

CREATE INDEX medtwin_review_revisions_prediction
    ON medtwin_review_revisions (prediction_id, revision_id);

-- Preserve the latest legacy review. Legacy actor labels were caller-controlled
-- in demo mode, so the migration cannot attest to their identity.
INSERT INTO medtwin_review_revisions (prediction_id, actor, decision, note, reviewed_at)
SELECT prediction_id, NULL, payload #>> '{clinician_review,status}',
       payload #>> '{clinician_review,note}',
       (payload #>> '{clinician_review,reviewed_at}')::timestamptz
FROM medtwin_predictions
WHERE payload #>> '{clinician_review,status}' IN ('accepted', 'overridden', 'needs_more_information')
  AND payload #>> '{clinician_review,reviewed_at}' IS NOT NULL;

UPDATE medtwin_predictions
SET payload = jsonb_set(payload, '{clinician_review,clinician_id}', 'null'::jsonb)
WHERE payload #>> '{clinician_review,clinician_id}' IS NOT NULL;

CREATE FUNCTION medtwin_reject_review_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Clinician review revisions are append-only';
END;
$$;

CREATE TRIGGER medtwin_review_revisions_immutable
    BEFORE UPDATE OR DELETE OR TRUNCATE ON medtwin_review_revisions
    FOR EACH STATEMENT EXECUTE FUNCTION medtwin_reject_review_mutation();
