from pathlib import Path
import json

root = Path("ai/evaluation/v25")


def read(name):
    return json.loads((root / (name + ".json")).read_text())


rows = []
tests = {}
for k in ["architectures", "image", "ckd", "diabetes", "heart", "liver", "stroke"]:
    for arm, a in read(k).items():
        for cond, r in a.items() if k == "image" else [("all", a)]:
            key = (k, arm, cond)
            rows.append((key, r))
            if arm not in ("plain", "control"):
                tests[key] = r["paired"]["p"]
adjusted = {}
running = 0
for i, (k, p) in enumerate(sorted(tests.items(), key=lambda item: item[1])):
    running = max(running, min(1, p * (len(tests) - i)))
    adjusted[k] = running
table = [
    "# Development comparisons",
    "",
    "Fixed thresholds and fold-specific preprocessing. Paired tests compare correct calls against the first arm in each condition. Holm adjustment across nine comparisons. [Aggregate intervals, calibration and confusion counts](../ai/evaluation/v25).",
    "",
    "Task | Arm | Condition | N | Accuracy | Sensitivity | Specificity | AUROC | AP | Brier | FN | FP | Holm p",
    "---|---|---|---|---|---|---|---|---|---|---|---|---",
]
for key, r in rows:
    table.append(
        " | ".join(
            map(
                str,
                [
                    *key,
                    *[
                        round(r[k], 4)
                        for k in [
                            "n",
                            "accuracy",
                            "sensitivity",
                            "specificity",
                            "auroc",
                            "auprc",
                            "brier",
                            "fn",
                            "fp",
                        ]
                    ],
                    format(adjusted[key], ".4g") if key in tests else "-",
                ],
            )
        )
    )
Path("docs/V25_CANDIDATE_RESULTS.md").write_text("\n".join(table) + "\n")
print(adjusted)
matrix = read("matrix")
old = Path("docs/V24_MODEL_RESULTS.md").read_text(encoding="utf8").splitlines()
needs = {
    l.split("|")[0].strip(): l.split("|")[-2].strip()
    for l in old
    if l.split("|")[0].strip().isdigit()
}
lines = [
    "# Original models at V2.5",
    "",
    "Fresh identity checks. Classification and [benchmark metrics](V21_MODEL_RESULTS.md) carried forward. No external test outcomes. Precision planning shows positive and negative counts respectively. [Full matrix](../ai/evaluation/v25/matrix.json).",
    "",
    "ID | Model | Technical | Numerical | Independent | Minimum planning counts | Evidence gap",
    "---|---|---|---|---|---|---",
]
for i, r in matrix.items():
    lines.append(
        " | ".join(
            [
                i,
                r["name"],
                r["technical"],
                r["performance"],
                r["independent"],
                " / ".join(map(str, r.get("precision_plan", ["-"]))),
                needs[i],
            ]
        )
    )
Path("docs/V25_MODEL_RESULTS.md").write_text("\n".join(lines) + "\n")
