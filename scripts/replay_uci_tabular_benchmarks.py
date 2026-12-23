"""Replay fixed public tabular releases without fitting or changing artifacts."""
import argparse
import json
from pathlib import Path
from functools import partial

from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score, roc_auc_score)
from sklearn.model_selection import train_test_split

from ai.diseases.models import CKDModel, DiabetesModel, LiverDiseaseModel
from ai.model_artifacts import MODEL_ROOT
from ai.train_public_diseases import diabetes, exclusion_counts, kidney, liver


def benchmark(name, loader, model, expected):
    frame, source, _ = loader()
    if source["sha256"] != expected["dataset_version"]:
        raise ValueError(f"{name}: source checksum differs from the release")
    features = model.feature_names
    if features != expected["feature_names"]:
        raise ValueError(f"{name}: feature order differs from the release")
    unique, exclusions = exclusion_counts(frame, features)
    split = expected["split"]
    _, held_out = train_test_split(unique, test_size=split["test_fraction"], stratify=unique["target"],
                                  random_state=split["seed"])
    if len(held_out) != split["evaluation_rows"]:
        raise ValueError(f"{name}: holdout size differs from the release")
    actual = held_out["target"]
    scores = model.model.predict_proba(held_out[features])[:, 1]
    labels = scores >= model.threshold
    tn, fp, fn, tp = confusion_matrix(actual, labels, labels=[0, 1]).ravel().tolist()
    output = {"model": name, "source": source, "rows": len(held_out), "exclusions": exclusions,
              "accuracy": accuracy_score(actual, labels), "precision": precision_score(actual, labels, zero_division=0),
              "f1": f1_score(actual, labels, zero_division=0), "specificity": tn/(tn+fp), "sensitivity": tp/(tp+fn),
              "auroc": roc_auc_score(actual, scores), "auprc_average_precision": average_precision_score(actual, scores),
              "brier": brier_score_loss(actual, scores), "confusion_matrix": [[tn, fp], [fn, tp]]}
    if name == "ckd":
        output["missing_count_auroc_without_fitting"] = roc_auc_score(actual, held_out[features].isna().sum(axis=1))
    if name == "liver_disease":
        output["gender_code_confusion"] = {
            str(int(code)): confusion_matrix(actual[held_out["gender"] == code],
                                             labels[held_out["gender"] == code], labels=[0, 1]).tolist()
            for code in held_out["gender"].dropna().unique()
        }
    return output


def main(diabetes_path=None, ckd_path=None, liver_path=None, output=None):
    metrics = json.loads((MODEL_ROOT / "public_disease_metrics.json").read_text(encoding="utf-8"))
    results = [benchmark(name, partial(loader, local=Path(local)) if local else loader, model(), metrics[name])
        for name, loader, model, local in (
        ("diabetes", diabetes, DiabetesModel, diabetes_path), ("ckd", kidney, CKDModel, ckd_path),
        ("liver_disease", liver, LiverDiseaseModel, liver_path),
    )]
    text = json.dumps(results, indent=2)
    if output:
        Path(output).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diabetes", type=Path)
    parser.add_argument("--ckd", type=Path)
    parser.add_argument("--liver", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    main(args.diabetes, args.ckd, args.liver, args.output)
