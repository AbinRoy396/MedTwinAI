# MedTwinAI research evaluation

The evaluation used the working tree based on `42f6d8e`, synthetic runtime fixtures, and loopback services. Benchmark calculations used checked-in aggregates. Patient-level datasets, training, and threshold changes were outside this evaluation.

## Architecture and research contribution

Next.js and FastAPI integrate timestamped EHR-like imports, longitudinal patient state, versioned classifiers and explanations, medication checks, authenticated review, and exports. PostgreSQL supports transactional patient updates, auditing, review revisions, and purpose-scoped research access. JSON persistence and standalone research simulators support local experiments. The demonstrated contribution is an integrated, reproducible evaluation and review workflow. Stroke and sepsis remain synthetic demonstrations. [Architecture](../architecture.md) · [Registry](../../ai/models/registry.json)

## Benchmark evidence

Sensitivity and specificity include population-conditional 95% Wilson intervals calculated from checked-in confusion counts. AUROC and Brier are reported values. The referenced benchmark reports contain case-resampling intervals where available. Reproduce the aggregate calculations with `python scripts/report_aggregate_benchmarks.py`. Paired outcomes and probabilities are unavailable here, so AUPRC and calibration intercept and slope remain unavailable.

| Benchmark | Positive / total | Threshold | Sensitivity % (95% CI) | Specificity % (95% CI) | FN | AUROC | Brier |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| Heart, Cleveland OOF | 139/303 | .475 | 79.1 (71.6–85.1) | 79.3 (72.4–84.8) | 29 | .841 | .160 |
| Heart, Hungary | 105/293 | .475 | 76.2 (67.2–83.3) | 82.4 (76.4–87.2) | 25 | .835 | .153 |
| Heart, Switzerland | 115/123 | .475 | 82.6 (74.7–88.5) | 50.0 (21.5–78.5) | 20 | .764 | .157 |
| Heart, VA | 149/200 | .475 | 83.9 (77.2–88.9) | 41.2 (28.8–54.8) | 24 | .684 | .186 |
| Diabetes | 67/192 | .290 | 77.6 (66.3–85.9) | 68.8 (60.2–76.3) | 15 | .824 | .170 |
| CKD | 62/100 | .470 | 98.4 (91.4–99.7) | 100.0 (90.8–100.0) | 1 | 1.000 | .009 |
| Liver | 102/143 | .745 | 57.8 (48.1–67.0) | 90.2 (77.5–96.1) | 43 | .752 | .173 |
| PneumoniaMNIST | 390/624 | .730 | 97.4 (95.3–98.6) | 70.5 (64.4–76.0) | 10 | .924 | .123 |

