CREATE TABLE medtwin_clinical_idempotency (
    actor text NOT NULL REFERENCES medtwin_users (username),
    action text NOT NULL,
    resource text NOT NULL,
    request_key uuid NOT NULL,
    request_digest char(64) NOT NULL,
    response jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (actor, action, resource, request_key)
);
