# MedTwinAI v1.4.0 • proposed academic release

The clinician dashboard adds a reference-based medication screen for synthetic charts. Review hypothetical additions, exact ingredient matches, duplication, selected patient concerns and dated label evidence. Preview and save remain separate. Existing ECG functionality is retained.

The [benchmark](V14_MEDICATION_EVALUATION.md) contains 56 cases. On 30 held-out pairs, 24 matched the expected result. Six documented interactions were missed through abstention, including a labeled contraindication. This prototype cannot establish safety, recommend treatment or predict individual response.

Back up PostgreSQL, ship the pinned reference JSON, apply additive migration 017, refresh workspace grants, rebuild Next.js and verify authorization. Retain historical snapshots under appropriate access controls. To roll back application code, preserve the additive table pending review.

[Setup and audit](V14_VERIFICATION.md) · [Architecture](V14_ARCHITECTURE.md) · [Security](V14_SECURITY.md) · [Walkthrough](V14_USER_GUIDE.md) · [Demo](V14_DEMO_SCRIPT.md)
