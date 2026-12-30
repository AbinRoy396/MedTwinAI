"""Export the v1.6.1 independent validation evidence and audit documents."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "ai/evaluation"
DOCS = ROOT / "docs"

BLOCKERS = {
    "release:ckd_model.joblib": "Synthetic-demo HGB checkpoint; embedded metrics only. No original held-out rows, labels, split manifest, or independent prediction vector. Releasing the synthetic training cohort would still not establish an independent holdout.",
    "release:cxr_model_chexpert.pt": "Strict checkpoint load succeeds, but CheXpert image files and patient-level held-out manifest are not present locally. The available PneumoniaMNIST research checkpoint is a different artifact and cannot substitute.",
    "release:diabetes_model.joblib": "Synthetic-demo HGB checkpoint; no original held-out cohort, labels, or split manifest. Public Pima is a different population and does not match this saved feature schema/provenance.",
    "release:ecg_model_ptbxl.pt": "Checkpoint loads strictly; the matching original PTB-XL held-out record IDs and split manifest for this release checkpoint are absent. Phase 22 ECG is a distinct checkpoint and split.",
    "release:fusion_model_gbdt.joblib": "Artifact has tabular/ECG/CXR feature dimensions but no aligned original multimodal holdout, labels, or fusion preprocessing/split manifest.",
    "release:heart_disease_model.joblib": "Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. Public heart benchmark validates a different artifact only.",
    "release:liver_disease_model.joblib": "Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. Public ILPD replay validates the separate public classifier only.",
    "release:medication_adr_model.joblib": "Original training source is seeded synthetic cohort generation in ai/medication/medication_ml.py; no independent labeled ADR cases or held-out records. Requires governed, independently adjudicated medication cohort.",
    "release:medication_ddi_model.joblib": "Original training source is seeded synthetic cohort generation; no independent labeled DDI cases, serious-interaction standard, or held-out records. Requires independently adjudicated interaction cohort.",
    "release:medication_outcome_model.joblib": "Original training source is seeded synthetic cohort generation; no independent treatment outcome cohort or held-out records. Requires governed longitudinal treatment/outcome labels.",
    "release:pneumonia_model.joblib": "Synthetic-demo tabular checkpoint; no original held-out rows/labels/split. PneumoniaMNIST is image data and a distinct public artifact, so cannot validate this model.",
    "release:sepsis_model.joblib": "Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. v1.5/Phase 25 sepsis models are distinct saved artifacts and tasks.",
    "release:stroke_model.joblib": "Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. v1.5 NHANES model is a distinct artifact/task and cannot substitute.",
    "release:tabular_model_hgb.joblib": "HGB artifact has a feature schema but no task identity, original labels, held-out inputs, split manifest, or associated prediction vector. Public heart/tabular benchmarks are distinct artifacts.",
}

NEXT_ACTION = {
    key: ("Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact."
          if not key.endswith("cxr_model_chexpert.pt") else "Obtain authorized CheXpert images plus the original patient-level split IDs and preprocessing manifest; run duplicate screening and replay the exact saved checkpoint.")
    for key in BLOCKERS
}
NEXT_ACTION["release:ecg_model_ptbxl.pt"] = "Recover authorized PTB-XL record IDs, patient-level split manifest, and exact signal preprocessing used for this checkpoint; replay by patient, not record."
NEXT_ACTION["release:fusion_model_gbdt.joblib"] = "Recover aligned held-out multimodal feature vectors, labels, preprocessing version, subject-level split IDs, and output semantics."
for key in ("release:medication_adr_model.joblib", "release:medication_ddi_model.joblib", "release:medication_outcome_model.joblib"):
    NEXT_ACTION[key] = "Supply a governed independent cohort with adjudicated labels/reference standards, patient/group split IDs, provenance and feature mapping; assess false negatives and coverage."

ORIGINAL_DATASETS = {
    "release:ckd_model.joblib": "Synthetic-demo CKD feature generator; independent holdout unavailable",
    "release:cxr_model_chexpert.pt": "CheXpert; authorized images and patient holdout unavailable",
    "release:diabetes_model.joblib": "Synthetic-demo diabetes feature generator; independent holdout unavailable",
    "release:ecg_model_ptbxl.pt": "PTB-XL; exact release split unavailable",
    "release:fusion_model_gbdt.joblib": "Multimodal fusion source not recorded with checkpoint",
    "release:heart_disease_model.joblib": "Synthetic-demo heart feature generator; independent holdout unavailable",
    "release:liver_disease_model.joblib": "Synthetic-demo liver feature generator; independent holdout unavailable",
    "release:medication_adr_model.joblib": "Seeded synthetic medication cohort generator",
    "release:medication_ddi_model.joblib": "Seeded synthetic medication cohort generator",
    "release:medication_outcome_model.joblib": "Seeded synthetic medication cohort generator",
    "release:pneumonia_model.joblib": "Synthetic-demo tabular pneumonia generator; image benchmarks are not matching data",
    "release:sepsis_model.joblib": "Synthetic-demo sepsis feature generator; independent holdout unavailable",
    "release:stroke_model.joblib": "Synthetic-demo stroke feature generator; independent holdout unavailable",
    "release:tabular_model_hgb.joblib": "Original task/dataset/split not identified in artifact metadata",
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    source = json.loads((EVAL / "v16_all_model_results.json").read_text(encoding="utf-8"))
    stroke = json.loads((EVAL / "v161_stroke_comparison.json").read_text(encoding="utf-8"))
    med_twin = json.loads((EVAL / "v161_medication_twin_synthetic.json").read_text(encoding="utf-8"))
    entries = source["models"]
    for row in entries:
        if row["model_id"] in BLOCKERS:
            row["validation"] = "BLOCKED"
            row["reason"] = BLOCKERS[row["model_id"]]
            row["required_action"] = NEXT_ACTION[row["model_id"]]
            row["independent_validation"] = False
            row["original_dataset"] = ORIGINAL_DATASETS[row["model_id"]]
            row["missing_evidence"] = BLOCKERS[row["model_id"]]
            row["locally_resolvable"] = False
            row["requires_external_data_or_authorization"] = True
        else:
            row["independent_validation"] = row["validation"] == "PASS"
    counts = {k: sum(r["validation"] == k for r in entries) for k in ("PASS", "FAIL", "BLOCKED")}
    final = {
        "schema_version": 2,
        "generated_by": "scripts/v161_export_audit.py",
        "validation_counts": counts,
        "denominator": len(entries),
        "coverage_percent": round(counts["PASS"] * 100 / len(entries), 2),
        "predictive_status_note": "Only original artifact replay on a provenance-verified appropriate held-out dataset is PASS. Synthetic rule/simulator conformance is separate evidence and does not change predictive model status.",
        "stroke_candidate": stroke,
        "synthetic_software_evaluations": med_twin,
        "models": entries,
    }
    (EVAL / "v161_all_model_results.json").write_text(json.dumps(final, indent=2) + "\n", encoding="utf-8")
    fields = ["model_id", "model", "task", "artifact", "artifact_sha256", "dataset", "original_dataset", "test_samples", "accuracy", "sensitivity", "precision", "f1", "roc_auc", "pr_auc", "validation", "reason", "missing_evidence", "locally_resolvable", "requires_external_data_or_authorization", "required_action"]
    with (EVAL / "v161_all_model_results.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(entries)

    rows = "\n".join(f"| `{r['model_id']}` | {r['task']} | `{r['artifact_sha256']}` | {r.get('dataset') or 'NOT VERIFIED'} | {r.get('test_samples') if r.get('test_samples') is not None else 'N/A'} | {r.get('accuracy') if r.get('accuracy') is not None else 'N/A'} | {r.get('sensitivity') if r.get('sensitivity') is not None else 'N/A'} | {r['validation']} |" for r in entries)
    inv = """# v1.6.1 model inventory and evidence status

