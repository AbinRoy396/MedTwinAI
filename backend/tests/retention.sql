-- Disposable CI database only. No real patients or persistent grants.
BEGIN;
CREATE ROLE retention_fixture NOLOGIN;
INSERT INTO medtwin_users VALUES ('retention-test','clinician_reviewer','unused','unused');
INSERT INTO medtwin_patients(patient_id,profile) VALUES ('retention-1','{}'),('retention-2','{}');
INSERT INTO medtwin_ecg_analyses VALUES
('00000000-0000-0000-0000-000000000001','retention-1','retention-test',now(),now(),
'synthetic',250,2500,'II','mV','fixture',
'{"quality":"insufficient","measurements":null,"classification":{"status":"withheld"},"method":"fixture","limitations":"fixture","preview":[]}');
INSERT INTO medtwin_ecg_reviews VALUES (gen_random_uuid(),'retention-1',
'00000000-0000-0000-0000-000000000001','retention-test','uninterpretable','fixture',now());
DO $$
DECLARE a uuid := '00000000-0000-0000-0000-000000000001';
        t uuid := '00000000-0000-0000-0000-000000000002';
BEGIN
    IF has_function_privilege('retention_fixture','medtwin_resolve_erasure(uuid,text,uuid,boolean)','EXECUTE')
       OR has_function_privilege('retention_fixture','medtwin_request_erasure(uuid,text,uuid)','EXECUTE')
    THEN RAISE EXCEPTION 'Unexpected public access'; END IF;
    BEGIN
        DELETE FROM medtwin_ecg_analyses WHERE analysis_id=a;
        RAISE EXCEPTION 'Unapproved ECG deletion';
    EXCEPTION WHEN check_violation THEN NULL; END;
    BEGIN
        DELETE FROM medtwin_patients WHERE patient_id='retention-1';
        RAISE EXCEPTION 'Unapproved cascade';
    EXCEPTION
        WHEN check_violation THEN NULL;
        WHEN raise_exception THEN
            IF SQLERRM <> 'This patient access record is immutable' THEN RAISE; END IF;
    END;
    PERFORM medtwin_request_erasure(t,'retention-1',a);
    BEGIN
        PERFORM medtwin_resolve_erasure(t,'retention-2',a,true);
        RAISE EXCEPTION 'Cross-patient access';
    EXCEPTION WHEN no_data_found THEN NULL; END;
    BEGIN
        PERFORM medtwin_resolve_erasure(t,'retention-1',a,true);
        RAISE EXCEPTION 'Self approval' USING ERRCODE='23514';
    EXCEPTION WHEN raise_exception THEN NULL; END;
END $$;
GRANT EXECUTE ON FUNCTION medtwin_resolve_erasure(uuid,text,uuid,boolean) TO retention_fixture;
SET SESSION AUTHORIZATION retention_fixture;
SELECT medtwin_resolve_erasure('00000000-0000-0000-0000-000000000002','retention-1',
                              '00000000-0000-0000-0000-000000000001',true);
RESET SESSION AUTHORIZATION;
SET CONSTRAINTS ALL IMMEDIATE;
DO $$
BEGIN
    IF EXISTS (SELECT FROM medtwin_ecg_analyses WHERE patient_id='retention-1')
       OR EXISTS (SELECT FROM medtwin_ecg_reviews WHERE patient_id='retention-1')
       OR NOT EXISTS (SELECT FROM medtwin_ecg_receipts WHERE reviews_removed=1 AND executed_by='retention_fixture')
    THEN RAISE EXCEPTION 'Incomplete erasure'; END IF;
    BEGIN
        DELETE FROM medtwin_ecg_receipts;
        RAISE EXCEPTION 'Audit deletion';
    EXCEPTION WHEN check_violation THEN NULL; END;
END $$;
ROLLBACK;
DO $$
BEGIN
    IF EXISTS (SELECT FROM medtwin_ecg_receipts WHERE executed_by='retention_fixture')
    THEN RAISE EXCEPTION 'Rollback failed'; END IF;
END $$;
