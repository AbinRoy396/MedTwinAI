ALTER TABLE medtwin_research_consent DROP CONSTRAINT medtwin_research_consent_pkey;
ALTER TABLE medtwin_research_consent ADD COLUMN purpose text NOT NULL DEFAULT 'legacy_unspecified';
ALTER TABLE medtwin_research_consent ALTER COLUMN purpose DROP DEFAULT;
ALTER TABLE medtwin_research_consent ADD COLUMN research_id uuid UNIQUE;
ALTER TABLE medtwin_research_consent ADD PRIMARY KEY (patient_id, purpose);
ALTER TABLE medtwin_research_consent ADD CHECK (
    (purpose = 'legacy_unspecified' AND research_id IS NULL)
    OR (purpose = 'longitudinal_measurements' AND research_id IS NOT NULL)
);
