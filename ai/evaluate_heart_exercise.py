"""Compare exercise-test measurements with the existing tabular research benchmark."""

import json

import numpy as np

from ai.train_heart_benchmark import (
    CATEGORICAL, FEATURES, MODELS, NUMERIC, SITES,
    build_pipeline, evaluate, exclude_training_matches, load_site,
)

EXERCISE = ["thalach", "exang", "oldpeak"]
COMBINED = FEATURES + EXERCISE


def exercise_available(frame):
    return (
        frame[EXERCISE].notna().all(axis=1)
        & frame["thalach"].gt(0)
        & frame["exang"].isin([0, 1])
    ).to_numpy()


def predict_with_fallback(frame, baseline, combined):
    available = exercise_available(frame)
    base = baseline.predict_proba(frame[FEATURES])[:, 1]
    routed = base.copy()
    if available.any():
        routed[available] = combined.predict_proba(frame.loc[available, COMBINED])[:, 1]
    return base, routed, available


def main():
    train, source = load_site("cleveland", COMBINED)
    if train.duplicated(FEATURES).any():
        raise ValueError("Baseline feature duplicates require explicit overlap handling.")
    complete = train.loc[exercise_available(train)]
    baseline = build_pipeline().fit(train[FEATURES], train["target"])
    combined = build_pipeline(NUMERIC + ["thalach", "oldpeak"], CATEGORICAL + ["exang"])
    combined.fit(complete[COMBINED], complete["target"])

    report = {
        "baseline_inputs": FEATURES,
        "added_inputs": EXERCISE,
        "training": {**source, "baseline_rows": len(train), "combined_rows": len(complete)},
        "fallback": "Use the tabular baseline whenever any exercise input is missing or invalid.",
        "site_holdouts": {},
    }
    for site in SITES[1:]:
        frame, source = load_site(site, COMBINED)
        frame, excluded = exclude_training_matches(frame, train)
        base, routed, available = predict_with_fallback(frame, baseline, combined)
        masked = frame.assign(**{name: np.nan for name in EXERCISE})
        _, masked_routed, masked_available = predict_with_fallback(masked, baseline, combined)
        np.testing.assert_array_equal(routed[~available], base[~available])
        np.testing.assert_array_equal(masked_routed, base)
        assert not masked_available.any()
        report["site_holdouts"][site] = {
            **source,
            "exact_training_feature_matches_excluded": excluded,
            "exercise_rows": int(available.sum()),
            "fallback_rows": int((~available).sum()),
            "baseline_all": evaluate(frame, base),
            "routed_all": evaluate(frame, routed),
            "baseline_with_exercise_available": evaluate(frame.loc[available], base[available]),
            "combined_with_exercise_available": evaluate(frame.loc[available], routed[available]),
        }
    (MODELS / "heart_exercise_benchmark_metrics.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
