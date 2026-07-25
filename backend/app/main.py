from fastapi import FastAPI
from pydantic import BaseModel

from ai.diseases.heart_disease import HeartDiseaseModel
from ai.diseases.diabetes import DiabetesModel
from ai.diseases.chronic_kidney_disease import ChronicKidneyDiseaseModel
from ai.diseases.pneumonia import PneumoniaModel
from ai.diseases.stroke_risk import StrokeRiskModel
from ai.diseases.sepsis import SepsisModel
from ai.diseases.liver_disease import LiverDiseaseModel

app = FastAPI(title="MedTwinAI MVP", version="0.1.0")
heart_model = HeartDiseaseModel()
diabetes_model = DiabetesModel()
ckd_model = ChronicKidneyDiseaseModel()
pneumonia_model = PneumoniaModel()
stroke_model = StrokeRiskModel()
sepsis_model = SepsisModel()
liver_model = LiverDiseaseModel()


class HeartDiseaseInput(BaseModel):
    age: int
    bmi: float
    systolic_bp: int
    cholesterol: int
    glucose: int
    smoking: int
    exercise: int
    family_history: int


class DiabetesInput(BaseModel):
    glucose: int
    bmi: float
    age: int
    blood_pressure: int
    insulin: int
    pregnancies: int


class CKDInput(BaseModel):
    age: int
    bmi: float
    systolic_bp: int
    creatinine: float
    egfr: int
    albuminuria: int
    diabetes: int
    hypertension: int


class PneumoniaInput(BaseModel):
    age: int
    fever: int
    cough: int
    shortness_of_breath: int
    oxygen_saturation: int
    chest_pain: int
    smoking: int
    immunocompromised: int


class StrokeInput(BaseModel):
    age: int
    bmi: float
    systolic_bp: int
    smoking: int
    diabetes: int
    heart_disease: int
    exercise: int
    family_history: int


class SepsisInput(BaseModel):
    age: int
    temperature: float
    heart_rate: int
    respiratory_rate: int
    wbc_count: float
    oxygen_saturation: int
    sepsis_history: int


class LiverDiseaseInput(BaseModel):
    age: int
    bmi: float
    alcohol_use: int
    viral_hepatitis: int
    bilirubin: float
    ast: int
    alt: int
    fatty_liver: int


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "MedTwinAI"}


@app.post("/predict/heart-disease")
def predict_heart_disease(payload: HeartDiseaseInput):
    result = heart_model.predict(payload.dict())
    return {
        "disease": "Heart Disease",
        "prediction": result.prediction,
        "confidence": result.confidence,
        "explanation": result.explanation,
        "top_contributors": result.top_contributors,
        "recommendation": result.recommendation,
    }


@app.post("/predict/diabetes")
def predict_diabetes(payload: DiabetesInput):
    result = diabetes_model.predict(payload.dict())
    return {
        "disease": "Diabetes",
        "prediction": result.prediction,
        "confidence": result.confidence,
        "explanation": result.explanation,
        "top_contributors": result.top_contributors,
        "recommendation": result.recommendation,
    }


@app.post("/predict/chronic-kidney-disease")
def predict_ckd(payload: CKDInput):
    result = ckd_model.predict(payload.dict())
    return {
        "disease": "Chronic Kidney Disease",
        "prediction": result.prediction,
        "confidence": result.confidence,
        "explanation": result.explanation,
        "top_contributors": result.top_contributors,
        "recommendation": result.recommendation,
    }


@app.post("/predict/pneumonia")
def predict_pneumonia(payload: PneumoniaInput):
    result = pneumonia_model.predict(payload.dict())
    return {
        "disease": "Pneumonia",
        "prediction": result.prediction,
        "confidence": result.confidence,
        "explanation": result.explanation,
        "top_contributors": result.top_contributors,
        "recommendation": result.recommendation,
    }


@app.post("/predict/stroke-risk")
def predict_stroke(payload: StrokeInput):
    result = stroke_model.predict(payload.dict())
    return {
        "disease": "Stroke Risk",
        "prediction": result.prediction,
        "confidence": result.confidence,
        "explanation": result.explanation,
        "top_contributors": result.top_contributors,
        "recommendation": result.recommendation,
    }


@app.post("/predict/sepsis")
def predict_sepsis(payload: SepsisInput):
    result = sepsis_model.predict(payload.dict())
    return {
        "disease": "Sepsis",
        "prediction": result.prediction,
        "confidence": result.confidence,
        "explanation": result.explanation,
        "top_contributors": result.top_contributors,
        "recommendation": result.recommendation,
    }


@app.post("/predict/liver-disease")
def predict_liver_disease(payload: LiverDiseaseInput):
    result = liver_model.predict(payload.dict())
    return {
        "disease": "Liver Disease",
        "prediction": result.prediction,
        "confidence": result.confidence,
        "explanation": result.explanation,
        "top_contributors": result.top_contributors,
        "recommendation": result.recommendation,
    }
