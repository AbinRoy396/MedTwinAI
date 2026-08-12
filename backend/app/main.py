from datetime import datetime, timezone
from typing import Annotated, Any, Dict, List, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import get_settings

from ai.diseases.heart_disease import HeartDiseaseModel
from ai.diseases.diabetes import DiabetesModel
from ai.diseases.chronic_kidney_disease import ChronicKidneyDiseaseModel
from ai.diseases.pneumonia import PneumoniaModel
from ai.diseases.stroke_risk import StrokeRiskModel
from ai.diseases.sepsis import SepsisModel
from ai.diseases.liver_disease import LiverDiseaseModel

from ai.imaging.ecg.ecg_model import ECGModel, ECGAnalysisResult
from ai.imaging.chest_xray.chest_xray_model import ChestXrayModel, ChestXrayAnalysisResult
from ai.imaging.multimodal.fusion_model import MultimodalFusionModel, FusionResult
from ai.imaging.reports.report_summarizer import ReportSummarizer, ECGReportSummarizer, RadiologyReportSummarizer, SummarizationResult
from ai.imaging.explainability.explainer import ModelExplainer, MultimodalExplainer, ExplanationResult

app = FastAPI(
    title="MedTwinAI MVP",
    version="0.2.0",
    description="Prototype clinical decision-support API. Outputs are not a diagnosis and require clinician review.",
)
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


Age = Annotated[int, Field(ge=0, le=120, description="Age in years (0–120).")]
BMI = Annotated[float, Field(ge=10, le=80, description="Body mass index (10–80).")]
BloodPressure = Annotated[int, Field(ge=40, le=300, description="Blood pressure in mmHg (40–300).")]
Glucose = Annotated[int, Field(ge=20, le=1000, description="Glucose measurement (20–1000).")]
BinaryIndicator = Annotated[int, Field(ge=0, le=1, description="Binary indicator: 0 = no, 1 = yes.")]
OxygenSaturation = Annotated[int, Field(ge=50, le=100, description="Oxygen saturation percentage (50–100).")]


class PatientLinkedInput(BaseModel):
    patient_id: str | None = Field(default=None, description="Optional ID from POST /patients for a demo digital-twin timeline.")


class HeartDiseaseInput(PatientLinkedInput):
    age: Age; bmi: BMI; systolic_bp: BloodPressure
    cholesterol: Annotated[int, Field(ge=50, le=600)]
    glucose: Glucose; smoking: BinaryIndicator; exercise: BinaryIndicator; family_history: BinaryIndicator


class DiabetesInput(PatientLinkedInput):
    glucose: Glucose; bmi: BMI; age: Age; blood_pressure: BloodPressure
    insulin: Annotated[int, Field(ge=0, le=2000)]
    pregnancies: Annotated[int, Field(ge=0, le=30)]


class CKDInput(PatientLinkedInput):
    age: Age; bmi: BMI; systolic_bp: BloodPressure
    creatinine: Annotated[float, Field(ge=0.1, le=30)]
    egfr: Annotated[int, Field(ge=0, le=200)]
    albuminuria: BinaryIndicator; diabetes: BinaryIndicator; hypertension: BinaryIndicator


class PneumoniaInput(PatientLinkedInput):
    age: Age; fever: BinaryIndicator; cough: BinaryIndicator; shortness_of_breath: BinaryIndicator
    oxygen_saturation: OxygenSaturation; chest_pain: BinaryIndicator; smoking: BinaryIndicator
    immunocompromised: BinaryIndicator


class StrokeInput(PatientLinkedInput):
    age: Age; bmi: BMI; systolic_bp: BloodPressure; smoking: BinaryIndicator; diabetes: BinaryIndicator
    heart_disease: BinaryIndicator; exercise: BinaryIndicator; family_history: BinaryIndicator


