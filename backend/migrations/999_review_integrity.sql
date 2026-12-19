-- Sort after 999_ecg_clinician_reviews. Existing mismatches must fail migration.
ALTER TABLE medtwin_ecg_analyses ADD CONSTRAINT ecg_patient_record
    UNIQUE (patient_id, analysis_id);
ALTER TABLE medtwin_ecg_reviews ADD CONSTRAINT ecg_review_record
    FOREIGN KEY (patient_id, analysis_id)
    REFERENCES medtwin_ecg_analyses(patient_id, analysis_id);

CREATE FUNCTION medtwin_protect_ecg_review() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'ECG annotations are append-only' USING ERRCODE = '23514';
END;
$$;
CREATE TRIGGER ecg_reviews_append_only BEFORE UPDATE OR DELETE ON medtwin_ecg_reviews
    FOR EACH ROW EXECUTE FUNCTION medtwin_protect_ecg_review();
CREATE TRIGGER ecg_reviews_no_truncate BEFORE TRUNCATE ON medtwin_ecg_reviews
    FOR EACH STATEMENT EXECUTE FUNCTION medtwin_protect_ecg_review();
