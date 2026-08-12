from ai.prediction.risk_model import HeartDiseaseRiskModel


def test_trained_model_output():
    model = HeartDiseaseRiskModel()
    result = model.predict(
        {
            "age": 62,
            "bmi": 31.2,
            "systolic_bp": 158,
            "cholesterol": 245,
            "glucose": 160,
            "smoking": 1,
            "exercise": 0,
            "family_history": 1,
        }
    )

    assert result.prediction in {"Low Risk", "Moderate Risk", "High Risk"}
    assert 0 <= result.confidence <= 100
    assert result.recommendation
    assert result.explanation
    assert len(result.top_contributors) > 0