The inventory preserves the v1.6 denominator and adds model-specific evidence/action notes in `ai/evaluation/v161_all_model_results.json`. PASS means an unchanged saved artifact was replayed on an identified, checksum-verified held-out set. Loading, embedded metrics, synthetic conformance, and another model's replay do not qualify.

| Model | Task | Artifact SHA-256 | Dataset | Test n | Accuracy | Sensitivity | Status |
|---|---|---|---|---:|---:|---:|---|
""" + rows + "\n\n## Blocked release artifacts\n\n"
    for mid, reason in BLOCKERS.items():
        item = next(x for x in entries if x["model_id"] == mid)
        inv += f"### `{mid}`\n\n- Artifact: `{item['artifact']}`; SHA-256 `{item['artifact_sha256']}`; load: `{item['loading_status']}`.\n- Original data source: {ORIGINAL_DATASETS[mid]}.\n- Missing evidence: {reason}\n- Required action: {NEXT_ACTION[mid]}\n- Locally resolvable: **No**. External data/authorization: **Required**.\n\n"
    (DOCS / "V161_MODEL_INVENTORY.md").write_text(inv.rstrip() + "\n", encoding="utf-8")
    (DOCS / "V161_MODEL_BY_MODEL_RESULTS.md").write_text("# v1.6.1 model-by-model results\n\nThe complete 28-instance table, exact hashes, metrics, independent statuses, and per-model blockers/actions are in [the machine-readable inventory](../ai/evaluation/v161_all_model_results.csv) and [JSON evidence](../ai/evaluation/v161_all_model_results.json). No missing metric is imputed.\n\n" + "\n".join(f"- `{r['model_id']}`: **{r['validation']}** — {r['reason']}" for r in entries), encoding="utf-8")

    b = stroke["baseline_v15"]; c = stroke["held_out_test_metrics"]
    def diff(key): return c[key] - b[key]
    stroke_doc = f"""# v1.6.1 stroke improvement evaluation

