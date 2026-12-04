# Phase 20: patient-owned profiles and consent-based clinician access

## Scope

Migration `012_patient_owned_access.sql` adds patient and doctor accounts without replacing the existing clinician-reviewer workflow. Patient registration creates a new, empty profile owned by that account. It does not import, match, or claim a legacy chart. Age and other unprovided demographics remain unknown.

Doctor registration creates a `pending` verification record. An administrator can mark it `verified`, `suspended`, or `rejected`; this is an application decision with an optional reference, not independent proof of a medical credential.

## Authorization model

| Actor | Authorization |
| --- | --- |
| Patient | Can access the patient profile they own and patient-authorized patient-report workflows. Cannot create clinician notes or medication events. |
| Doctor | Must be verified and hold a current patient-approved grant containing the scope required by that route. |
| Clinician reviewer | Retains the legacy explicit-assignment behavior for unowned legacy charts. Existing reviewer access is not converted into patient grants. |
| Administrator | Retains workspace administration, but cannot read or assign patient-owned charts through the existing patient-scoped workspace routes. |
| Researcher | Retains the purpose-specific research view; cannot use these clinical access routes. |

Supported grant scopes are `records:read`, `documents:review`, `clinical_notes:write`, `clinical_records:amend`, and `medications:manage`. The route-to-scope mapping is enforced by the backend. A doctor cannot use a pending request, revoked/expired grant, unverified status, another patient's grant, or an unrelated scope to authorize a patient-scoped request.

`workspace.authorize` performs the request-level role/scope check. PostgreSQL patient transactions recheck ownership or the active verified-doctor grant and lock the relevant access rows before committing patient data changes. Access therefore cannot be preserved merely by holding a stale client session after revocation.

## Ownership and sharing

- Each patient account owns one new patient profile through a unique owner row. Ownership rows are protected from update/delete; legacy patient rows are never implicitly claimed.
- Internal patient identifiers are not used as proof of consent. Patients may share a public UUID or create a short-lived sharing challenge.
- The doctor access-request listing returns that public UUID rather than the internal patient identifier. The internal identifier is only included in the doctor's grant listing after approval.
- A sharing challenge is random, expires after five minutes, and is consumed once. Only its SHA-256 digest is stored. Creating, scanning, or presenting the challenge does not itself grant chart access.
- A verified doctor may request one or more distinct scopes. The patient may approve a subset or deny the request. Grants expire after 90 days and may be revoked by the patient.
- Doctor verification suspension/rejection and patient grant revocation are checked on subsequent scoped operations.

## Profile and provenance

`PATCH /v2/me/profile` currently changes only the owned profile's `display_name` and the corresponding display-name field in an existing twin snapshot. It does not accept additional fields, create age/sex/demographic values, or rewrite medical-history events. Patient-submitted reports retain `patient_reported` provenance; clinician-authored notes retain `clinician_recorded` provenance and are not writable by patient accounts.

No medication order is created or changed by access-grant, profile, notification, or report-submission actions. A patient cannot use the legacy medication-event route to create an active medication course.

## Audit and notifications

Migration 012 adds append-only access events for patient-scoped outcomes and transactional notification-outbox entries for applicable access activity. Successful doctor access is rechecked when logged; a grant lost before the audit recheck changes the response to a denial rather than returning success. Existing workspace audit logging remains in place.

Notifications are currently in-app records only. The outbox is not connected to email, SMS, push delivery, or a retry/dispatch worker. Notification preference values control future outbox creation and daily-summary presentation. Access-event details intentionally omit clinical document contents.

## Limitations and rollout

- No external credential-verification service or reviewer workflow for credential evidence is implemented.
- No legacy patient-chart ownership-claim workflow is implemented. Unowned legacy charts remain unclaimed.
- Account recovery, verified email/phone, MFA, delegated guardianship, external notification delivery, and cross-provider identity matching are not added in this phase.
- The new routes require authenticated PostgreSQL mode. They return unavailable when that prerequisite is not enabled.
- Frontend source, production activation gates, and clinical inference behavior are unchanged. This implementation is not a declaration of clinical readiness.

## Verification

Phase 20 acceptance tests use synthetic accounts and a disposable PostgreSQL 16 schema. They cover registration, pending/verified doctor states, patient profile edits, scope-limited approval, grant revocation, one-use challenges, notification/audit visibility, administrative isolation, cross-patient isolation, legacy unclaimed charts, and patient-reported versus clinician-recorded provenance. See the [implementation report](PHASE20_IMPLEMENTATION_REPORT.md) for measured test results.
