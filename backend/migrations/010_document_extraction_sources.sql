-- Attach photo evidence to the existing document ledger without copying the original.
ALTER TABLE medtwin_documents
    DROP CONSTRAINT medtwin_documents_kind_check,
    DROP CONSTRAINT medtwin_documents_media_type_check,
    ADD COLUMN attachment_id uuid,
    ADD CONSTRAINT medtwin_documents_kind_check
        CHECK (kind IN ('lab_report','prescription','discharge_summary','radiology_report','clinical_note')),
    ADD CONSTRAINT medtwin_documents_source_check CHECK (
        (attachment_id IS NULL AND media_type = 'application/pdf')
        OR (attachment_id IS NOT NULL AND attachment_id = document_id AND media_type IN ('image/jpeg','image/png'))
    ),
    ADD FOREIGN KEY (patient_id, attachment_id) REFERENCES medtwin_medical_files (patient_id, file_id);

ALTER TABLE medtwin_document_runs ADD COLUMN extracted_pages jsonb NOT NULL DEFAULT '[]'
    CHECK (jsonb_typeof(extracted_pages) = 'array' AND jsonb_array_length(extracted_pages) <= 20
           AND octet_length(extracted_pages::text) <= 700000);