class SepsisInput(PatientLinkedInput):
    age: Age; temperature: Annotated[float, Field(ge=30, le=45)]
    heart_rate: Annotated[int, Field(ge=20, le=300)]
    respiratory_rate: Annotated[int, Field(ge=5, le=80)]
    wbc_count: Annotated[float, Field(ge=0.1, le=200)]
    oxygen_saturation: OxygenSaturation; sepsis_history: BinaryIndicator


class LiverDiseaseInput(PatientLinkedInput):
    age: Age; bmi: BMI; alcohol_use: BinaryIndicator; viral_hepatitis: BinaryIndicator
    bilirubin: Annotated[float, Field(ge=0.1, le=100)]
    ast: Annotated[int, Field(ge=1, le=10000)]
    alt: Annotated[int, Field(ge=1, le=10000)]
    fatty_liver: BinaryIndicator


class ECGInput(PatientLinkedInput):
    ecg_signal: List[List[float]] = Field(
        description="12-lead ECG signal as list of 12 lists, each with 1000 samples (10 seconds at 100Hz)"
    )
    sampling_rate: int = Field(default=100, description="Sampling rate in Hz")


class ChestXrayInput(PatientLinkedInput):
    image_base64: str = Field(description="Base64 encoded chest X-ray image (PNG/JPEG)")
    view: str = Field(default="PA", description="X-ray view: PA, AP, or LATERAL")


class MultimodalInput(PatientLinkedInput):
    tabular_data: Dict[str, float] = Field(description="Clinical tabular features")
    ecg_signal: List[List[float]] | None = Field(default=None, description="Optional 12-lead ECG signal")
    image_base64: str | None = Field(default=None, description="Optional base64 encoded chest X-ray image")


class ReportSummarizationInput(BaseModel):
    report_text: str = Field(min_length=10, max_length=50000, description="Full medical report text")
    report_type: str = Field(default="general", description="Report type: general, ecg, chest_xray")


class ExplainabilityInput(BaseModel):
    model_type: str = Field(description="Model type: tabular, ecg, chest_xray, multimodal")
    instance_data: Dict[str, Any] = Field(description="Input instance to explain")
    method: str = Field(default="auto", description="Explanation method: shap, lime, auto")
    background_data: List[List[float]] | None = Field(default=None, description="Background data for SHAP/LIME")


class Contributor(BaseModel):
    feature: str
    value: float


class TopPrediction(BaseModel):
    condition: str
    probability: float


class ImagingAnalysisResult(BaseModel):
    predictions: Dict[str, float]
    top_predictions: List[TopPrediction]
    risk_level: str
    confidence: float
    explanation: str
    contributors: List[Contributor]
    recommendation: str
    model_version: str = "1.0"


class Condition(BaseModel):
    id: str
    name: str
    endpoint: str
    input_fields: List[str]
    example: Dict[str, Any]


class PredictionDetails(BaseModel):
    label: str = Field(description="Model risk category.")
    confidence_percent: int = Field(ge=0, le=100, description="Model confidence, not diagnostic certainty.")


class TrustSummary(BaseModel):
    score: int = Field(ge=0, le=100, description="A compact prototype trust indicator based on model confidence.")
    level: str
    summary: str
    disclaimer: str = "Prototype decision support only; this result is not a diagnosis and requires clinician review."


class ClinicianReview(BaseModel):
    status: Literal["pending", "accepted", "overridden", "needs_more_information"]
    required: bool = True
    summary: str
    reviewed_at: datetime | None = None
    clinician_id: str | None = None
    note: str | None = None


class ClinicianReviewInput(BaseModel):
    clinician_id: str = Field(min_length=1, max_length=100)
    decision: Literal["accepted", "overridden", "needs_more_information"]
    note: str | None = Field(default=None, max_length=500)


class PatientProfileInput(BaseModel):
    display_name: str = Field(min_length=1, max_length=100, description="Demo label only; do not use real patient-identifying data.")
    age: Age
    sex: Literal["female", "male", "intersex", "not_recorded"] = "not_recorded"
    notes: str | None = Field(default=None, max_length=500)


