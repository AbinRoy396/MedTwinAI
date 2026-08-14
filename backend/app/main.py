from datetime import datetime, timezone
from typing import Annotated, Any, Dict, List, Literal, Optional
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import get_settings

from ai.diseases.models import (
    HeartDiseaseModel, DiabetesModel, CKDModel,
    LiverDiseaseModel, PneumoniaModel, StrokeRiskModel, SepsisModel
)

from ai.imaging.ecg.ecg_model import ECGModel, ECGAnalysisResult
from ai.imaging.chest_xray.chest_xray_model import ChestXrayModel, ChestXrayAnalysisResult
from ai.imaging.multimodal.fusion_model import MultimodalFusionModel, FusionResult
from ai.imaging.reports.report_summarizer import ReportSummarizer, ECGReportSummarizer, RadiologyReportSummarizer, SummarizationResult
from ai.imaging.explainability.explainer import ModelExplainer, MultimodalExplainer, ExplanationResult

from ai.drugs.drug_database import (
    DRUG_DATABASE, DRUG_INTERACTIONS, DRUG_DISEASE_CONTRAINDICATIONS,
    RENAL_DOSING_GUIDELINES, HEPATIC_DOSING_GUIDELINES,
    Drug, DrugInteraction, DrugContraindication, AdverseDrugReaction, DrugDosing,
    InteractionSeverity, ContraindicationType
)

from ai.digital_twin.models import (
    DigitalTwinPatient, DigitalTwinTimeline, VitalSign, VitalType,
    ClinicalEvent, EventType, MedicationEvent, RiskTrajectoryPoint,
    WhatIfScenario, ClinicalSummary,
    create_digital_twin, get_digital_twin, update_patient_profile,
    DIGITAL_TWINS, WHAT_IF_SCENARIOS, CLINICAL_SUMMARIES
)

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


# Digital Twin API Models
class VitalSignInput(BaseModel):
    vital_type: str = Field(description="Type of vital sign (e.g., heart_rate, blood_pressure_systolic, glucose)")
    value: float = Field(description="Measured value")
    unit: str = Field(description="Unit of measurement")
    measured_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = Field(default="manual", description="Source: manual, device, lab, calculated")
    reference_range: Optional[str] = None
    notes: Optional[str] = None


class VitalSignOutput(BaseModel):
    vital_type: str
    value: float
    unit: str
    measured_at: datetime
    source: str
    reference_range: Optional[str] = None
    is_abnormal: bool = False
    notes: Optional[str] = None


class MedicationEventInput(BaseModel):
    drug_name: str
    dose: str
    route: str = "oral"
    frequency: str = "daily"
    event_type: str = Field(description="medication_start, medication_stop, medication_change")
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    indication: Optional[str] = None
    prescriber: Optional[str] = None
    notes: Optional[str] = None


class MedicationEventOutput(BaseModel):
    drug_name: str
    dose: str
    route: str
    frequency: str
    event_type: str
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    indication: Optional[str] = None
    prescriber: Optional[str] = None
    notes: Optional[str] = None


class ClinicalEventInput(BaseModel):
    event_type: str = Field(description="Type: vitals, lab_result, medication_start, medication_stop, diagnosis, hospitalization, procedure, prediction, drug_safety_check, clinical_note")
    title: str
    description: str = ""
    occurred_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = "manual"
    severity: str = "info"
    metadata: Dict[str, Any] = {}
    related_prediction_id: Optional[str] = None
    related_drug_safety_id: Optional[str] = None


class ClinicalEventOutput(BaseModel):
    event_id: str
    event_type: str
    title: str
    description: str
    occurred_at: datetime
    recorded_at: datetime
    source: str
    severity: str
    metadata: Dict[str, Any]
    related_prediction_id: Optional[str] = None
    related_drug_safety_id: Optional[str] = None


class RiskTrajectoryPointOutput(BaseModel):
    condition: str
    risk_score: float
    risk_category: str
    confidence: float
    timestamp: datetime
    prediction_id: Optional[str] = None
    key_contributors: Dict[str, float] = {}


class DigitalTwinPatientInput(BaseModel):
    display_name: str = Field(min_length=1, max_length=100)
    date_of_birth: Optional[datetime] = None
    sex: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=0, le=120)
    height_cm: Optional[float] = Field(default=None, ge=30, le=250)
    weight_kg: Optional[float] = Field(default=None, ge=1, le=300)
    primary_conditions: List[str] = []
    allergies: List[str] = []
    primary_care_provider: Optional[str] = None
    care_team: List[str] = []
    language: str = "en"
    timezone: str = "UTC"


class DigitalTwinPatientOutput(BaseModel):
    patient_id: str
    display_name: str
    date_of_birth: Optional[datetime] = None
    sex: Optional[str] = None
    age: Optional[int] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    primary_conditions: List[str]
    allergies: List[str]
    current_medications: List[MedicationEventOutput] = []
    primary_care_provider: Optional[str] = None
    care_team: List[str]
    language: str
    timezone: str
    created_at: datetime
    updated_at: datetime


class DigitalTwinTimelineOutput(BaseModel):
    patient: DigitalTwinPatientOutput
    vital_signs: List[VitalSignOutput] = []
    clinical_events: List[ClinicalEventOutput] = []
    risk_trajectories: Dict[str, List[RiskTrajectoryPointOutput]] = {}
    predictions_count: int = 0
    drug_safety_checks_count: int = 0
    last_updated: datetime


class WhatIfScenarioInput(BaseModel):
    name: str
    description: str = ""
    medication_changes: List[Dict[str, Any]] = []  # {"action": "add|remove|change", "drug": "...", "dose": "..."}
    vital_changes: List[Dict[str, Any]] = []  # {"vital_type": "...", "value": ...}
    condition_changes: List[str] = []


class WhatIfScenarioOutput(BaseModel):
    scenario_id: str
    name: str
    description: str
    created_at: datetime
    medication_changes: List[Dict[str, Any]]
    vital_changes: List[Dict[str, Any]]
    condition_changes: List[str]
    predicted_risk_changes: Dict[str, float] = {}
    drug_safety_impact: Optional[Dict[str, Any]] = None
    clinical_summary: Optional[str] = None


class ClinicalSummaryOutput(BaseModel):
    summary_id: str
    patient_id: str
    generated_at: datetime
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None
    overview: str
    active_issues: List[str]
    risk_summary: Dict[str, str]
    medication_review: str
    monitoring_recommendations: List[str]
    follow_up_actions: List[str]
    model_version: str
    confidence: float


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


heart_model = HeartDiseaseModel(); diabetes_model = DiabetesModel(); ckd_model = CKDModel()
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


# Enhanced Digital Twin Endpoints

def _convert_to_digital_twin(patient_id: str) -> DigitalTwinTimeline:
    """Convert legacy patient to enhanced digital twin if needed."""
    if patient_id in DIGITAL_TWINS:
        return DIGITAL_TWINS[patient_id]
    
    # Create from legacy patient
    legacy_patient = PATIENTS.get(patient_id)
    if not legacy_patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Calculate age from date of birth if not provided
    age = legacy_patient.age
    dt_patient = DigitalTwinPatient(
        patient_id=legacy_patient.patient_id,
        display_name=legacy_patient.display_name,
        age=age,
        sex=legacy_patient.sex,
        created_at=legacy_patient.created_at,
        updated_at=datetime.now(timezone.utc),
    )
    timeline = create_digital_twin(dt_patient)
    
    # Migrate existing predictions
    for pred_id in PATIENT_TIMELINES.get(patient_id, []):
        pred = PREDICTIONS.get(pred_id)
        if pred:
            timeline.add_prediction({
                "prediction_id": pred.prediction_id,
                "condition": pred.condition.id,
                "risk_category": pred.prediction.label,
                "confidence": pred.prediction.confidence_percent,
                "generated_at": pred.generated_at,
                "top_contributors": [{"feature": c.feature, "value": c.value} for c in pred.top_contributors],
                "explanation": pred.clinical_summary,
                "recommendation": pred.recommendation,
            })
    
    return timeline


