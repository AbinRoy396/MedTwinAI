# V2 research checkpoint

Branch feature/v16-independent-validation, PR 8. Starting revision 29e3280. The [machine tracker](../ai/evaluation/v2/progress.json) records phase status. Do not reset, overwrite v170 or infer validation from software checks.

## V2-P01 locked before any new confirmation

The [historical floors](../scripts/v167_policy.py) remain immutable. Sensitivity limits missed positives, specificity limits false alerts, AUROC screens ranking and AP above prevalence requires lift over a constant predictor. Kidney and imaging favor sensitivity, sepsis prioritizes specificity, and ECG requires both. Exact numbers for all eight domains are local engineering choices without a documented utility analysis, external clinical consensus or regulatory basis. They are neither published benchmarks nor clinical requirements. No floor exists for medication outcomes. No material change authorized.

Require an independent custodian to freeze source commit, environment, weights and preprocessing hashes, units, feature order, missingness policy, threshold, inclusion and exclusion rules, time zero, endpoint, adjudication, site and subgroup definitions, sample plan and patient manifest before opening outcomes. Exclude all training, tuning and prior test people and studies across mirrors. Keep ambiguous linkage blocked. Do not train on final outcomes. No new confirmation cohort authorized by this document.

For planning only, require at least 385 independent positives and 385 independent negatives per primary site and label for approximate worst-case 95% precision of five percentage points on conditional rates. Increase for design effect and loss. Separately power calibration, subgroup and paired comparisons from development assumptions with independent statistical review before enrollment. Resample subjects within site including all their observations, 2,000 bootstrap draws, seed 200. Use paired draws for AUROC differences and exact McNemar for one paired binary outcome per independent person. Use Holm adjustment across prespecified primary comparisons. Report all labels and sites, prevalence, coverage and errors among abstentions. Small strata and exposed panels remain descriptive. No pooled result rescues a failing site. No retrospective upgrades.

## Verified bibliography and application

- Collins et al. (2024), [TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods](https://pubmed.ncbi.nlm.nih.gov/38626948/). Record target population, predictors, missingness, evaluation and performance.
- Moons et al. (2025), [PROBAST+AI: an updated quality, risk of bias, and applicability assessment tool for prediction models using regression or artificial intelligence methods](https://pubmed.ncbi.nlm.nih.gov/40127903/). Unverified identity, selection and predictor timing prevent low-risk conclusions.
- Sounderajah et al. (2025), [The STARD-AI reporting guideline for diagnostic accuracy studies using artificial intelligence](https://pubmed.ncbi.nlm.nih.gov/40954311/). Specify reference standards and unreadable inputs.
- Tejani et al. (2024), [Checklist for Artificial Intelligence in Medical Imaging (CLAIM): 2024 Update](https://pubmed.ncbi.nlm.nih.gov/38809149/). Track acquisition, image transformations and split leakage.
- Vasey et al. (2022), [Reporting guideline for the early-stage clinical evaluation of decision support systems driven by artificial intelligence: DECIDE-AI](https://pubmed.ncbi.nlm.nih.gov/35585198/). Future live evaluation requires workflow and human factors evidence.
- Liu et al. (2020), [Reporting guidelines for clinical trial reports for interventions involving artificial intelligence: the CONSORT-AI extension](https://pubmed.ncbi.nlm.nih.gov/33328048/). Applicable to a future randomized intervention trial. No such trial conducted.

These publications guide reporting or appraisal. None is an approval or evidence that this implementation meets clinical safety standards.

## Execution status

All 28 original weights and loads matched in the fresh research environment. Twenty-one scored, including an ineligible ECG probe. Twenty usable historical benchmarks, six with recorded subject separation. Six numerical passes lack independent provenance. Independent decisions remain zero PASS, 14 FAIL and 14 BLOCKED. No accepted replacements or deployment. Automated ECG diagnosis remains WITHHELD.

Phase | Status | Completed | Remaining work
---|---|---|---
1 protocol | COMPLETED | Protocol and verified reporting bibliography | Obtain statistical and clinical review before any policy revision
2 provenance | PARTIALLY COMPLETED | Provenance, near-image and identifier screens | Resolve missing source rights and cross-site linkage
3 qualifiers | BLOCKED | All six qualifiers replayed | Obtain keyed training exclusions and fresh cohorts
4 tabular | PARTIALLY COMPLETED | Four tabular development studies | Resolve shortcut bias and acquire keyed test sites
5 ecg | PARTIALLY COMPLETED | 45 misses and stress tests | Recover five-label provenance and fresh multisite signals
6 imaging | PARTIALLY COMPLETED | Border and saliency sensitivity | Obtain image crosswalks and authorized training images
7 temporal | PARTIALLY COMPLETED | Precision replay and survey risk review | Obtain prospective onset and follow-up data
8 endpoints | BLOCKED | Eight endpoint intake contracts | Obtain adjudicated schemas before implementing source loaders
9 twin | PARTIALLY COMPLETED | Cutoff-aware simulations and dashboard | Verify source timestamps and prospective behavior
10 uncertainty | PARTIALLY COMPLETED | Calibration, coverage and attribution | Validate abstention and explanation stability externally
11 validation | BLOCKED | Three-axis matrix and clean decision comparison | Lock eligible external cohort with independent adjudication
12 application | PARTIALLY COMPLETED | Mobile evidence UI, precision timings and dependency review | Verify patched CUDA pair and profile API and database latency
13 verification | PARTIALLY COMPLETED | Local suite and CPU reconstruction | Review workflow logs and remaining environment-specific skips

Use the [experiment register](V2_EXPERIMENT_REGISTER.md), [results](V2_MODEL_STATUS.md), [source register](V2_DATASET_REGISTER.md), [access requests](V2_BLOCKERS.md), [decision log](V2_DECISION_LOG.md) and [reproduction package](V2_REPRODUCIBILITY.md). See [PR 8](https://github.com/AbinRoy396/MedTwinAI/pull/8) for final commit-specific checks. Resume by verifying the progress manifest against the recorded hashes. Reuse the prior fits unless the protocol, data or reproducibility question has changed.
