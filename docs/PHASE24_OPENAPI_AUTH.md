# Phase 24 OpenAPI authentication representation

## Change

The app's generated OpenAPI now declares a `WorkspaceSessionCookie` API-key security scheme:

```json
{
  "type": "apiKey",
  "in": "cookie",
  "name": "medtwin_session"
}
```

Protected operations reference this scheme. `/health`, `/auth/login`, `/auth/session`,
`/auth/register/patient`, and `/auth/register/doctor` are left public in the OpenAPI contract; `/auth/logout`
requires the session. This mirrors the route exemptions in `workspace.authorize`. The cookie remains HttpOnly,
SameSite Strict, Secure by default, and has an eight-hour lifetime.

## Security interpretation

The OpenAPI scheme describes session authentication only. It does not encode role checks, clinician assignments,
patient ownership, consent scopes, doctor grants, or record-level access. Those remain runtime checks. The browser
must use credentials and an explicitly configured origin. Mutating requests are origin-checked; this metadata does
not replace that protection or add a bearer-token path.

Focused verification: `test_actual_openapi_describes_cookie_auth_only_on_protected_routes` passed. The full
authenticated-mode snapshot reports 77 paths and 83 operations; the document flag was unset.