## Task and protocol

This is cross-sectional classification of self-reported **ever having had a stroke** in NHANES MCQ160F, not prediction of a future event. The original v1.5 test set has {b['n']} people and only {b['confusion_matrix'][1][0] + b['confusion_matrix'][1][1]} positive cases. The candidate and threshold were selected using train/validation only; this uses the recorded test split once for final comparison. No candidate was deployed.

| Metric | Original | Candidate | Difference |
|---|---:|---:|---:|
| Accuracy | {b['accuracy']:.4f} | {c['accuracy']:.4f} | {diff('accuracy'):+.4f} |
| Sensitivity | {b['sensitivity']:.4f} | {c['sensitivity']:.4f} | {diff('sensitivity'):+.4f} |
| Precision | {b['precision']:.4f} | {c['precision']:.4f} | {diff('precision'):+.4f} |
| False positives | {b['false_positives']} | {c['false_positives']} | {c['false_positives']-b['false_positives']:+d} |
| False negatives | {b['false_negatives']} | {c['false_negatives']} | {c['false_negatives']-b['false_negatives']:+d} |
| Brier score | {b['brier']:.5f} | {c['brier']:.5f} | {diff('brier'):+.5f} |
| Specificity | {b['specificity']:.4f} | {c['specificity']:.4f} | {diff('specificity'):+.4f} |
| AUROC | {b['roc_auc']:.4f} | {c['roc_auc']:.4f} | {diff('roc_auc'):+.4f} |

Original confusion matrix: `[[{b['confusion_matrix'][0][0]}, {b['confusion_matrix'][0][1]}], [{b['confusion_matrix'][1][0]}, {b['confusion_matrix'][1][1]}]]`; candidate: `[[{c['confusion_matrix'][0][0]}, {c['confusion_matrix'][0][1]}], [{c['confusion_matrix'][1][0]}, {c['confusion_matrix'][1][1]}]]`.

## Paired statistical comparison

On paired test subjects, candidate-minus-original accuracy difference is +0.1190 (95% percentile-bootstrap CI +0.0983 to +0.1398); sensitivity difference is -0.1304 (CI -0.2391 to -0.0435; only 46 positive subjects); specificity difference is +0.1298 (CI +0.1091 to +0.1515); false-positive difference is -138 (CI -161 to -116); false-negative difference is +6 (CI +2 to +11); Brier difference is +0.06405 (CI +0.05415 to +0.07379). Exact paired McNemar p for accuracy discordance is 6.70e-30. These describe this benchmark split; the small positive denominator makes sensitivity imprecise and no result establishes clinical benefit.

