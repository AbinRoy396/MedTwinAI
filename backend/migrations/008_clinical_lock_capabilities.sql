-- Narrow row-lock capabilities. Runtime readers do not need UPDATE on authorization or evidence tables.
DO $migration$
DECLARE
    namespace text := current_schema();
BEGIN
    EXECUTE format($ddl$
        CREATE FUNCTION %1$I.medtwin_lock_session(text)
        RETURNS TABLE(username text, role text)
        LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog
        AS $body$
            SELECT s.username, u.role
            FROM %1$I.medtwin_sessions s JOIN %1$I.medtwin_users u USING (username)
            WHERE s.session_digest = $1 AND s.expires_at > clock_timestamp()
            FOR SHARE OF s, u
        $body$
    $ddl$, namespace);
    EXECUTE format($ddl$
        CREATE FUNCTION %1$I.medtwin_lock_assignment(text, text)
        RETURNS boolean
        LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog
        AS $body$
            SELECT true FROM %1$I.medtwin_assignments
            WHERE username = $1 AND patient_id = $2 FOR SHARE
        $body$
    $ddl$, namespace);
    EXECUTE format($ddl$
        CREATE FUNCTION %1$I.medtwin_lock_document(text, uuid)
        RETURNS boolean
        LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog
        AS $body$
            SELECT true FROM %1$I.medtwin_documents
            WHERE patient_id = $1 AND document_id = $2 FOR UPDATE
        $body$
    $ddl$, namespace);
    EXECUTE format('REVOKE ALL ON FUNCTION %I.medtwin_lock_session(text) FROM PUBLIC', namespace);
    EXECUTE format('REVOKE ALL ON FUNCTION %I.medtwin_lock_assignment(text, text) FROM PUBLIC', namespace);
    EXECUTE format('REVOKE ALL ON FUNCTION %I.medtwin_lock_document(text, uuid) FROM PUBLIC', namespace);
END
$migration$;