- **CKD.** UCI describes a 400-record hospital dataset from roughly two months. The repository's missingness-only AUROC is .823. Diagnostic feature timing and the effects of test-ordering and collection practices remain unresolved. Test temporal availability at a defined index time and evaluate a locked artifact on a patient-disjoint external cohort. [UCI provenance](https://archive.ics.uci.edu/dataset/336/chronic) · [CKD report](ckd.md) · [Missingness audit](public_operating_point_audit.md)
- **Liver.** The UCI Indian Liver holdout had 43 false negatives and 4 false positives at .745. The earlier .694 comparison on the same holdout had 36 and 11. This is a descriptive trade-off on a reused holdout. [Liver report](liver_disease.md) · [Threshold audit](public_operating_point_audit.md)
- **Heart.** The historical UCI site cohorts show substantial case-mix shift. Swiss specificity uses eight negatives. The checked-in sex subgroup metrics use .500 while site metrics use .475. In Hungary, sensitivity at .500 was 1/12 for sex code 0 (8.3%, CI 1.5–35.4) and 76/93 for code 1 (81.7%, CI 72.7–88.3). Swiss code 0 had zero negatives. Verify prespecified subgroups at the actual operating point, with adequate sample sizes and independent sites. [Heart report](heart_disease.md) · [Subgroup code](../../ai/train_heart_benchmark.py)
- **Diabetes.** The OpenML Pima benchmark represents a historical cohort of adult women of Pima Indian heritage. The evaluation cannot establish performance in other populations. [Diabetes report](diabetes.md)
- **Pneumonia.** The reported pediatric benchmark checks exact train/test pixel equality and found zero matches. Patient-group overlap and near duplicates remain unverified. A follow-up needs the source patient grouping manifest, perceptual matching and adjudication, and deduplication before measuring performance. [Pneumonia report](pneumonia.md) · [MedMNIST metadata](https://github.com/MedMNIST/MedMNIST/blob/main/medmnist/info.py)

These intervals do not quantify clustering, model selection, or deployment shift. An intended-use evaluation needs a locked artifact, patient and temporal separation, retained evaluation scores, average precision with a prevalence baseline, calibration analyses, prespecified subgroup intervals, and external validation. [TRIPOD+AI](https://www.bmj.com/content/385/bmj-2023-078378)

## Medication evidence and software validation

The catalog contains 13 single agents, three combination aliases, 16 interaction pairs, 20 global contraindications, 36 drug-attached contraindications, and 13 entries each in its renal and hepatic guideline maps. Only 8 of the 78 possible pairs of single-agent catalog keys have a direct rule. That count measures catalog coverage rather than the prevalence of important interactions. Unlisted drugs remain unsupported outside specific ingredient and allergy-name checks. [Catalog](../../ai/drugs/drug_database.py)

| Reviewed evidence | Revision and applicability |
| --- | --- |
| FORTAMET renal contraindication | FDA August 2026 label, sections 2.2 and 4. The eGFR cutoff agrees for the reviewed product. The complete initiation, continuation, contrast, and formulation-specific instructions extend beyond the rule. [FDA](https://www.accessdata.fda.gov/drugsatfda_docs/label/2026/021574s032lbl.pdf) |
| AUGMENTIN ingredients and serious hypersensitivity | DailyMed set 04a31a42, reviewed 2026-11-30, sections 4 and 5. Product ingredient mapping is supported. The label includes serious prior beta-lactam hypersensitivity, which exact-name and alias checking cannot adjudicate. [DailyMed](https://dailymed.nlm.nih.gov/dailymed/lookup.cfm?setid=04a31a42-d79e-bbb4-e063-6394a90a63ee) |
| Atorvastatin | LIPITOR April 2024 label. The local broad active-liver-disease and pregnancy Category X entries diverge from this label's specified hepatic contraindications and separate pregnancy warning. [DailyMed](https://dailymed.nlm.nih.gov/dailymed/lookup.cfm?setid=a60cc18b-0631-4cf0-b021-9f52224ece65) |
| Warfarin | DailyMed warfarin set 21255cd5, reviewed 2026-11-30. The categorical pregnancy rule omits the reviewed label's exception for some high-risk mechanical heart valves. [DailyMed](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=21255cd5-3c2e-4574-9620-9347d14256b3) |

Authoritative review remains partial. Run `python -m scripts.inventory_medication_rules` to export the 228 local catalog claims, including individual renal and hepatic entries, adverse reactions, and dosing entries. This inventory is the starting point for pharmacist review of product, source, revision, indication, severity, and applicability. It does not establish evidence for the listed claims or validate code-derived scores. Synthetic tests cover renal and hepatic context, ingredients, interactions, missing inputs, and conflicts. The comprehensive endpoint now returns **Undetermined** in the absence of a catalog finding, and the UI states that an absent alert does not establish safety. [Rule evidence](../medication-safety-evidence.md) · [Synthetic evaluation](medication_rules.md)

## Digital Twin evaluation

Synthetic eGFR observations submitted out of order were exported in observation-time order. The latest eligible measurement triggered the chart medication rule. The prior prediction remained unchanged and a new explicitly submitted supported feature generated a separate historical entry. State observations, historical model results, and experimental scenarios remain distinct. Longitudinal forecasts require a prospectively specified index time, outcome and horizon, patient-level and temporal splits, persistence and other baselines, uncertainty evaluation, and independent workflow validation. The mean-reversion simulator is evaluated against its own synthetic assumptions. [Clinical integrity tests](../../backend/tests/test_clinical_integrity.py) · [Simulation report](digital_twin_simulation.md)

## Operational verification

- **Local suite:** 82 passed. Three PostgreSQL integration tests passed separately. They exercised expiry, logout, consent and assignment revocation, audit rollback, conflict rejection, and identical concurrent clinical retries.
- **Authenticated Chromium:** clinician assignment isolation, prediction and review submission, and researcher measurement minimization passed, including sign-out. The test found that imported heart rate used `/min` while the researcher projection expected `bpm`. The projection now normalizes the supported spelling without changing the chart. Local HTTP used the demo cookie override. Deployment TLS remains unverified.
- **PostgreSQL 16.13 restore:** synthetic rows matched after `pg_dump -Fc` and `pg_restore --exit-on-error` in user, patient, prediction, review, audit, and retry tables. Point-in-time and interrupted recovery remain unverified.
- **Paced mixed load:** four loopback clients, 80 synthetic profiles, four active patient IDs, 30 seconds, 120 ms minimum cadence per client, and writes every fourth request. All **732 reads** and **245 writes** succeeded at 24.31 and 8.14 req/s, with **16.79 ms** and **26.90 ms** p95. All 245 observations persisted. No advisory waits appeared in the samples collected at 100 ms intervals. This sampling can miss short waits. The trial does not establish saturation throughput.
- **Docker:** the configuration declares a non-root UID and separates read-only artifact storage from writable state. No available engine allowed verification of effective runtime permissions. [Dockerfile](../../backend/Dockerfile) · [Compose](../../docker-compose.yml)

- **Optional Torch:** added an ECG and chest X-ray test with synthetic network weights. The Windows Torch 2.4 import failed on fbgemm.dll or a dependency before the fixture could execute. Runtime verification remains open. [Synthetic imaging test](../../backend/tests/test_torch_artifacts.py)

Run `python -m pytest backend/tests digital_twin/tests -q` for the local suite. For authenticated checks, migrate a disposable loopback PostgreSQL 16 database and run `python -m pytest backend/tests/test_workspace.py -q` with authentication enabled. For the optional synthetic imaging fixture, install research dependencies and run `python -m pytest backend/tests/test_torch_artifacts.py -q`. To reproduce browser checks, create synthetic clinician and researcher accounts, assign one of two synthetic records to both, grant only the longitudinal purpose, and verify the displayed records and sign-out. Reproduce restore by comparing row JSON before and after restoring a custom-format dump into a fresh database.

## Deployment restrictions

Use loopback services and synthetic data only. Retry records retain the original response and need a retention policy before sensitive use. The research projection is pseudonymous. Clinical readiness, prescriptive safety, and intended-use generalization remain unverified.
