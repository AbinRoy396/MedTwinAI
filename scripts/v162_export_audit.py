"""Build v1.6.2 machine-readable audit and requested narrative evidence files."""
from __future__ import annotations
import csv, json
from pathlib import Path
from hashlib import sha256
import joblib

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "ai/evaluation"
DOCS = ROOT / "docs"

def read(path): return json.loads(path.read_text(encoding="utf-8"))
def write(path, text): path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text.rstrip()+"\n", encoding="utf-8")

PROV = {
 "ckd_model.joblib": ("ai/train_all_diseases.py", "seeded synthetic CKD-like cohort, 400 generated rows; UCI schema inspired, not UCI observations", "synthetic thresholded clinical-marker formula with forced class balance; 1=CKD", "stratified 80/20 row split, random_state=42; no persisted IDs", "median imputer and StandardScaler fitted on training partition; boolean features encoded 0/1", "HistGradientBoostingClassifier(max_depth=6, learning_rate=.05, max_iter=300, early_stopping=True, random_state=42)"),
 "diabetes_model.joblib": ("ai/train_all_diseases.py", "seeded synthetic Pima-like cohort, 768 generated rows; not OpenML Pima patient records", "synthetic probability plus forced 268 positives; 1=positive", "stratified 80/20 row split, random_state=42; no persisted IDs", "median imputer and StandardScaler fitted on training partition", "HistGradientBoostingClassifier(max_depth=5, learning_rate=.05, max_iter=200, early_stopping=True, random_state=42)"),
 "heart_disease_model.joblib": ("ai/train_all_diseases.py", "UCI Cleveland plus optional untracked ai/data/raw/tabular/heart_disease.csv; optional source file and checksum absent", "binary presence target>0", "stratified 80/20 row split, random_state=42; no persisted IDs; scaler/imputer fit before split (leakage)", "median imputation and standard scaling fit on full concatenated data; stored feature order differs from matrix source order", "HistGradientBoostingClassifier(max_depth=6, learning_rate=.05, max_iter=300, early_stopping=True, random_state=42)"),
 "liver_disease_model.joblib": ("ai/train_all_diseases.py", "seeded synthetic ILPD-like cohort, 583 generated rows; not UCI ILPD observations", "synthetic formula plus forced 167 positives", "stratified 80/20 row split, random_state=42; no persisted IDs", "Male=1 and numeric inputs; median imputer and StandardScaler fitted on training partition", "HistGradientBoostingClassifier(max_depth=6, learning_rate=.05, max_iter=300, early_stopping=True, random_state=42)"),
 "pneumonia_model.joblib": ("ai/train_all_diseases.py", "seeded synthetic tabular cohort, 500 rows", "synthetic probability formula plus forced 180 positives", "stratified 80/20 row split, random_state=42; no persisted IDs", "median imputer and StandardScaler fitted on training partition", "HistGradientBoostingClassifier(max_depth=6, learning_rate=.05, max_iter=300, early_stopping=True, random_state=42)"),
 "stroke_model.joblib": ("ai/train_all_diseases.py", "seeded synthetic stroke-like cohort, 500 rows", "CHADS2-VASc-inspired synthetic probability plus forced 95 positives; not future incident-stroke labels", "stratified 80/20 row split, random_state=42; no persisted IDs", "median imputer and StandardScaler fitted on training partition", "HistGradientBoostingClassifier(max_depth=6, learning_rate=.05, max_iter=300, early_stopping=True, random_state=42)"),
 "sepsis_model.joblib": ("ai/train_all_diseases.py", "seeded synthetic sepsis-like cohort, 500 rows", "synthetic feature formula; no temporal event labels/horizon", "stratified 80/20 row split, random_state=42; no persisted IDs", "median imputer and StandardScaler fitted on training partition", "HistGradientBoostingClassifier(max_depth=6, learning_rate=.05, max_iter=300, early_stopping=True, random_state=42)"),
 "cxr_model_chexpert.pt": ("ai/train.py; ai/imaging/chest_xray/chest_xray_model.py", "CheXpert claimed; source files, download checksum and exact run manifest unavailable", "seven multi-label CheXpert findings; uncertainty policy ones in trainer", "row-level random 80/20 split random_state=42 in trainer; patient separation not established; original IDs absent", "224x224 resize, ToTensor, ImageNet mean/std normalization; DenseNet121 sigmoid outputs", "trainer defaults 30 epochs, batch 16, AdamW lr=1e-4; exact release invocation/model selection unavailable"),
 "ecg_model_ptbxl.pt": ("ai/train.py; ai/imaging/ecg/ecg_model.py", "PTB-XL claimed; exact training files and checksum not recorded with release checkpoint", "five PTB-XL superclass multilabel labels", "stratified 80/20 row split random_state=42; patient-level separation not demonstrated; original IDs absent", "12-lead waveform handling defined in ECG model; exact release preprocessing/version manifest unavailable", "trainer defaults 50 epochs, batch 32, AdamW lr=1e-3; exact run/model selection unavailable"),
 "fusion_model_gbdt.joblib": ("ai/train_multimodal.py", "UCI heart tabular plus PTB-XL ECG plus CheXpert CXR feature sources; source instances and joined subject/time keys absent", "binary heart disease labels inherited from tabular cohort", "truncate each modality independently to minimum row count, concatenate by position; random 80/20 row split seed 42; subject alignment unverified", "13 tabular + 256 ECG + 1024 CXR features; scaler/imputer embedded extraction pipelines not bound to saved estimator", "HistGradientBoostingClassifier(max_depth=6, learning_rate=.05, max_iter=300, early_stopping=True, random_state=42); validation fraction .1"),
 "medication_adr_model.joblib": ("ai/medication/medication_ml.py", "seeded synthetic medication cohort, 2400 generated rows, seed 42", "synthetic ADR severity labels low/moderate/high", "stratified 80/20 row split, random_state=42; no patient IDs", "40 tabular/medication features; generated values; no clinical cohort preprocessing manifest", "RandomForestClassifier(n_estimators=400, random_state=42, class_weight=balanced_subsample, min_samples_leaf=2)"),
 "medication_ddi_model.joblib": ("ai/medication/medication_ml.py", "seeded synthetic medication cohort, 2400 generated rows, seed 42", "synthetic interaction labels none/minor/moderate/major", "stratified 80/20 row split, random_state=42; no patient IDs", "17 graph/clinical features computed from seeded synthetic cohort and app drug graph", "RandomForestClassifier(n_estimators=350, random_state=42, class_weight=balanced_subsample, min_samples_leaf=2)"),
 "medication_outcome_model.joblib": ("ai/medication/medication_ml.py", "seeded synthetic medication cohort, 2400 generated rows, seed 42", "synthetic treatment outcome labels respond_well/limited_or_no_response/worsening_or_intolerance", "stratified 80/20 row split, random_state=42; no patient IDs", "40 tabular/medication features; generated values; no clinical cohort preprocessing manifest", "RandomForestClassifier(n_estimators=400, random_state=42, class_weight=balanced_subsample, min_samples_leaf=2)"),
 "tabular_model_hgb.joblib": ("ai/train_multimodal.py", "unknown; heart-like 13 feature schema is not provenance", "unknown", "unknown; split indices absent", "embedded StandardScaler and SimpleImputer; feature order recorded in artifact", "Exact training script/lineage not identified; related ai/train_multimodal.py does not prove this exact artifact's origin; HistGradientBoostingClassifier parameters and model-selection record unavailable"),
}

