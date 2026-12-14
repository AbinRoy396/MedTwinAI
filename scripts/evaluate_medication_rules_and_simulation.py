"""Reproduce synthetic medication-rule and digital-twin simulation evaluations."""

import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

SCENARIO_FILE = ROOT / "ai" / "medication" / "medication_rule_scenarios.json"
REPORT_DIR = ROOT / "docs" / "evaluation_reports"
ALERT_CATEGORIES = (
    "drug_interaction",
    "allergy_match",
    "contraindication",
    "missing_allergy_status",
    "unsupported_drug",
    "partial_coverage",
)


def _client_for_scenario(client, scenario):
    patient_id = f"med-eval-{uuid4()}"
    base = {
        "patient_id": patient_id,
        "display_name": "Synthetic medication evaluation case",
        "conditions": scenario.get("conditions", []),
        "current_medications": scenario.get("current_medications", []),
        "allergies": scenario.get("allergies", []),
        "allergy_status": scenario["allergy_status"],
    }
    if "egfr" in scenario:
        base["measurements"] = [{"name": "egfr", "value": scenario["egfr"], "unit": "mL/min/1.73m2"}]
    history = scenario.get("medication_history", [])
    records = [{**base, "medication_history": []}]
    records.extend({
        **base,
        "medication_history": [event],
        "encounter_date": event.get("stopped_at") or event.get("started_at") or "2026-01-01T00:00:00Z",
    } for event in history)
    imported = client.post("/ehr/import", json={"records": records})
    if imported.status_code != 200:
        raise RuntimeError(f"Scenario {scenario['id']} could not be imported: {imported.text}")
    response = client.post(f"/digital-twin/{patient_id}/medications/assess", json={
        "medication_name": scenario["medication_name"],
    })
    if response.status_code != 200:
        raise RuntimeError(f"Scenario {scenario['id']} could not be assessed: {response.text}")
    return response.json()


def evaluate_medication_rules(client, scenarios):
    observations = []
    counts = {
        category: {"cases": 0, "true_positive": 0, "false_positive": 0, "false_negative": 0, "true_negative": 0}
        for category in ALERT_CATEGORIES
    }
    for scenario in scenarios:
        assessment = _client_for_scenario(client, scenario)
        actual = {
            "drug_interaction": assessment["interaction_count"] > 0,
            "allergy_match": bool(assessment.get("recorded_allergy_matches")),
            "contraindication": bool(assessment["contraindications"]),
            "missing_allergy_status": assessment.get("allergy_status") == "unknown",
            "unsupported_drug": assessment["drug_coverage_status"] == "unsupported",
            "partial_coverage": assessment["drug_coverage_status"] == "partial",
        }
        expected = set(scenario["expected_alerts"])
        for category in ALERT_CATEGORIES:
            want = category in expected
            found = actual[category]
            row = counts[category]
            row["cases"] += 1
            if want and found:
                row["true_positive"] += 1
            elif want:
                row["false_negative"] += 1
            elif found:
                row["false_positive"] += 1
            else:
                row["true_negative"] += 1
        observations.append({
            "id": scenario["id"],
            "category": scenario["category"],
            "expected_alerts": sorted(expected),
            "actual_alerts": sorted(category for category, found in actual.items() if found),
            "drug_catalog_version": assessment["drug_catalog_version"],
            "drug_coverage_status": assessment["drug_coverage_status"],
            "allergy_status": assessment.get("allergy_status"),
            "reference": scenario.get("reference"),
        })
    for row in counts.values():
        row["missed_alerts"] = row["false_negative"]
        row["incorrect_alerts"] = row["false_positive"]
        row["precision"] = (
            row["true_positive"] / (row["true_positive"] + row["false_positive"])
            if row["true_positive"] + row["false_positive"] else None
        )
        row["recall"] = (
            row["true_positive"] / (row["true_positive"] + row["false_negative"])
            if row["true_positive"] + row["false_negative"] else None
        )
    return {"scenario_count": len(scenarios), "categories": counts, "cases": observations}


def evaluate_simulation():
    from digital_twin.simulation_engine import NORMALS, simulate_trajectory

    starts = [90.0, 110.0, 150.0, 190.0]
    horizon = 12
    samples = 500
    rows = []
    for index, start in enumerate(starts):
        prediction = simulate_trajectory(
            {"vitals": [{"systolic_bp": start}]},
            horizon=horizon,
            dt_hours=1,
            seed=42 + index,
            samples=samples,
        )
        endpoints = [trajectory[-1]["state"]["systolic_bp"] for trajectory in prediction["trajectories"]]
        assumed_target = NORMALS["systolic_bp"] + (start - NORMALS["systolic_bp"]) * (0.95 ** horizon)
        rows.append({
            "initial_systolic_bp": start,
            "synthetic_target_at_12h": assumed_target,
            "simulator_mean_at_12h": float(np.mean(endpoints)),
            "persistence_baseline_at_12h": start,
        })
    simulator_errors = [row["simulator_mean_at_12h"] - row["synthetic_target_at_12h"] for row in rows]
    baseline_errors = [row["persistence_baseline_at_12h"] - row["synthetic_target_at_12h"] for row in rows]
    return {
        "target": "Synthetic 12-hour systolic blood pressure under a fixed mean-reversion equation",
        "horizon_hours": horizon,
        "assumptions": {
            "mean_reversion_per_step": 0.05,
            "reference_systolic_bp": NORMALS["systolic_bp"],
            "step_hours": 1,
            "stochastic_samples_per_start": samples,
            "seed": 42,
            "interventions": "None",
            "synthetic_target_equation": "120 + (initial - 120) * (0.95 ** 12)",
        },
        "simulator_mae": float(np.mean(np.abs(simulator_errors))),
        "simulator_rmse": float(np.sqrt(np.mean(np.square(simulator_errors)))),
        "persistence_baseline_mae": float(np.mean(np.abs(baseline_errors))),
        "persistence_baseline_rmse": float(np.sqrt(np.mean(np.square(baseline_errors)))),
        "cases": rows,
        "interpretation": "Software consistency check against synthetic assumptions only; this does not evaluate clinical forecasting.",
    }


