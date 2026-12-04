# Phase 29 security and acceptance evidence

## Acceptance decision

**Accepted for the bounded synthetic integration and handoff scope only.** The configured application completed the
synthetic workflow against disposable PostgreSQL, the default OpenAPI contract remained unchanged from Phase 28,
the opt-in contracts were compared, and the seven registered artifacts replayed in their research-only contracts.
The post-change backend regression completed with 456 passed, 0 failed, 23 skipped, and 2,536 warnings in
191.55 seconds. Full results are in the [Phase 29 final report](PHASE29_FINAL_REPORT.md).

This acceptance does not mean production readiness, clinical readiness, a penetration test, external validation, or
permission to enable gated routes. Clinical production inference remains disabled.

## Security controls exercised

| Control | Evidence |
| --- | --- |
| Authentication/session | Anonymous patient-list access denied; session cookie checked for `HttpOnly`, `Secure`, and `SameSite=Strict`. |
| Origin and patient authorization | Cross-origin writes denied; assigned clinician access permitted; unassigned and cross-patient requests denied. |
| Data handling | Synthetic patients/documents only; private test config/storage and the disposable database were outside the repository and loopback-bound. |
| OCR review/publication | OCR output remained review-required; clinician correction and explicit publication required; publication replay was idempotent and source proposal retained. |
| Imaging validation | Five malformed, unsupported, or category-mismatched submissions rejected with no persisted file. |
| Least privilege | Four distinct role logins passed effective-permission checks; projection-role audit mutation was denied. Grants were reapplied three times on a separate migrated disposable database with no permission drift. |
| Research isolation | Catalogue metadata only; inference request returned `503 research_disabled`; no prediction was persisted. |

These are regression and integration checks in a controlled local profile. They do not evaluate network exposure,
operational monitoring, all deployment secrets, or the security of an independently configured deployment.

## Explicit non-claims

- Synthetic artifact replay is not a held-out test or clinical prediction.
- Metadata association is not image interpretation.
- Clinician report content is not a substitute for clinical review.
- The default API did not gain new operations or changed schemas.
- Optional routes appearing in OpenAPI are not automatically enabled for other deployments.
- No vulnerability-free, compliance, or production-readiness conclusion is made.
