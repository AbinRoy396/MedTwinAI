# v1.6.7 research acceptance audit

[All 28 originals](V167_ALL_28_MODELS.md) | [Decision record](../ai/evaluation/v167/decisions.json) | [Fresh scores](../ai/evaluation/v167/fresh_evaluation_results.json) | [Hash pairs](../ai/evaluation/v167/artifact_checksums.json)

28 matched and loaded. 21 ran inference including an inadmissible release ECG probe. 20 have fresh benchmarks including two site replays replacing contaminated Cleveland reconstructions. Six have a subject-keyed split on the main benchmark (3, 20, 21, 26, 27, 28). No claim of 20 independent cohorts. All 14 prior passes were rescored. All comparable main accuracies reproduced exactly. Eight prior passes missed the new numerical gates and six await subject evidence. The six original failures still miss gates and eight original blockers persist. Total 0 PASS, 14 FAIL, 14 BLOCKED, 0 NOT EVALUATED.

## Research decision rules

[Policy](../scripts/v167_policy.py) committed at 6f63e31 before fresh inference, with prior benchmark outcomes already known. These are engineering screens proposed for this audit, without clinical ratification. Historical 80% counts have no decision role. Legacy flags in raw replay output reproduce the older algorithm only. Use decisions.json for current status.

| Task | Minimum sensitivity | Minimum specificity | Minimum AUROC | Emphasis |
|---|---:|---:|---:|---|
| Kidney | .90 | .80 | .85 | Limit missed cases and excess referrals |
| Diabetes and liver | .75 | .65 | .75 | Reject one-class outputs and weak recall |
| Heart and HGB | .75 | .70 | .75 | Preserve specificity across sites |
| Chest imaging | .90 | .65 | .80 | Limit missed findings for every label |
| Binary ECG | .85 | .75 | .80 | Limit misses and false abnormal calls |
| Sepsis research labels | .75 | .90 | .75 | Penalize false alerts on rare events |
| Prior stroke | .75 | .75 | .75 | Balance status classification errors |

Require average precision above prevalence as well. Use locked decision thresholds and point estimates. A missed floor on a usable benchmark is FAIL even when subject provenance limits generalization. For PASS require all panels to clear their floors and verified subject separation without unresolved duplication. Missing endpoint, unusable inputs or unresolved independence after numerical success means BLOCKED. Unattempted work without established blockers would be NOT EVALUATED. This audit grants no clinical use. Unspecified tasks need endpoint-specific protocols before testing. New endpoints cannot inherit proxy gates.

Numerical qualifiers 2, 5, 8, 16, 22 and 24 require patient-keyed manifests or new external patients. Row and pixel exclusions cannot supply this. Model 23 also has 56 duplicate test feature rows. Main score JSON includes accuracy intervals (1,000 bootstrap draws, seed 163, grouped when subject keys exist), sensitivity, specificity, precision, F1, AUROC, AUPRC, Brier, ten-bin calibration error, FP/FN counts and confusion matrices where defined. Null precision denotes no positive calls or undefined macro precision. Intervals reflect sampling only. Repeated site use, duplicate records and limited positives restrict interpretation.

## Recovery experiments

[Private candidate hashes and development scores](../ai/evaluation/v167/model_recovery_experiments.json) | [Heart sites](../ai/evaluation/v167/external_validation.json) | [CXR contrast](../ai/evaluation/v167/cxr_stress.json)

Balanced random forests with 300 trees, seed 167 and minimum leaf size 3. Five grouped folds use training-only imputation, indicators and scaling. Fixed 0.5 threshold. Freeze the final development fit and verify its hash before site scoring. No final-test tuning. No replacement accepted.

| Parent | Development or stress result | Action |
|---|---|---|
| CKD 1 | 99.33% CV on 300, specificity .982 | Verify appetite coding and secure a separate 24-feature cohort |
| Diabetes 4 | 77.60% CV on 576, sensitivity .701 | Missed gate. Require Pima-compatible measurements with independent IDs |
| Liver 10 | 67.49% CV on 323, specificity .421 | Missed gate. Obtain a new ILPD-compatible lab panel and adjudicated diagnosis |
| Heart 9 and HGB 19 | Shared Cleveland fit 83.17% CV on 303. Swiss 78.86%, VA 75.25% | Reject. Specificity 4/8 and 22/51 respectively. IDs missing, sites previously inspected |
| CheXpert 3 | Fixed autocontrast on 234 images, 200 patients, seven labels. Macro accuracy unchanged at 57.20%, AUROC .477 | Reject transformation. Access to separate training images required |

