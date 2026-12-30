# v1.6.3 final audit

**Partial.** All 28 hashes and loads verified. 21 artifacts produced predictions, including 18 benchmark runs, two contaminated heart reconstructions and one exploratory release ECG probe. Seven lacked defensible inputs or targets. 14 technical passes, six failures, eight blocked. Nine of 18 benchmark accuracies reach 80%. Nine fall below. Counting all raw scores would add three inadmissible results above 80%. No clinical promotion.

¹ The original columns describe the primary run. Candidate accuracies use new cohorts. Compare only against the paired originals in the improvement report.

[All 28 results](V163_ALL_28_MODEL_EVALUATION.md) · [Candidate comparisons](V163_MODEL_IMPROVEMENT_REPORT.md) · [Blockers](V163_INDEPENDENT_VALIDATION.md)

Six candidate artifacts, two paired accuracy increases and zero accepted replacements. Eight blocked models require provenance or new labels. Rebuild the two leaked heart pipelines. Replace the three failed synthetic classifiers and CXR stub. Keep automated ECG diagnosis withheld.

Two executions produced identical reported baseline metrics and confusion counts for all 21 scored artifacts. Prediction hashes matched for 18. Rows 22–24 differed in file hash. All six refitted candidate hashes changed. Development ExtraTrees mean probability for ILPD and Brier score for ECG varied by less than 2e-16. Both paired evaluations including prediction hashes matched. Treat the published hashes as specific to the second execution. The manifest records the base Git revision and execution script digests.

Local regression run — 629 backend passes, 119 skips and zero failures. Production build and TypeScript passed. Four ECG browser checks passed including warning display. The CI workflow runs the full browser suite and authenticated PostgreSQL checks separately. See PR #8 for commit-specific results.

The research gate requires balanced accuracy and AUROC above 0.5, positive sensitivity and specificity, and no detected cross-split contamination or preprocessing leakage. These are minimal technical checks selected for this audit. They do not establish clinical utility. 80% is a development target. Dataset pins freeze the first fresh run for replay. Original data availability and patient identity vary.

Accuracy intervals use 1,000 percentile bootstrap draws with seed 163 by subject when available, otherwise by row. Repeats can make row intervals optimistic. Intervals on leaked splits describe only the replay. ECE uses ten equal bins. AUPRC uses average precision. Confusion order is TN, FP, FN, TP. A dash or null indicates missing evidence or an undefined denominator. Precision is undefined with no predicted positives. Strict macro precision is undefined if any constituent is undefined. Multilabel accuracy averages label decisions. See exact match and individual labels in JSON.

For a complete record join the row numbers in [fresh results](../ai/evaluation/v163_full_revalidation/fresh_evaluation_results.json), [inventory](../ai/evaluation/v163_full_revalidation/model_inventory.json), [data and splits](../ai/evaluation/v163_full_revalidation/dataset_provenance.json) and [experiments](../ai/evaluation/v163_full_revalidation/model_improvement_experiments.json) using the parents array. These contain ordered inputs, preprocessing, hashes, sample and subject counts, uncertainty, limitations and comparisons.

Run at repository root using the versions in reproducibility_manifest.json (Python, NumPy, pandas, sklearn, joblib, Torch in order). Supply V163_PARENT containing MedTwinAI-phase19, phase21, phase22, phase25 and v15 directories with their original names, V163_UCI with diabetes.arff and processed.*.data, ignored ai/data/raw sources and V163_PRIVATE outside Git for candidates, CDC files and private NPZ outputs. Preserve the original file layout. The default parent is D:/ and the private directory is D:/MedTwinAI-v163. Only aggregate evidence belongs in Git.

~~~powershell
python -m scripts.v163_run
python -m scripts.v163_candidates
python -m scripts.v163_report
python -m pytest backend/tests -q
~~~