def artifact_provenance(row):
    name = Path(row["artifact"]).name
    source_script, dataset, target, split, preprocessing, training = PROV[name]
    paths = [Path(p.strip().replace("\\", "/")) for p in source_script.split(";")]
    sources = [{"path": p.as_posix(), "sha256": sha256((ROOT/p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() if (ROOT/p).is_file() else None} for p in paths]
    obj = None
    if name.endswith(".joblib"):
        try: obj = joblib.load(ROOT/row["artifact"])
        except Exception: obj = None
    features = None
    labels = None
    if isinstance(obj, dict):
        features = obj.get("feature_names") or obj.get("tabular_feature_names")
        labels = obj.get("labels")
        if name == "fusion_model_gbdt.joblib":
            features = {"tabular": obj.get("tabular_feature_names"), "ecg_dim": obj.get("ecg_feature_dim"), "cxr_dim": obj.get("cxr_feature_dim"), "total_dim": getattr(obj.get("model"), "n_features_in_", None)}
    if name == "ecg_model_ptbxl.pt": features = {"leads": 12, "samples": 1000, "classes": ["NORM","MI","STTC","CD","HYP"]}
    if name == "cxr_model_chexpert.pt": features = {"image_size": [224,224], "classes": ["Atelectasis","Cardiomegaly","Consolidation","Edema","Pleural Effusion","Pneumonia","Pneumothorax"]}
    metrics = obj.get("metrics") if isinstance(obj, dict) else None
    artifact_metadata = ({"version":"1.0-chexpert-dev-stub", "threshold":0.5,
        "note":"Development stub - replace with trained weights from GPU training on real CheXpert data"}
        if name == "cxr_model_chexpert.pt" else None)
    return {"source_scripts": sources, "dataset_source_version": dataset,
        "dataset_sha256": row.get("dataset_sha256"), "target_definition": target,
        "features_and_order": features, "output_labels": labels,
        "artifact_metadata": artifact_metadata,
        "preprocessing": preprocessing, "split": split, "random_seed": 42,
        "subject_identifiers": "Not saved/recovered with this release artifact.",
        "historical_embedded_metrics": metrics,
        "model_selection": training,
        "provenance_completeness": "PARTIAL; see per-field missingness and blocker notes"}

def main():
    prior = read(EVAL/"v161_all_model_results.json")
    external = {r["model_id"]: r for r in read(EVAL/"v162_external_disease_results.json")}
    cxr_path = EVAL/"v162_external_cxr_results.json"
    if cxr_path.is_file():
        external.update({r["model_id"]: r for r in [read(cxr_path)]})
    heart_path = EVAL/"v162_heart_provenance_replay.json"
    heart = read(heart_path) if heart_path.is_file() else None
    release_alias = {"release:ckd_model.joblib":"release_ckd", "release:cxr_model_chexpert.pt":"release_cxr",
        "release:diabetes_model.joblib":"release_diabetes", "release:ecg_model_ptbxl.pt":"release_ecg",
        "release:fusion_model_gbdt.joblib":"release_fusion", "release:heart_disease_model.joblib":"release_heart",
        "release:liver_disease_model.joblib":"release_liver", "release:medication_adr_model.joblib":"release_medication_adr",
        "release:medication_ddi_model.joblib":"release_medication_ddi", "release:medication_outcome_model.joblib":"release_medication_outcome",
        "release:pneumonia_model.joblib":"release_pneumonia", "release:sepsis_model.joblib":"release_sepsis",
        "release:stroke_model.joblib":"release_stroke", "release:tabular_model_hgb.joblib":"release_tabular_hgb"}
    rows = prior["models"]
    for row in rows:
        row["evidence_route"] = "NO VALID EVALUATION AVAILABLE" if row["validation"] == "BLOCKED" else "HISTORICAL HOLDOUT REPRODUCED"
        row["artifact_integrity"] = "VERIFIED" if row.get("artifact_sha256") else "NOT VERIFIED"
        row["artifact_loading"] = row.get("loading_status", "NOT VERIFIED")
        row["predictive_evaluation"] = "EVALUATED" if row["validation"] == "PASS" else row["validation"]
        row["predictive_performance"] = "METRICS REPRODUCED; quality assessed separately" if row["validation"] == "PASS" else "NOT VERIFIED"
        row["clinical_validation"] = "NOT ESTABLISHED"
        if row["model_id"].startswith("release:") and Path(row["artifact"]).name in PROV:
            row["provenance"] = artifact_provenance(row)
        row["reproduction_command"] = ("python -m scripts.v162_external_cxr_eval" if row["model_id"] == "release:cxr_model_chexpert.pt" and row["model_id"] in external else
            "python -m scripts.v162_external_disease_eval" if row["model_id"] in external else
            "python -m scripts.v16_validate_models --model " + release_alias[row["model_id"]] if row["model_id"] in release_alias else
            "python -m scripts.v16_validate_models --all")
        if row["model_id"] in external:
            ev = external[row["model_id"]]
            for key in ("dataset", "test_samples", "positive_cases", "accuracy", "balanced_accuracy", "sensitivity", "specificity", "precision", "f1", "roc_auc", "pr_auc", "brier", "confusion_matrix"):
                if key in ev: row[key] = ev[key]
            row["dataset_sha256"] = ev.get("dataset_sha256") or ev.get("dataset_manifest_sha256")
            row["evidence_route"] = ev["evidence_route"]
            row["validation"] = ev["validation"]
            row["predictive_evaluation"] = "EVALUATED"
            row["predictive_performance"] = ("FAIL: below majority baseline or clinically unusable discrimination at the fixed threshold" if ev["validation"] == "FAIL" else "Performance metrics reproduced; clinical readiness not established")
            row["reason"] = ev["limitations"]
            row["confidence_intervals"] = ev.get("ci95_percentile_class_stratified_bootstrap_2000") or {name: metrics.get("ci95_patient_bootstrap") for name,metrics in ev.get("class_metrics",{}).items()}
            if row["model_id"] == "release:cxr_model_chexpert.pt":
                row["artifact_loading"] = "STRICT_LOAD_OK_AFTER_NAMESPACE_COMPATIBILITY_ADAPTER"
                row["class_metrics"] = ev.get("class_metrics")
            row["required_action"] = ("Do not deploy this release classifier. Replace/retrain as a new version using governed representative data and a locked independent cohort; preserve this artifact and report." if ev["validation"] == "FAIL" else "Further external multi-institution validation and clinical governance remain required before deployment.")
            row["external_evaluation"] = ev
        if heart and row["model_id"] == heart["model_id"]:
            h = heart["historical_replay"]
            row.update({"validation":"FAIL", "evidence_route":"HISTORICAL HOLDOUT REPRODUCED",
                "predictive_evaluation":"EVALUATED; historical replay only",
                "predictive_performance":"FAIL: replayed split is contaminated by duplicate source rows and preprocessing leakage",
                "dataset":"Concatenated local Cleveland heart files (606 rows; duplicated source records)",
                "dataset_sha256":h["dataset_sha256"], "test_samples":h["test_rows"],
                "positive_cases":h["positive_test_cases"], "accuracy":h["accuracy"],
                "balanced_accuracy":h["balanced_accuracy"], "sensitivity":h["sensitivity"],
                "specificity":h["specificity"], "precision":h["precision"], "f1":h["replayed_metrics"]["f1"],
                "roc_auc":h["replayed_metrics"]["roc_auc"], "pr_auc":h["pr_auc"], "brier":h["brier"],
                "confusion_matrix":h["replayed_metrics"]["confusion_matrix"], "reason":h["failure_reason"],
                "historical_replay":heart,
                "confidence_intervals":"NOT COMPUTED: replayed historical split is contaminated",
                "required_action":"Retrain/version separately with deduplicated patient-level data, preprocessing fit inside training folds and a locked patient-disjoint holdout."})
            row["reproduction_command"] = "python -m scripts.v162_replay_heart_and_sites"
        row["confidence_intervals"] = row.get("confidence_intervals", "NOT VERIFIED")
    counts = {s: sum(r["validation"] == s for r in rows) for s in ("PASS", "FAIL", "BLOCKED")}
    result = {"schema_version": 1, "generated_by": "scripts.v162_export_audit.py",
        "baseline_commit": "410bf0322965fc76305099c4193972c58ea8a126",
        "branch_head_at_audit": "5bafa44a47a60f34cfee523abfab2b92b3f51e14",
        "counts": counts, "denominator": len(rows), "pass_coverage_percent": round(counts["PASS"]*100/len(rows),2),
        "models_evaluated": counts["PASS"]+counts["FAIL"], "new_external_evaluations": len(external),
        "new_historical_holdouts_reproduced": int(heart is not None),
        "synthetic_training_holdout_reconstruction": {"models": ["release:ckd_model.joblib", "release:diabetes_model.joblib", "release:liver_disease_model.joblib", "release:pneumonia_model.joblib", "release:stroke_model.joblib", "release:sepsis_model.joblib"], "result": "reconstructed source/split yields saved embedded metrics; supplemental provenance only, not one of the accepted held-out evidence routes because source cohort/test rows and saved split manifest were not persisted", "independent_clinical_evidence": False},
        "models_with_unresolved_training_overlap": ["release:heart_disease_model.joblib", "release:tabular_model_hgb.joblib", "release:fusion_model_gbdt.joblib", "release:ecg_model_ptbxl.pt"],
        "clinical_evidence_insufficient": sum(r["clinical_validation"] == "NOT ESTABLISHED" for r in rows),
        "models": rows}
    write(EVAL/"v162_all_model_results.json", json.dumps(result, indent=2, allow_nan=False))
    keys = ["model_id","model","task","artifact","artifact_sha256","dataset","dataset_sha256","test_samples","positive_cases","accuracy","sensitivity","specificity","precision","f1","roc_auc","pr_auc","brier","evidence_route","validation","reason"]
    with (EVAL/"v162_all_model_results.csv").open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=keys,extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    byid={r["model_id"]:r for r in rows}
    release=[r for r in rows if r["model_id"].startswith("release:") and r["model_id"] not in {"release:ckd_public.joblib","release:diabetes_public.joblib","release:liver_disease_public.joblib","release:pneumonia_public.joblib","release:heart_disease_benchmark.joblib"}]
    blocker=[r for r in release if r["validation"]=="BLOCKED"]
    def positive_value(value):
        return "; ".join(f"{k}:{v}" for k,v in value.items()) if isinstance(value,dict) else (value if value is not None else "NOT VERIFIED")
    def table(rs):
        return "| Model | Artifact SHA-256 | Dataset / route | N / positive | Accuracy | Sens. | Prec. | F1 | AUROC | Status |\n|---|---|---|---:|---:|---:|---:|---:|---:|---|\n"+"\n".join("| {model_id} | `{artifact_sha256}` | {dataset} / {evidence_route} | {n} / {p} | {a} | {s} | {pr} | {f} | {auc} | {status} |".format(model_id=r["model_id"],artifact_sha256=r.get("artifact_sha256","NOT VERIFIED"),dataset=r.get("dataset") or "NOT VERIFIED",evidence_route=r.get("evidence_route"),n=r.get("test_samples") or "NOT VERIFIED",p=positive_value(r.get("positive_cases")),a=r.get("accuracy") if r.get("accuracy") is not None else "NOT VERIFIED",s=r.get("sensitivity") if r.get("sensitivity") is not None else "NOT VERIFIED",pr=r.get("precision") if r.get("precision") is not None else "NOT VERIFIED",f=r.get("f1") if r.get("f1") is not None else "NOT VERIFIED",auc=r.get("roc_auc") if r.get("roc_auc") is not None else "NOT VERIFIED",status=r.get("validation")) for r in rs)
    external_fail=sum(r["validation"]=="FAIL" for r in rows if r.get("evidence_route")=="NEW INDEPENDENT EVALUATION")
    summary=f"PASS {counts['PASS']}; FAIL {counts['FAIL']}; BLOCKED {counts['BLOCKED']} of {len(rows)}. PASS coverage {result['pass_coverage_percent']}%; {result['models_evaluated']}/28 were evaluated. {len(external)} new external evaluations include {external_fail} performance FAILs."
    release_provenance=[r for r in rows if r.get("provenance")]
    write(DOCS/"V162_MODEL_PROVENANCE.md", "# v1.6.2 Model Provenance\n\n"+summary+"\n\n## Scope and methods\n\nThe committed release manifest pins artifact SHA-256 values. Original source inspection located `ai/train_all_diseases.py`, `ai/train.py`, `ai/train_multimodal.py`, `ai/imaging/ecg/ecg_model.py`, `ai/imaging/chest_xray/chest_xray_model.py`, and `ai/medication/medication_ml.py`. The seven synthetic disease generators use seeded generated labels; medication models use a seeded synthetic cohort. Six disease generator/split replays reproduced embedded training metrics, but original test rows, subject IDs, and split manifests were not saved. This is provenance corroboration, not historical held-out replay. Heart replay recovered both local source CSV checksums and reproduced embedded metrics exactly, but found duplicate Cleveland rows across split sides, pre-split preprocessing leakage and a feature-order contract mismatch; this is a reproduced but invalid historical evaluation, not independent evidence.\n\n## Required 14 release artifacts\n\n"+table(release_provenance)+"\n\nEach of these rows also contains a `provenance` record in `ai/evaluation/v162_all_model_results.json` with source script hashes, dataset version/checksum status, target definition, feature order, preprocessing, split/seed, subject-ID evidence, embedded metrics where available, and model-selection evidence. Missing data are called out explicitly. No clinical validation is established.\n")
    failed=[r for r in rows if r.get("evidence_route")=="NEW INDEPENDENT EVALUATION"]
    write(DOCS/"V162_BLOCKER_RESOLUTION.md", "# v1.6.2 Blocker Resolution\n\n"+summary+"\n\nCompatible external benchmarks were run on the exact persisted artifacts without fitting or threshold selection. The disease release classifiers failed at the saved 0.5 threshold: CKD and diabetes predict every case positive, while liver predicts every case negative. The CXR model was evaluated separately on the locally staged patient-disjoint official CheXpert validation subset.\n\n## Newly evaluated artifacts\n\n"+table(failed)+"\n\nPatient-cluster bootstrap intervals and confusion matrices are in the JSON evidence file. Remaining blockers:\n\n"+table(blocker)+"\n\n## Exact next evidence\n\n- ECG: exact checkpoint preprocessing and patient-level split/IDs, or a compatible labeled ECG cohort disjoint from PTB-XL, with defensible mapping to the five superclasses.\n- Fusion: training task/labels, preprocessing, subject-aligned multimodal input and a locked independent subject holdout.\n- Heart: recover optional concatenated training CSV and exact matrix order/split; otherwise use a new cohort proven distinct from all training source rows.\n- Medication ADR/DDI/outcome: governed independent adjudicated labeled cohort matching each model target, including serious interaction/contraindication references and outcomes.\n- Pneumonia: same tabular predictors and clinically adjudicated labels; image datasets are incompatible.\n- Sepsis: temporally aligned ICU cohort, exact horizon and patient/hospital split; existing research checkpoint task is not a substitute.\n- Stroke: future incident-stroke outcome with temporally prior predictors if intended as risk; current release label generator does not establish an outcome definition.\n- Tabular HGB: recover target, dataset, input order, preprocessing and split.\n")
    write(DOCS/"V162_INDEPENDENT_VALIDATION.md", "# v1.6.2 Independent Validation\n\n"+summary+"\n\nNew evaluation rows:\n\n"+table([r for r in rows if r.get("evidence_route")=="NEW INDEPENDENT EVALUATION"])+"\n\nCKD used UCI Chronic Kidney Disease (400 records), diabetes used OpenML Pima (768), liver used UCI ILPD (583). The CXR model used 234 official CheXpert validation images from 200 patients; image paths were hashed locally and patient overlap with the local training CSV was zero. No image data were added to Git. Exact per-class results and cluster-bootstrap 95% intervals are in the JSON/CSV. These benchmarks assess the exact saved artifacts and do not establish clinical readiness.\n\nHeart historical metrics were reproduced on 122 rows, but that replay is invalid as independent evidence because 86 duplicate feature rows crossed the split and preprocessing leakage was confirmed; it is reported separately as a historical reproduction and FAIL. No compatible independent evaluation was available for remaining blocked models because of task/schema mismatch, missing labels/split evidence, absent authorized data, or unresolved overlap.\n")
    write(DOCS/"V162_MODEL_BY_MODEL_RESULTS.md", "# v1.6.2 Model-by-Model Results\n\n"+summary+"\n\nThe complete 28-instance table follows. `NOT VERIFIED` means no result was recorded for that exact artifact. Research checkpoints retain their distinct identities.\n\n"+table(rows)+"\n")
    write(DOCS/"V162_ECG_VALIDATION.md", "# v1.6.2 ECG Validation\n\nRelease artifact `ai/models/ecg_model_ptbxl.pt`, SHA-256 `"+byid["release:ecg_model_ptbxl.pt"]["artifact_sha256"]+"`, strictly loads into the documented 12-lead five-superclass architecture. Predictive validation remains BLOCKED: original PTB-XL patient-level IDs, split, labels and training preprocessing are absent. Phase 22 ECG evidence is a distinct checkpoint and is not transferred. The current clinician workflow remains measurement/review oriented; no automatic diagnosis or emergency alert is enabled. Needed: exact checkpoint contract, PTB-XL split IDs and signal preprocessing or a verified new patient-disjoint cohort, mapped classes, independent prediction metrics and signal exclusion accounting.\n")
    cxr=external.get("release:cxr_model_chexpert.pt")
    if cxr:
        ctab="| Finding | N+ | Sensitivity | Specificity | Precision | F1 | AUROC | PR-AUC | Brier | 95% patient CI (AUROC) |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n"+"\n".join(f"| {name} | {metric['positive_cases']} | {metric['sensitivity']:.3f} | {metric['specificity']:.3f} | {metric['precision']:.3f} | {metric['f1']:.3f} | {metric['roc_auc']:.3f} | {metric['pr_auc']:.3f} | {metric['brier']:.3f} | {metric['ci95_patient_bootstrap']['roc_auc']} |" for name,metric in cxr["class_metrics"].items())
        cxr_doc=f"# v1.6.2 Chest X-ray Validation\n\nStatus: **{cxr['validation']}** by predictive performance on the external benchmark. Exact artifact SHA-256 `{cxr['artifact_sha256']}`. Checkpoint metadata identifies it as `{cxr['checkpoint_metadata'].get('version')}` and states it is a development stub. The seven-output DenseNet checkpoint now strictly loads through the application wrapper after a namespace-only compatibility map.\n\n## Independent benchmark\n\nDataset: [CheXpert](https://stanfordmlgroup.github.io/competitions/chexpert/) official radiologist-labeled validation subset. Evaluated {cxr['images']} images from {cxr['patients']} patients; the local training CSV and validation IDs shared {cxr['train_csv_patient_overlap']} patient IDs. Threshold: {cxr['threshold']}. Dataset manifest SHA-256: `{cxr['dataset_manifest_sha256']}`; validation CSV SHA-256: `{cxr['label_csv_sha256']}`. Images remain in ignored local storage and are not committed.\n\nMacro metrics: AUROC {cxr['macro_roc_auc']:.3f}; accuracy {cxr['accuracy']:.3f}; sensitivity {cxr['sensitivity']:.3f}; specificity {cxr['specificity']:.3f}; F1 {cxr['f1']:.3f}.\n\n{ctab}\n\nThe held-out subset is small, includes rare labels, and comes from one source. Results are technical external benchmark evidence only; this does not establish diagnostic performance or clinical readiness."
    else:
        cxr_doc=f"# v1.6.2 Chest X-ray Validation\n\nRelease checkpoint SHA-256 `{byid['release:cxr_model_chexpert.pt']['artifact_sha256']}` strictly loads as seven-output DenseNet121. Predictive validation remains BLOCKED because a compatible authorized patient-level test set is unavailable."
    write(DOCS/"V162_CXR_VALIDATION.md",cxr_doc)
    write(DOCS/"V162_MEDICATION_VALIDATION.md", "# v1.6.2 Medication Model Validation\n\nADR, DDI and outcome release models are BLOCKED for predictive validation. Their source generator is synthetic and there is no patient-level labeled holdout. The 13-case synthetic software conformance suite checks rules/behavior, not prediction accuracy. No claims are made about serious interaction sensitivity or contraindication false negatives. Unblock with a governed independently adjudicated reference cohort matching the exact target, versioned labels, patient grouping, coverage/abstention accounting and a locked evaluation set. If unavailable, replace/retrain as separate versioned models.\n")
    write(DOCS/"V162_REPRODUCIBILITY.md", "# v1.6.2 Reproducibility\n\nCommands used from the repository root:\n\n```powershell\n& 'D:\\MedTwinAI-phase19\\venv\\Scripts\\python.exe' -m scripts.v162_external_disease_eval\n& 'D:\\MedTwinAI-phase19\\venv\\Scripts\\python.exe' -m scripts.v162_external_cxr_eval\n& 'D:\\MedTwinAI-phase19\\venv\\Scripts\\python.exe' -m scripts.v162_export_audit\n& '.venv\\Scripts\\python.exe' -m pytest backend/tests -q\npush-location frontend; npm.cmd run build; npx.cmd tsc --noEmit; pop-location\npush-location frontend; $env:ECG_COMPONENT_SERVER='1'; $env:MEDTWIN_WEB_URL='http://127.0.0.1:3378'; npm.cmd run test:e2e -- --reporter=line; pop-location\n```\n\nExternal classifiers are never fitted or threshold-tuned. The disease evaluation records artifact/source SHA-256, confusion matrices, and class-stratified percentile bootstrap intervals (2,000 replicates, seed 162). The CXR evaluation records checksums for the labels and each image, uses a fixed checkpoint threshold, and bootstraps at patient level. Raw public medical data remain in ignored local storage and were not committed. The historical synthetic generator replay for six disease artifacts reproduces embedded metrics, but it is not held-out predictive validation because original test rows and IDs were not persisted. External evaluation used Python 3.12, scikit-learn 1.7.2, joblib 1.6, NumPy 2.5.4, and the phase19 Torch/Torchvision environment. Backend tests: 625 passed/0 failed/119 skipped; Next.js production build and TypeScript passed; Playwright: 7 passed/0 failed/3 skipped with the local API running in JSON demo mode. PostgreSQL tests were skipped because Docker and a disposable PostgreSQL service are unavailable.\n")
    write(DOCS/"V162_FINAL_AUDIT.md", f"# v1.6.2 Final Audit\n\n## Verdict: PARTIAL — validation failures and blockers remain\n\n{summary}\n\n| Measure | Result |\n|---|---:|\n| Persisted model instances | 28 |\n| Previously PASS | 14 |\n| New external evaluations | {len(external)} ({external_fail} performance FAIL) |\n| PASS after this audit | {counts['PASS']} |\n| FAIL | {counts['FAIL']} |\n| BLOCKED | {counts['BLOCKED']} |\n| PASS coverage | {result['pass_coverage_percent']}% |\n| New historical holdouts reproduced | {result['new_historical_holdouts_reproduced']} (heart replay is contaminated and FAIL) |\n| Insufficient clinical evidence | 28 |\n| Backend software tests | 625 passed, 0 failed, 119 skipped |\n| Frontend production build | PASS |\n| TypeScript check | PASS |\n| Browser E2E | 7 passed, 0 failed, 3 skipped |\n| PostgreSQL integration | NOT RUN; Docker unavailable, DB tests skipped |\n\nThe complete metric table is in `V162_MODEL_BY_MODEL_RESULTS.md` and `ai/evaluation/v162_all_model_results.csv`. Artifact integrity/loading, predictive evaluation, performance and clinical validation are separate fields in JSON. Software test success does not establish predictive accuracy. This audit does not merge, tag, or release.\n")
    print(json.dumps({"counts":counts,"denominator":len(rows),"coverage":result["pass_coverage_percent"]},indent=2))

if __name__ == "__main__": main()
