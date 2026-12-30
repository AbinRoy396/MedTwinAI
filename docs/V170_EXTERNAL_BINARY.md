# Offline external binary review

Use only inside an authorized environment. Keep all inputs outside Git. This tool reviews supplied probabilities. It cannot establish who generated them, verify approvals, resolve aliases, or issue research acceptance.

## Recovery priorities

Rechecking the archived per-panel failure lists under the v167 policy identifies nine originals with AUROC or PR lift failures (1, 3, 4, 9, 10, 19, 20, 26, 27). Moving a cutoff cannot change these rank metrics on fixed scores. Check preprocessing, score orientation and label mapping against the training contract before developing separate candidates. Model 1 produced 150 false positives among 150 negatives and model 4 produced 500 among 500. Do not flip scores on the basis of these outcomes.

Models 11 and 28 missed sensitivity. Models 21, 23 and 25 missed specificity. Explore trade-offs only on development data. Changes to a cutoff require a separately frozen candidate. Preserve the original results. The eight endpoint blockers and six identity blockers remain unchanged.

## Inputs for originals 1, 2, 4, 5, 8, 9, 10, 11, 16, 19, 22, 23, 24, 25 and 26

1. Before outcome access, have the data steward link patients across all sites and prior training, development and evaluation cohorts. Generate stable lowercase 64-hex HMAC tokens with a common secret held by the steward. Do not use raw identifiers. Store the union of all previously exposed tokens as a JSON array in prior.json. Stop if linkage is incomplete.
2. Select one prespecified index record per patient. Use opaque site codes. Freeze the analysis protocol, required sample size, mapping, preprocessing, positive class, exclusions, source version, and all site counts. Obtain the membership digest with scripts.v170_external_binary.membership on a list of dictionaries containing site and key before unsealing outcomes. Record the plan in an independently controlled read-only store.
3. plan.json is an object containing original (integer ID), sha256 and threshold copied exactly from the v169 decision, source (dataset name), protocol_sha256, membership_sha256, site_counts (site to integer count), and boolean attestations authorized, unexposed, linkage_complete, labels_adjudicated, inputs_verified, protocol_frozen and duplicates_checked. Verify source aliases and all prior exposures manually. The registry only rejects known names.
4. Run preflight(plan, prior, rows) with site and key only before scoring. Verify actual weight and preprocessing hashes independently. Generate scores blind to outcomes. Join adjudicated labels only after scores are locked. rows.json is an array with site, key, label (integer 0 or 1) and score (positive probability). Verify the frozen plan, provenance and score file before review.

Run from the repository root in the research environment.

```sh
python -m scripts.v170_external_binary /secure/plan.json /secure/prior.json /secure/rows.json
```

Each site is assessed separately using score >= threshold, average precision, Brier score and the unchanged v167 criteria. Intervals use 1,000 patient bootstrap samples stratified by outcome within site, conditional on observed prevalence. Two examples per class are a computation guard only. Small or perfect samples can yield uninformative intervals. Enforce protocol sample sizes separately. Review calibration, subgroup errors, missingness, exclusions and interval precision before adjudication. For ECG also review quality retention and screened performance separately. Suppress small cells before sharing. No result updates the historical archive.

## First paired study — early-stage diabetes, original 23

Use the 16 ordered fields in entry 23 of [the evidence file](../ai/evaluation/v169/fresh_evaluation_results.json). Verify the questionnaire wording, coding, reference labels, missingness handling and positive class against the original pipeline. The original artifact was stored outside this repository. The old UCI 529 benchmark recorded 56 test duplicates. Repeated symptom profiles cannot establish or exclude repeat patients. Require independent patient linkage and a new population.

The [archived development experiment](../ai/evaluation/v168/development_thresholds.json) selected 0.216 on 117 validation records with 58/64 positives detected and 43/53 negatives correctly rejected. These are selection estimates. There is no independent result at this cutoff. A higher cutoff can only reduce or preserve sensitivity at a fixed set of scores. Measure that cost alongside any reduction in false alarms. For model 25, the proposed reduction from 0.5 to 0.102 cannot improve specificity on fixed scores, so this study excludes it.

Before scoring, include candidate "v168-23-cutoff-0216" and candidate_threshold 0.216 in the frozen plan. Keep the original threshold exactly as stored. Run both analyses together once on the same locked scores.

```sh
python -m scripts.v170_diabetes_pair /secure/plan.json /secure/prior.json /secure/rows.json
```

The candidate reports paired changes relative to the original by site. The percentile intervals for sensitivity and specificity differences resample changed decisions within each outcome class. They can collapse when no decisions change. Ranking metrics and Brier score are identical because the scores are unchanged. Neither report can promote a model. Evaluate uncertainty, subgroup performance and the acceptability of additional misses separately.
