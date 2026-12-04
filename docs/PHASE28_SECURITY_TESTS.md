# Phase 28 security regression results

## Verified controls

- DICOM category/modality mismatch is rejected before persistence; malformed or unknown inputs fail closed.
- Mixed-batch validation has no partial-write behavior.
- Historical modality/category mismatches are excluded from new association proposals and are not rewritten.
- PostgreSQL grants require exact database/schema confirmation and loopback targeting; role, ownership, privilege, and
  missing-object cases are covered.
- Authenticated workspace tests passed with synthetic accounts/patients in the disposable PostgreSQL database.
- Research API authorization, disabled-inference behavior, request bounds, and no-persistence behavior were covered
  by the regression suite and detached synthetic route test.
- OCR remained local and required explicit clinician review/correction and publication.
- Phase 27 TLS identity cleanup checks found no private-key container files, trusted CA thumbprint, or 8443/8444
  listeners in the named disposable profile.

## Results and limitations

The full backend security-inclusive regression completed with 456 passed, 0 failed, 23 skipped, and 2,536 warnings.
The authenticated workspace selection passed 4/4. These are local synthetic tests; they are not a penetration test,
production authorization review, or evidence of deployment hardening.

No broad exception behavior, production gate, or patient authorization rule was changed to obtain these results.
No frontend source, secret, real patient data, or live/shared database was touched.
