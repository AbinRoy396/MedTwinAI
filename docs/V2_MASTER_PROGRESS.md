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
