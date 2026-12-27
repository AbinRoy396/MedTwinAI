import numpy as np
import pandas as pd
import pytest
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler

from scripts.v5_diabetes_review import explain_linear, risk_curve
from scripts.v5_twin_learning import features


def test_analytic_contributions():
    train = pd.DataFrame({"a": [0., 1., 2., 3., 4., 5.], "b": [2., 2., 2., 2., 2., 2.]})
    model = make_pipeline(SimpleImputer(strategy="median"), RobustScaler(),
                          LogisticRegression()).fit(train, [0, 0, 0, 1, 1, 1])
    test = pd.DataFrame({"a": [np.nan, 5., 0.], "b": [2., 2., 2.]})
    base, values, err = explain_linear(model, train, test)
    assert err < 1e-10 and values[1, 0] > 0 > values[2, 0]
    assert np.allclose(values[:, 1], 0)
    assert np.allclose(base + values.sum(axis=1), model.decision_function(test))
    shifted, other, _ = explain_linear(model, train.iloc[:3], test)
    assert shifted != base and np.allclose(other.sum(axis=1)+shifted, values.sum(axis=1)+base)
    with pytest.raises(ValueError):
        explain_linear(model, train, test[["b", "a"]])
    model[-1].coef_[0, 0] = np.nan
    with pytest.raises(ValueError):
        explain_linear(model, train, test)


def test_risk_curve_accounts_for_every_outcome():
    y = np.arange(20) % 2
    p = np.full(20, .5)
    curve = risk_curve(y, p, p, np.arange(50, 70))
    assert [v["retained"] for v in curve] == [20, 19, 18, 16, 14]
    for r in curve:
        assert r["retained"] + r["withheld_positive"] + r["withheld_negative"] == len(y)
        assert r["retained"] == r["full_panel_correct"] + r["fp"] + r["fn"]
        assert r["subgroups"]["under60"]["withheld"] == 0
    with pytest.raises(ValueError):
        risk_curve(y, p*np.nan, p, np.arange(20))


def test_trajectory_features():
    t = np.arange(91)
    assert np.allclose(features(t, t), features(t+20, t+7))
    with pytest.raises(ValueError):
        features(t[::-1], t)
    with pytest.raises(ValueError):
        features(t, t*np.nan)


def test_saved_development_denominators():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[2] / "ai/evaluation/v5"
    result = json.loads((root / "diabetes_review.json").read_text())
    assert result["independent"] is False and result["promoted"] is False
    for model, rows in result["selective"].items():
        assert [r["target_percent"] for r in rows] == [100, 95, 90, 80, 70]
        assert rows[0]["fn"] == result[model]["fn"] and rows[0]["fp"] == result[model]["fp"]
        for r in rows:
            withheld = r["withheld_positive"] + r["withheld_negative"]
            assert sum(group["withheld"] for group in r["subgroups"].values()) == withheld
            assert r["retained"] + withheld == result["n"]
            assert r["retained"] == r["full_panel_correct"] + r["fp"] + r["fn"]
    twin = json.loads((root / "twin_recovery.json").read_text())
    assert twin["synthetic"] is True and twin["promoted"] is False
    for sample in twin["panels"].values():
        assert set(sample["trees"]) == {"7", "30", "60", "90", "180"}
        for h, m in sample["trees"].items():
            assert m["n"] == 1000 and m["mae"] < sample["persistence"][h]["mae"]
        assert min(m["coverage"] for m in sample["trees"].values()) < .90