**Decision: retain the original model.** Candidate accuracy is higher and false positives are lower, but sensitivity falls below 78.26%, false negatives increase, and Brier score worsens. It fails the stated acceptance gate. No recalibration or threshold was chosen using the final test set. See `v161_stroke_comparison.json` for split counts, bootstrap method, confidence intervals, and exact metrics. The paired metric plot is `images/v161_stroke_metrics.svg`.
"""
    (DOCS / "V161_STROKE_IMPROVEMENT.md").write_text(stroke_doc, encoding="utf-8")
    plot_dir = DOCS / "images"
    plot_dir.mkdir(exist_ok=True)
    panels = [("Accuracy", b["accuracy"], c["accuracy"]),
              ("Sensitivity", b["sensitivity"], c["sensitivity"])]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="340" viewBox="0 0 760 340">',
           '<rect width="100%" height="100%" fill="white"/>',
           '<text x="380" y="30" text-anchor="middle" font-family="Arial" font-size="20">Stroke holdout metrics (same 1,109 subjects)</text>']
    for pi, (title, old, new) in enumerate(panels):
        x0 = 100 + pi * 340
        svg.append(f'<text x="{x0+120}" y="75" text-anchor="middle" font-family="Arial" font-size="17">{title}</text>')
        svg.append(f'<line x1="{x0}" y1="280" x2="{x0+250}" y2="280" stroke="#444"/>')
        for bi, (label, value, color) in enumerate((("Original",old,"#2563eb"),("Candidate",new,"#dc2626"))):
            x = x0 + 45 + bi * 110; height = value * 175
            svg.append(f'<rect x="{x}" y="{280-height:.1f}" width="62" height="{height:.1f}" fill="{color}"/>')
            svg.append(f'<text x="{x+31}" y="{270-height:.1f}" text-anchor="middle" font-family="Arial" font-size="14">{value:.1%}</text>')
            svg.append(f'<text x="{x+31}" y="302" text-anchor="middle" font-family="Arial" font-size="13">{label}</text>')
    svg += ['<text x="380" y="330" text-anchor="middle" font-family="Arial" font-size="12">Positive test cases: 46; candidate improves accuracy but loses sensitivity</text>', '</svg>']
    (plot_dir / "v161_stroke_metrics.svg").write_text("\n".join(svg), encoding="utf-8")

    med = med_twin["medication"]
    categories = med["categories"]
    med_text = "\n".join(f"| {k} | {v['cases']} | {v['true_positive']} | {v['false_positive']} | {v['false_negative']} | {v['precision']} | {v['recall']} |" for k,v in categories.items())
    (DOCS / "V161_MEDICATION_SAFETY.md").write_text(f"""# v1.6.1 medication safety evaluation

Three learned medication classifiers are **BLOCKED** for predictive validation. Their source generator `ai/medication/medication_ml.py` creates seeded synthetic features and labels. Historical artifact metrics therefore do not measure independent medication outcomes. No independent human-labeled/reference-standard cases are available locally.

Separately, the existing deterministic medication rules were replayed against 13 versioned synthetic software-conformance scenarios. These hand-authored expectations are not independently adjudicated clinical labels and do not represent the learned ADR/DDI/outcome classifiers.

| Rule category | Cases | TP | FP | FN | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
{med_text}

The 13 cases cover programmed pair interactions, recorded allergy matches, contraindication rules, unknown allergy status, unsupported drugs and partial catalog coverage. This is conformance only. Serious-interaction sensitivity, contraindication miss rate on a representative clinical cohort, model accuracy/F1, external false negatives, and predictive abstention/coverage remain **NOT VERIFIED**. Evaluation coverage for these learned models is 0%. Resolving the block requires governed independently adjudicated medication cases with patient/group split identity, source documentation, and feature mapping. Exact cases and output are in `ai/evaluation/v161_medication_twin_synthetic.json`; scenario SHA-256 is `{sha(ROOT / 'ai/medication/medication_rule_scenarios.json')}`.
""", encoding="utf-8")

    twin = (EVAL / "v161_twin_rolling_origin.md").read_text(encoding="utf-8").strip()
    (DOCS / "V161_DIGITAL_TWIN_VALIDATION.md").write_text("""# v1.6.1 Digital Twin forecasting validation

