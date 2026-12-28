"""Build the exact explanation availability inventory from historical receipts."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ai/evaluation/v5"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def build():
    original = read(OUT / "model_registry.json")
    probes = read(OUT.parent / "v31/probes.json")
    shapley = read(OUT.parent / "v31/synthetic_shapley.json")
    image = read(OUT / "pixel_explanation.json")
    rows = []
    if [r["id"] for r in original] != list(range(1, 29)) or set(probes) != set(map(str, range(1, 29))):
        raise ValueError("inventory mismatch")
    for model in original:
        i = model["id"]
        methods = ["synthetic estimator-space masking"]
        evidence = ["ai/evaluation/v31/probes.json"]
        if str(i) in shapley:
            methods.append("synthetic permutation Shapley")
            evidence.append("ai/evaluation/v31/synthetic_shapley.json")
        if i in (25, 26):
            methods.append("synthetic integrated gradients")
            evidence.append("ai/evaluation/v31/gradient.json")
        if i == 25:
            methods.append("exposed image Grad-CAM and integrated gradients")
            evidence.append("ai/evaluation/v5/attribution.json")
        if i == 16:
            if image["sha256"] != model["sha256"] or image["independent"] is not False or image["max_reconstruction_error"] > 1e-9:
                raise ValueError("image explanation receipt")
            methods.append("exposed image linear log-odds contributions")
            evidence.append("ai/evaluation/v5/pixel_explanation.json")
        api = i in (2, 5, 8, 11, 16, 17, 18)
        if i in (2, 5, 8, 11):
            methods.append("frozen training reference substitution")
            evidence.append("backend/tests/test_api.py")
        if i == 16:
            evidence.append("backend/tests/test_v5_pixel_attribution.py")
        if i in (17, 18):
            methods.append("synthetic example reference substitution")
            evidence.append("backend/tests/test_v5_complete_served_adapters.py")
        rows.append(dict(id=i, name=model["name"], sha256=model["sha256"],
                         methods=methods, evidence=evidence,
                         interface="/explain" if api else "offline research only",
                         technical=model["technical"], clinical=False,
                         limitations=model["limitation"]))
    return rows


def render(rows):
    return ("# Original model explanation coverage\n\n"
            "All 28 originals have historical masking probes. These use synthetic estimator inputs. "
            "Four currently served tabular benchmark contracts have reference-substitution explanations. "
            "Model 16 adds an image reference explanation API and exact pixel contributions on exposed development images. "
            "Models 17 and 18 expose fixed synthetic example reference substitutions for their existing demo contracts. "
            "Historical synthetic probes establish numerical behavior only. "
            "No explanation establishes medical causation or localization.\n\n"
            "ID | Artifact | Methods | Interface | Technical status\n"
            "--- | --- | --- | --- | ---\n" +
            "\n".join(f"{r['id']} | {r['name']} | {', '.join(r['methods'])} | {r['interface']} | {r['technical']}" for r in rows)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    rows = build()
    for path, encoded in ((OUT/"explanation_registry.json", json.dumps(rows, indent=2)+"\n"),
                          (ROOT/"docs/V5_EXPLANATION_COVERAGE.md", render(rows))):
        if args.write:
            path.write_text(encoded, encoding="utf8")
        elif path.read_text(encoding="utf8") != encoded:
            raise ValueError("Explanation coverage changed")
    print("28 explanation inventory rows verified")
