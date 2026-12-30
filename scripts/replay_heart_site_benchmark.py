"""Replay the pinned heart artifact on official UCI site holdouts. No fitting."""
import argparse
import json
from pathlib import Path

from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score, roc_auc_score)

from ai.diseases.models import HeartDiseaseModel
from ai.train_heart_benchmark import FEATURES, exclude_training_matches, load_site


def main(source_dir=None, output=None):
    source_dir = Path(source_dir) if source_dir else None
    training, source = load_site("cleveland", local=source_dir / "processed.cleveland.data" if source_dir else None)
    model = HeartDiseaseModel()
    if model.feature_names != FEATURES:
        raise RuntimeError("heart_feature_contract_mismatch")
    results = []
    for site in ("hungarian", "switzerland", "va"):
        frame, provenance = load_site(site, local=source_dir / f"processed.{site}.data" if source_dir else None)
        held_out, excluded = exclude_training_matches(frame, training.drop_duplicates(subset=FEATURES))
        truth = held_out["target"]
        scores = model.model.predict_proba(held_out[FEATURES])[:, 1]
        prediction = scores >= model.threshold
        tn, fp, fn, tp = confusion_matrix(truth, prediction, labels=[0, 1]).ravel().tolist()
        results.append({
            "site": site, "source": provenance, "rows": len(held_out),
            "excluded_matching_rows": excluded,
            "accuracy": accuracy_score(truth, prediction), "precision": precision_score(truth, prediction, zero_division=0),
            "sensitivity": tp / (tp + fn), "specificity": tn / (tn + fp),
            "f1": f1_score(truth, prediction, zero_division=0),
            "auroc": roc_auc_score(truth, scores), "auprc_average_precision": average_precision_score(truth, scores),
            "brier": brier_score_loss(truth, scores), "confusion_matrix": [[tn, fp], [fn, tp]],
        })
    text = json.dumps({"training_reference": source, "threshold": model.threshold, "sites": results}, indent=2)
    if output:
        Path(output).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    main(args.source_dir, args.output)
