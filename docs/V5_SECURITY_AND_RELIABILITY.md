# Research boundaries

daba6a2 rejects nested malformed worker replies. Regression coverage includes scope checks and recovery. b2ab9d3 restricts the radiograph modality contract and rejects insufficient study capacity. Automated ECG diagnosis stays withheld. Medication checks remain advisory. No new clinical grants, model serving approvals or schema privileges.

Demo disables authentication on loopback. Never use real records. Operational environments require access review, encrypted storage and recovery testing. Dependency CI checks npm at high severity and direct demo pins via pip-audit. These checks leave transitive Python exposure and production configuration outside their scope. Use [existing incident controls](V4_SECURITY.md). Stop the workspace and revert code through review if a guard fails. Verify migrations before reconnecting restored data.

## Five-batch verification

Research encounter UUIDs are created on the server and bound to the patient. Active clinician roles and patient grants are checked for append and snapshot operations. The journal rejects stale versions, handles idempotent retries and logs changes in the transaction. The explanation endpoint rejects partial and non-numeric model input. Archived synthetic fallback is removed from this route. See [regression evidence](V5_TEST_RESULTS.md).

## Model input and journal discovery

Duplicate JSON fields, NaN and infinity are rejected before model request validation. Strict feature schemas reject coerced numeric types. The explanation route discloses the requested method and the method actually used, rejecting custom backgrounds and unsupported methods. Journal history is patient-scoped and no-store, with revision-bound replay. No original diagnosis-withholding or medication policy has changed.

## Local engineering refinements

A served artifact that fails checksum verification invalidates the initialized adapter. The catalogue reports initialized, checksum verified or unavailable. The UI disables known unavailable predictors. Bounded batch inference returns only successful complete results. Scenario comparisons share authorized historical revision inputs. No model promotion or clinical activation.

## Recovery safeguards

Legacy ECG, CXR and fusion routes withhold inference even when optional model libraries are present. Input validation still handles malformed uploads and waveform payloads. Bounded model admission prevents an unbounded wait queue. Journal evidence is patient-authorized, typed and no-store; scope is server acceptance cutoff and optional exact revision. Withdrawals and missing linked modalities remain explicit. Occupied native demonstration ports fail before dependency imports and listeners are preserved.

The frontend dependency audit identified GHSA-67xj-gfww-g738 in postcss-selector-parser 6.1.5. The pinned override was updated to 6.1.6, the patched release. A clean npm ci, npm audit --audit-level=moderate (zero vulnerabilities) and production build all succeeded. The advisory concerns synchronous parsing of untrusted selector input; the application uses the package in build tooling. [Advisory](https://github.com/advisories/GHSA-67xj-gfww-g738).

The authenticated application now requests explanations using /predictions/{prediction_id}/explanation. Existing workspace authorization resolves the recorded patient, checks assignment, and rechecks access before and after explanation. Tabular features come from the saved record; image input must match its stored hash. Raw research explanation remains restricted in authenticated clinician sessions. WSL authenticated tests verified access denial, revocation, audit and no-store response.