def _write_reports(medication, simulation):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "medication_rule_evaluation.json").write_text(
        json.dumps(medication, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    (REPORT_DIR / "digital_twin_simulation.json").write_text(
        json.dumps(simulation, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    medication_rows = [
        "| Category | Cases | Expected positive cases | Missed alerts | Incorrect alerts | Precision | Recall |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for category, values in medication["categories"].items():
        precision = "N/A" if values["precision"] is None else f"{values['precision']:.3f}"
        recall = "N/A" if values["recall"] is None else f"{values['recall']:.3f}"
        medication_rows.append(
            f"| {category} | {values['cases']} | {values['true_positive'] + values['false_negative']} | "
            f"{values['missed_alerts']} | {values['incorrect_alerts']} | {precision} | {recall} |"
        )
    case_rows = ["| Scenario | Expected labels | Observed labels | Catalog coverage | Allergy status | Reference |", "| --- | --- | --- | --- | --- | --- |"]
    for case in medication["cases"]:
        case_rows.append(
            f"| {case['id']} | {', '.join(case['expected_alerts']) or 'none'} | "
            f"{', '.join(case['actual_alerts']) or 'none'} | {case['drug_coverage_status']} | {case['allergy_status']} | "
            + (f"[Product label]({case['reference']}) |" if case["reference"] else "— |")
        )
    (REPORT_DIR / "medication_rules.md").write_text(
        "# Medication Rule Evaluation\n\n"
        f"Evaluated {medication['scenario_count']} labeled synthetic software-conformance scenarios against the local, versioned catalog. "
        "Most scenarios check implementation behavior. Product-label scenarios use a public reference to identify coverage gaps. "
        "These synthetic scenarios have no independent reviewer.\n\n"
        + "\n".join(medication_rows)
        + "\n\n## Scenario detail\n\n"
        + "\n".join(case_rows)
        + "\n\nThe set exercises interaction, allergy alias, contraindication, unknown and explicitly none-known allergy status, inactive medication, and unsupported-drug paths. "
        "Exact-name/catalog alias matching does not test class cross-reactivity. These counts do not estimate clinical sensitivity or safety. "
        "Regenerate with `python scripts/evaluate_medication_rules_and_simulation.py` from the repository root.\n",
        encoding="utf-8",
    )
    (REPORT_DIR / "digital_twin_simulation.md").write_text(
        "# Digital-Twin Simulation Evaluation\n\n"
        "## Defined target\n\n"
        f"{simulation['target']}; horizon {simulation['horizon_hours']} hours. "
        f"Simulator MAE/RMSE: {simulation['simulator_mae']:.3f}/{simulation['simulator_rmse']:.3f}. "
        f"Persistence baseline MAE/RMSE: {simulation['persistence_baseline_mae']:.3f}/{simulation['persistence_baseline_rmse']:.3f}.\n\n"
        "## Assumptions\n\n"
        + "\n".join(f"- **{key}:** {value}" for key, value in simulation["assumptions"].items())
        + "\n\n"
        + "\n".join(
            f"- Initial {case['initial_systolic_bp']:.0f}: synthetic target {case['synthetic_target_at_12h']:.2f}, "
            f"simulator mean {case['simulator_mean_at_12h']:.2f}, persistence {case['persistence_baseline_at_12h']:.2f}."
            for case in simulation["cases"]
        )
        + f"\n\n{simulation['interpretation']} The mean-reversion and noise terms are design assumptions, not estimated treatment effects or patient-specific physiology.\n"
        "Regenerate with `python scripts/evaluate_medication_rules_and_simulation.py` from the repository root.\n",
        encoding="utf-8",
    )


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-output", type=Path, help="Write a combined JSON report at this path.")
    args = parser.parse_args()
    scenarios = json.loads(SCENARIO_FILE.read_text(encoding="utf-8"))["scenarios"]
    with TemporaryDirectory(prefix="medtwin-rule-eval-") as directory:
        os.environ["MEDTWIN_AUTH"] = "0"
        os.environ["MEDTWIN_LOCAL_DEVELOPMENT"] = "1"
        os.environ["MEDTWIN_STORAGE"] = "json"
        os.environ["MEDTWIN_STATE_FILE"] = str(Path(directory) / "state.json")
        from fastapi.testclient import TestClient
        from app.main import app

        async def loopback(scope, receive, send):
            if scope["type"] == "http":
                scope = {**scope, "client": ("127.0.0.1", 50000)}
            await app(scope, receive, send)

        with TestClient(loopback, base_url="http://localhost") as client:
            medication = evaluate_medication_rules(client, scenarios)
    simulation = evaluate_simulation()
    if args.json_output:
        args.json_output.write_text(
            json.dumps({"medication": medication, "simulation": simulation}, indent=2) + "\n",
            encoding="utf-8",
        )
    else:
        _write_reports(medication, simulation)


if __name__ == "__main__":
    main()
