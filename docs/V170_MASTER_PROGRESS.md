# v1.7.0 master progress

## Locked protocol before acquisition

Baseline fbcd4e0 on feature/v16-independent-validation, PR 8. All 28 SHA-256 checks matched. Preserve v167_policy.py and all historical decisions. Freeze original weights and operating points in v169/fresh_evaluation_results.json and binary ECG weights and cutoff .34 in v168/ecg_lock.json. No refitting, threshold search or adaptation of these comparators. Missing or inadequate evidence cannot confer PASS.

1. PTB-XL 1.0.3. Additional same-archive replication only. Seed 170, first 400 eligible unexamined fold 10 subjects after prior v168 confirmation, selection and local cache exclusions. One recording per person, no repeated waveform, diagnostic NORM alone versus one or more abnormal diagnostic superclasses without NORM. Full panel required. Original 26 at .5, frozen v168 at .34, both on all and quality-retained recordings. Report delta errors and patient bootstrap intervals. No transfer to 6. Record site and device groups with at least five of each class. No claim of independent external acceptance.
2. NHANES 2003–04. Apply v169 stroke eligibility and preprocessing unchanged to originals 21 and 28 and frozen v168 candidate. Target MCQ160F prior stroke only. Require unique respondent keys, exclude overlap with both development cycles. Report all eligible respondents and age strata without survey weights. No inference about model 18.
3. Precision plan for descriptive replication. At least 97 positives and 97 negatives for approximate worst-case 95% half-width .10 per conditional proportion, ceiling of 1.96 squared times .25 divided by .10 squared. Estimate 400 ECG records with roughly a third to two thirds positives, and roughly 4,000 examined survey adults at 3% positive based on past panels. Report actual support, Wilson bounds and any shortfall. Five-point precision would require 385 per class. No claim of power for clinical noninferiority. Neither sample size nor numerical success establishes external provenance.
4. Other experiments are explicitly development or exposed stress tests. No original or replacement promotion based on them. Use only designated development splits to fit and select. No protected records, binaries or individual predictions in Git.

## Execution checkpoint

