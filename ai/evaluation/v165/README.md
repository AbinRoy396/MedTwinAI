# MedTwinAI v1.6.5 engineering audit and research roadmap

**Controlled research only. Clinical release denied.** The baseline at 1506629 matched the branch and open [PR #8](https://github.com/AbinRoy396/MedTwinAI/pull/8). Its push and PR workflows succeeded. All 28 local artifact hashes matched. No newer work was present at intake. Earlier comparisons, private study assets and legacy artifacts remain separate from this cycle.

| Original artifact status | Count | Interpretation |
|---|---:|---|
| PASS | 14 | Historical research gate only |
| FAIL | 6 | Failure or leakage remains attached to the original |
| BLOCKED | 8 | Required evidence still missing |
| Usable benchmark evidence across audits | 20 | Includes two heart models screened by site and exact features without patient keys |
| Meeting 80% development accuracy | 9 | Historical primary benchmark count |
| Clinical approvals or promotions | 0 | No clinical deployment |

The [inventory](inventory.json) binds each intended research comparison and status to a hash. Row 19 uses the reconstructed Cleveland task in place of the ambiguous historical tabular fusion label. The [recovery ledger](candidates.json) covers seven v1.6.4 and four new development candidates. Earlier stroke and ECG candidates remain in the [v1.6.3 experiments](../v163_full_revalidation/model_improvement_experiments.json). No candidate was added to a runtime allowlist.

## Evidence and release controls

The registry checks local bytes against the evidence before publishing aggregate metadata. The [manifest](manifest.json) binds code and evidence by LF-normalized hash for CI replay. An attacker able to replace the manifest and files together is outside this check. Require independent review of commits and external signatures for any future release. The offline gate requires references to intended use, data, artifact, locked protocol, independent evaluation, statistical and clinical review, safety, privacy, regulatory and organizational decisions and rollback evidence. Missing material holds the model. Complete references still require manual verification. No code path in the gate approves use.

Research workers verify artifact bytes, constrain parallelism and abstain on poor ECG input. The single-lead waveform API continues to withhold diagnosis. The clinician panel loads older annotations, indicates that follow-up annotations send no alerts and retains attribution. The database path separates requesting and executing identities, guards against changed review counts and records removal or cancellation. Only synthetic fixtures were erased and rolled back. No operator privileges were provisioned. See [retention and incident handling](../../../docs/V165_OPERATIONS.md).

## Hazard and dependency register

| Priority | Hazard | Control and outstanding requirement | Accountable function |
|---|---|---|---|
| P0 | Research output mistaken for diagnosis | Withhold automated ECG, deny automatic promotion. Verify comprehension with independent users and prevent unsigned report reuse. | Clinical safety |
| P0 | Wrong patient, lost annotation or unauthorized erasure | Composite keys, append-only history, independent database sessions, restricted receipt. Validate legal holds, backup erasure and audit retention before grants. | Privacy and database owners |
| P0 | Dependency or credential compromise | Separate demo and optional research builds, direct dependency checks, restricted checkout credentials. Isolate research environment until remediation and rescan. | Security |
| P0 | Excess missed cases or alert fatigue | Reject noisy ECG candidate, prior stroke operating points and live sepsis alerts. Require prospective adjudication. | Study leads |
| P1 | Biased evaluation or modality mismatch | Freeze subjects, require consistent patient, encounter, index time and source records. Obtain external sites and representative populations. | Data governance |
| P1 | Distribution shift and calibration drift | Log coverage, subgroup uncertainty, missingness and device changes. Revalidate each model, cutoff or preprocessing change. | Model owner |

## Milestone index

- [v1.7 recovery](../v17/README.md) compares nested development and frozen heart replays. No fresh independent tabular cohort or licensed CheXpert training images.
- [v1.8 evidence](../v18/README.md) includes additional ECG subjects, site-specific sepsis alert burden and all eight blockers. The metadata preflight is tested on synthetic envelopes. It does not supply clinical labels or run fusion.
- [v1.9 protocol](../v19/protocol.md) defines proposed studies. No enrollment, signed clinical decisions, human usability evaluation or external approvals.
- [Verification and security findings](verification.md) and [implementation backlog](backlog.md) apply across these milestones.

## Patient experience and later releases

The research interface should keep the patient timeline, signal limitations and attribution together. Corrections require a new linked annotation with the superseded record retained. Clinical signing remains out of scope until an independent identity, authorization and signature service and informed consent process exist. Future exports should bind patient, recording, reviewer and immutable revision, carry a research watermark and exclude identifiers by default. Require explicit authorization before delivery. For interoperability, evaluate FHIR Observation, DiagnosticReport, Provenance, Consent and AuditEvent with scoped authorization and validated terminology mappings. These are design proposals. No FHIR integration or signature service was commissioned.

**v2.0 pilot remains closed.** Determine jurisdiction, classification, clinical evaluation, ethics, QMS, institutional approval, trained oversight, deployment security, encrypted backup recovery and explicit authorization before any patient-facing change. For v2.1+ review input drift, site mix, coverage, alert burden, latency and incidents weekly, and adjudicated performance, calibration and subgroup disparities monthly when outcomes mature. Review access and external evidence quarterly. Stop and escalate unauthorized disclosure, missed critical hazards or breach of approved limits. Freeze versions, roll back under change control and require independent revalidation before reactivation. No autonomous retraining or scheduled deployment.
