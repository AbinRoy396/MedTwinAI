"""Run available v1.6 artifact and held-out replay checks, export gates, and fail closed.

Examples:
  python -m scripts.v16_validate_models --all
  python -m scripts.v16_validate_models --model stroke
  python -m scripts.v16_validate_models --model sepsis
  python -m scripts.v16_validate_models --model heart
  python -m scripts.v16_validate_models --model medication_ddi

External datasets/checkpoints stay outside the repository. Pass their roots when they
are stored elsewhere. A successful process exit requires every selected inventory row
to be PASS; missing evidence is reported as BLOCKED and returns exit status 1.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE_ALIASES = {
    "release_ckd": "release:ckd_model.joblib",
    "release_cxr": "release:cxr_model_chexpert.pt",
    "release_diabetes": "release:diabetes_model.joblib",
    "release_ecg": "release:ecg_model_ptbxl.pt",
    "release_fusion": "release:fusion_model_gbdt.joblib",
    "release_heart": "release:heart_disease_model.joblib",
    "release_liver": "release:liver_disease_model.joblib",
    "release_medication_adr": "release:medication_adr_model.joblib",
    "release_medication_ddi": "release:medication_ddi_model.joblib",
    "release_medication_outcome": "release:medication_outcome_model.joblib",
    "release_pneumonia": "release:pneumonia_model.joblib",
    "release_sepsis": "release:sepsis_model.joblib",
    "release_stroke": "release:stroke_model.joblib",
    "release_tabular_hgb": "release:tabular_model_hgb.joblib",
}


def run(label: str, args: list[str], log: Path) -> bool:
    command = [sys.executable, *args]
    try:
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("COMMAND: " + " ".join(command) + "\n\nSTDOUT:\n" + completed.stdout +
                       "\nSTDERR:\n" + completed.stderr + f"\nEXIT: {completed.returncode}\n", encoding="utf-8")
        print(f"{label}: {'PASS' if completed.returncode == 0 else 'FAIL'} (log: {log.relative_to(ROOT)})")
        if completed.returncode:
            print(completed.stderr, file=sys.stderr)
        return completed.returncode == 0
    except Exception:
        detail = traceback.format_exc()
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("COMMAND: " + " ".join(command) + "\n\nTRACEBACK:\n" + detail, encoding="utf-8")
        print(detail, file=sys.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--all", action="store_true")
    selection.add_argument("--model", choices=("stroke", "sepsis", "heart", "diabetes", "ckd", "liver", "pneumonia", "ecg", "cxr", "fusion", "medication", "medication_adr", "medication_ddi", "medication_outcome", *RELEASE_ALIASES))
    parser.add_argument("--v15-data", type=Path, default=Path("D:/MedTwinAI-v15"))
    parser.add_argument("--phase19-data", type=Path, default=Path("D:/MedTwinAI-phase19/data"))
    parser.add_argument("--phase21-data", type=Path, default=Path("D:/MedTwinAI-phase21/data"))
    parser.add_argument("--phase22-artifacts", type=Path, default=Path("D:/MedTwinAI-phase22/artifacts"))
    parser.add_argument("--phase22-metrics", type=Path, default=Path("D:/MedTwinAI-phase22/metrics"))
    parser.add_argument("--phase25-root", type=Path, default=Path("D:/MedTwinAI-phase25"))
    parser.add_argument("--uci-cache", type=Path, default=Path("C:/Users/abinr/AppData/Local/Temp/medtwin-eval-sources"))
    args = parser.parse_args()
    requested = "all" if args.all else args.model
    task_request = requested.removeprefix("release_") if requested != "all" else requested
    reports = ROOT / "ai/evaluation"
    logs = ROOT / "tmp"
    tasks: list[tuple[str, list[str]]] = []

    # Every mode starts with manifest hash and deserialization checks. This is
    # reported separately from the predictive gates in the exported inventory.
    tasks.append(("release artifact integrity/loading", ["-m", "scripts.v16_artifact_probe"]))
    if task_request == "all" or task_request in ("ckd", "diabetes", "liver", "ecg", "cxr", "pneumonia"):
        tasks.append(("Phase 22 five-checkpoint replay", ["-m", "scripts.phase23_validate_artifacts",
            "--phase19-data", str(args.phase19_data), "--phase21-data", str(args.phase21_data),
            "--artifacts", str(args.phase22_artifacts), "--metrics", str(args.phase22_metrics),
            "--output", str(reports / "v16_phase22_replay.json")]))
    if task_request == "all" or task_request in ("stroke", "sepsis"):
        tasks.append(("v1.5 stroke/sepsis replay", ["-m", "scripts.v15_verify", str(args.v15_data)]))
    if task_request == "all" or task_request in ("stroke", "sepsis"):
        tasks.append(("Phase 25 original checkpoint replay", ["-m", "scripts.v16_replay_phase25",
            "--research-root", str(args.phase25_root), "--output", str(reports / "v16_phase25_replay.json")]))
    if task_request == "all" or task_request == "stroke":
        tasks.append(("stroke validation-only candidate comparison", ["-m", "scripts.v16_stroke_compare",
            "--data-root", str(args.v15_data), "--output", str(reports / "v16_stroke_comparison.json")]))
    if task_request == "all" or task_request in ("diabetes", "ckd", "liver"):
        tasks.append(("public disease release replay", ["-m", "scripts.replay_uci_tabular_benchmarks",
            "--diabetes", str(args.uci_cache / "diabetes.arff"), "--ckd", str(args.phase19_data / "ckd.csv"),
            "--liver", str(args.phase19_data / "ilpd.csv"), "--output", str(reports / "v16_release_public_tabular.json")]))
    if task_request == "all" or task_request == "heart":
        tasks.append(("heart multi-site release replay", ["-m", "scripts.replay_heart_site_benchmark",
            "--source-dir", str(args.uci_cache), "--output", str(reports / "v16_release_heart.json")]))
    if task_request == "all" or task_request == "pneumonia":
        tasks.append(("public pneumonia release replay", ["-m", "scripts.replay_pneumonia_benchmark",
            "--local", str(args.phase19_data / "pneumoniamnist.npz"), "--output", str(reports / "v16_release_pneumonia.json")]))

    run_results = [run(label, command, logs / ("v16-" + str(i) + ".log"))
                   for i, (label, command) in enumerate(tasks, start=1)]
    succeeded = all(run_results)
    succeeded = run("inventory export", ["-m", "scripts.v16_export_inventory"], logs / "v16-export.log") and succeeded
    result_path = reports / "v16_all_model_results.json"
    if not result_path.is_file():
        print("Inventory results were not produced", file=sys.stderr)
        return 1
    inventory = json.loads(result_path.read_text(encoding="utf-8"))
    models = inventory["models"]
    if requested == "all":
        selected = models
    elif requested in RELEASE_ALIASES:
        selected = [row for row in models if row["model_id"] == RELEASE_ALIASES[requested]]
    else:
        key = requested.replace("_", " ").lower()
        selected = [row for row in models
                    if key in (row["task"] + " " + row["model"] + " " + row["model_id"]).lower()]
    blocked = [row["model_id"] for row in selected if row["validation"] != "PASS"]
    print(f"Selected {len(selected)} models; independently PASS={len(selected)-len(blocked)}, blocked/failing={len(blocked)}")
    if blocked:
        print("Unresolved selected models: " + ", ".join(blocked))
    return 0 if succeeded and selected and not blocked else 1


if __name__ == "__main__":
    raise SystemExit(main())