Forecasting components are deterministic trend/mean-reversion simulations, not trained models. `scripts/evaluate_twin.py` performs a time-ordered rolling-origin replay on 12 fictional profiles and 16 monthly observations per profile across 10 targets (eGFR plus nine registered indicators), at 30- and 90-day horizons. It evaluates 107 forecast targets per target/horizon (2,140 rows total). There are 110/1,920 intentionally missing synthetic observations (5.73%).

""" + twin + """

These synthetic results do not establish clinical validity. The illustrative band is not a calibrated prediction interval; coverage is descriptive only. No empirical clinical sequences or patient-level evaluation are available. Command: `PYTHONPATH=.;backend python scripts/evaluate_twin.py` (PowerShell: `$env:PYTHONPATH='.;backend'`).
""" + "\nSee [baseline comparison plot](images/v161_twin_baseline_wins.svg) for the count of target/horizon cells where the configured forecast has lower MAE than each comparator.\n", encoding="utf-8")
    twin_rows = []
    for line in twin.splitlines():
        if not line.startswith("| ") or line.startswith("|---") or "Indicator" in line:
            continue
        cols = [part.strip() for part in line.strip("|").split("|")]
        if len(cols) == 16 and cols[1].isdigit():
            twin_rows.append([float(cols[i]) for i in (3, 6, 9, 12)])
    wins = [sum(row[0] < row[j] for row in twin_rows) for j in (1, 2, 3)]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="300" viewBox="0 0 720 300">',
           '<rect width="100%" height="100%" fill="white"/>',
           '<text x="360" y="30" text-anchor="middle" font-family="Arial" font-size="19">Synthetic rolling-origin cells with lower configured forecast MAE (out of 20)</text>']
    for i, (label, count, color) in enumerate(zip(("LOCF", "Historical mean", "Linear trend"), wins, ("#2563eb", "#16a34a", "#9333ea"))):
        y = 75 + i * 65
        svg.append(f'<text x="25" y="{y+22}" font-family="Arial" font-size="14">{label}</text>')
        svg.append(f'<rect x="170" y="{y}" width="{count*20}" height="34" fill="{color}"/>')
        svg.append(f'<text x="{180+count*20}" y="{y+23}" font-family="Arial" font-size="14">{count}/20</text>')
    svg.append('<text x="360" y="285" text-anchor="middle" font-family="Arial" font-size="12">Different indicators retain their native units; only paired cell counts are summarized.</text>')
    svg.append('</svg>')
    (plot_dir / "v161_twin_baseline_wins.svg").write_text("\n".join(svg), encoding="utf-8")

    (DOCS / "V161_ECG_CXR_VALIDATION.md").write_text("""# v1.6.1 ECG and chest X-ray validation

## ECG

The release PTB-XL checkpoint `ecg_model_ptbxl.pt` strictly loads and its artifact hash is verified, but is **BLOCKED** for predictive replay because the release checkpoint's exact held-out record list, labels, patient-level split identity, and preprocessing manifest are not present. The separate Phase 22 ECG checkpoint did replay against its recorded holdout: 48 samples, accuracy 0.7083, sensitivity 0.5833, precision 0.7778, F1 0.6667. That research checkpoint's result cannot be transferred to the release checkpoint. Patient-level independence of the release split, class-wise sensitivity/AUROC/PR-AUC, and release false negatives are NOT VERIFIED.

## Chest X-ray