class PatientProfile(PatientProfileInput):
    patient_id: str
    created_at: datetime


class PatientTimeline(BaseModel):
    patient: PatientProfile
    predictions: List["PredictionResponse"]


class PredictionResponse(BaseModel):
    schema_version: str = "1.0"
    prediction_id: str = Field(description="Identifier for the in-memory prototype review workflow.")
    generated_at: datetime
    patient_id: str | None = None
    condition: Condition
    prediction: PredictionDetails
    trust: TrustSummary
    clinical_summary: str
    top_contributors: List[Contributor]
    recommendation: str
    clinician_review: ClinicianReview


heart_model = HeartDiseaseModel(); diabetes_model = DiabetesModel(); ckd_model = ChronicKidneyDiseaseModel()
pneumonia_model = PneumoniaModel(); stroke_model = StrokeRiskModel(); sepsis_model = SepsisModel(); liver_model = LiverDiseaseModel()

ecg_model = ECGModel()
cxr_model = ChestXrayModel()
fusion_model = MultimodalFusionModel()
report_summarizer = ReportSummarizer()
ecg_report_summarizer = ECGReportSummarizer()
radiology_report_summarizer = RadiologyReportSummarizer()

CONDITIONS = [
    Condition(id="heart-disease", name="Heart Disease", endpoint="/predict/heart-disease", input_fields=list(HeartDiseaseInput.model_fields), example={"age": 62, "bmi": 31.2, "systolic_bp": 158, "cholesterol": 245, "glucose": 160, "smoking": 1, "exercise": 0, "family_history": 1}),
    Condition(id="diabetes", name="Diabetes", endpoint="/predict/diabetes", input_fields=list(DiabetesInput.model_fields), example={"glucose": 148, "bmi": 33.6, "age": 50, "blood_pressure": 72, "insulin": 0, "pregnancies": 6}),
    Condition(id="chronic-kidney-disease", name="Chronic Kidney Disease", endpoint="/predict/chronic-kidney-disease", input_fields=list(CKDInput.model_fields), example={"age": 62, "bmi": 31.2, "systolic_bp": 158, "creatinine": 1.4, "egfr": 58, "albuminuria": 1, "diabetes": 1, "hypertension": 1}),
    Condition(id="pneumonia", name="Pneumonia", endpoint="/predict/pneumonia", input_fields=list(PneumoniaInput.model_fields), example={"age": 68, "fever": 1, "cough": 1, "shortness_of_breath": 1, "oxygen_saturation": 92, "chest_pain": 1, "smoking": 1, "immunocompromised": 0}),
    Condition(id="stroke-risk", name="Stroke Risk", endpoint="/predict/stroke-risk", input_fields=list(StrokeInput.model_fields), example={"age": 68, "bmi": 31.2, "systolic_bp": 165, "smoking": 1, "diabetes": 1, "heart_disease": 1, "exercise": 0, "family_history": 1}),
    Condition(id="sepsis", name="Sepsis", endpoint="/predict/sepsis", input_fields=list(SepsisInput.model_fields), example={"age": 68, "temperature": 38.2, "heart_rate": 118, "respiratory_rate": 28, "wbc_count": 16.8, "oxygen_saturation": 88, "sepsis_history": 1}),
    Condition(id="liver-disease", name="Liver Disease", endpoint="/predict/liver-disease", input_fields=list(LiverDiseaseInput.model_fields), example={"age": 62, "bmi": 31.2, "alcohol_use": 1, "viral_hepatitis": 0, "bilirubin": 1.8, "ast": 92, "alt": 74, "fatty_liver": 1}),
]
CONDITION_BY_ID = {condition.id: condition for condition in CONDITIONS}
PREDICTIONS: Dict[str, PredictionResponse] = {}
PATIENTS: Dict[str, PatientProfile] = {}
PATIENT_TIMELINES: Dict[str, List[str]] = {}


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "MedTwinAI", "schema_version": "1.0"}


