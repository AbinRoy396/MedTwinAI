-- No grants to application roles. One ticket covers one ECG and its annotations.
CREATE TABLE medtwin_ecg_pending (
    ticket uuid PRIMARY KEY,
    patient_id text NOT NULL,
    analysis_id uuid NOT NULL UNIQUE,
    approved_by name NOT NULL,
    expires_at timestamptz NOT NULL,
    review_count bigint NOT NULL,
    executing xid8,
    FOREIGN KEY(patient_id,analysis_id) REFERENCES medtwin_ecg_analyses(patient_id,analysis_id)
        DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE medtwin_ecg_receipts (
    ticket uuid PRIMARY KEY,
    approved_by name NOT NULL,
    executed_by name NOT NULL,
    completed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    disposition text NOT NULL CHECK (disposition IN ('erased','cancelled')),
    reviews_removed bigint NOT NULL CHECK (reviews_removed >= 0)
);
REVOKE ALL ON medtwin_ecg_pending,medtwin_ecg_receipts FROM PUBLIC;

CREATE FUNCTION medtwin_request_erasure(case_id uuid, patient text, recording uuid)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER AS $$
BEGIN
    PERFORM 1 FROM medtwin_ecg_analyses WHERE patient_id=patient AND analysis_id=recording FOR UPDATE;
    IF NOT FOUND OR EXISTS (SELECT FROM medtwin_ecg_receipts WHERE ticket=case_id) THEN
        RAISE EXCEPTION 'Unavailable retention target or ticket';
    END IF;
    INSERT INTO medtwin_ecg_pending(ticket,patient_id,analysis_id,approved_by,expires_at,review_count)
    SELECT case_id,patient,recording,session_user,clock_timestamp()+interval '24 hours',count(*)
    FROM medtwin_ecg_reviews WHERE analysis_id=recording AND patient_id=patient;
END $$;

CREATE OR REPLACE FUNCTION medtwin_protect_ecg_review() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER AS $$
BEGIN
    IF TG_OP='DELETE' AND TG_TABLE_NAME IN ('medtwin_ecg_reviews','medtwin_ecg_analyses') THEN
        IF EXISTS (SELECT FROM medtwin_ecg_pending
                   WHERE analysis_id=OLD.analysis_id AND patient_id=OLD.patient_id
                   AND executing=pg_current_xact_id() AND approved_by<>session_user) THEN
            RETURN OLD;
        END IF;
    END IF;
    RAISE EXCEPTION 'Protected ECG history' USING ERRCODE='23514';
END $$;
CREATE TRIGGER ecg_record_protected BEFORE UPDATE OR DELETE ON medtwin_ecg_analyses
    FOR EACH ROW EXECUTE FUNCTION medtwin_protect_ecg_review();
CREATE TRIGGER ecg_record_no_truncate BEFORE TRUNCATE ON medtwin_ecg_analyses
    FOR EACH STATEMENT EXECUTE FUNCTION medtwin_protect_ecg_review();
CREATE TRIGGER ecg_receipt_protected BEFORE UPDATE OR DELETE OR TRUNCATE ON medtwin_ecg_receipts
    FOR EACH STATEMENT EXECUTE FUNCTION medtwin_protect_ecg_review();

CREATE FUNCTION medtwin_resolve_erasure(case_id uuid, patient text, recording uuid, erase boolean)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER AS $$
DECLARE
    item medtwin_ecg_pending%ROWTYPE;
    removed bigint := 0;
BEGIN
    SELECT * INTO STRICT item FROM medtwin_ecg_pending
        WHERE ticket=case_id AND patient_id=patient AND analysis_id=recording FOR UPDATE;
    IF erase THEN
        PERFORM 1 FROM medtwin_ecg_analyses WHERE patient_id=patient AND analysis_id=recording FOR UPDATE;
        IF NOT FOUND OR item.approved_by=session_user OR item.expires_at<=clock_timestamp() THEN
            RAISE EXCEPTION 'Independent, unexpired approval required';
        END IF;
        UPDATE medtwin_ecg_pending SET executing=pg_current_xact_id() WHERE ticket=case_id;
        DELETE FROM medtwin_ecg_reviews WHERE patient_id=patient AND analysis_id=recording;
        GET DIAGNOSTICS removed = ROW_COUNT;
        IF removed<>item.review_count THEN
            RAISE EXCEPTION 'Review history changed. Cancel and request again';
        END IF;
        DELETE FROM medtwin_ecg_analyses WHERE patient_id=patient AND analysis_id=recording;
        IF NOT FOUND THEN RAISE EXCEPTION 'Erasure aborted'; END IF;
    END IF;
    DELETE FROM medtwin_ecg_pending WHERE ticket=case_id;
    INSERT INTO medtwin_ecg_receipts(ticket,approved_by,executed_by,disposition,reviews_removed)
    VALUES (case_id,item.approved_by,session_user,CASE WHEN erase THEN 'erased' ELSE 'cancelled' END,removed);
END $$;

-- Pin the actual installation schema, including isolated integration-test schemas.
DO $$
DECLARE fn text;
BEGIN
    FOREACH fn IN ARRAY ARRAY['medtwin_request_erasure(uuid,text,uuid)',
        'medtwin_resolve_erasure(uuid,text,uuid,boolean)','medtwin_protect_ecg_review()'] LOOP
        EXECUTE format('ALTER FUNCTION %s SET search_path TO pg_catalog,%I,pg_temp',fn,current_schema());
        EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC',fn);
    END LOOP;
END $$;