The protocol was committed at bd33900 before acquisition. Replay and experiments are in ff76e53, with exposure and metric regression checks in e2b9da2. The current branch is [PR 8](https://github.com/AbinRoy396/MedTwinAI/pull/8). No runtime, original weights or clinical approval changes. Automated ECG diagnosis remains WITHHELD.

* [Table A, all 28 originals](V170_ORIGINALS.md) and [Table B, nine challengers or operating rules](V170_CHALLENGERS.md) link this analysis to each SHA-256. Read Table A alongside [historical panels](../ai/evaluation/v169/decisions.json). Reasons include failures on earlier sites even if the displayed replay panel cleared that floor.
* All 28 hashes and loads matched. The 21 scored replays reproduced the prior truth and decision arrays, including an ineligible probe for 6. Seven models had no compatible inference inputs. For 9 and 19 use the two separately replayed sites, excluding the contaminated local comparison. No evidence of patient separation can be inferred from a hash.
* 0 PASS, 14 FAIL, 14 BLOCKED. Twenty usable benchmarks, six with prior subject separation. The [baseline](../ai/evaluation/v170/baseline.json) describes the incoming audit alone. The [replay](../ai/evaluation/v170/replay.json) preserves the superseded 14/6/8 legacy screen for traceability. Neither is a promotion mechanism. Apply [task floors](../scripts/v167_policy.py) per label and site plus independence, endpoint and exposure requirements. No universal accuracy gate.
* Zero newly accepted replacements. One earlier narrowly scoped binary ECG result remains in the historical record. It failed replication. Across this audit there are zero independently accepted original or replacement-supported tasks out of 28. No permission to return a diagnostic result follows from research status.

## Design and results

[Vector figure](../ai/evaluation/v170/comparison.svg) shows ROC, precision against recall, observed fraction against mean score, and counts. Blue is original, orange challenger. Curves use a grid of 201 thresholds for display. For prior stroke the comparator is 21. Only the first two rows are additional replication panels. The lower two are exposed stress tests. Numerical scores use the full empirical rankings.

For frozen score p and threshold t, call positive when p >= t. Sensitivity is TP/(TP+FN), specificity TN/(TN+FP), balanced accuracy their mean. Macro F1 averages both class F1 scores. AUROC credits tied pairs by half. AP sums precision times increments in recall, grouping equal scores. Policy requires AP above observed prevalence. Brier is mean squared probability error. ECE sums absolute differences between bin mean score and event rate weighted by frequency over ten equal-width bins. The bootstrap uses seed 170 and 1,000 resamples for [replay](../ai/evaluation/v170/statistics.json) and [replication](../ai/evaluation/v170/replication_statistics.json) statistics. Use the 2.5th and 97.5th percentiles, excluding undefined replicates and reporting valid counts. Resample CheXpert patients, hourly sepsis stays, model 23 profiles, otherwise records. Individual ECG subjects each contribute one record. Row intervals cannot account for unidentified repeat people. Paired ECG differences use 2,000 class-stratified subject draws. Intervals are descriptive, conditional on the fitted models, with no multiplicity adjustment.

### New data

* [PTB-XL 1.0.3](https://physionet.org/content/ptb-xl/1.0.3/) open records under the release terms, Wagner et al. Seeded sample from 100 Hz waveforms. File checksums, subject and waveform exclusions and aggregate digest in the fetch code and [ECG evidence](../ai/evaluation/v170/ecg.json). 217 abnormal and 183 normal subjects. Original 26 versus the frozen binary model gave 70.25% versus 80.75% accuracy, 59.45% versus 79.26% sensitivity and 83.06% versus 82.51% specificity. Sensitivity change +19.82 percentage points (95% interval +12.90 to +26.73), specificity change -0.55 (-7.10 to +6.01). The candidate corrected 55 misses and introduced 12. It missed the 85% floor. Screening retained 386/400 and removed 14 positives, reducing candidate sensitivity among those retained to 78.33%. Review rejected records separately. Site and device strata are descriptive and potentially underpowered. [Earlier transfer and noise evidence](V169_ECG_EXTERNAL_VALIDATION.md) remains relevant. No five-label inference claim.
* [CDC NHANES 2003-04](https://wwwn.cdc.gov/nchs/NHANES/search/variablelist.aspx?Component=Questionnaire&Cycle=2003-2004) public use only. Four XPORT hashes in [survey evidence](../ai/evaluation/v170/prior_stroke.json). Join by unique SEQN, restrict to examined adults 20-80 with known sex and MCQ160F yes/no, apply frozen age, sex, BMI and hypertension processing. No respondent-key intersection with the two development cycles. No cross-cycle identity proof or re-identification. 146 positives and 4,207 negatives met the planned support. Model 21 failed specificity, 28 failed sensitivity. The balanced challenger saved 436 false positives versus 21 while missing 20 additional positives. Among 37 positive respondents under 60, model 28 detected zero and the challenger detected five. Post hoc missingness strata include 122 incomplete records with only 11 positives. Keep those estimates exploratory. Unweighted convenience estimates exclude survey design effects and cannot establish incidence, temporal validity or population prevalence.

### Recovery and negative results

[Previous mechanisms and ablations](V169_MODEL_RECOVERY.md) informed development. These experiments cannot determine a unique causal explanation for distribution shift.

* 1 and 4 had zero specificity. Model 10 missed all positives and 11 missed the sensitivity floor. Check coding and missingness before changing decision thresholds. 9 and 19 have duplicated Cleveland source and preprocessing concerns, with poor transfer on Switzerland and VA. The [nested experiment](../ai/evaluation/v170/nested.json) grouped equal feature vectors into five outer and four inner stratified folds, seed 170. Imputation, indicators and scaling are fitted inside training. Compare balanced logistic C=.25, 120 balanced Extra Trees with minimum leaf 3 and histogram boosting with 60 iterations and seven leaves. Search .01 to .99 on inner folds, preferring policy compliance, worst conditional margin, then lower Brier. Final refit hashes identify research files only. Outer accuracy was 96.51% renal, 75.69% diabetes, 63.78% liver and 82.84% heart. Liver missed three floors. Other development successes still need keyed external data. Do not compare unpaired development percentages as treatment effects.
* For 23, changing only the cutoff from the serialized value near .15 to .216 eliminated seven false positives and added two misses on 105 exposed rows. [Paired profile analysis](../ai/evaluation/v170/paired23.json) has only 49 clusters. Both intervals touch zero. Keep the external preflight intact.
* 3 failed on individual CheXpert labels including near-constant calls. Threshold changes cannot fix weak ranking. Preserve the small evaluation cohort. Request authorized training images before transfer learning. For 25, a [residual CNN](../ai/evaluation/v170/cnn.json) used three blocks at widths 16/32/32, global pooling, training normalization, noise SD .025, AdamW .002, batch 96, CUDA mixed precision and patience four. Selected epoch zero, threshold .34. Specificity fell from .753 on validation to .372 on exposed test. Nine fewer misses cost 50 additional false positives versus the original. No patient crosswalk.
* 20 and 27 have different horizons. Preserve the earlier boosting comparisons for 20. For 27 a [causal GRU](../ai/evaluation/v170/gru.json) used 32 hidden units, training standardization, clipping to eight SD, masked padding to 48 hours, weighted binary cross entropy, AdamW .003, batch 64, gradient norm limit two and patience four. Epoch zero, threshold .094. Both deep learners used seed 170 and saved weights before test inference. On 360 stays with only 15 positive stays the GRU increased six-hour-suppressed false alerts from 605 to 1,050 over 12,615 hours. Positive-hour detection before suppression fell from 13 to 12 stays. Median first alert to first positive label among alerted event stays was three versus seven hours. This is neither physiological onset nor a prospective benefit. CPU versus CUDA changed three GRU calls at maximum score difference .0001191 and zero CNN calls. Block interchangeability pending numerical review. No runtime changes.

## Acquisition boundaries and next gates

The [source-by-source exclusion and access log](V169_INDEPENDENT_EVIDENCE.md) remains operative. No new licenses, identity mappings or institutional approvals were obtained. No private payloads accompany this report.

1. Seek custodian split attestations and a fresh linked cohort for 2/22 (UCI 336 renal panel), 5 (OpenML 37 Pima), 8 (UCI 45 heart), 16 ([MedMNIST](https://medmnist.com/v1) pediatric source) and 24 (ILPD). UCI 857, 412 and 571 cannot supply equivalent independent inputs. Mirrors on Kaggle or OpenML do not create new subjects. NIH ChestX-ray14 and RSNA detection images do not establish matching pediatric or seven-label reference standards. Verify dataset-specific terms and obtain permissions before any reuse.
2. For 6 recover training exclusions and the five SCP superclasses. [Chapman](https://physionet.org/content/ecg-arrhythmia/1.0.0/) and CPSC rhythm labels are insufficient. For 7 and 15 require time-linked encounters, imaging, presentation predictors and adjudicated outcomes. For 12-14 obtain the exposure, control, adjudication and follow-up fields in Table A. For 17 and 18 obtain dated at-risk populations, observation windows, adjudicated onset and censoring, then prespecify horizon and exclusions.
3. For [MIMIC-IV](https://physionet.org/content/mimiciv/3.1/), [MIMIC-CXR](https://physionet.org/content/mimic-cxr/2.1.0/) and [eICU](https://physionet.org/content/eicu-crd/2.0/) follow [PhysioNet access](https://physionet.org/about/faqs/) individually. Register, supply credentialing identity, affiliation and reference, submit the required CITI training report and sign each project agreement after approval. Confirm local ethics, storage, linkage and use permissions. For [CheXpert](https://stanfordmlgroup.github.io/competitions/chexpert/) request the training release from Stanford AIMI with institutional affiliation, use description and authorized terms acceptance. Credentials alone cannot establish adjudication.
4. Freeze the next protocol and candidate against a content manifest before outcomes. Verify cross-site patient exclusion with custodians, independently review endpoints and power, then run one evaluation. Registered dataset names guard against accidental reuse only. A renamed source or a changed hash is insufficient evidence of independence.

## Reproduction and verification

Use a clean research workspace with the original local manifests and caches described in [v169](V169_FINAL_EXECUTION_REPORT.md), including prior prediction archives for the equality checks. Use a separate copy before rerunning because experimental outputs use fixed paths. Data downloads require source access. From the repository root in PowerShell run the following. The optional patched import path below was tested after training. For exact historical package identity see the original private freeze. Do not expose that environment to untrusted files.

```powershell
$d='D:/MedTwinAI-v170'
$p="$d/env/Scripts/python.exe"
$g='D:/MedTwinAI-phase21/venv/Scripts/python.exe'
uv venv --python 3.12 "$d/env"
uv pip sync --offline --python $p backend/requirements-v168.txt
uv pip check --python $p
uvx pip-audit -r backend/requirements-v168.txt --disable-pip --no-deps -f json -o "$d/audit.json"
uv pip freeze --python $g | Set-Content "$d/gpu.txt" -Encoding ascii
uvx pip-audit --disable-pip --no-deps -r "$d/gpu.txt" -f json -o "$d/gpu_audit.json"
uv pip install --python $g --target "$d/overlay" filelock==4.7.0 setuptools==84.2.1
$env:PYTHONPATH="$d/overlay"
(Get-Content "$d/gpu.txt" | Where-Object {$_ -notmatch '^(filelock|setuptools)=='}) + (uv pip freeze --target "$d/overlay") | Set-Content "$d/overlay.txt" -Encoding ascii
uvx pip-audit --disable-pip --no-deps -r "$d/overlay.txt" -f json -o "$d/overlay_audit.json"
& $p -m scripts.v170_evidence_gate
& $p -m scripts.v170_fetch
& $p -m scripts.v170_ecg
& $p -m scripts.v170_survey_fetch
& $p -m scripts.v170_stroke
& $p -m scripts.v170_nested
& $g -m scripts.v170_cnn
& $g -m scripts.v170_gru
& $p -c "from scripts import v163 as b,v163_run as r;b.PRIVATE=r.PRIVATE=b.BASE/'MedTwinAI-v170';b.OUT=r.OUT=b.PRIVATE/'baseline';r.run()"
& $p -m scripts.v170_analysis
& $p -m scripts.v170_temporal
& $p -m scripts.v170_oof
& $p -m scripts.v170_report
python -m pytest backend/tests -q --disable-warnings
python -m pytest backend/tests -k v170 -q --disable-warnings
Push-Location frontend
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
npm.cmd audit --audit-level=high
Pop-Location
```

Windows, Python 3.12.10, RTX 4050 Laptop 6141 MiB, driver 621.24, torch 2.12.0+cu132 for GPU training. CUDA tensor smoke result 24. No binary reproducibility guarantee across devices or serialization versions. Retain actual artifact hashes separately from decision digests. Local logs in D:/MedTwinAI-v170 include replay.log, analysis.log, nested.log, gpu.log, gru.log, test.log and target.log. Public JSON includes epoch losses, cutoffs, confusion counts, OOF fold selections and [fixed-prediction intervals](../ai/evaluation/v170/nested_statistics.json), excluding retraining uncertainty. No private predictions or checkpoints in version control.

Local backend before adding six tests had 706 passed and 119 skipped with 2,526 warnings. A literal wildcard pytest invocation collected nothing on Windows. The corrected focused run after adding tests had 45 passed, 786 deselected and 190 warnings. TypeScript, production build and npm audit passed with zero npm vulnerabilities. Research environment dependency check passed for 59 packages and the pinned audit found no known vulnerabilities. Separate GPU freeze flagged 30 advisories for filelock 4.2.4 and five for setuptools 78.1.0. Isolated overlay retest found none among scanned packages and CUDA smoke passed. Both GPU audits skipped local torch and torchvision builds. The existing shared environment remains unchanged and requires maintenance. Consult the [branch workflow history](https://github.com/AbinRoy396/MedTwinAI/actions?query=branch%3Afeature%2Fv16-independent-validation) and PR for commit-specific database, migration and browser checks. No clinical deployment, signed interpretation or independent professional approval.
