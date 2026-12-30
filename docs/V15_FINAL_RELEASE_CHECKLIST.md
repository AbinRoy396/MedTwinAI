# Release controls

- [x] Confirm main includes PR 5 and preserve historical artifacts, ECG and medication safeguards.
- [x] Freeze two targets, source selection, preprocessing, partition rules and validation-only selection.
- [x] Record input and artifact digests, scoring denominators, calibration, subgroup limitations and both types of error.
- [x] Refit on development data and independently recalculate held-out scores.
- [x] Verify migration 018 and replay, permission denial, assignment revocation, patient isolation, transactional audit and rollback.
- [x] Check production build, tests and fictional desktop/mobile screens.
- [x] Keep raw data, participant keys and individual prediction files outside version control.
- [ ] At merge time compare current head with PR evidence, verify both workflows, latest base and review state.
- [ ] Obtain explicit merge and publication authorization.
- [ ] Only after approval verify main, tag the approved revision and publish the [academic notes](V15_RELEASE_NOTES.md).