The release CheXpert DenseNet121 strictly loads, but authorized CheXpert images and patient-level holdout IDs are unavailable locally. It remains **BLOCKED**. No duplicate-image screen or release-checkpoint sensitivity/specificity can be calculated. The separate Phase 22 PneumoniaMNIST checkpoint replayed on its recorded test set (449 samples; accuracy 0.8352, sensitivity 0.9662, precision 0.7981, F1 0.8741); this is an internal research benchmark with a different model, dataset, labels, and resolution, not external validation of CheXpert. Obtain approved datasets and exact split IDs before replay. No clinical generalization claim is supported.
""", encoding="utf-8")

    (DOCS / "V161_VALIDATION_FAILURES.md").write_text("# v1.6.1 unresolved blockers\n\n" + "\n".join(f"{i}. **{mid}** — {BLOCKERS[mid]}\n   - Required: {NEXT_ACTION[mid]}" for i,mid in enumerate(BLOCKERS,1)) + "\n\nAdditional non-model blockers: the medication and Digital Twin evaluations are synthetic conformance experiments, not clinically grounded evaluation. Release ECG/CXR patient split and duplicate checks remain unavailable. Stroke candidate fails the release acceptance rule. Historical suite skips still apply; see final audit.\n", encoding="utf-8")
    (DOCS / "V161_REPRODUCIBILITY.md").write_text("""# v1.6.1 reproducibility

## Environment

Release joblib artifacts were inspected in the recovered Python 3.12 environment (`D:\\MedTwinAI-phase19\\venv`; Python 3.12.10, NumPy 2.5.4, scikit-learn 1.7.2, joblib 1.6.0, PyTorch 2.7.1+cpu). The compatible backend test environment is `D:\\MedTwinAI-phase19\\backend-test-venv` (Python 3.12, FastAPI 0.115, NumPy 2.5.5, sklearn 1.7.2). The original release artifacts were not modified. Hashes are present per model in `ai/evaluation/v161_all_model_results.json`.

## Commands

```powershell
& 'D:\\MedTwinAI-phase19\\venv\\Scripts\\python.exe' -m scripts.v16_validate_models --all
& 'D:\\MedTwinAI-phase19\\venv\\Scripts\\python.exe' -m scripts.v16_validate_models --model stroke
& 'D:\\MedTwinAI-phase19\\venv\\Scripts\\python.exe' -m scripts.v16_validate_models --model sepsis
& 'D:\\MedTwinAI-phase19\\venv\\Scripts\\python.exe' -m scripts.v16_validate_models --model medication_ddi
& 'D:\\MedTwinAI-phase19\\backend-test-venv\\Scripts\\python.exe' scripts/evaluate_medication_rules_and_simulation.py --json-output ai/evaluation/v161_medication_twin_synthetic.json
$env:PYTHONPATH='.;backend'; & 'D:\\MedTwinAI-phase19\\backend-test-venv\\Scripts\\python.exe' scripts/evaluate_twin.py
```

The coordinator intentionally exits nonzero while selected predictive entries are BLOCKED/FAIL. It performs an artifact probe and any available matching replay; it does not infer a PASS from load-only checks. The `medication_ddi` selector returns that model's explicit blocked status until independently labeled data and an applicable replay exist. Synthetic rule and simulator outputs are separately recorded in `v161_medication_twin_synthetic.json`.

## Checksums

The original release artifact SHA-256 values are individually recorded in the JSON/CSV inventory. The synthetic scenario file SHA-256 is `""" + sha(ROOT / "ai/medication/medication_rule_scenarios.json") + """`. Private/credentialed source datasets and their row-level identifiers remain outside Git. Historical model replays retain their source/split hashes in the v1.6 evidence files. No restricted records are copied into this repository.
""", encoding="utf-8")
    (DOCS / "V161_INDEPENDENT_VALIDATION.md").write_text("""# v1.6.1 independent validation report

Independent replay is defined as fresh inference from the exact persisted model plus independently recalculated metrics on a verified appropriate held-out dataset. Artifact hash/load checks are separate. The unchanged v1.6 framework already independently replayed 14/28 artifacts (50.00%): five public release classifiers, v1.5 stroke/sepsis, five Phase 22 research models, and two Phase 25 research models. The 14 release artifacts lacking valid held-out replay remain BLOCKED; model-specific reasons and actions are in `V161_MODEL_INVENTORY.md`.

