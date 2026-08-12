from ai.diseases.heart_disease import HeartDiseaseModel
from ai.diseases.diabetes import DiabetesModel
from ai.diseases.chronic_kidney_disease import ChronicKidneyDiseaseModel
from ai.diseases.pneumonia import PneumoniaModel
from ai.diseases.stroke_risk import StrokeRiskModel
from ai.diseases.sepsis import SepsisModel
from ai.diseases.liver_disease import LiverDiseaseModel


def test_heart_disease_model():
    model = HeartDiseaseModel()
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
    assert result.prediction in {"Low Risk", "High Risk"}
    assert 0 <= result.confidence <= 100
    assert result.recommendation


def test_diabetes_model():
    model = DiabetesModel()
    result = model.predict(
        {
            "glucose": 148,
            "bmi": 33.6,
            "age": 50,
            "blood_pressure": 72,
            "insulin": 0,
            "pregnancies": 6,
        }
    )
    assert result.prediction in {"Low Risk", "High Risk"}
    assert 0 <= result.confidence <= 100
    assert result.recommendation


def test_ckd_model():
    model = ChronicKidneyDiseaseModel()
    result = model.predict(
        {
            "age": 62,
            "bmi": 31.2,
            "systolic_bp": 158,
            "creatinine": 1.4,
            "egfr": 58,
            "albuminuria": 1,
            "diabetes": 1,
            "hypertension": 1,
        }
    )
    assert result.prediction in {"Low Risk", "High Risk"}
    assert 0 <= result.confidence <= 100
    assert result.recommendation


def test_pneumonia_model():
    model = PneumoniaModel()
    result = model.predict(
        {
            "age": 68,
            "fever": 1,
            "cough": 1,
            "shortness_of_breath": 1,
            "oxygen_saturation": 92,
            "chest_pain": 1,
            "smoking": 1,
            "immunocompromised": 0,
        }
    )
    assert result.prediction in {"Low Risk", "High Risk"}
    assert 0 <= result.confidence <= 100
    assert result.recommendation


def test_stroke_model():
    model = StrokeRiskModel()
    result = model.predict(
        {
            "age": 68,
            "bmi": 31.2,
            "systolic_bp": 165,
            "smoking": 1,
            "diabetes": 1,
            "heart_disease": 1,
            "exercise": 0,
            "family_history": 1,
        }
    )
    assert result.prediction in {"Low Risk", "High Risk"}
    assert 0 <= result.confidence <= 100
    assert result.recommendation


def test_sepsis_model():
    model = SepsisModel()
    result = model.predict(
        {
            "age": 68,
            "temperature": 38.2,
            "heart_rate": 118,
            "respiratory_rate": 28,
            "wbc_count": 16.8,
            "oxygen_saturation": 88,
            "sepsis_history": 1,
        }
    )
    assert result.prediction in {"Low Risk", "High Risk"}
    assert 0 <= result.confidence <= 100
    assert result.recommendation


def test_liver_disease_model():
    model = LiverDiseaseModel()
    result = model.predict(
        {
            "age": 62,
            "bmi": 31.2,
            "alcohol_use": 1,
            "viral_hepatitis": 0,
            "bilirubin": 1.8,
            "ast": 92,
            "alt": 74,
            "fatty_liver": 1,
        }
    )
    assert result.prediction in {"Low Risk", "High Risk"}
    assert 0 <= result.confidence <= 100
    assert result.recommendation