The [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease), [OpenML 37](https://www.openml.org/d/37), [ILPD](https://archive.ics.uci.edu/dataset/225/ilpd+indian+liver+patient+dataset) and [UCI heart](https://archive.ics.uci.edu/dataset/45/heart+disease) sources were already exposed. Mirrors cannot establish new identities. [CheXpert](https://stanfordmlgroup.github.io/competitions/chexpert/) validation images remained excluded from training. See [earlier defect analysis](V166_MODEL_RECOVERY.md) for permuted targets and leakage.

## Additional data and unresolved contracts

* **6 ECG**. Recovered the final 33 [PTB-XL](https://physionet.org/content/ptb-xl/1.0.3/) fold 10 subjects using source checksums, exclusions for prior subjects and waveforms, and the frozen binary candidate. [New results](../ai/evaluation/v167/additional_ecg.json) show 25/33 each before filtering, 95% bootstrap interval 60.61–90.91%, four missed cases and four false positives each. All clean signals retained, no noisy signals retained. Including [earlier panels](V166_ECG_ROBUSTNESS.md) gives 127/160 original and 135/160 candidate, descriptive only after interim inspection. Recover five-output training IDs, exact preprocessing and independent SCP labels. Diagnosis WITHHELD.
* **7 fusion and 15 pneumonia**. [MIMIC-IV-ECG](https://physionet.org/content/mimic-iv-ecg/0.2/) offers linkage possibilities under credentialed access. No authorized linked extract here. Seek time-aligned ECG, imaging, structured inputs and outcomes by encounter for fusion. Pneumonia needs ten presentation fields with adjudication. Image labels alone cannot fill these gaps.
* **12 ADR, 13 DDI, 14 response**. [FDA reports](https://open.fda.gov/apis/drug/event/) lack reliable exposure denominators and causal adjudication. Obtain graded exposure events with controls, reviewed co-exposure severity, and treatment changes with timed response respectively. Current generated labels and rules cannot establish any of these.
* **17 sepsis**. [Challenge labels](https://physionet.org/content/challenge-2019/1.0.0/) support research replays only. The release lacks an onset contract and matching history. Define event-free landmarks, adjudicated onset, available-at-time features and alert horizon before collecting separated stays.
* **18 stroke**. [CDC MCQ160F](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2009/DataFiles/MCQ_F.htm) measures reported history. Require stroke-free index, incident events, follow-up and censoring before fitting prospective risk.

[New prior-stroke evaluation](../ai/evaluation/v167/prior_stroke.json) used 2009–10 NHANES after finding previous use of 2013–14 and 2011–12. Joined DEMO, MCQ, BMX and BPQ one-to-one by SEQN. Examined adults aged 20–80 with yes/no responses, n=6,053 including 218 positives. Preserved artifact-specific BPQ coding, missing-value handling and thresholds. No shared respondent keys against 2015–16 or 2017–18. No persistent cross-cycle person link. Unweighted estimates describe this sample only. Model 21 missed 32 with 2,143 false positives. Model 28 missed 116 despite 85.02% accuracy. The frozen v164 adjusted candidate missed 21 but produced 2,862 false positives. Reject promotion.

## Reproduce in a separate checkout

Use the [v166 prerequisites](V166_EXECUTION_REPORT.md), original private sources, prior model files, fold locks and phase19 interpreter. Keep D:/MedTwinAI-v167 outside Git. The replay manifest records the policy commit at execution. Use the PR revision containing these scripts for reruns. Network downloads are limited to public ECG and survey files. Raw data, predictions and fitted binaries remain external.

~~~powershell
python -m scripts.v167_replay
python -m scripts.v167_recovery
python -m scripts.v167_cxr
python -m scripts.v167_ecg
python -m scripts.v167_fetch
python -m scripts.v167_stroke
python -m scripts.v167_report
python -m pytest backend/tests/test_v167.py -q --disable-warnings
python -m pytest backend/tests -q --disable-warnings
~~~

From frontend run `npx.cmd tsc --noEmit --incremental false`, `npm.cmd run build` and `npm.cmd audit --audit-level=high`. See [PR #8](https://github.com/AbinRoy396/MedTwinAI/pull/8) for final workflow results. Demo dependency scans do not resolve [research environment advisories](V166_SECURITY_REMEDIATION.md). Research only. No runtime change, signed clinical review or deployment authorization.