@app.get("/conditions", response_model=List[Condition], tags=["catalog"])
def list_conditions():
    """List every supported condition, endpoint, accepted fields, and a runnable example."""
    return CONDITIONS


@app.post("/patients", response_model=PatientProfile, status_code=201, tags=["digital twin"])
def create_patient(payload: PatientProfileInput):
    """Create a non-persistent, demo-only patient profile for grouping predictions."""
    patient = PatientProfile(
        patient_id=str(uuid4()),
        created_at=datetime.now(timezone.utc),
        **payload.model_dump(),
    )
    PATIENTS[patient.patient_id] = patient
    PATIENT_TIMELINES[patient.patient_id] = []
    return patient


@app.get("/patients/{patient_id}", response_model=PatientTimeline, tags=["digital twin"])
def get_patient_timeline(patient_id: str):
    patient = PATIENTS.get(patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Demo patient not found or the prototype API was restarted.")
    prediction_ids = PATIENT_TIMELINES[patient_id]
    return PatientTimeline(patient=patient, predictions=[PREDICTIONS[item] for item in prediction_ids])


def create_prediction_response(condition_id: str, result: Any, patient_id: str | None = None) -> PredictionResponse:
    if patient_id is not None and patient_id not in PATIENTS:
        raise HTTPException(status_code=404, detail="Demo patient not found or the prototype API was restarted.")
    confidence = result.confidence
    level = "High" if confidence >= 80 else "Moderate" if confidence >= 60 else "Low"
    prediction = PredictionResponse(
        prediction_id=str(uuid4()),
        generated_at=datetime.now(timezone.utc),
        patient_id=patient_id,
        condition=CONDITION_BY_ID[condition_id],
        prediction=PredictionDetails(label=result.prediction, confidence_percent=confidence),
        trust=TrustSummary(
            score=confidence,
            level=level,
            summary=f"{level} trust signal: the prototype model was {confidence}% confident in its assigned risk category.",
        ),
        clinical_summary=result.explanation,
        top_contributors=result.top_contributors,
        recommendation=result.recommendation,
        clinician_review=ClinicianReview(
            status="pending",
            summary="A clinician must review this prototype result before it is used in a care decision.",
        ),
    )
    PREDICTIONS[prediction.prediction_id] = prediction
    if patient_id is not None:
        PATIENT_TIMELINES[patient_id].append(prediction.prediction_id)
    return prediction


@app.post("/predictions/{prediction_id}/clinician-review", response_model=PredictionResponse, tags=["clinical review"])
def record_clinician_review(prediction_id: str, payload: ClinicianReviewInput):
    """Record a clinician's review of a prediction during the active API process.

    This is deliberately in-memory for the MVP and is not an audit-grade clinical record.
    """
    prediction = PREDICTIONS.get(prediction_id)
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found or the prototype API was restarted.")

    prediction.clinician_review = ClinicianReview(
        status=payload.decision,
        summary=f"Clinician review recorded as '{payload.decision}'.",
        reviewed_at=datetime.now(timezone.utc),
        clinician_id=payload.clinician_id,
        note=payload.note,
    )
    return prediction


@app.post("/predict/heart-disease", response_model=PredictionResponse, tags=["predictions"])
def predict_heart_disease(payload: HeartDiseaseInput): return create_prediction_response("heart-disease", heart_model.predict(payload.model_dump()), payload.patient_id)

@app.post("/predict/diabetes", response_model=PredictionResponse, tags=["predictions"])
def predict_diabetes(payload: DiabetesInput): return create_prediction_response("diabetes", diabetes_model.predict(payload.model_dump()), payload.patient_id)

@app.post("/predict/chronic-kidney-disease", response_model=PredictionResponse, tags=["predictions"])
def predict_ckd(payload: CKDInput): return create_prediction_response("chronic-kidney-disease", ckd_model.predict(payload.model_dump()), payload.patient_id)

@app.post("/predict/pneumonia", response_model=PredictionResponse, tags=["predictions"])
def predict_pneumonia(payload: PneumoniaInput): return create_prediction_response("pneumonia", pneumonia_model.predict(payload.model_dump()), payload.patient_id)

@app.post("/predict/stroke-risk", response_model=PredictionResponse, tags=["predictions"])
def predict_stroke(payload: StrokeInput): return create_prediction_response("stroke-risk", stroke_model.predict(payload.model_dump()), payload.patient_id)

@app.post("/predict/sepsis", response_model=PredictionResponse, tags=["predictions"])
def predict_sepsis(payload: SepsisInput): return create_prediction_response("sepsis", sepsis_model.predict(payload.model_dump()), payload.patient_id)

@app.post("/predict/liver-disease", response_model=PredictionResponse, tags=["predictions"])
def predict_liver_disease(payload: LiverDiseaseInput): return create_prediction_response("liver-disease", liver_model.predict(payload.model_dump()), payload.patient_id)


@app.post("/analyze/ecg", response_model=ImagingAnalysisResult, tags=["medical imaging"])
def analyze_ecg(payload: ECGInput):
    """Analyze 12-lead ECG signal for cardiac abnormalities."""
    import numpy as np
    ecg_array = np.array(payload.ecg_signal, dtype=np.float32)
    if ecg_array.shape != (12, 1000):
        raise HTTPException(status_code=400, detail="ECG signal must be 12 leads x 1000 samples")
    result = ecg_model.predict(ecg_array)
    top_preds = [TopPrediction(condition=p["condition"], probability=p["probability"]) for p in result.top_predictions]
    contributors = [Contributor(feature=c["feature"], value=c["value"]) for c in result.contributors]
    return ImagingAnalysisResult(
        predictions=result.predictions,
        top_predictions=top_preds,
        risk_level=result.risk_level,
        confidence=result.confidence,
        explanation=result.explanation,
        contributors=contributors,
        recommendation=result.recommendation,
        model_version=result.model_version,
    )


@app.post("/analyze/chest-xray", response_model=ImagingAnalysisResult, tags=["medical imaging"])
def analyze_chest_xray(payload: ChestXrayInput):
    """Analyze chest X-ray image for pulmonary and cardiac findings."""
    import base64
    from PIL import Image
    import io
    try:
        image_data = base64.b64decode(payload.image_base64)
        image = Image.open(io.BytesIO(image_data)).convert('RGB')
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image data: {str(e)}")
    result = cxr_model.predict(image)
    top_preds = [TopPrediction(condition=p["condition"], probability=p["probability"]) for p in result.top_predictions]
    contributors = [Contributor(feature=c["feature"], value=c["value"]) for c in result.contributors]
    return ImagingAnalysisResult(
        predictions=result.predictions,
        top_predictions=top_preds,
        risk_level=result.risk_level,
        confidence=result.confidence,
        explanation=result.explanation,
        contributors=contributors,
        recommendation=result.recommendation,
        model_version=result.model_version,
    )


@app.post("/predict/multimodal", response_model=ImagingAnalysisResult, tags=["medical imaging"])
def predict_multimodal(payload: MultimodalInput):
    """Multimodal risk prediction combining tabular, ECG, and Chest X-ray data."""
    import numpy as np
    from PIL import Image
    import io
    import base64
    
    ecg_array = None
    if payload.ecg_signal is not None:
        ecg_array = np.array(payload.ecg_signal, dtype=np.float32)
        if ecg_array.shape != (12, 1000):
            raise HTTPException(status_code=400, detail="ECG signal must be 12 leads x 1000 samples")
    
    cxr_image = None
    if payload.image_base64 is not None:
        try:
            image_data = base64.b64decode(payload.image_base64)
            cxr_image = Image.open(io.BytesIO(image_data)).convert('RGB')
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid image data: {str(e)}")
    
    result = fusion_model.predict(
        tabular_data=payload.tabular_data,
        ecg_data=ecg_array,
        cxr_image=cxr_image,
    )
    top_preds = [TopPrediction(condition=result.prediction, probability=result.confidence / 100.0)]
    contributors = [Contributor(feature=c["feature"], value=c["importance"]) for c in result.top_contributors]
    return ImagingAnalysisResult(
        predictions={"multimodal_risk": result.confidence / 100.0},
        top_predictions=top_preds,
        risk_level=result.prediction,
        confidence=result.confidence,
        explanation=result.explanation,
        contributors=contributors,
        recommendation=result.recommendation,
        model_version=result.model_version,
    )


@app.post("/summarize/report", response_model=dict, tags=["medical imaging"])
def summarize_report(payload: ReportSummarizationInput):
    """Summarize medical report (radiology, ECG, or general clinical note)."""
    if payload.report_type == "ecg":
        result = ecg_report_summarizer.summarize(payload.report_text)
    elif payload.report_type == "chest_xray":
        result = radiology_report_summarizer.summarize(payload.report_text)
    else:
        result = report_summarizer.summarize(payload.report_text)
    
    return {
        "summary": result.summary,
        "key_findings": result.key_findings,
        "impressions": result.impressions,
        "recommendations": result.recommendations,
        "structured_data": result.structured_data,
        "confidence": result.confidence,
        "model_used": result.model_used,
    }


@app.post("/explain", response_model=dict, tags=["explainable AI"])
def explain_prediction(payload: ExplainabilityInput):
    """Generate explanation for a model prediction using SHAP or LIME."""
    import numpy as np
    
    instance = np.array([list(payload.instance_data.values())], dtype=np.float32)
    feature_names = list(payload.instance_data.keys())
    
    background = None
    if payload.background_data is not None:
        background = np.array(payload.background_data, dtype=np.float32)
    
    if payload.model_type == "tabular":
        explainer = ModelExplainer(
            model=heart_model,
            feature_names=feature_names,
            model_type="tabular",
            background_data=background,
        )
    elif payload.model_type == "multimodal":
        explainer = MultimodalExplainer(
            fusion_model=fusion_model.fusion_model,
            tabular_feature_names=feature_names,
            ecg_feature_dim=256,
            cxr_feature_dim=1024,
        )
        result = explainer.explain_modality_contributions(instance)
        return {
            "method": result.method,
            "modality_contributions": result.feature_importance,
            "local_explanation": result.local_explanation,
            "metadata": result.metadata,
        }
    else:
        return {"error": f"Model type {payload.model_type} not yet supported for explanations"}
    
    result = explainer.explain_instance(instance, method=payload.method)
    return {
        "method": result.method,
        "feature_importance": result.feature_importance,
        "local_explanation": result.local_explanation,
        "visualization_base64": result.visualization_base64,
        "metadata": result.metadata,
    }


@app.get("/imaging/conditions", tags=["medical imaging"])
def list_imaging_conditions():
    """List supported medical imaging analysis endpoints."""
    return [
        {
            "id": "ecg-analysis",
            "name": "12-Lead ECG Analysis",
            "endpoint": "/analyze/ecg",
            "description": "PTB-XL based multi-label ECG classification (NORM, MI, STTC, CD, HYP)",
            "input_format": "12 leads x 1000 samples (10s @ 100Hz)",
        },
        {
            "id": "chest-xray-analysis",
            "name": "Chest X-ray Analysis",
            "endpoint": "/analyze/chest-xray",
            "description": "CheXpert based multi-label CXR classification (7 pathologies)",
            "input_format": "Base64 encoded PNG/JPEG image",
        },
        {
            "id": "multimodal-fusion",
            "name": "Multimodal Risk Fusion",
            "endpoint": "/predict/multimodal",
            "description": "Combined tabular + ECG + CXR risk prediction",
            "input_format": "Tabular features + optional ECG + optional CXR",
        },
    ]
