# Academic release checklist

- [x] Confirm PR 4 branches, initial SHA, clean checkout, review threads and stable tag.
- [x] Record [audit evidence](V13_FINAL_RELEASE_AUDIT.md), fix clipping and UTC conversion, rerun regressions.
- [x] Replay 48 records, compare coverage and baseline, keep classifier offline.
- [x] Check patient boundaries, redaction, dependency scope and audit logging.
- [x] Upgrade, replay and restore a disposable PostgreSQL database.
- [x] Rehearse [desktop and mobile workflows](V13_DEMO_SCRIPT.md) and capture screenshots.
- [x] Prepare [draft notes](V13_RELEASE_NOTES.md) and identify remaining limitations.
- [ ] At merge time verify the exact current SHA against the final PR evidence, successful push and PR workflows, review state and unchanged base. Re-audit any new code.
- [ ] Obtain explicit user approval for merge and publication.
- [ ] Only after approval, merge, verify main, tag the approved release commit and publish academic notes. Preserve v1.2.0.
