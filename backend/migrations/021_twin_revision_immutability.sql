-- Journal corrections and withdrawals are appended as new revisions.
-- Patient retention can still delete the stream through the existing cascade.
CREATE FUNCTION medtwin_reject_twin_revision_update() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Research journal revisions are immutable' USING ERRCODE = '23514';
END;
$$;

CREATE TRIGGER medtwin_twin_revisions_no_update
BEFORE UPDATE ON medtwin_twin_revisions
FOR EACH ROW EXECUTE FUNCTION medtwin_reject_twin_revision_update();