Validation counts: **28 instances; 14 PASS; 0 predictive FAIL; 14 BLOCKED; coverage 50.00%.** `v161_all_model_results.json` preserves the previous metrics and adds per-model blockers, stroke candidate evidence, and separated synthetic software evaluations. A synthetic conformance run is never counted in predictive coverage. Research benchmark passes are retrospective computational reproducibility, not clinical validity.

The stroke comparison fails sensitivity and calibration gates and is not adopted. Medication rules achieved expected outputs on 13 hand-authored synthetic cases, while three learned models remain unevaluated. Digital Twin forecasts are compared against LOCF, mean, and trend baselines. Release ECG/CXR strict loading does not replace a missing patient-level held-out replay. Detailed specialized reports: `V161_STROKE_IMPROVEMENT.md`, `V161_MEDICATION_SAFETY.md`, `V161_DIGITAL_TWIN_VALIDATION.md`, and `V161_ECG_CXR_VALIDATION.md`.
""", encoding="utf-8")

    (DOCS / "V161_FINAL_AUDIT.md").write_text("""# MedTwinAI v1.6.1 final audit

## Verdict

**PARTIAL — VALIDATION FAILURES OR BLOCKERS REMAIN**

## Validation

The committed v1.6 inventory is preserved: 28 persisted instances, 14 independently replayed PASS, 0 predictive FAIL, and 14 BLOCKED (50.00%). No previously validated results were removed and no synthetic conformance result was counted as an independent predictive PASS. All 14 blocked artifact hashes and compatible-environment load results remain recorded. The full list of missing data/splits and exact recovery actions is in `V161_VALIDATION_FAILURES.md`.

## Stroke

The comparison candidate has 74.30% accuracy, 65.22% sensitivity, 269 false positives, 16 false negatives, and Brier 0.10291 against original 62.40%, 78.26%, 407, 10, and 0.03886. Paired 95% bootstrap differences and McNemar accuracy comparison are in `V161_STROKE_IMPROVEMENT.md`; they quantify this benchmark only. It is rejected; original remains. This NHANES task is historical self-report classification, not future event prediction.

## Medication and Digital Twin

The rules conformance experiment has 13 synthetic cases and no independent adjudication. Three learned medication checkpoints were trained from generated synthetic data and lack external holdouts. The rolling-origin twin experiment covers 12 fictional profiles and ten indicators at 30/90 days; comparator metrics are in `V161_DIGITAL_TWIN_VALIDATION.md`. Clinical prediction interval coverage and empirical forecasting validity remain unavailable.

## ECG and imaging

The release ECG/CheXpert checkpoints strict-load and hash-verify, but their matching authorized patient-level holdout data/split identities are unavailable. Distinct Phase 22 research checkpoints retain their separate successful internal replay results; these are not transferable.

## Software tests and delivery

This v1.6.1 work ran the full local backend suite: **613 passed, 119 skipped, 0 failed**. The focused v1.6 evidence tests (3 passed) and v1.6.1 evidence tests (2 passed) are included within this full-suite total and are not added again. Python compilation passed for the changed validation scripts. `npm.cmd run build` passed, including Next.js type validation and production output. The v1.6.1 push CI run [49635333959](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49635333959) passed: backend 612 passed/118 skipped; workspace access 100 passed/3 skipped; E2E 4 passed/3 skipped; PostgreSQL migration, backup/restore, production build, and synthetic rolling forecast step passed. The duplicate PR-triggered run [49635352634](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49635352634) also passed. These test suites are separate; counts are not added together. Optional skipped cases are reflected in the suite counts. Docker is unavailable locally; the CI runs supplied the PostgreSQL and live browser coverage.

Branch `feature/v16-independent-validation`; PR #8 against `main`. Commit `c4599ffe3863a6df6d2edd205a3dc914089de855` is pushed. Evaluation assets: `ai/evaluation/v161_all_model_results.{json,csv}`, stroke replay, and medication/twin synthetic conformance JSON. PR #8 remains open; no merge, tag, or release was made.
""", encoding="utf-8")

    print(json.dumps({"counts": counts, "coverage_percent": final["coverage_percent"], "rows": len(entries)}, indent=2))


if __name__ == "__main__":
    main()
