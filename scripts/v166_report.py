"""Aggregate verified replay outputs without importing private rows."""

import json
from pathlib import Path

from scripts.v166_fetch import ROOT

out = Path("ai/evaluation/v166")


def read(name):
    return json.loads((out / (name + ".json")).read_text())


def save(name, data):
    (out / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n")


def audit(file):
    data = json.loads((ROOT / (file + ".json")).read_text())
    result = {}
    for package in data["dependencies"]:
        entries = {}
        for issue in package["vulns"]:
            row = entries.setdefault(issue["id"], {"aliases": [], "fixes": []})
            for k, src in [("aliases", "aliases"), ("fixes", "fix_versions")]:
                row[k] = sorted(set(row[k] + issue.get(src, [])))
        if entries:
            result[package["name"]] = {
                "version": package["version"],
                "raw": len(package["vulns"]),
                "unique": len(entries),
                "issues": entries,
            }
    return result


def main():
    rows = read("fresh_model_results")
    checks = {
        "6": "PTB-XL high-resolution lists and Git history lack a checkpoint-linked training exclusion set.",
        "7": "Independent ECG and CXR sampling cannot establish patient or encounter linkage.",
        "12": "Spontaneous ADR reports lack controls, linked exposure and adjudicated severity.",
        "13": "Interaction rules cannot independently adjudicate concurrent medication outcomes.",
        "14": "No longitudinal drug exposure and timed response records.",
        "15": "CheXpert and PneumoniaMNIST lack matched clinical predictors.",
        "17": "PhysioNet shifted hourly labels do not match a static synthetic target.",
        "18": "NHANES history cannot establish incident stroke after a verified index.",
    }
    blocked = {
        i: {
            **rows[i],
            "investigation": note,
            "independence": "unverified",
            "eligible_result": None,
        }
        for i, note in checks.items()
    }
    save("blocker_resolution", blocked)
    save("medication_fusion_evidence", {k: blocked[k] for k in ["7", "12", "13", "14"]})
    save(
        "stroke_sepsis_validation",
        {
            "fresh_research_replays": {k: rows[k] for k in ["20", "21", "27", "28"]},
            "incident_stroke": None,
            "clinical_sepsis_onset": None,
            "historical_alarm_simulation": read("../v18/sepsis"),
        },
    )
    save(
        "dependency_security",
        {
            "baseline": audit("audit"),
            "two_pin_trial": audit("after"),
            "overlay": audit("overlay") if (ROOT / "overlay.json").exists() else None,
            "severity": "Unverified. pip-audit supplied no CVSS scores.",
            "reachability": "Model loading and image processing present. Training and experiment services optional. No exploitability test performed.",
        },
    )
    save(
        "risk_register",
        [
            {"hazard": h, "control": c, "owner": o, "state": "open"}
            for h, c, o in [
                (
                    "False reassurance",
                    "Withhold diagnosis and report misses",
                    "Safety lead",
                ),
                (
                    "Contaminated validation",
                    "Lock splits and require site confirmation",
                    "Statistician",
                ),
                (
                    "Missing exposure labels",
                    "Require adjudicated encounters",
                    "Clinical investigator",
                ),
                (
                    "Research advisories",
                    "Isolate and rescan before use",
                    "Security lead",
                ),
                (
                    "Patient linkage",
                    "Minimize, authorize and audit access",
                    "Privacy officer",
                ),
            ]
        ],
    )
    sites = read("external_validation")
    dev = read("model_recovery_experiments")
    lines = [
        "# v1.6.6 original model cards",
        "",
        "Scores are fractions. Candidate CV uses separate development rows. Swiss and VA results are site replays with unknown patient overlap. A dash indicates unavailable or undefined. The two contaminated Cleveland scores and the release ECG probe are excluded. See fresh_model_results.json for full contracts, sample counts, thresholds, intervals and overlap checks.",
        "",
        "| # | Model | Fresh accuracy | Sensitivity | Specificity | Precision | F1 | AUROC | Candidate accuracy | Independent evidence | Status |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for k, r in rows.items():
        heart = k in ("9", "19")
        ms = (
            [v[k] for v in sites.values()]
            if heart
            else [r.get("metrics", {}) if k != "6" else {}]
        )
        values = [
            " / ".join(f"{m[t]:.3f}" if m.get(t) != None else "—" for m in ms)
            for t in [
                "accuracy",
                "sensitivity",
                "specificity",
                "precision",
                "f1",
                "auroc",
            ]
        ]
        candidate = next(
            (
                f"{v['development']['accuracy']:.3f} CV"
                for v in dev.values()
                if v.get("parent") == int(k) and "development" in v
            ),
            "—",
        )
        if heart:
            candidate = " / ".join(
                f"{v['candidate']['accuracy']:.3f}" for v in sites.values()
            )
        dataset = (
            "Swiss / VA 123 / 198"
            if heart
            else "Blocked"
            if k in blocked
            else f"{r['dataset']} N={r['metrics'].get('sample_count', '234 images')} subjects={r.get('subjects') or 'unknown'}"
        )
        lines.append(
            "| "
            + " | ".join([k, r["model_id"], *values, candidate, dataset, r["status"]])
            + " |"
        )
    Path("docs/V166_ALL_28_MODELS.md").write_text(
        "\n".join(lines) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
