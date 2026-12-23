"""Read-only research catalog. Runtime release authority stays in ai/model_registry.py."""

import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "ai/evaluation/v3"


def read(name):
    return json.loads((OUT.parent / name).read_text(encoding="utf8"))


def build():
    rows = read("v25/matrix.json")
    prior = read("v21/compatibility.json")
    requirements = {
        line.split("|")[0].strip(): line.split("|")[-1].strip()
        for line in (BASE / "docs/V25_MODEL_RESULTS.md")
        .read_text(encoding="utf8")
        .splitlines()
        if line.split("|")[0].strip().isdigit()
    }
    ids = set(map(str, range(1, 29)))
    if set(rows) != ids or set(prior) != ids or set(requirements) != ids:
        raise ValueError("Incomplete catalog")
    for i, r in rows.items():
        if any(
            r[k] != prior[i][k]
            for k in [
                "name",
                "sha256",
                "technical",
                "performance",
                "independent",
                "threshold",
            ]
        ):
            raise ValueError("Audit drift")
        r.update(
            {
                k: prior[i].get(k)
                for k in [
                    "endpoint",
                    "horizon",
                    "modality",
                    "fitted_labels",
                    "training_exclusion_proven",
                    "operating_point_verified",
                ]
            }
        )
        r.update(next_evidence=requirements[i], clinical_authorization=False)
    return rows


def export():
    rows = build()
    OUT.mkdir(exist_ok=True)
    (OUT / "registry.json").write_text(
        json.dumps(rows, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    lines = [
        "# Original research model cards",
        "",
        "Research only. No clinical use. Historical scores and confidence intervals are in [the benchmark register](V21_MODEL_RESULTS.md). Thresholds describe recorded operating points and never confer approval. Candidates are separate.",
    ]
    with (OUT / "registry.csv").open("w", encoding="utf8", newline="") as f:
        keys = [
            "name",
            "technical",
            "performance",
            "independent",
            "sha256",
            "next_evidence",
            "clinical_authorization",
        ]
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id"] + keys)
        for i, r in rows.items():
            writer.writerow([i] + [r[k] for k in keys])
            lines.extend(
                [
                    "",
                    f"## {i}. {r['name']}",
                    "",
                    f"Research target **{r['endpoint']}**. Source {r['training_source']}. Horizon {r['horizon']}.",
                    "",
                    f"Technical **{r['technical']}**, numerical **{r['performance']}**, independent **{r['independent']}**.",
                    "",
                    f"Recorded threshold `{r['threshold']}`. Operating point verified `{r['operating_point_verified']}`. Training exclusion proven `{r['training_exclusion_proven']}`.",
                    "",
                    f"Preprocessing `{r['preprocessing']}`",
                    "",
                    f"SHA-256 `{r['sha256']}`",
                    "",
                    f"Next evidence requested — {r['next_evidence']}.",
                ]
            )
    (BASE / "docs/V3_MODEL_CARDS.md").write_text(
        "\n".join(lines) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    export()
