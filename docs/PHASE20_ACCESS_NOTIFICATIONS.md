# Phase 20: access and notification API contract

All routes require authenticated PostgreSQL mode and the existing secure, HTTP-only workspace session cookie. Send browser credentials and use an allowed origin. The production frontend is unchanged; the following is a backend handoff, not a deployed UI contract. Use synthetic data only in development.

## Registration and profile

| Method and path | Request | Success response | Access |
| --- | --- | --- | --- |
| `POST /auth/register/patient` | `{ "username", "password", "display_name" }` | `201`: `{ "username", "role": "patient", "verification_status": null }`; sets session cookie | Public registration; username is normalized to lowercase. Password length 12–256; display name 1–120. |
| `POST /auth/register/doctor` | Same plus required `jurisdiction` | `201`: `{ "username", "role": "doctor", "verification_status": "pending" }`; sets session cookie | Public registration; jurisdiction 1–120. |
| `GET /v2/me/profile` | None | `{ "patient_id", "public_id", "profile" }` | Patient account only. |
| `PATCH /v2/me/profile` | `{ "display_name": "..." }` | `{ "patient_id", "public_id", "profile" }` | Patient account only; extra fields rejected; display name is trimmed and cannot be blank. |
| `GET /v2/doctors/me/status` | None | `{ "status", "display_name", "jurisdiction", "submitted_at", "decided_at" }` | Doctor account only. New accounts start `pending`. |
| `PUT /v2/admin/doctors/{doctor_username}/verification` | `{ "status": "verified" \| "suspended" \| "rejected", "verification_reference": null \| "..." }` | `{ "username", "status" }` | Administrator only. The reference is not independently validated credential evidence. |

New patient profiles contain no invented age or clinical observations. Existing unowned patient records are not claimed by registration.

## Request, approve, and revoke access

Valid scopes: `records:read`, `documents:review`, `clinical_notes:write`, `clinical_records:amend`, `medications:manage`.

| Method and path | Request | Success response | Access |
| --- | --- | --- | --- |
| `POST /v2/me/sharing-challenges` | None | `{ "challenge": "<opaque token>", "expires_in_seconds": 300 }` | Patient account only. The raw challenge is returned once; it is single-use and expires after five minutes. |
| `POST /v2/doctors/access-requests` | Exactly one of `{ "patient_public_id": "<UUID>" }` or `{ "sharing_challenge": "<token>" }`, plus `{ "scopes": ["..."] }` | `201`: `{ "request_id", "status": "pending", "scopes": [...] }` | Verified doctor only. One to five unique scopes. |
| `GET /v2/me/access-requests` | None | Up to 100 requests: `request_id`, `scopes`, `status`, `requested_at`, `doctor_name`, `jurisdiction` | Owning patient only. |
| `GET /v2/doctors/access-requests` | None | Up to 100 requests: `request_id`, `patient_public_id`, `scopes`, `status`, `requested_at`, `responded_at` | Verified doctor only. Does not disclose the internal patient identifier before approval. |
| `POST /v2/me/access-requests/{request_id}/decision` | Approve: `{ "approved": true, "scopes": [...] }`; deny: `{ "approved": false }` | `{ "request_id", "status", "grant_id", "scopes" }` | Owning patient only; approved scopes must be a subset of those requested. Grant expires in 90 days. |
| `GET /v2/me/grants` | None | Grant list with `grant_id`, doctor name/jurisdiction, scopes, grant/expiry dates, status | Owning patient only. |
| `GET /v2/doctors/grants` | None | Grant list with `grant_id`, `patient_id`, patient display name, scopes, grant/expiry dates, status | Verified doctor only; only approved grant holders see these rows. |
| `POST /v2/me/grants/{grant_id}/revoke` | None | `{ "grant_id", "status": "revoked" }` | Owning patient only; subsequent scoped requests are denied. |

Access-request states are `pending`, `approved`, or `denied`; grant states are `active`, `revoked`, or `expired`. Clients should handle `401` for no session, `403` for role/scope denial, `404` for inaccessible or unknown references, `409` for duplicate/pending/conflicting actions, and `422` for invalid payloads. Do not disclose whether a patient chart exists when the server returns an inaccessible result.

## Audit events and notification preferences

| Method and path | Request | Success response | Notes |
| --- | --- | --- | --- |
| `GET /v2/me/access-events?limit=100` | `limit` 1–200 | Event list: `event_id`, `occurred_at`, actor, doctor name, action, resource category, outcome, status code | Patient-only, newest first. Events do not include document text or clinical payloads. |
| `PUT /v2/me/notification-preferences` | `{ "access_notifications": "every_access" \| "daily_summary" \| "off" }` | `{ "access_notifications": "..." }` | Patient-only. |
| `GET /v2/me/notifications?limit=50` | `limit` 1–100 | `{ "mode", "items": [...] }` | `every_access` items include event time, doctor name, action, resource category, outcome and read time. `daily_summary` items are `{ "date", "access_count" }`. `off` suppresses new outbox entries; previously-created inbox entries remain available. |
| `POST /v2/me/notifications/{notification_id}/read` | None | `{ "notification_id", "read": true }` | Patient-only; idempotent for that patient's notification. |

The database outbox is not an external notification delivery service. No email, SMS, push, retry worker, or delivery receipt is implemented. Do not promise delivery outside this API.

## Consent boundary

Access requests and sharing challenges do not grant access. A grant authorizes only the server-mapped scopes and only while the doctor remains verified and the grant remains active and unexpired. Medication context and saved-check reads use `records:read`; saving a medication check uses `clinical_records:amend`; creating a medication-course event uses `medications:manage`. Patient report submissions are explicitly unverified; they do not create clinician-authored entries. Medication events and clinician notes remain unavailable to patient accounts. The model-prediction routes remain outside the doctor-grant scope contract; no clinical production inference gate is enabled.

See the [patient-owned architecture](PHASE20_PATIENT_OWNED_ARCHITECTURE.md) and [implementation report](PHASE20_IMPLEMENTATION_REPORT.md).
