CREATE TABLE medtwin_medications (
  drug_id uuid PRIMARY KEY, generic_name text NOT NULL, formulation text NOT NULL,
  route text NOT NULL, UNIQUE(generic_name, formulation, route)
);
CREATE TABLE medtwin_medication_ingredients (
  drug_id uuid REFERENCES medtwin_medications, ingredient text NOT NULL,
  PRIMARY KEY(drug_id, ingredient)
);
CREATE TABLE medtwin_medication_references (
  drug_id uuid REFERENCES medtwin_medications, version int CHECK(version > 0),
  jurisdiction text NOT NULL, source_url text NOT NULL, retrieved_at date NOT NULL,
  evidence jsonb NOT NULL CHECK(jsonb_typeof(evidence)='object'),
  PRIMARY KEY(drug_id, version)
);
CREATE TABLE medtwin_clinical_rule_versions (
  rule_version text PRIMARY KEY, drug_id uuid NOT NULL, version int NOT NULL,
  FOREIGN KEY(drug_id,version) REFERENCES medtwin_medication_references
);
CREATE TABLE medtwin_drug_interaction_rules (
  rule_version text REFERENCES medtwin_clinical_rule_versions,
  interacting_ingredient text, source_section text NOT NULL,
  PRIMARY KEY(rule_version, interacting_ingredient)
);
CREATE TABLE medtwin_adverse_effect_references (
  rule_version text REFERENCES medtwin_clinical_rule_versions,
  effect text, source_section text NOT NULL, PRIMARY KEY(rule_version,effect)
);
-- The synthetic chart is a distinct, explicit projection. Never merge into clinical lab events.
CREATE TABLE medtwin_safety_charts (
  patient_id text PRIMARY KEY REFERENCES medtwin_patients,
  synthetic boolean NOT NULL CHECK(synthetic), as_of date NOT NULL,
  revision int NOT NULL DEFAULT 1 CHECK(revision > 0)
);
CREATE TABLE medtwin_patient_conditions (
  patient_id text REFERENCES medtwin_safety_charts, condition_name text,
  PRIMARY KEY(patient_id,condition_name)
);
CREATE TABLE medtwin_patient_allergies (
  patient_id text REFERENCES medtwin_safety_charts, allergen text,
  PRIMARY KEY(patient_id,allergen)
);
CREATE TABLE medtwin_patient_medications (
  patient_id text REFERENCES medtwin_safety_charts, course_id uuid DEFAULT gen_random_uuid(),
  drug_id uuid REFERENCES medtwin_medications, recorded_name text NOT NULL,
  strength text, formulation text, route text, schedule text,
  started date, stopped date, source text NOT NULL,
  PRIMARY KEY(patient_id,course_id), CHECK(stopped IS NULL OR started IS NULL OR stopped >= started)
);
CREATE TABLE medtwin_patient_symptoms (
  patient_id text REFERENCES medtwin_safety_charts, symptom_id uuid DEFAULT gen_random_uuid(),
  symptom text NOT NULL, onset_day date, source text NOT NULL, PRIMARY KEY(patient_id,symptom_id)
);
CREATE TABLE medtwin_patient_observations (
  patient_id text REFERENCES medtwin_safety_charts, observation_id uuid DEFAULT gen_random_uuid(),
  code text NOT NULL, measured date NOT NULL, value double precision NOT NULL
    CHECK(value >= 0 AND value < 'Infinity'::double precision),
  unit text NOT NULL CHECK(length(trim(unit))>0), source text NOT NULL CHECK(length(trim(source))>0),
  quality text NOT NULL CHECK(quality IN ('verified','unverified','conflicting')),
  PRIMARY KEY(patient_id,observation_id)
);
CREATE INDEX medtwin_series ON medtwin_patient_observations(patient_id,code,measured);
CREATE TABLE medtwin_medication_safety_alerts (
  patient_id text REFERENCES medtwin_safety_charts, alert_id uuid DEFAULT gen_random_uuid(),
  rule_version text NOT NULL REFERENCES medtwin_clinical_rule_versions,
  snapshot text NOT NULL, finding_key text NOT NULL, finding jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(patient_id,alert_id),
  UNIQUE(patient_id,snapshot,rule_version,finding_key)
);
CREATE TABLE medtwin_clinician_reviews (
  patient_id text, alert_id uuid, revision int CHECK(revision>0),
  actor text NOT NULL REFERENCES medtwin_users,
  decision text NOT NULL CHECK(decision IN ('reviewed','acknowledged','further_assessment','dismissed')),
  reason text NOT NULL CHECK(length(trim(reason)) BETWEEN 1 AND 500),
  created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(patient_id,alert_id,revision),
  FOREIGN KEY(patient_id,alert_id) REFERENCES medtwin_medication_safety_alerts
);
CREATE FUNCTION medtwin_keep_safety_history() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'Safety history is append-only';
END
$$;
CREATE TRIGGER immutable_review BEFORE UPDATE OR DELETE ON medtwin_clinician_reviews
FOR EACH ROW EXECUTE FUNCTION medtwin_keep_safety_history();
CREATE TRIGGER immutable_alert BEFORE UPDATE OR DELETE ON medtwin_medication_safety_alerts
FOR EACH ROW EXECUTE FUNCTION medtwin_keep_safety_history();