@app.post("/digital-twin", response_model=DigitalTwinPatientOutput, status_code=201, tags=["digital twin"])
def create_digital_twin_endpoint(payload: DigitalTwinPatientInput):
    """Create an enhanced digital twin patient profile."""
    patient = DigitalTwinPatient(
        patient_id=str(uuid4()),
        display_name=payload.display_name,
        date_of_birth=payload.date_of_birth,
        sex=payload.sex,
        age=payload.age,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        primary_conditions=payload.primary_conditions,
        allergies=payload.allergies,
        primary_care_provider=payload.primary_care_provider,
        care_team=payload.care_team,
        language=payload.language,
        timezone=payload.timezone,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    create_digital_twin(patient)
    
    # Also create legacy patient for backwards compatibility
    legacy_patient = PatientProfile(
        patient_id=patient.patient_id,
        created_at=patient.created_at,
        display_name=patient.display_name,
        age=patient.age or 0,
        sex=patient.sex or "not_recorded",
        notes=None
    )
    PATIENTS[patient.patient_id] = legacy_patient
    PATIENT_TIMELINES[patient.patient_id] = []
    
    return DigitalTwinPatientOutput(
        patient_id=patient.patient_id,
        display_name=patient.display_name,
        date_of_birth=patient.date_of_birth,
        sex=patient.sex,
        age=patient.age,
        height_cm=patient.height_cm,
        weight_kg=patient.weight_kg,
        primary_conditions=patient.primary_conditions,
        allergies=patient.allergies,
        current_medications=[],
        primary_care_provider=patient.primary_care_provider,
        care_team=patient.care_team,
        language=patient.language,
        timezone=patient.timezone,
        created_at=patient.created_at,
        updated_at=patient.updated_at,
    )


@app.get("/digital-twin/{patient_id}", response_model=DigitalTwinTimelineOutput, tags=["digital twin"])
def get_digital_twin_timeline(patient_id: str):
    """Get the complete digital twin timeline with all longitudinal data."""
    timeline = _convert_to_digital_twin(patient_id)
    patient = timeline.patient
    
    # Convert vital signs
    vitals_output = [
        VitalSignOutput(
            vital_type=v.vital_type.value,
            value=v.value,
            unit=v.unit,
            measured_at=v.measured_at,
            source=v.source,
            reference_range=v.reference_range,
            is_abnormal=v.is_abnormal,
            notes=v.notes
        ) for v in timeline.vital_signs
    ]
    
    # Convert clinical events
    events_output = [
        ClinicalEventOutput(
            event_id=e.event_id,
            event_type=e.event_type.value,
            title=e.title,
            description=e.description,
            occurred_at=e.occurred_at,
            recorded_at=e.recorded_at,
            source=e.source,
            severity=e.severity,
            metadata=e.metadata,
            related_prediction_id=e.related_prediction_id,
            related_drug_safety_id=e.related_drug_safety_id
        ) for e in timeline.clinical_events
    ]
    
    # Convert risk trajectories
    risk_output = {}
    for condition, points in timeline.risk_trajectories.items():
        risk_output[condition] = [
            RiskTrajectoryPointOutput(
                condition=p.condition,
                risk_score=p.risk_score,
                risk_category=p.risk_category,
                confidence=p.confidence,
                timestamp=p.timestamp,
                prediction_id=p.prediction_id,
                key_contributors=p.key_contributors
            ) for p in points
        ]
    
    return DigitalTwinTimelineOutput(
        patient=DigitalTwinPatientOutput(
            patient_id=patient.patient_id,
            display_name=patient.display_name,
            date_of_birth=patient.date_of_birth,
            sex=patient.sex,
            age=patient.age,
            height_cm=patient.height_cm,
            weight_kg=patient.weight_kg,
            primary_conditions=patient.primary_conditions,
            allergies=patient.allergies,
            current_medications=[
                MedicationEventOutput(
                    drug_name=m.drug_name,
                    dose=m.dose,
                    route=m.route,
                    frequency=m.frequency,
                    event_type=m.event_type.value,
                    started_at=m.started_at,
                    stopped_at=m.stopped_at,
                    indication=m.indication,
                    prescriber=m.prescriber,
                    notes=m.notes
                ) for m in patient.current_medications
            ],
            primary_care_provider=patient.primary_care_provider,
            care_team=patient.care_team,
            language=patient.language,
            timezone=patient.timezone,
            created_at=patient.created_at,
            updated_at=patient.updated_at,
        ),
        vital_signs=vitals_output,
        clinical_events=events_output,
        risk_trajectories=risk_output,
        predictions_count=len(timeline.predictions),
        drug_safety_checks_count=len(timeline.drug_safety_checks),
        last_updated=patient.updated_at,
    )


@app.post("/digital-twin/{patient_id}/vitals", response_model=VitalSignOutput, tags=["digital twin"])
def add_vital_sign(patient_id: str, payload: VitalSignInput):
    """Add a vital sign / lab measurement to the digital twin."""
    timeline = _convert_to_digital_twin(patient_id)
    
    try:
        vital_type = VitalType(payload.vital_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown vital type: {payload.vital_type}")
    
    vital = VitalSign(
        vital_type=vital_type,
        value=payload.value,
        unit=payload.unit,
        measured_at=payload.measured_at,
        source=payload.source,
        reference_range=payload.reference_range,
        notes=payload.notes,
    )
    timeline.add_vital_sign(vital)
    
    # Add clinical event
    event = ClinicalEvent(
        event_type=EventType.VITALS,
        title=f"{vital_type.value.replace('_', ' ').title()}: {payload.value} {payload.unit}",
        description=f"Recorded via {payload.source}",
        occurred_at=payload.measured_at,
        source=payload.source,
        severity="info" if not vital.is_abnormal else "warning",
        metadata={"vital_type": vital_type.value, "value": payload.value, "unit": payload.unit}
    )
    timeline.add_event(event)
    
    patient = timeline.patient
    patient.updated_at = datetime.now(timezone.utc)
    
    return VitalSignOutput(
        vital_type=vital.vital_type.value,
        value=vital.value,
        unit=vital.unit,
        measured_at=vital.measured_at,
        source=vital.source,
        reference_range=vital.reference_range,
        is_abnormal=vital.is_abnormal,
        notes=vital.notes
    )


@app.post("/digital-twin/{patient_id}/medications", response_model=MedicationEventOutput, tags=["digital twin"])
def add_medication_event(patient_id: str, payload: MedicationEventInput):
    """Add a medication event (start/stop/change) to the digital twin."""
    timeline = _convert_to_digital_twin(patient_id)
    
    try:
        event_type = EventType(payload.event_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown event type: {payload.event_type}")
    
    med_event = MedicationEvent(
        drug_name=payload.drug_name,
        dose=payload.dose,
        route=payload.route,
        frequency=payload.frequency,
        event_type=event_type,
        started_at=payload.started_at,
        stopped_at=payload.stopped_at,
        indication=payload.indication,
        prescriber=payload.prescriber,
        notes=payload.notes,
    )
    
    # Update patient's medication list
    patient = timeline.patient
    if event_type == EventType.MEDICATION_START:
        patient.current_medications.append(med_event)
    elif event_type == EventType.MEDICATION_STOP:
        # Mark existing medication as stopped
        for m in patient.current_medications:
            if m.drug_name.lower() == payload.drug_name.lower() and m.stopped_at is None:
                m.stopped_at = payload.stopped_at or datetime.now(timezone.utc)
                m.event_type = EventType.MEDICATION_STOP
    elif event_type == EventType.MEDICATION_CHANGE:
        # Stop old, start new
        for m in patient.current_medications:
            if m.drug_name.lower() == payload.drug_name.lower() and m.stopped_at is None:
                m.stopped_at = datetime.now(timezone.utc)
                m.event_type = EventType.MEDICATION_STOP
        patient.current_medications.append(med_event)
    
    # Add clinical event
    event = ClinicalEvent(
        event_type=event_type,
        title=f"Medication {event_type.value.replace('medication_', '')}: {payload.drug_name} {payload.dose} {payload.route} {payload.frequency}",
        description=payload.indication or "",
        occurred_at=payload.started_at or datetime.now(timezone.utc),
        source="manual",
        severity="info",
        metadata={"drug": payload.drug_name, "dose": payload.dose, "route": payload.route, "frequency": payload.frequency}
    )
    timeline.add_event(event)
    
    patient.updated_at = datetime.now(timezone.utc)
    
    return MedicationEventOutput(
        drug_name=med_event.drug_name,
        dose=med_event.dose,
        route=med_event.route,
        frequency=med_event.frequency,
        event_type=med_event.event_type.value,
        started_at=med_event.started_at,
        stopped_at=med_event.stopped_at,
        indication=med_event.indication,
        prescriber=med_event.prescriber,
        notes=med_event.notes
    )


@app.post("/digital-twin/{patient_id}/events", response_model=ClinicalEventOutput, tags=["digital twin"])
def add_clinical_event(patient_id: str, payload: ClinicalEventInput):
    """Add a clinical event to the digital twin timeline."""
    timeline = _convert_to_digital_twin(patient_id)
    
    try:
        event_type = EventType(payload.event_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown event type: {payload.event_type}")
    
    event = ClinicalEvent(
        event_type=event_type,
        title=payload.title,
        description=payload.description,
        occurred_at=payload.occurred_at,
        source=payload.source,
        severity=payload.severity,
        metadata=payload.metadata,
        related_prediction_id=payload.related_prediction_id,
        related_drug_safety_id=payload.related_drug_safety_id,
    )
    timeline.add_event(event)
    
    patient = timeline.patient
    patient.updated_at = datetime.now(timezone.utc)
    
    return ClinicalEventOutput(
        event_id=event.event_id,
        event_type=event.event_type.value,
        title=event.title,
        description=event.description,
        occurred_at=event.occurred_at,
        recorded_at=event.recorded_at,
        source=event.source,
        severity=event.severity,
        metadata=event.metadata,
        related_prediction_id=event.related_prediction_id,
        related_drug_safety_id=event.related_drug_safety_id
    )


@app.get("/digital-twin/{patient_id}/risk-trajectory/{condition}", response_model=List[RiskTrajectoryPointOutput], tags=["digital twin"])
def get_risk_trajectory(patient_id: str, condition: str, limit: int = 20):
    """Get the risk trajectory for a specific condition."""
    timeline = _convert_to_digital_twin(patient_id)
    points = timeline.get_risk_trend(condition, limit)
    
    return [
        RiskTrajectoryPointOutput(
            condition=p.condition,
            risk_score=p.risk_score,
            risk_category=p.risk_category,
            confidence=p.confidence,
            timestamp=p.timestamp,
            prediction_id=p.prediction_id,
            key_contributors=p.key_contributors
        ) for p in points
    ]


@app.post("/digital-twin/{patient_id}/what-if", response_model=WhatIfScenarioOutput, tags=["digital twin"])
def simulate_what_if(patient_id: str, payload: WhatIfScenarioInput):
    """Run a what-if simulation for treatment changes."""
    timeline = _convert_to_digital_twin(patient_id)
    
    scenario = WhatIfScenario(
        name=payload.name,
        description=payload.description,
        medication_changes=payload.medication_changes,
        vital_changes=payload.vital_changes,
        condition_changes=payload.condition_changes,
    )
    
    # Simulate risk changes (simplified - in production would use actual models)
    risk_changes = {}
    for condition, trajectory in timeline.risk_trajectories.items():
        if trajectory:
            current_risk = trajectory[-1].risk_score
            # Simple heuristic: adding statin/ACEi reduces CV risk by ~15%
            # Adding metformin reduces diabetes risk by ~20%
            # Stopping harmful meds reduces risk
            delta = 0.0
            for change in payload.medication_changes:
                action = change.get("action", "")
                drug = change.get("drug", "").lower()
                if action == "add":
                    if drug in ["atorvastatin", "simvastatin", "rosuvastatin"] and condition in ["heart-disease", "stroke-risk"]:
                        delta -= 0.15
                    elif drug in ["lisinopril", "ramipril", "enalapril"] and condition in ["heart-disease", "chronic-kidney-disease"]:
                        delta -= 0.10
                    elif drug == "metformin" and condition == "diabetes":
                        delta -= 0.20
                    elif drug in ["empagliflozin", "dapagliflozin"] and condition in ["diabetes", "heart-disease", "chronic-kidney-disease"]:
                        delta -= 0.15
                elif action == "remove":
                    if drug in ["warfarin"] and condition in ["heart-disease"]:
                        delta += 0.10  # Removing anticoagulation increases stroke risk
            
            new_risk = max(0.0, min(1.0, current_risk + delta))
            risk_changes[condition] = round(new_risk - current_risk, 3)
    
    scenario.predicted_risk_changes = risk_changes
    
    # Drug safety impact
    if payload.medication_changes:
        new_meds = [c.get("drug", "") for c in payload.medication_changes if c.get("action") == "add"]
        current_meds = [m.drug_name for m in timeline.patient.current_medications if m.stopped_at is None]
        all_meds = current_meds + new_meds
        
        if len(all_meds) >= 2:
            safety_input = ComprehensiveSafetyCheckInput(
                drugs=all_meds,
                conditions=timeline.patient.primary_conditions,
                egfr=None,
                hepatic_impairment=None,
                age=timeline.patient.age
            )
            scenario.drug_safety_impact = comprehensive_drug_safety_check(safety_input)
        elif len(all_meds) == 1:
            # Single drug - just check contraindications and dosing
            drug_name = all_meds[0]
            contra_result = check_drug_contraindications(DrugDiseaseCheckInput(
                drug=drug_name, conditions=timeline.patient.primary_conditions
            ))
            dose_result = calculate_dosage_adjustment(DosageAdjustmentInput(
                drug=drug_name,
                egfr=None,
                hepatic_impairment=None,
                age=timeline.patient.age
            ))
            scenario.drug_safety_impact = {
                "safety_level": "Safe" if contra_result.absolute_count == 0 else "High Risk",
                "drugs_analyzed": all_meds,
                "contraindications": [{"drug": drug_name, "result": contra_result.model_dump()}],
                "dosing_adjustments": [dose_result.model_dump()],
            }
    
    # Generate clinical summary
    summary_parts = []
    if risk_changes:
        for cond, delta in risk_changes.items():
            direction = "decrease" if delta < 0 else "increase"
            summary_parts.append(f"{cond}: predicted {abs(delta)*100:.0f}% {direction} in risk")
    scenario.clinical_summary = "; ".join(summary_parts) if summary_parts else "No significant risk changes predicted."
    
    WHAT_IF_SCENARIOS[scenario.scenario_id] = scenario
    
    return WhatIfScenarioOutput(
        scenario_id=scenario.scenario_id,
        name=scenario.name,
        description=scenario.description,
        created_at=scenario.created_at,
        medication_changes=scenario.medication_changes,
        vital_changes=scenario.vital_changes,
        condition_changes=scenario.condition_changes,
        predicted_risk_changes=scenario.predicted_risk_changes,
        drug_safety_impact=scenario.drug_safety_impact,
        clinical_summary=scenario.clinical_summary
    )


@app.get("/digital-twin/{patient_id}/summary", response_model=ClinicalSummaryOutput, tags=["digital twin"])
def generate_clinical_summary(patient_id: str, days_back: int = 90):
    """Generate an AI clinical summary for the digital twin."""
    timeline = _convert_to_digital_twin(patient_id)
    patient = timeline.patient
    
    # Calculate period
    period_end = datetime.now(timezone.utc)
    from datetime import timedelta
    period_start = period_end - timedelta(days=days_back) if days_back > 0 else None
    
    # Filter recent events
    recent_events = [
        e for e in timeline.clinical_events
        if e.occurred_at >= (period_start or datetime.min)
    ]
    recent_predictions = [
        p for p in timeline.predictions
        if p.get("generated_at", datetime.min) >= (period_start or datetime.min)
    ]
    recent_safety = [
        s for s in timeline.drug_safety_checks
    ]
    
    # Active issues
    active_issues = list(patient.primary_conditions)
    
    # Risk summary
    risk_summary = {}
    for condition, trajectory in timeline.risk_trajectories.items():
        if trajectory:
            latest = trajectory[-1]
            risk_summary[condition] = latest.risk_category
    
    # Medication review
    active_meds = patient.current_medications
    med_review = f"Currently on {len(active_meds)} medications: " + ", ".join([
        f"{m.drug_name} {m.dose} {m.route} {m.frequency}" for m in active_meds
    ]) if active_meds else "No active medications."
    
    # Monitoring recommendations
    monitoring = []
    for med in active_meds:
        drug = _find_drug(med.drug_name)
        if drug:
            if drug.generic_name == "warfarin":
                monitoring.append("INR monitoring (target 2-3)")
            elif drug.generic_name == "metformin":
                monitoring.append("Renal function (eGFR) and B12 levels")
            elif drug.generic_name == "lisinopril":
                monitoring.append("Renal function, potassium, blood pressure")
            elif drug.generic_name == "atorvastatin":
                monitoring.append("LFTs and CK if myalgia")
            elif drug.generic_name == "furosemide":
                monitoring.append("Electrolytes, renal function, volume status")
    
    # Add condition-specific monitoring
    for condition in patient.primary_conditions:
        if "diabetes" in condition.lower():
            monitoring.append("HbA1c every 3-6 months")
        if "hypertension" in condition.lower() or "heart" in condition.lower():
            monitoring.append("Blood pressure monitoring")
        if "kidney" in condition.lower():
            monitoring.append("eGFR and albuminuria monitoring")
    
    # Follow-up actions
    follow_up = []
    high_risk_conditions = [c for c, r in risk_summary.items() if r in ["High Risk", "Very High Risk"]]
    if high_risk_conditions:
        follow_up.append(f"Urgent review for high-risk conditions: {', '.join(high_risk_conditions)}")
    
    if recent_safety:
        last_safety = recent_safety[-1]
        if last_safety.get("safety_level") in ["High Risk", "Contraindicated"]:
            follow_up.append("Review drug safety alerts from last safety check")
    
    # Overview narrative
    overview = f"{patient.display_name}, {patient.age or 'unknown'}yo {patient.sex or 'patient'} with {len(patient.primary_conditions)} chronic condition(s). "
    if active_meds:
        overview += f"On {len(active_meds)} medication(s). "
    if risk_summary:
        high_risk = [c for c, r in risk_summary.items() if r in ["High Risk", "Very High Risk"]]
        if high_risk:
            overview += f"Elevated risk for: {', '.join(high_risk)}. "
        else:
            overview += "Risk profiles generally favorable. "
    overview += f"Last updated {patient.updated_at.strftime('%Y-%m-%d')}."
    
    summary = ClinicalSummary(
        patient_id=patient.patient_id,
        period_start=period_start,
        period_end=period_end,
        overview=overview,
        active_issues=active_issues,
        risk_summary=risk_summary,
        medication_review=med_review,
        monitoring_recommendations=list(set(monitoring)),
        follow_up_actions=follow_up,
        model_version="1.0",
        confidence=0.85,  # Placeholder
    )
    CLINICAL_SUMMARIES[summary.summary_id] = summary
    
    return ClinicalSummaryOutput(
        summary_id=summary.summary_id,
        patient_id=summary.patient_id,
        generated_at=summary.generated_at,
        period_start=summary.period_start,
        period_end=summary.period_end,
        overview=summary.overview,
        active_issues=summary.active_issues,
        risk_summary=summary.risk_summary,
        medication_review=summary.medication_review,
        monitoring_recommendations=summary.monitoring_recommendations,
        follow_up_actions=summary.follow_up_actions,
        model_version=summary.model_version,
        confidence=summary.confidence
    )


@app.get("/digital-twin/{patient_id}/export", tags=["digital twin"])
def export_digital_twin(patient_id: str, format: str = "json"):
    """Export digital twin data for clinician handoff or backup."""
    timeline = _convert_to_digital_twin(patient_id)
    
    export_data = {
        "patient": {
            "patient_id": timeline.patient.patient_id,
            "display_name": timeline.patient.display_name,
            "age": timeline.patient.age,
            "sex": timeline.patient.sex,
            "primary_conditions": timeline.patient.primary_conditions,
            "allergies": timeline.patient.allergies,
            "current_medications": [
                {
                    "drug_name": m.drug_name,
                    "dose": m.dose,
                    "route": m.route,
                    "frequency": m.frequency,
                    "started_at": m.started_at.isoformat() if m.started_at else None,
                    "indication": m.indication,
                } for m in timeline.patient.current_medications if m.stopped_at is None
            ],
            "care_team": timeline.patient.care_team,
        },
        "vital_signs": [
            {
                "type": v.vital_type.value,
                "value": v.value,
                "unit": v.unit,
                "measured_at": v.measured_at.isoformat(),
                "source": v.source,
                "reference_range": v.reference_range,
                "is_abnormal": v.is_abnormal,
            } for v in timeline.vital_signs
        ],
        "clinical_events": [
            {
                "event_id": e.event_id,
                "type": e.event_type.value,
                "title": e.title,
                "description": e.description,
                "occurred_at": e.occurred_at.isoformat(),
                "severity": e.severity,
            } for e in timeline.clinical_events
        ],
        "risk_trajectories": {
            condition: [
                {
                    "risk_score": p.risk_score,
                    "risk_category": p.risk_category,
                    "confidence": p.confidence,
                    "timestamp": p.timestamp.isoformat(),
                    "key_contributors": p.key_contributors,
                } for p in points
            ] for condition, points in timeline.risk_trajectories.items()
        },
        "predictions": timeline.predictions[-10:],  # Last 10
        "drug_safety_checks": timeline.drug_safety_checks[-5:],  # Last 5
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "version": "1.0",
    }
    
    if format.lower() == "json":
        return export_data
    else:
        raise HTTPException(status_code=400, detail="Only JSON format supported currently")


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
        # Also add to digital twin timeline
        if patient_id in DIGITAL_TWINS:
            timeline = DIGITAL_TWINS[patient_id]
            # Handle both dict and object formats for top_contributors
            contributors = []
            for c in result.top_contributors:
                if isinstance(c, dict):
                    contributors.append({"feature": c.get("feature", ""), "value": c.get("value", 0)})
                else:
                    contributors.append({"feature": c.feature, "value": c.value})
            timeline.add_prediction({
                "prediction_id": prediction.prediction_id,
                "condition": condition_id,
                "risk_category": result.prediction,
                "confidence": confidence,
                "generated_at": prediction.generated_at,
                "top_contributors": contributors,
                "explanation": result.explanation,
                "recommendation": result.recommendation,
            })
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


class UnifiedPredictionResponse(BaseModel):
    """Unified response for all disease predictions."""
    ecg_conditions: Dict[str, float]
    cxr_conditions: Dict[str, float]
    heart_disease_risk: float
    overall_risk_level: str
    confidence: float


class UnifiedPredictionInput(BaseModel):
    """Input for unified prediction."""
    ecg_signal: Optional[List[List[float]]] = None
    image_base64: Optional[str] = None
    tabular_data: Optional[Dict[str, float]] = None


# Drug API Models
class DrugInteractionCheckInput(BaseModel):
    drugs: List[str] = Field(min_length=2, description="List of drug generic names to check for interactions")
    patient_conditions: Optional[List[str]] = Field(default=None, description="Patient's medical conditions for context")


class DrugDiseaseCheckInput(BaseModel):
    drug: str = Field(description="Drug generic name")
    conditions: List[str] = Field(min_length=1, description="Patient's medical conditions")


class DosageAdjustmentInput(BaseModel):
    drug: str = Field(description="Drug generic name")
    indication: Optional[str] = Field(default=None, description="Specific indication for dosing")
    egfr: Optional[float] = Field(default=None, ge=0, le=200, description="Estimated GFR in mL/min/1.73m2")
    creatinine_clearance: Optional[float] = Field(default=None, ge=0, le=200, description="Creatinine clearance in mL/min")
    hepatic_impairment: Optional[str] = Field(default=None, description="Hepatic impairment severity: mild, moderate, severe, Child-Pugh A/B/C")
    age: Optional[int] = Field(default=None, ge=0, le=120, description="Patient age in years")
    weight: Optional[float] = Field(default=None, ge=1, le=300, description="Patient weight in kg")


class DrugLookupInput(BaseModel):
    drug_name: str = Field(description="Drug generic or brand name")


class DrugInteractionOutput(BaseModel):
    drug_a: str
    drug_b: str
    severity: str
    mechanism: str
    clinical_effect: str
    management: str
    evidence_level: str


class DrugContraindicationOutput(BaseModel):
    drug: str
    condition: str
    type: str
    reason: str
    severity: str


class AdverseReactionOutput(BaseModel):
    drug: str
    reaction: str
    frequency: str
    severity: str
    system_organ_class: str
    onset_time: Optional[str] = None


class DosingOutput(BaseModel):
    drug: str
    indication: str
    adult_dose: str
    pediatric_dose: Optional[str] = None
    renal_adjustment: Optional[str] = None
    hepatic_adjustment: Optional[str] = None
    elderly_adjustment: Optional[str] = None
    max_daily_dose: Optional[str] = None
    route: str = "oral"
    frequency: str = "daily"


class DrugDetailOutput(BaseModel):
    name: str
    generic_name: str
    brand_names: List[str]
    drug_class: str
    mechanism_of_action: str
    indications: List[str]
    contraindications: List[DrugContraindicationOutput]
    interactions: List[DrugInteractionOutput]
    adverse_reactions: List[AdverseReactionOutput]
    dosing: List[DosingOutput]
    pregnancy_category: str
    breastfeeding_safety: str
    controlled_substance: bool
    half_life: Optional[str] = None
    metabolism: Optional[str] = None
    excretion: Optional[str] = None


class InteractionCheckResult(BaseModel):
    interactions_found: List[DrugInteractionOutput]
    interaction_count: int
    highest_severity: Optional[str] = None
    warnings: List[str] = []


class ContraindicationCheckResult(BaseModel):
    contraindications_found: List[DrugContraindicationOutput]
    absolute_count: int
    relative_count: int
    precaution_count: int
    warnings: List[str] = []


class DosageAdjustmentResult(BaseModel):
    drug: str
    indication: Optional[str] = None
    standard_dose: Optional[str] = None
    adjusted_dose: Optional[str] = None
    renal_adjustment: Optional[str] = None
    hepatic_adjustment: Optional[str] = None
    elderly_adjustment: Optional[str] = None
    warnings: List[str] = []
    monitoring_recommendations: List[str] = []


@app.post("/predict/all-conditions", response_model=UnifiedPredictionResponse, tags=["unified"])
def predict_all_conditions(payload: UnifiedPredictionInput):
    """Predict all 5 ECG + 7 CXR + 1 Heart Disease conditions in one call."""
    import numpy as np
    import base64
    from PIL import Image
    import io
    
    ecg_signal = payload.ecg_signal
    image_base64 = payload.image_base64
    tabular_data = payload.tabular_data
    
    # Default tabular data if not provided
    if tabular_data is None:
        tabular_data = {
            'age': 50, 'bmi': 25, 'systolic_bp': 120, 'diastolic_bp': 80,
            'cholesterol': 200, 'glucose': 100, 'smoking': 0, 'diabetes': 0,
            'hypertension': 0, 'family_history': 0, 'exercise': 1, 'diet': 1, 'stress': 1
        }
    
    results = {"ecg": {}, "cxr": {}, "heart": 0.5}
    
    # ECG predictions (5 conditions)
    if ecg_signal is not None:
        ecg_array = np.array(ecg_signal, dtype=np.float32)
        if ecg_array.shape == (12, 1000):
            ecg_result = ecg_model.predict(ecg_array)
            results["ecg"] = ecg_result.predictions
    
    # CXR predictions (7 conditions)
    if image_base64 is not None:
        try:
            image_data = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_data)).convert('RGB')
            cxr_result = cxr_model.predict(image)
            results["cxr"] = cxr_result.predictions
        except Exception as e:
            results["cxr"] = {"error": str(e)}
    
    # Heart disease risk (tabular + multimodal)
    if ecg_signal is not None or image_base64 is not None:
        ecg_array = None
        if ecg_signal is not None:
            ecg_array = np.array(ecg_signal, dtype=np.float32)
            if ecg_array.shape != (12, 1000):
                ecg_array = None
        
        cxr_image = None
        if image_base64 is not None:
            try:
                image_data = base64.b64decode(image_base64)
                cxr_image = Image.open(io.BytesIO(image_data)).convert('RGB')
            except:
                pass
        
        fusion_result = fusion_model.predict(
            tabular_data=tabular_data,
            ecg_data=ecg_array,
            cxr_image=cxr_image,
        )
        results["heart"] = fusion_result.confidence / 100.0
    else:
        # Tabular only
        heart_result = heart_model.predict(tabular_data)
        results["heart"] = heart_result.confidence / 100.0
    
    # Determine overall risk
    all_probs = list(results["ecg"].values()) + list(results["cxr"].values()) + [results["heart"]]
    max_prob = max(all_probs) if all_probs else 0.5
    if max_prob > 0.7:
        overall_risk = "High Risk"
    elif max_prob > 0.4:
        overall_risk = "Moderate Risk"
    else:
        overall_risk = "Low Risk"
    
    return UnifiedPredictionResponse(
        ecg_conditions=results["ecg"],
        cxr_conditions=results["cxr"],
        heart_disease_risk=results["heart"],
        overall_risk_level=overall_risk,
        confidence=max_prob,
    )


# Drug Safety API Endpoints

def _find_drug(drug_name: str) -> Optional[Drug]:
    """Find drug by generic name, brand name, or database key (case-insensitive)."""
    drug_name_lower = drug_name.lower().strip()
    for key, drug in DRUG_DATABASE.items():
        if key.lower() == drug_name_lower:
            return drug
        if drug.generic_name.lower() == drug_name_lower:
            return drug
        for brand in drug.brand_names:
            if brand.lower() == drug_name_lower:
                return drug
    return None


def _drug_to_detail_output(drug: Drug) -> DrugDetailOutput:
    """Convert Drug dataclass to DrugDetailOutput."""
    return DrugDetailOutput(
        name=drug.name,
        generic_name=drug.generic_name,
        brand_names=drug.brand_names,
        drug_class=drug.drug_class,
        mechanism_of_action=drug.mechanism_of_action,
        indications=drug.indications,
        contraindications=[
            DrugContraindicationOutput(
                drug=c.drug,
                condition=c.condition,
                type=c.type.value,
                reason=c.reason,
                severity=c.severity
            ) for c in drug.contraindications
        ],
        interactions=[
            DrugInteractionOutput(
                drug_a=i.drug_a,
                drug_b=i.drug_b,
                severity=i.severity.value,
                mechanism=i.mechanism,
                clinical_effect=i.clinical_effect,
                management=i.management,
                evidence_level=i.evidence_level
            ) for i in drug.interactions
        ],
        adverse_reactions=[
            AdverseReactionOutput(
                drug=a.drug,
                reaction=a.reaction,
                frequency=a.frequency,
                severity=a.severity,
                system_organ_class=a.system_organ_class,
                onset_time=a.onset_time
            ) for a in drug.adverse_reactions
        ],
        dosing=[
            DosingOutput(
                drug=d.drug,
                indication=d.indication,
                adult_dose=d.adult_dose,
                pediatric_dose=d.pediatric_dose,
                renal_adjustment=d.renal_adjustment,
                hepatic_adjustment=d.hepatic_adjustment,
                elderly_adjustment=d.elderly_adjustment,
                max_daily_dose=d.max_daily_dose,
                route=d.route,
                frequency=d.frequency
            ) for d in drug.dosing
        ],
        pregnancy_category=drug.pregnancy_category,
        breastfeeding_safety=drug.breastfeeding_safety,
        controlled_substance=drug.controlled_substance,
        half_life=drug.half_life,
        metabolism=drug.metabolism,
        excretion=drug.excretion
    )


@app.get("/drugs", response_model=List[str], tags=["drug safety"])
def list_drugs():
    """List all available drugs in the database."""
    return sorted([drug.generic_name for drug in DRUG_DATABASE.values()])


@app.get("/drugs/{drug_name}", response_model=DrugDetailOutput, tags=["drug safety"])
def get_drug_detail(drug_name: str):
    """Get detailed information for a specific drug."""
    drug = _find_drug(drug_name)
    if drug is None:
        raise HTTPException(status_code=404, detail=f"Drug '{drug_name}' not found in database")
    return _drug_to_detail_output(drug)


@app.post("/drugs/lookup", response_model=DrugDetailOutput, tags=["drug safety"])
def lookup_drug(payload: DrugLookupInput):
    """Look up a drug by generic or brand name."""
    drug = _find_drug(payload.drug_name)
    if drug is None:
        raise HTTPException(status_code=404, detail=f"Drug '{payload.drug_name}' not found in database")
    return _drug_to_detail_output(drug)


@app.post("/drugs/interactions/check", response_model=InteractionCheckResult, tags=["drug safety"])
def check_drug_interactions(payload: DrugInteractionCheckInput):
    """Check for drug-drug interactions among a list of drugs."""
    found_interactions = []
    drugs_lower = [d.lower().strip() for d in payload.drugs]
    
    for interaction in DRUG_INTERACTIONS:
        drug_a_lower = interaction.drug_a.lower()
        drug_b_lower = interaction.drug_b.lower()
        
        if drug_a_lower in drugs_lower and drug_b_lower in drugs_lower:
            found_interactions.append(DrugInteractionOutput(
                drug_a=interaction.drug_a,
                drug_b=interaction.drug_b,
                severity=interaction.severity.value,
                mechanism=interaction.mechanism,
                clinical_effect=interaction.clinical_effect,
                management=interaction.management,
                evidence_level=interaction.evidence_level
            ))
    
    # Check reverse combinations
    for i, drug_a in enumerate(drugs_lower):
        for drug_b in drugs_lower[i+1:]:
            for interaction in DRUG_INTERACTIONS:
                if ((interaction.drug_a.lower() == drug_a and interaction.drug_b.lower() == drug_b) or
                    (interaction.drug_a.lower() == drug_b and interaction.drug_b.lower() == drug_a)):
                    # Already added above
                    pass
    
    # Sort by severity
    severity_order = {"contraindicated": 0, "major": 1, "moderate": 2, "minor": 3, "unknown": 4}
    found_interactions.sort(key=lambda x: severity_order.get(x.severity, 5))
    
    highest_severity = found_interactions[0].severity if found_interactions else None
    
    warnings = []
    if highest_severity == "contraindicated":
        warnings.append("CONTRAINDICATED combination detected - avoid concurrent use")
    elif highest_severity == "major":
        warnings.append("MAJOR interaction detected - close monitoring or alternative therapy recommended")
    elif highest_severity == "moderate":
        warnings.append("MODERATE interaction detected - monitor patient and consider dose adjustment")
    
    return InteractionCheckResult(
        interactions_found=found_interactions,
        interaction_count=len(found_interactions),
        highest_severity=highest_severity,
        warnings=warnings
    )


@app.post("/drugs/contraindications/check", response_model=ContraindicationCheckResult, tags=["drug safety"])
def check_drug_contraindications(payload: DrugDiseaseCheckInput):
    """Check for drug-disease contraindications."""
    drug = _find_drug(payload.drug)
    if drug is None:
        raise HTTPException(status_code=404, detail=f"Drug '{payload.drug}' not found in database")
    
    conditions_lower = [c.lower().strip() for c in payload.conditions]
    found_contraindications = []
    
    # Check drug-specific contraindications
    for contraindication in drug.contraindications:
        if contraindication.condition.lower() in conditions_lower:
            found_contraindications.append(DrugContraindicationOutput(
                drug=contraindication.drug,
                condition=contraindication.condition,
                type=contraindication.type.value,
                reason=contraindication.reason,
                severity=contraindication.severity
            ))
    
    # Check global drug-disease contraindications
    for contraindication in DRUG_DISEASE_CONTRAINDICATIONS:
        if contraindication.drug.lower() == drug.generic_name.lower():
            if contraindication.condition.lower() in conditions_lower:
                # Avoid duplicates
                exists = any(c.condition.lower() == contraindication.condition.lower() for c in found_contraindications)
                if not exists:
                    found_contraindications.append(DrugContraindicationOutput(
                        drug=contraindication.drug,
                        condition=contraindication.condition,
                        type=contraindication.type.value,
                        reason=contraindication.reason,
                        severity=contraindication.severity
                    ))
    
    absolute_count = sum(1 for c in found_contraindications if c.type == "absolute")
    relative_count = sum(1 for c in found_contraindications if c.type == "relative")
    precaution_count = sum(1 for c in found_contraindications if c.type == "precaution")
    
    warnings = []
    if absolute_count > 0:
        warnings.append(f"{absolute_count} ABSOLUTE contraindication(s) - drug should not be used")
    if relative_count > 0:
        warnings.append(f"{relative_count} RELATIVE contraindication(s) - use with caution, weigh benefits vs risks")
    if precaution_count > 0:
        warnings.append(f"{precaution_count} PRECAUTION(s) - monitor closely")
    
    return ContraindicationCheckResult(
        contraindications_found=found_contraindications,
        absolute_count=absolute_count,
        relative_count=relative_count,
        precaution_count=precaution_count,
        warnings=warnings
    )


@app.post("/drugs/adr/predict", response_model=List[AdverseReactionOutput], tags=["drug safety"])
def predict_adverse_reactions(payload: DrugLookupInput):
    """Get known adverse drug reactions for a drug (ADR profile)."""
    drug = _find_drug(payload.drug_name)
    if drug is None:
        raise HTTPException(status_code=404, detail=f"Drug '{payload.drug_name}' not found in database")
    
    return [
        AdverseReactionOutput(
            drug=a.drug,
            reaction=a.reaction,
            frequency=a.frequency,
            severity=a.severity,
            system_organ_class=a.system_organ_class,
            onset_time=a.onset_time
        ) for a in drug.adverse_reactions
    ]


@app.post("/drugs/dosage/adjust", response_model=DosageAdjustmentResult, tags=["drug safety"])
def calculate_dosage_adjustment(payload: DosageAdjustmentInput):
    """Calculate dosage adjustments for renal/hepatic impairment and elderly."""
    drug = _find_drug(payload.drug)
    if drug is None:
        raise HTTPException(status_code=404, detail=f"Drug '{payload.drug}' not found in database")
    
    # Find standard dosing for the indication
    standard_dose = None
    dosing_info = None
    for d in drug.dosing:
        if payload.indication is None or d.indication.lower() == payload.indication.lower():
            standard_dose = d.adult_dose
            dosing_info = d
            break
    
    if standard_dose is None and drug.dosing:
        standard_dose = drug.dosing[0].adult_dose
        dosing_info = drug.dosing[0]
    
    warnings = []
    monitoring = []
    renal_adj = None
    hepatic_adj = None
    elderly_adj = None
    adjusted_dose = standard_dose
    
    # Renal adjustment
    if payload.egfr is not None or payload.creatinine_clearance is not None:
        egfr = payload.egfr if payload.egfr is not None else payload.creatinine_clearance
        renal_guidelines = RENAL_DOSING_GUIDELINES.get(drug.generic_name, {})
        
        if egfr >= 60:
            renal_adj = "No adjustment needed (eGFR >= 60)"
        elif egfr >= 45:
            renal_adj = renal_guidelines.get("eGFR_45_59", renal_guidelines.get("CrCl_30_59", "Use with caution, monitor renal function"))
        elif egfr >= 30:
            renal_adj = renal_guidelines.get("eGFR_30_44", renal_guidelines.get("CrCl_15_29", "Reduce dose, monitor closely"))
        elif egfr >= 15:
            renal_adj = renal_guidelines.get("eGFR_15_29", renal_guidelines.get("CrCl_15_29", "Significant dose reduction required"))
        else:
            renal_adj = renal_guidelines.get("eGFR_<15", renal_guidelines.get("CrCl_<15", "Contraindicated or avoid"))
        
        if "contraindicated" in renal_adj.lower() or "avoid" in renal_adj.lower():
            warnings.append(f"RENAL: {renal_adj}")
        else:
            monitoring.append(f"Monitor renal function (eGFR: {egfr})")
    
    # Hepatic adjustment
    if payload.hepatic_impairment:
        hepatic_guidelines = HEPATIC_DOSING_GUIDELINES.get(drug.generic_name, {})
        hep_key = payload.hepatic_impairment.lower()
        
        if "child-pugh" in hep_key or "child" in hep_key:
            if "a" in hep_key:
                hepatic_adj = hepatic_guidelines.get("Child-Pugh_A", hepatic_guidelines.get("mild", "No adjustment needed"))
            elif "b" in hep_key:
                hepatic_adj = hepatic_guidelines.get("Child-Pugh_B", hepatic_guidelines.get("moderate", "Use with caution"))
            elif "c" in hep_key:
                hepatic_adj = hepatic_guidelines.get("Child-Pugh_C", hepatic_guidelines.get("severe", "Avoid"))
        else:
            if "mild" in hep_key:
                hepatic_adj = hepatic_guidelines.get("mild", "No adjustment needed")
            elif "moderate" in hep_key:
                hepatic_adj = hepatic_guidelines.get("moderate", "Use with caution")
            elif "severe" in hep_key:
                hepatic_adj = hepatic_guidelines.get("severe", "Avoid")
        
        if "avoid" in hepatic_adj.lower() or "contraindicated" in hepatic_adj.lower():
            warnings.append(f"HEPATIC: {hepatic_adj}")
        else:
            monitoring.append(f"Monitor hepatic function ({payload.hepatic_impairment})")
    
    # Elderly adjustment
    if payload.age is not None and payload.age >= 65:
        if dosing_info and dosing_info.elderly_adjustment:
            elderly_adj = dosing_info.elderly_adjustment
        else:
            elderly_adj = "Start at lower dose, titrate slowly, monitor for adverse effects"
        monitoring.append(f"Elderly patient (age {payload.age}) - increased sensitivity, monitor closely")
    
    # Weight-based dosing
    if payload.weight is not None and drug.generic_name in ["gabapentin", "levothyroxine", "insulin_glargine"]:
        monitoring.append(f"Weight-based dosing may apply (weight: {payload.weight} kg)")
    
    # Drug-specific monitoring
    if drug.generic_name == "warfarin":
        monitoring.append("Monitor INR regularly (target typically 2-3)")
    elif drug.generic_name == "metformin":
        monitoring.append("Monitor renal function and vitamin B12 levels")
    elif drug.generic_name == "lisinopril":
        monitoring.append("Monitor renal function, potassium, and blood pressure")
    elif drug.generic_name == "atorvastatin":
        monitoring.append("Monitor LFTs and CK if myopathy symptoms")
    elif drug.generic_name in ["furosemide", "metoprolol"]:
        monitoring.append("Monitor electrolytes, renal function, and vital signs")
    
    return DosageAdjustmentResult(
        drug=drug.generic_name,
        indication=payload.indication or (dosing_info.indication if dosing_info else None),
        standard_dose=standard_dose,
        adjusted_dose=adjusted_dose,
        renal_adjustment=renal_adj,
        hepatic_adjustment=hepatic_adj,
        elderly_adjustment=elderly_adj,
        warnings=warnings,
        monitoring_recommendations=monitoring
    )


class ComprehensiveSafetyCheckInput(BaseModel):
    """Input for comprehensive drug safety check."""
    drugs: List[str] = Field(min_length=1, description="List of drugs patient is taking")
    conditions: List[str] = Field(default=[], description="Patient's medical conditions")
    egfr: Optional[float] = Field(default=None, ge=0, le=200, description="eGFR for renal dosing")
    hepatic_impairment: Optional[str] = Field(default=None, description="Hepatic impairment severity")
    age: Optional[int] = Field(default=None, ge=0, le=120, description="Patient age")


@app.post("/drugs/safety/comprehensive", tags=["drug safety"])
def comprehensive_drug_safety_check(payload: ComprehensiveSafetyCheckInput):
    """Comprehensive drug safety check combining interactions, contraindications, and dosing."""
    
    # Check interactions
    interaction_result = check_drug_interactions(DrugInteractionCheckInput(
        drugs=payload.drugs, patient_conditions=payload.conditions
    ))
    
    # Check contraindications for each drug
    contraindication_results = []
    for drug_name in payload.drugs:
        result = check_drug_contraindications(DrugDiseaseCheckInput(
            drug=drug_name, conditions=payload.conditions
        ))
        if result.contraindications_found:
            contraindication_results.append({
                "drug": drug_name,
                "result": result
            })
    
    # Check dosing adjustments for each drug
    dosing_results = []
    for drug_name in payload.drugs:
        result = calculate_dosage_adjustment(DosageAdjustmentInput(
            drug=drug_name,
            egfr=payload.egfr,
            hepatic_impairment=payload.hepatic_impairment,
            age=payload.age
        ))
        dosing_results.append(result)
    
    # Overall safety assessment
    all_warnings = interaction_result.warnings.copy()
    for cr in contraindication_results:
        all_warnings.extend(cr["result"].warnings)
    for dr in dosing_results:
        all_warnings.extend(dr.warnings)
    
    safety_level = "Safe"
    if interaction_result.highest_severity == "contraindicated":
        safety_level = "Contraindicated"
    elif interaction_result.highest_severity == "major" or any(cr["result"].absolute_count > 0 for cr in contraindication_results):
        safety_level = "High Risk"
    elif interaction_result.highest_severity == "moderate" or any(cr["result"].relative_count > 0 for cr in contraindication_results):
        safety_level = "Moderate Risk"
    elif interaction_result.highest_severity == "minor" or any(cr["result"].precaution_count > 0 for cr in contraindication_results):
        safety_level = "Low Risk"
    
    return {
        "safety_level": safety_level,
        "drugs_analyzed": payload.drugs,
        "conditions_considered": payload.conditions,
        "interactions": interaction_result,
        "contraindications": contraindication_results,
        "dosing_adjustments": dosing_results,
        "overall_warnings": all_warnings,
        "disclaimer": "This is a prototype decision support tool. Results require clinician review and are not a substitute for clinical judgment."
    }


# Integration with Disease Prediction API


class DiseaseDrugSafetyInput(BaseModel):
    """Input for combined disease prediction and drug safety check."""
    condition: Literal[
        "heart-disease", "diabetes", "chronic-kidney-disease", 
        "pneumonia", "stroke-risk", "sepsis", "liver-disease"
    ] = Field(description="Condition to predict")
    patient_data: Dict[str, Any] = Field(description="Patient data for disease prediction")
    current_medications: List[str] = Field(default=[], description="Patient's current medications")
    patient_conditions: List[str] = Field(default=[], description="Patient's known medical conditions")
    egfr: Optional[float] = Field(default=None, ge=0, le=200, description="eGFR for renal dosing")
    hepatic_impairment: Optional[str] = Field(default=None, description="Hepatic impairment severity")
    age: Optional[int] = Field(default=None, ge=0, le=120, description="Patient age")


@app.post("/predict/disease-drug-safety", tags=["integrated"])
def predict_disease_with_drug_safety(payload: DiseaseDrugSafetyInput):
    """
    Predict disease risk AND check drug safety in one call.
    Combines disease prediction with comprehensive drug safety analysis.
    """
    # Map condition to model and endpoint
    condition_models = {
        "heart-disease": (heart_model, HeartDiseaseInput),
        "diabetes": (diabetes_model, DiabetesInput),
        "chronic-kidney-disease": (ckd_model, CKDInput),
        "pneumonia": (pneumonia_model, PneumoniaInput),
        "stroke-risk": (stroke_model, StrokeInput),
        "sepsis": (sepsis_model, SepsisInput),
        "liver-disease": (liver_model, LiverDiseaseInput),
    }
    
    if payload.condition not in condition_models:
        raise HTTPException(status_code=400, detail=f"Unknown condition: {payload.condition}")
    
    model, input_class = condition_models[payload.condition]
    
    # Run disease prediction
    try:
        prediction_input = input_class(**payload.patient_data)
        disease_result = model.predict(prediction_input.model_dump())
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid patient data for {payload.condition}: {str(e)}")
    
    # Run drug safety check
    safety_input = ComprehensiveSafetyCheckInput(
        drugs=payload.current_medications,
        conditions=payload.patient_conditions,
        egfr=payload.egfr,
        hepatic_impairment=payload.hepatic_impairment,
        age=payload.age
    )
    safety_result = comprehensive_drug_safety_check(safety_input)
    
    # Add disease-specific drug recommendations
    disease_drug_recommendations = _get_disease_drug_recommendations(
        payload.condition, disease_result.prediction, payload.current_medications
    )
    
    return {
        "disease_prediction": {
            "condition": payload.condition,
            "risk_category": disease_result.prediction,
            "confidence": disease_result.confidence,
            "explanation": disease_result.explanation,
            "top_contributors": disease_result.top_contributors,
            "recommendation": disease_result.recommendation,
        },
        "drug_safety": safety_result,
        "disease_specific_recommendations": disease_drug_recommendations,
        "disclaimer": "This is a prototype decision support tool. Results require clinician review and are not a substitute for clinical judgment."
    }


def _get_disease_drug_recommendations(condition: str, risk_category: str, current_meds: List[str]) -> Dict[str, Any]:
    """Get disease-specific drug therapy recommendations."""
    recommendations = {
        "recommended_additions": [],
        "consider_discontinuing": [],
        "monitor_closely": [],
        "notes": []
    }
    
    current_meds_lower = [m.lower() for m in current_meds]
    
    if condition == "heart-disease":
        if "atorvastatin" not in current_meds_lower and "simvastatin" not in current_meds_lower:
            recommendations["recommended_additions"].append({
                "drug": "atorvastatin",
                "reason": "Guideline-recommended for CVD risk reduction",
                "strength": "Strong"
            })
        if "lisinopril" not in current_meds_lower and "ramipril" not in current_meds_lower:
            recommendations["recommended_additions"].append({
                "drug": "lisinopril (or other ACEi/ARB)",
                "reason": "Guideline-recommended for HFrEF, post-MI, hypertension with CVD",
                "strength": "Strong"
            })
        if "metoprolol" not in current_meds_lower and "carvedilol" not in current_meds_lower and "bisoprolol" not in current_meds_lower:
            recommendations["recommended_additions"].append({
                "drug": "metoprolol succinate (or carvedilol/bisoprolol)",
                "reason": "Guideline-recommended for HFrEF, post-MI",
                "strength": "Strong"
            })
        
    elif condition == "diabetes":
        if "metformin" not in current_meds_lower:
            recommendations["recommended_additions"].append({
                "drug": "metformin",
                "reason": "First-line therapy for type 2 diabetes",
                "strength": "Strong"
            })
        if risk_category in ["High Risk", "Very High Risk"]:
            recommendations["recommended_additions"].append({
                "drug": "SGLT2 inhibitor (empagliflozin/dapagliflozin) or GLP-1 RA",
                "reason": "Cardiovascular and renal benefit in high-risk diabetes",
                "strength": "Strong"
            })
    
    elif condition == "chronic-kidney-disease":
        if "lisinopril" not in current_meds_lower and "losartan" not in current_meds_lower:
            recommendations["recommended_additions"].append({
                "drug": "ACE inhibitor or ARB",
                "reason": "Renoprotective, slows CKD progression",
                "strength": "Strong"
            })
        if "metformin" in current_meds_lower:
            recommendations["monitor_closely"].append({
                "drug": "metformin",
                "reason": "Adjust dose based on eGFR; contraindicated if eGFR <30",
                "action": "Check eGFR and adjust per renal dosing guidelines"
            })
        if "furosemide" in current_meds_lower:
            recommendations["monitor_closely"].append({
                "drug": "furosemide",
                "reason": "Monitor electrolytes, renal function, volume status",
                "action": "Regular BMP monitoring"
            })
    
    elif condition == "stroke-risk":
        if risk_category in ["High Risk", "Moderate Risk"]:
            if not any(m in current_meds_lower for m in ["warfarin", "apixaban", "rivaroxaban", "dabigatran", "edoxaban"]):
                if "atrial fibrillation" in " ".join(current_meds_lower):  # placeholder - would need condition data
                    recommendations["recommended_additions"].append({
                        "drug": "Direct oral anticoagulant (DOAC) preferred over warfarin",
                        "reason": "Stroke prevention in AFib",
                        "strength": "Strong"
                    })
            if "atorvastatin" not in current_meds_lower:
                recommendations["recommended_additions"].append({
                    "drug": "atorvastatin 40-80mg",
                    "reason": "Secondary stroke prevention",
                    "strength": "Strong"
                })
    
    elif condition == "liver-disease":
        if "atorvastatin" in current_meds_lower:
            recommendations["monitor_closely"].append({
                "drug": "atorvastatin",
                "reason": "Hepatotoxicity risk; monitor LFTs",
                "action": "Check LFTs at baseline, 12 weeks, then periodically"
            })
        if "metformin" in current_meds_lower:
            recommendations["monitor_closely"].append({
                "drug": "metformin",
                "reason": "Lactic acidosis risk in advanced liver disease",
                "action": "Use with caution, monitor lactate if decompensated"
            })
    
    return recommendations


@app.get("/drugs/conditions/{condition}/recommendations", tags=["integrated"])
def get_disease_drug_recommendations(
    condition: str,
    risk_level: Optional[str] = None,
    current_medications: Optional[List[str]] = None
):
    """Get drug therapy recommendations for a specific disease condition."""
    meds = current_medications or []
    risk = risk_level or "Moderate Risk"
    return _get_disease_drug_recommendations(condition, risk, meds)
