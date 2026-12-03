"""Evaluate research operating points and kidney feature sensitivity on fixed splits."""

from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split

from ai.train_public_diseases import (
    build_pipeline, diabetes, exclusion_counts, kidney, liver, select_threshold,
)


def audit(name, loader):
    frame, source, categorical = loader()
    features = frame.columns.drop("target").tolist()
    unique, _ = exclusion_counts(frame, features)
    train, test = train_test_split(unique, test_size=0.25, stratify=unique["target"], random_state=42)
    train_labels = train["target"].astype(int)
    test_labels = test["target"].astype(int)
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    variants = [("Existing feature set", features, False)]
    if name == "Kidney":
        variants.extend([("Age and blood pressure", ["age", "bp"], False), ("Missingness indicators only", features, True)])
    rows = []
    for variant, columns, missingness_only in variants:
        categories = [column for column in columns if column in categorical and not missingness_only]
        model = build_pipeline([column for column in columns if column not in categories], categories)
        train_input, test_input = train[columns], test[columns]
        if missingness_only:
            train_input, test_input = train_input.isna().astype(int), test_input.isna().astype(int)
        oof = cross_val_predict(model, train_input, train_labels, cv=folds, method="predict_proba")[:, 1]
        policies = [(variant, select_threshold(train_labels, oof))]
        if name == "Diabetes":
            fpr, tpr, thresholds = roc_curve(train_labels, oof, drop_intermediate=False)
            eligible = np.flatnonzero(tpr >= 0.80)
            best = min(eligible, key=lambda index: (fpr[index], -thresholds[index]))
            policies.append(("Training recall ≥80%", thresholds[best]))
        if name == "Liver":
            fpr, tpr, thresholds = roc_curve(train_labels, oof, drop_intermediate=False)
            eligible = np.flatnonzero(fpr <= 0.25)
            best = max(eligible, key=lambda index: (tpr[index], thresholds[index]))
            policies.append(("Training specificity ≥75%", thresholds[best]))
        scores = model.fit(train_input, train_labels).predict_proba(test_input)[:, 1]
        for policy, threshold in policies:
            tn, fp, fn, tp = confusion_matrix(test_labels, scores >= threshold, labels=[0, 1]).ravel()
            rows.append(
                f"| {name} | {policy} | {threshold:.3f} | {roc_auc_score(test_labels, scores):.3f} | "
                f"{tp / (tp + fn):.3f} | {tn / (tn + fp):.3f} | {fn} | {fp} |"
            )
    return rows, f"- {name} ({len(test)} evaluation rows), SHA-256 `{source['sha256']}`."


def main():
    rows = []
    sources = []
    for name, loader in [("Diabetes", diabetes), ("Liver", liver), ("Kidney", kidney)]:
        results, source = audit(name, loader)
        rows.extend(results)
        sources.append(source)
    output = Path(__file__).resolve().parents[1] / "docs/evaluation_reports/public_operating_point_audit.md"
    output.write_text(
        "# Public Disease Operating-Point Audit\n\n"
        "Thresholds were selected on training-only five-fold out-of-fold predictions. "
        "Each holdout uses the original benchmark's stratified split. The targets are exploratory "
        "and this audit reuses previously examined holdouts. Independent evaluation remains outstanding.\n\n"
        "| Model | Policy or feature set | Threshold | ROC-AUC | Recall | Specificity | Missed positives | False positives |\n"
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |\n"
        + "\n".join(rows)
        + "\n\nThe kidney comparisons show how much separation remains with minimal inputs or with missingness alone. "
        "The comparisons cannot establish whether measurements preceded diagnosis. "
        "The candidate thresholds are research comparisons; the application still uses its existing artifacts.\n\n"
        + "\n".join(sources)
        + "\n\nRun `python -m ai.audit_public_operating_points` from the repository root.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
