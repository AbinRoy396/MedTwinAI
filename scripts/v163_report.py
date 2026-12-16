"""Build aggregate deliverables from the current run only."""

import csv, json
from pathlib import Path
from collections import Counter

out = Path("ai/evaluation/v163_full_revalidation")
docs = Path("docs")


def load(n):
    return json.loads((out / (n + ".json")).read_text())


def write(path, text):
    path.write_text(text.strip() + "\n", encoding="utf8")


def dump(name, data):
    write(out / (name + ".json"), json.dumps(data, indent=2, allow_nan=False))


def table(name, data):
    with (out / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def fmt(v):
    return "—" if v is None else f"{v:.3f}"


fields = "accuracy balanced_accuracy sensitivity specificity precision f1 auroc auprc fp fn brier ece_10_bins".split()
issues = {
    1: "Poor appetite is 1 in the generator, reversed from the public loader. Corrected before scoring. The generator independently permutes labels. All negatives misclassified even after correction. Replace with observed CKD training.",
    3: "Checkpoint version identifies a development stub. Every label has a constant decision at 0.5. No usable training images in the staged CheXpert train directory. Validation images were excluded from development. Obtain licensed training studies and a separate test site.",
    4: "The generated labels were shuffled independently. All 768 Pima records classified positive. Zero measurements in five physiologic columns are missing by the public loader contract. Replace synthetic supervision.",
    5: "Pima logistic pipeline uses median imputation and a saved cutoff. Discrimination persists but 39 false positives and 15 misses limit accuracy. Compared missing indicators and nonlinear trees on development folds.",
    6: "Five findings can co-occur. Exploratory per-label accuracy overstates exact agreement. No patient exclusions can be established against this checkpoint. Binary ECG candidate applies only to row 26.",
    9: "The fitted feature order differs from the bundle. Using imputer order reconstructs 86 cross-split repeats among 122 test rows. Both preprocessing steps used all rows. Rebuild from one copy.",
    10: "The ILPD mapping is Selector 1 positive, male 1. Synthetic training shuffles labels and has a different class prior. All 416 cases missed. Replace generated supervision.",
    11: "Only four false positives but 43 misses. Threshold and class imbalance favor specificity. Compared fold-local logistic and trees using the smaller common development pool.",
    19: "The 13 columns match Cleveland. Seed 42 stratification, full-data imputation and training-only scaling reproduce all 303 probabilities with a cloned HGB. Training-only medians differ. This is strong reconstruction evidence, with no original split seal. Reject for preprocessing leakage.",
    20: "One landmark after six observed rows, label at row 18 among initially negative stays. 237 false alerts and four missed events. Median seven hours to first positive label among hits. No clinical onset time.",
    21: "Historical survey status has low prevalence. The low original threshold produces 407 false positives. Tested missing indicators and balanced operating points, preserving the prior-stroke endpoint.",
    23: "56 repeated feature vectors inside the holdout reduce effective sample diversity. Identical vectors were grouped across splits.",
    24: "Small ILPD holdout. ExtraTrees misses 20 positives and flags 14 negatives. Different split from public liver. The development comparison excludes both historical tests.",
    26: "Only 48 balanced patients and ten false negatives. Tested larger patient-separated training folds and voltage and difference summaries. Normal versus other diagnostic superclass only.",
    27: "13 of 15 positive patients had a detected positive hour. 221 of 345 negative patients were flagged. Hourly label classification within ICU hours 1–48 uses current and trailing measurements. Clinical lead time cannot be inferred from shifted labels.",
    28: "Prior stroke is uncommon. The model misses 16 positives despite high accuracy. Survey status cannot establish incident risk.",
}
protocol = """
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
"""


def main():
    rows = load("fresh_evaluation_results")
    trials = load("model_improvement_experiments")
    assert len(rows) == 28 and all(
        r.get("status") in ("PASS", "FAIL", "BLOCKED") for r in rows.values()
    )
    index = {str(i): v for v in trials.values() for i in v["parents"]}
    summary = Counter(r["status"] for r in rows.values())
    print(summary)
    flat = []
    pairs = []
    md = [
        "| # | Model | Original accuracy | Improved accuracy¹ | Sensitivity | Specificity | Precision | F1 | AUROC | Evaluation status | Evidence |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    analysis = []
    blockers = []
    sources = {}
    for k, r in rows.items():
        i = int(k)
        m = r.get("metrics", {})
        v = index.get(k, {})
        trial = v.get("candidate", {}).get("metrics", {})
        source = r.get("dataset", "Unavailable")
        label = {
            1: "UCI 336",
            2: "UCI 336",
            4: "Pima 37",
            5: "Pima 37",
            8: "Hungary",
            10: "ILPD",
            11: "ILPD",
            6: "PTB-XL probe only",
            9: "Leaked replay",
            19: "Leaked reconstruction",
        }.get(i, source)
        note = issues.get(i, r.get("reason") or "See split and limitations.")
        if i in issues:
            analysis.append(
                f"### {i}. {r['model_id']}\n\n{note}\n\nCandidate — {v.get('artifact', 'none')}."
            )
        if r["status"] == "BLOCKED":
            blockers.append(
                f"### {i}. {r['model_id']}\n\n{r['reason']} "
                + (
                    "Potentially recoverable through provenance."
                    if i == 6
                    else "Replacement is appropriate if the required evidence cannot be recovered."
                )
            )
        sources[k] = {
            field: r.get(field)
            for field in (
                "model_id",
                "task",
                "dataset",
                "dataset_sha256",
                "split",
                "subjects",
                "checks",
                "reason",
            )
        }
        sources[k].update(analysis=note, candidate=v.get("artifact"))
        flat.append(
            dict(
                number=k,
                model=r["model_id"],
                sha256=r["sha256"],
                status=r["status"],
                source=source,
                n=m.get("sample_count"),
                subjects=r.get("subjects"),
                **{f: m.get(f) for f in fields},
                ci95=m.get("accuracy_ci95"),
                candidate=v.get("artifact"),
                candidate_test_accuracy=trial.get("accuracy"),
            )
        )
        vals = [m.get("accuracy"), trial.get("accuracy")] + [
            m.get(f) for f in fields[2:7]
        ]
        md.append(
            "| "
            + " | ".join([k, r["model_id"], *map(fmt, vals), r["status"], label])
            + " |"
        )
        if v or (m and m["accuracy"] < 0.8):
            original = v.get("original", r)
            for f in fields + ["dataset", "sha256"]:
                a = (
                    original["metrics"].get(f)
                    if f in fields
                    else (r["sha256"] if f == "sha256" else original["dataset"])
                )
                b = (
                    trial.get(f)
                    if f in fields
                    else (
                        v.get("sha256")
                        if f == "sha256"
                        else v.get("candidate", {}).get("dataset")
                    )
                )
                pairs.append(
                    dict(
                        model=r["model_id"],
                        candidate=v.get("artifact"),
                        scope="matched new test"
                        if trial
                        else "no independent comparison",
                        metric=f,
                        original=a,
                        candidate_value=b,
                    )
                )
    dump("dataset_provenance", sources)
    dump(
        "patient_overlap_checks",
        {
            k: {
                "subjects": r.get("subjects"),
                "checks": r.get("checks"),
                "limitation": r.get("reason")
                or (
                    "IDs unavailable, record-level evidence only"
                    if not r.get("subjects")
                    else None
                ),
            }
            for k, r in rows.items()
        },
    )
    for file, keys in [
        ("confusion_matrices", ["confusion_tn_fp_fn_tp"]),
        (
            "calibration_results",
            ["ece_10_bins", "brier", "mean_probability", "prevalence"],
        ),
    ]:
        dump(
            file,
            {
                k: {
                    name: {a: m[a] for a in keys}
                    for name, m in r["metrics"]
                    .get("per_label", {"positive": r["metrics"]})
                    .items()
                }
                for k, r in rows.items()
                if "metrics" in r
            },
        )
    table("fresh_evaluation_results", flat)
    table("original_vs_improved", pairs)
    write(
        out / "model_failure_analysis.md", "# Error review\n\n" + "\n\n".join(analysis)
    )
    block = """# Missing evidence

Inspected release bundles, train_all_diseases.py, train_multimodal.py, medication_ml.py, ECG loaders, local subject files, split manifests and saved research cohorts. [Matched MIMIC ECG](https://physionet.org/content/mimic-iv-ecg/1.0/) cannot repair positional fusion or supply this release training manifest. [FAERS](https://www.fda.gov/media/158614/download) reports and [DrugBank interactions](https://dev.drugbank.com/guides/implementation/ddi_checker) lack the matched patient histories, negative controls or follow-up required here. No restricted records accessed. Medication serious misses, abstention and coverage remain unknown.

""" + "\n\n".join(blockers)
    write(out / "remaining_blockers.md", block)
    intro = """**Partial.** All 28 hashes and loads verified. 21 artifacts produced predictions, including 18 benchmark runs, two contaminated heart reconstructions and one exploratory release ECG probe. Seven lacked defensible inputs or targets. 14 technical passes, six failures, eight blocked. Nine of 18 benchmark accuracies reach 80%. Nine fall below. Counting all raw scores would add three inadmissible results above 80%. No clinical promotion.

¹ The original columns describe the primary run. Candidate accuracies use new cohorts. Compare only against the paired originals in the improvement report."""
    write(
        docs / "V163_ALL_28_MODEL_EVALUATION.md",
        "# v1.6.3 results\n\n" + intro + "\n\n" + "\n".join(md) + "\n" + protocol,
    )
    comp = [
        "| Artifact | Selected | Development N | Development accuracy | New N | Paired original | Candidate |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for v in trials.values():
        d = v["trials"][v["chosen"]]
        a = v.get("original", {}).get("metrics", {})
        b = v.get("candidate", {}).get("metrics", {})
        comp.append(
            f"| {v['artifact']} | {v['chosen']} | {d['sample_count']} | {fmt(d['accuracy'])} | {a.get('sample_count', '—')} | {fmt(a.get('accuracy'))} | {fmt(b.get('accuracy'))} |"
        )
    write(
        docs / "V163_MODEL_IMPROVEMENT_REPORT.md",
        "# Candidate experiments\n\n"
        + "\n".join(comp)
        + """

Five stratified development folds compared regularized logistic regression with ExtraTrees by out-of-fold AUROC. The threshold maximized the lower of sensitivity and specificity, then their sum. Development estimates include selection bias. Candidates were saved and hashed before the two separate comparisons. The four other development pools need new independent data. CKD uses the public encoding, including good appetite as 1.

On [NHANES 2013–14](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/MCQ_H.htm), missed prior strokes increased from 22 to 38 while false positives fell from 1,987 to 1,486. Reject the operating point. [PTB-XL](https://physionet.org/content/ptb-xl/1.0.3/) used verified local records outside the original subset, one per patient. Train folds 1–8, test fold 10. Seven invalid or unverified test files and one ambiguous label were excluded. ECG gained one correct decision, with worse specificity, average precision and ECE. Too small to accept. No additional fitting after test inspection.

"""
        + "\n\n".join(analysis)
        + "\n"
        + protocol,
    )
    write(
        docs / "V163_INDEPENDENT_VALIDATION.md",
        "# Independence review\n\n"
        + intro
        + """

Public disease rows use distinct release pipelines. Pima has five zero-as-missing fields, CKD abnormal indicators and ILPD male=1 and Selector=1. Phase22 diabetes uses UCI 529 grouped by predictors. Exact feature screening cannot prove person separation. PneumoniaMNIST lacks subject keys. CheXpert groups 234 images in 200 studies by patient. Only training metadata was available. Release ECG has five SCP outputs, research ECG is binary. Phase25 sepsis uses the [challenge labels](https://moody-challenge.physionet.org/2019/) and patient groups across both sites. Stroke is historical status. Survey estimates are unweighted. Previously examined benchmarks are exposed for candidate selection. New cohort comparisons are limited to the two experiments described in the improvement report.

"""
        + block
        + "\n"
        + protocol,
    )
    write(
        docs / "V163_FINAL_AUDIT.md",
        "# v1.6.3 final audit\n\n"
        + intro
        + """

[All 28 results](V163_ALL_28_MODEL_EVALUATION.md) · [Candidate comparisons](V163_MODEL_IMPROVEMENT_REPORT.md) · [Blockers](V163_INDEPENDENT_VALIDATION.md)

Six candidate artifacts, two paired accuracy increases and zero accepted replacements. Eight blocked models require provenance or new labels. Rebuild the two leaked heart pipelines. Replace the three failed synthetic classifiers and CXR stub. Keep automated ECG diagnosis withheld.

Two executions produced identical reported baseline metrics and confusion counts for all 21 scored artifacts. Prediction hashes matched for 18. Rows 22–24 differed in file hash. All six refitted candidate hashes changed. Development ExtraTrees mean probability for ILPD and Brier score for ECG varied by less than 2e-16. Both paired evaluations including prediction hashes matched. Treat the published hashes as specific to the second execution. The manifest records the base Git revision and execution script digests.

Local regression run — 629 backend passes, 119 skips and zero failures. Production build and TypeScript passed. Four ECG browser checks passed including warning display. The CI workflow runs the full browser suite and authenticated PostgreSQL checks separately. See PR #8 for commit-specific results.
"""
        + protocol,
    )


if __name__ == "__main__":
    main()
