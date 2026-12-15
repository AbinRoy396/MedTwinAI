-- One review ruleset can use several independently versioned US labels.
CREATE TABLE medtwin_safety_sources (
    rule_version text REFERENCES medtwin_clinical_rule_versions,
    drug_id uuid NOT NULL, version integer NOT NULL,
    summary jsonb NOT NULL CHECK (jsonb_typeof(summary) = 'object'),
    PRIMARY KEY (rule_version, drug_id),
    FOREIGN KEY (drug_id, version) REFERENCES medtwin_medication_references
);
CREATE TRIGGER immutable_safety_sources BEFORE UPDATE OR DELETE ON medtwin_safety_sources
FOR EACH ROW EXECUTE FUNCTION medtwin_keep_safety_history();
CREATE INDEX medtwin_exposure_history ON medtwin_patient_medications(patient_id,started,stopped);
CREATE INDEX medtwin_symptom_history ON medtwin_patient_symptoms(patient_id,onset_day);
CREATE INDEX medtwin_review_by_actor ON medtwin_clinician_reviews(actor,created_at);
CREATE INDEX medtwin_chart_audit ON medtwin_access_audit(patient_id,occurred_at);
