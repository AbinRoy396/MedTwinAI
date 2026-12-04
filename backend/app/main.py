import csv
import io
import json
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from functools import wraps
from inspect import signature
from hashlib import sha256
from typing import Annotated, Any, Dict, List, Literal, Optional
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from ai.model_artifacts import MODEL_ROOT, load_verified_joblib
from app.config import get_settings
from app.document_routes import mount_document_api
from app.local_document_workflow import configured_workflow
from app.research_routes import mount_research
from app import workspace
from app import patient_access
from app import postgres_store
from app.manual_clinical_entry import (ManualEntryInput, ManualEntryOutput, Text as ManualText,
                                       append_entry, manual_entries)
from sqlalchemy import text
from backend.request_limits import RequestSizeLimit
from app.state_store import (
    get_patient_predictions,
    get_patient_profiles,
    get_patient_record,
    get_prediction_record,
    get_twin_record,
    save_patient_record,
    save_patient_records,
    save_prediction_record,
    save_review_revision,
    workspace_transaction,
)
from ai.medication.medication_module import MedicationAssessmentInput as MedicationAssessmentServiceInput
from ai.medication.medication_module import analyze_medication_assessment, recorded_allergy_matches as _recorded_allergy_matches
from ai.medication.medication_ml import predict_medication_intelligence
from ai.ehr.ingestion import EHRIngestionPipeline, parse_encounter_date

from ai.diseases.models import (
    HeartDiseaseModel, DiabetesModel, CKDModel,
    LiverDiseaseModel, PneumoniaModel, StrokeRiskModel, SepsisModel
)
from ai.model_registry import MODEL_REGISTRY, get_model_metadata

try:
    from ai.tabular.explainability import TabularExplainer, TabularExplanationResult, create_tabular_explainer, explain_tabular_prediction
except Exception:
    TabularExplainer = TabularExplanationResult = create_tabular_explainer = explain_tabular_prediction = None

try:
    from ai.imaging.ecg.ecg_model import ECGModel, ECGAnalysisResult
    from ai.imaging.chest_xray.chest_xray_model import ChestXrayModel, ChestXrayAnalysisResult
    from ai.imaging.multimodal.fusion_model import MultimodalFusionModel, FusionResult
    from ai.imaging.reports.report_summarizer import ReportSummarizer, ECGReportSummarizer, RadiologyReportSummarizer, SummarizationResult
    from ai.imaging.explainability.explainer import MultimodalExplainer
    IMAGING_AVAILABLE = True
except Exception:
    ECGModel = ChestXrayModel = MultimodalFusionModel = ReportSummarizer = ECGReportSummarizer = RadiologyReportSummarizer = None
    ECGAnalysisResult = ChestXrayAnalysisResult = FusionResult = SummarizationResult = ExplanationResult = None
    MultimodalExplainer = None
    IMAGING_AVAILABLE = False

from ai.drugs.drug_database import (
    DRUG_DATABASE, DRUG_INTERACTIONS, DRUG_DISEASE_CONTRAINDICATIONS,
    RENAL_DOSING_GUIDELINES, HEPATIC_DOSING_GUIDELINES,
    COMBINATION_PRODUCTS, DRUG_CATALOG_VERSION, DISABLED_CONTRAINDICATION_NOTICES,
    Drug, DrugInteraction, DrugContraindication, AdverseDrugReaction, DrugDosing,
    InteractionSeverity, ContraindicationType
)

from ai.digital_twin.medical_history import (
    active_medications, chart_measurements, close_medication_courses, normalized_history, normalized_unit, utc,
)
from ai.digital_twin.models import (
    AllergyRecord, DigitalTwinPatient, DigitalTwinTimeline, VitalSign, VitalType,
    ClinicalEvent, EventType, MedicationEvent, RiskTrajectoryPoint,
    WhatIfScenario, ClinicalSummary,
)

from ai.diseases.feature_schemas import (
    MODEL_FEATURE_SCHEMAS, FEATURE_MODELS, validate_features,
    get_model_schema, DataSource,
    HeartDiseaseFeatures, DiabetesFeatures, CKDFeatures,
    LiverDiseaseFeatures, PneumoniaFeatures, StrokeFeatures, SepsisFeatures,
)

app = FastAPI(
    title="MedTwinAI MVP",
    version="0.2.0",
    description="Prototype clinical decision-support API. Outputs are not a diagnosis and require clinician review.",
    dependencies=[Depends(workspace.authorize)],
)
app.include_router(workspace.router)
app.include_router(patient_access.router)
mount_document_api(app)

configured_workflow(app)
mount_research(app)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    if workspace.AUTH_ENABLED:
        scheme_name = "WorkspaceSessionCookie"
        schema.setdefault("components", {}).setdefault("securitySchemes", {})[scheme_name] = {
            "type": "apiKey",
            "in": "cookie",
            "name": workspace.COOKIE,
            "description": "Workspace session cookie set by POST /auth/login.",
        }
        public_paths = {
            "/health",
            "/auth/login",
            "/auth/session",
            "/auth/register/patient",
            "/auth/register/doctor",
        }
        for path, path_item in schema["paths"].items():
            if path in public_paths:
                continue
            for operation in path_item.values():
                if isinstance(operation, dict) and "responses" in operation:
                    operation["security"] = [{scheme_name: []}]
    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi
if workspace.AUTH_ENABLED:
    app.middleware("http")(workspace.audit_request)
app.add_middleware(RequestSizeLimit, path_limits={"/auth/login": 8192})
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def safe_validation_error(_: Request, exception: RequestValidationError):
    errors = [{key: error[key] for key in ("type", "loc", "msg")} for error in exception.errors()[:30]]
    return JSONResponse({"detail": errors}, status_code=422)


Age = Annotated[int, Field(ge=0, le=120, description="Age in years (0–120).")]
BMI = Annotated[float, Field(ge=10, le=80, description="Body mass index (10–80).")]
BloodPressure = Annotated[int, Field(ge=40, le=300, description="Blood pressure in mmHg (40–300).")]
Glucose = Annotated[int, Field(ge=20, le=1000, description="Glucose measurement (20–1000).")]
BinaryIndicator = Annotated[int, Field(ge=0, le=1, description="Binary indicator: 0 = no, 1 = yes.")]
OxygenSaturation = Annotated[int, Field(ge=50, le=100, description="Oxygen saturation percentage (50–100).")]


class PatientLinkedInput(BaseModel):
    patient_id: str | None = Field(default=None, description="Optional ID from POST /patients for a demo digital-twin timeline.")


# Disease input models that EXACTLY match saved model artifacts
# No extra fields, no missing fields, no defaults for required features

class HeartDiseaseInput(PatientLinkedInput, HeartDiseaseFeatures):
    """Heart Disease prediction input - matches UCI Cleveland model features exactly."""
    pass


class DiabetesInput(PatientLinkedInput, DiabetesFeatures):
    """Diabetes prediction input - matches Pima Indians Diabetes model features exactly."""
    pass


class CKDInput(PatientLinkedInput, CKDFeatures):
    """Chronic Kidney Disease prediction input - matches UCI CKD model features exactly."""
    pass


class LiverDiseaseInput(PatientLinkedInput, LiverDiseaseFeatures):
    """Liver Disease prediction input - matches Indian Liver Patient Dataset model features exactly."""
    pass


class PneumoniaInput(PatientLinkedInput, PneumoniaFeatures):
    """PneumoniaMNIST benchmark image input."""
    pass


class StrokeInput(PatientLinkedInput, StrokeFeatures):
    """Stroke Risk prediction input - matches synthetic stroke model features exactly."""
    pass


class SepsisInput(PatientLinkedInput, SepsisFeatures):
    """Sepsis prediction input - matches synthetic sepsis model features exactly."""
    pass


ECGSample = Annotated[float, Field(ge=-3.4e38, le=3.4e38, allow_inf_nan=False)]
ECGLead = Annotated[list[ECGSample], Field(min_length=1000, max_length=1000)]
ECGSignal = Annotated[list[ECGLead], Field(min_length=12, max_length=12)]
ImagePayload = Annotated[str, Field(min_length=1, max_length=4 * 1024 * 1024)]
MAX_IMPORT_RECORDS = 500


class ECGInput(PatientLinkedInput):
    ecg_signal: ECGSignal = Field(
        description="12-lead ECG signal as list of 12 lists, each with 1000 samples (10 seconds at 100Hz)"
    )
    sampling_rate: int = Field(default=100, ge=1, le=10000, description="Sampling rate in Hz")


class ChestXrayInput(PatientLinkedInput):
    image_base64: ImagePayload = Field(description="Base64 encoded chest X-ray image (PNG/JPEG)")
    view: str = Field(default="PA", description="X-ray view: PA, AP, or LATERAL")


class MultimodalInput(PatientLinkedInput):
    tabular_data: Dict[str, float] = Field(description="Clinical tabular features")
    ecg_signal: ECGSignal | None = Field(default=None, description="Optional 12-lead ECG signal")
    image_base64: ImagePayload | None = Field(default=None, description="Optional base64 encoded chest X-ray image")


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
    model_status: str = "candidate"
    data_source: str = "unknown"
    warning: str | None = None


class PredictionDetails(BaseModel):
    label: str = Field(description="Model risk category.")
    confidence_percent: int = Field(ge=0, le=100, description="Model confidence, not diagnostic certainty.")


class TrustSummary(BaseModel):
    score: int = Field(ge=0, le=100, description="Legacy field for assigned-category model score.")
    uncertainty: Literal["clinical_uncertainty_not_estimated"] = "clinical_uncertainty_not_estimated"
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
    decision: Literal["accepted", "overridden", "needs_more_information"]
    note: str | None = Field(default=None, max_length=500)


class PatientProfileInput(BaseModel):
    display_name: str = Field(min_length=1, max_length=100, description="Demo label only; do not use real patient-identifying data.")
    age: Age
    sex: Literal["female", "male", "intersex", "not_recorded"] = "not_recorded"
    notes: str | None = Field(default=None, max_length=500)


class PatientProfile(PatientProfileInput):
    age: Age | None = None
    patient_id: str
    created_at: datetime


class PatientTimeline(BaseModel):
    patient: PatientProfile
    predictions: List["PredictionResponse"]


class EHRIngestionInput(BaseModel):
    patient_id: str = Field(default="patient-demo", description="Stable patient identifier for the ingested EHR record")
    display_name: str = Field(default="Demo patient")
    age: Optional[int] = Field(default=None, ge=0, le=120)
    sex: Optional[str] = Field(default=None, description="female|male|intersex|not_recorded")
    conditions: List[str] = Field(default_factory=list)
    current_medications: List[str] = Field(default_factory=list)
    labs: Dict[str, Any] = Field(default_factory=dict)
    vitals: Dict[str, Any] = Field(default_factory=dict)
    measurements: List[Dict[str, Any]] = Field(default_factory=list)
    medication_history: List[Dict[str, Any]] = Field(default_factory=list)
    allergies: List[Any] = Field(default_factory=list)
    allergy_records: List[Dict[str, Any]] = Field(default_factory=list)
    allergy_status: Literal["unknown", "none_known", "known"] | None = None
    encounter_date: Optional[datetime] = None


class EHRImportRequest(BaseModel):
    format: Literal["json", "csv"] = "json"
    records: List[Dict[str, Any]] | None = Field(default=None, max_length=MAX_IMPORT_RECORDS, description="JSON array of patient records to import")
    csv_text: str | None = Field(default=None, max_length=1024 * 1024, description="CSV text with a hospital-style encounter schema")


class EHRIngestionSummary(BaseModel):
    patient_id: str
    display_name: str
    conditions: List[str]
    active_medications: List[str]
    vital_count: int
    event_count: int


class EHRIngestionResult(BaseModel):
    status: str
    ingested_records: int
    patient_ids: List[str]
    patients: List[EHRIngestionSummary]
    summary: Dict[str, Any]


# Digital Twin API Models
class VitalSignInput(BaseModel):
    vital_type: str = Field(description="Type of vital sign (e.g., heart_rate, blood_pressure_systolic, glucose)")
    value: float = Field(description="Measured value")
    unit: str = Field(description="Unit of measurement")
    measured_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))
    recorded_at: Optional[datetime] = None
    source: str = Field(default="manual", description="Source: manual, device, lab, calculated")
    reference_range: Optional[str] = None
    notes: Optional[str] = None


class VitalSignOutput(BaseModel):
    vital_type: str
    value: float
    unit: str
    measured_at: datetime
    recorded_at: datetime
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
    recorded_at: Optional[datetime] = None
    indication: Optional[str] = None
    prescriber: Optional[str] = None
    notes: Optional[str] = None
    source: str = "manual"
    source: str = "manual"


class MedicationEventOutput(BaseModel):
    drug_name: str
    dose: str
    route: str
    frequency: str
    event_type: str
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    recorded_at: Optional[datetime] = None
    indication: Optional[str] = None
    prescriber: Optional[str] = None
    notes: Optional[str] = None
    source: str = "manual"
    source: str = "manual"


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
    risk_score: float | None = None
    series_kind: Literal["historical_model_category"] = "historical_model_category"
    risk_category: str
    confidence: float
    timestamp: datetime
    prediction_id: Optional[str] = None
    key_contributors: Dict[str, float] = {}


class AllergyRecordInput(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    substance: str = Field(min_length=1, max_length=120)
    reactions: List[str] = Field(default_factory=list)
    recorded_at: Optional[datetime] = None
    source: str = "manual"
    severity: str | None = Field(default=None, max_length=80)


class AllergyRecordCorrection(BaseModel):
    previous: AllergyRecordInput
    reactions: list[str]
    severity: str | None = Field(default=None, max_length=80)
    recorded_at: datetime
    source: str = Field(min_length=1, max_length=120)


class DigitalTwinPatientInput(BaseModel):
    display_name: str = Field(min_length=1, max_length=100)
    date_of_birth: Optional[datetime] = None
    sex: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=0, le=120)
    height_cm: Optional[float] = Field(default=None, ge=30, le=250)
    weight_kg: Optional[float] = Field(default=None, ge=1, le=300)
    primary_conditions: List[str] = []
    allergies: List[str] = []
    allergy_status: Literal["unknown", "none_known", "known"] | None = None
    allergy_records: List[AllergyRecordInput] = []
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
    allergy_status: Literal["unknown", "none_known", "known"] = "unknown"
    allergy_records: List[AllergyRecordInput] = []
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
    model_config = ConfigDict(extra="forbid")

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
    evidence_status: Literal["experimental_unvalidated"] = "experimental_unvalidated"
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
    current_manual_entries: list[ManualEntryOutput] = Field(default_factory=list)
    confidence: float


class BenchmarkImageInputRecord(BaseModel):
    width: Literal[28] = 28
    height: Literal[28] = 28
    pixel_format: Literal["grayscale-u8-row-major"] = "grayscale-u8-row-major"
    pixel_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class PredictionResponse(BaseModel):
    schema_version: str = "1.0"
    prediction_id: str = Field(description="Identifier for the in-memory prototype review workflow.")
    generated_at: datetime
    patient_id: str | None = None
    condition: Condition
    model_status: str
    model_version: str | None = None
    decision_threshold: float | None = None
    inputs_used: dict[str, int | float] | None = None
    image_input: BenchmarkImageInputRecord | None = None
    warning: str
    prediction: PredictionDetails
    trust: TrustSummary
    clinical_summary: str
    top_contributors: List[Contributor]
    recommendation: str
    clinician_review: ClinicianReview


class SyntheticDemoResponse(BaseModel):
    """Response for synthetic demo models - clearly marked as non-clinical."""
    schema_version: str = "1.0"
    prediction_id: str = Field(description="Demo prediction identifier.")
    generated_at: datetime
    patient_id: str | None = None
    condition: Condition
    model_status: str = "synthetic_demo"
    warning: str
    prediction: PredictionDetails
    trust: TrustSummary
    clinical_summary: str
    top_contributors: List[Contributor]
    recommendation: str
    clinician_review: ClinicianReview


heart_model = HeartDiseaseModel(); diabetes_model = DiabetesModel(); ckd_model = CKDModel()
pneumonia_model = PneumoniaModel(); stroke_model = StrokeRiskModel(); sepsis_model = SepsisModel(); liver_model = LiverDiseaseModel()

ecg_model = ECGModel(model_path=MODEL_ROOT / "ecg_model_ptbxl.pt") if IMAGING_AVAILABLE else None
cxr_model = ChestXrayModel(model_path=MODEL_ROOT / "cxr_model_chexpert.pt") if IMAGING_AVAILABLE else None
fusion_model = MultimodalFusionModel(model_path=MODEL_ROOT / "fusion_model_gbdt.joblib") if IMAGING_AVAILABLE else None
report_summarizer = ReportSummarizer() if IMAGING_AVAILABLE else None
ecg_report_summarizer = ECGReportSummarizer() if IMAGING_AVAILABLE else None
radiology_report_summarizer = RadiologyReportSummarizer() if IMAGING_AVAILABLE else None


def _require_imaging_model(model: Any, name: str):
    if model is None:
        raise HTTPException(status_code=503, detail=f"{name} is unavailable in this environment.")
    return model

CONDITIONS = [
    Condition(
        id="heart-disease",
        name="Heart Disease",
        endpoint="/predict/heart-disease",
        input_fields=list(HeartDiseaseInput.model_fields),
        example={
            "age": 62, "sex": 1, "cp": 0, "trestbps": 158, "chol": 245,
            "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
            "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2
        },
        model_status="candidate_unvalidated",
        data_source="real-data (UCI Cleveland)",
        warning="AUC=0.99 claim not reproducible; nested CV AUC=0.88; saved artifact broken. Do not use clinically."
    ),
    Condition(
        id="diabetes",
        name="Diabetes",
        endpoint="/predict/diabetes",
        input_fields=list(DiabetesInput.model_fields),
        example={
            "pregnancies": 6, "glucose": 148, "blood_pressure": 72,
            "skin_thickness": 35, "insulin": 0, "bmi": 33.6,
            "diabetes_pedigree": 0.627, "age": 50
        },
        model_status="synthetic_demo",
        data_source="synthetic-demo (Pima structure)",
        warning="SYNTHETIC DEMO ONLY - Model trained on synthetic data (AUC=0.55). No clinical validity. For UI/workflow demonstration only."
    ),
    Condition(
        id="chronic-kidney-disease",
        name="Chronic Kidney Disease",
        endpoint="/predict/chronic-kidney-disease",
        input_fields=list(CKDInput.model_fields),
        example={
            "age": 62, "bp": 80, "sg": 1.02, "al": 1, "su": 0,
            "rbc": 1, "pc": 1, "pcc": 0, "ba": 0, "bgr": 120,
            "bu": 40, "sc": 1.4, "sod": 140, "pot": 4.5,
            "hemo": 13.5, "pcv": 40, "wc": 7800, "rc": 4.5,
            "htn": 1, "dm": 1, "cad": 0, "appet": 1, "pe": 0, "ane": 0
        },
        model_status="synthetic_demo",
        data_source="synthetic-demo (CKD-EPI structure)",
        warning="SYNTHETIC DEMO ONLY - Model trained on synthetic data (AUC=0.51, F1=0.00). No clinical validity. For UI/workflow demonstration only."
    ),
    Condition(
        id="pneumonia",
        name="Pneumonia",
        endpoint="/predict/pneumonia",
        input_fields=list(PneumoniaInput.model_fields),
        example={},
    ),
    Condition(
        id="stroke-risk",
        name="Stroke Risk",
        endpoint="/predict/stroke-risk",
        input_fields=list(StrokeInput.model_fields),
        example={
            "age": 68, "bmi": 31.2, "systolic_bp": 165, "smoking": 1,
            "diabetes": 1, "heart_disease": 1, "exercise": 0,
            "family_history": 1, "atrial_fib": 0, "cholesterol": 245
        },
        model_status="synthetic_demo",
        data_source="synthetic-demo (CHADS₂-VASc structure)",
        warning="SYNTHETIC DEMO ONLY - Model trained on synthetic data (AUC=0.52, F1=0.00). No clinical validity. For UI/workflow demonstration only."
    ),
    Condition(
        id="sepsis",
        name="Sepsis",
        endpoint="/predict/sepsis",
        input_fields=list(SepsisInput.model_fields),
        example={
            "age": 68, "temperature": 38.2, "heart_rate": 118,
            "respiratory_rate": 28, "wbc_count": 16.8,
            "oxygen_saturation": 88, "map": 65, "lactate": 4.2,
            "sepsis_history": 1, "immunocompromised": 0
        },
        model_status="synthetic_demo",
        data_source="synthetic-demo (qSOFA structure)",
        warning="SYNTHETIC DEMO ONLY - Model trained on synthetic data (AUC=0.46, F1=0.00). WORSE THAN RANDOM. DANGEROUS if used clinically. For UI/workflow demonstration only."
    ),
    Condition(
        id="liver-disease",
        name="Liver Disease",
        endpoint="/predict/liver-disease",
        input_fields=list(LiverDiseaseInput.model_fields),
        example={
            "age": 62, "gender": 1, "total_bilirubin": 2.5,
            "direct_bilirubin": 1.2, "alkaline_phosphotase": 180,
            "sgpt": 85, "sgot": 92, "total_proteins": 7.2,
            "albumin": 3.8, "ag_ratio": 1.1
        },
        model_status="synthetic_demo",
        data_source="synthetic-demo (ILPD structure)",
        warning="SYNTHETIC DEMO ONLY - Model trained on synthetic data (AUC=0.50, F1=0.00). No clinical validity. For UI/workflow demonstration only."
    ),
]
CONDITION_BY_ID = {condition.id: condition for condition in CONDITIONS}
# Registry metadata overrides display values so the API cannot drift from the release policy.
for _condition in CONDITIONS:
    _metadata = get_model_metadata(_condition.id)
    _condition.model_status = _metadata["status"]
    _condition.data_source = _metadata["data_source"]
    _condition.warning = _metadata["warning"]


def _validate_prediction_payload(prediction_payload: Dict[str, Any]) -> PredictionResponse:
    """Hydrate pre-governance persisted demo records without losing them."""
    payload = dict(prediction_payload)
    condition_payload = payload.get("condition", {})
    condition_id = condition_payload.get("id") if isinstance(condition_payload, dict) else None
    if condition_id in MODEL_REGISTRY:
        metadata = get_model_metadata(condition_id)
        payload.setdefault("model_status", metadata["status"])
        payload.setdefault("warning", metadata["warning"])
    if isinstance(payload.get("trust"), dict) and payload.get("model_status") != "synthetic_demo":
        payload["trust"] = {
            **payload["trust"], "level": "Unvalidated model score",
            "summary": "The assigned-category model score does not quantify diagnostic certainty or clinical reliability.",
        }
    return PredictionResponse.model_validate(payload)


_twin_adapter = TypeAdapter(DigitalTwinTimeline)
_RETRYABLE_CLINICAL_WRITES = {
    "record_clinician_review", "add_vital_sign", "add_medication_event",
    "add_clinical_event", "correct_allergy_record", "save_medication_check",
}


def _clinical_retry(request, payload):
    key = request.headers.get("Idempotency-Key")
    if key is None:
        return None
    try:
        request_key = UUID(key)
    except ValueError:
        raise HTTPException(422, "Idempotency-Key must be a UUID.") from None
    identity = {
        "actor": request.state.user["username"],
        "action": request.state.audit_action,
        "resource": json.dumps(request.path_params, sort_keys=True),
        "request_key": request_key,
    }
    encoded = json.dumps(jsonable_encoder(payload, exclude_unset=True), sort_keys=True, separators=(",", ":"))
    return identity, sha256(encoded.encode()).hexdigest()


def _workspace_operation(function, *, write: bool):
    parameters = signature(function)

    @wraps(function)
    def locked(*args, **kwargs):
        arguments = parameters.bind(*args, **kwargs).arguments
        request = workspace.current_request.get()
        patient_id = arguments.get("patient_id") or getattr(arguments.get("payload"), "patient_id", None)
        if function.__name__ in {"ingest_ehr", "import_ehr_records"}:
            patient_id = None
        elif patient_id is None and request is not None:
            patient_id = getattr(request.state, "patient_id", None)
        with workspace_transaction(write, patient_id):
            workspace.recheck_patient_access(request, patient_id)
            retry = (
                _clinical_retry(request, arguments["payload"])
                if request is not None and function.__name__ in _RETRYABLE_CLINICAL_WRITES
                else None
            )
            if retry is not None:
                identity, digest = retry
                prior = postgres_store.read_clinical_retry(identity)
                if prior is not None:
                    if prior["request_digest"] != digest:
                        raise HTTPException(409, "Idempotency key already used for different inputs.")
                    request.state.audit_action += " (idempotent replay)"
                    workspace.audit_mutation(request)
                    return prior["response"]
            result = function(*args, **kwargs)
            if write and request is not None:
                workspace.audit_mutation(request)
            if retry is not None:
                postgres_store.save_clinical_retry(identity, digest, jsonable_encoder(result))
            return result
    return locked


def _serialize_demo_write(function):
    return _workspace_operation(function, write=True)


def _read_workspace(function):
    return _workspace_operation(function, write=False)


def _twin_record(timeline: DigitalTwinTimeline) -> dict[str, Any]:
    return _twin_adapter.dump_python(timeline, mode="json", exclude={"predictions", "risk_trajectories"})


def _profile_for_twin(timeline: DigitalTwinTimeline) -> PatientProfile:
    patient = timeline.patient
    existing = _hydrate_patient(patient.patient_id)
    return PatientProfile(
        patient_id=patient.patient_id,
        display_name=patient.display_name,
        created_at=patient.created_at,
        age=patient.age,
        sex=patient.sex or "not_recorded",
        notes=existing.notes if existing else None,
    )


def _save_twin(timeline: DigitalTwinTimeline) -> None:
    profile = _profile_for_twin(timeline)
    save_patient_record(profile.model_dump(mode="json"), _twin_record(timeline))


def _hydrate_patient(patient_id: str) -> PatientProfile | None:
    record = get_patient_record(patient_id)
    return PatientProfile.model_validate(record) if record is not None else None


def _hydrate_prediction(prediction_id: str) -> PredictionResponse | None:
    record = get_prediction_record(prediction_id)
    return _validate_prediction_payload(record) if record is not None else None


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "MedTwinAI", "schema_version": "1.0"}


def _coerce_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        if value.startswith("["):
            try:
                parsed = json.loads(value)
                return _coerce_list(parsed)
            except Exception:
                pass
        return [p.strip() for p in value.replace(";", ",").split(",") if p.strip()]
    return [str(value).strip()]


def _coerce_mapping(value: Any) -> Dict[str, float]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return {str(k): float(v) for k, v in value.items() if v is not None}
    if isinstance(value, str):
        if value.startswith("{"):
            try:
                parsed = json.loads(value)
                return _coerce_mapping(parsed)
            except Exception:
                pass
        pairs: Dict[str, float] = {}
        for chunk in value.replace(";", ",").split(","):
            if not chunk or ":" not in chunk:
                continue
            key, val = chunk.split(":", 1)
            try:
                pairs[key.strip()] = float(val.strip())
            except ValueError:
                continue
        return pairs
    return {}


def _parse_ehr_import_records(payload: EHRImportRequest) -> List[Dict[str, Any]]:
    if payload.records:
        records = payload.records
    elif payload.csv_text:
        reader = csv.DictReader(io.StringIO(payload.csv_text), strict=True)
        try:
            records = []
            for record in reader:
                if len(records) >= MAX_IMPORT_RECORDS:
                    raise HTTPException(422, "Too many EHR records in one import.")
                if None in record:
                    raise HTTPException(422, "CSV row has more values than columns.")
                records.append(record)
        except csv.Error as exc:
            raise HTTPException(422, "Invalid EHR CSV.") from exc
    else:
        raise HTTPException(status_code=400, detail="Provide records or csv_text for EHR import.")

    normalized: List[Dict[str, Any]] = []
    for row_number, raw in enumerate(records, start=1):
        if raw is None:
            continue
        row = dict(raw)
        try:
            raw_date = row.get("encounter_date") or row.get("date")
            encounter_date = parse_encounter_date(raw_date) if raw_date else None
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Invalid encounter date in record {row_number}.") from exc
        record = {
            "patient_id": row.get("patient_id") or row.get("patientId") or row.get("MRN")
                or "import-" + sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:32],
            "display_name": row.get("display_name") or row.get("patient_name") or row.get("name") or "Imported patient",
            "age": row.get("age"),
            "sex": row.get("sex") or row.get("gender") or "not_recorded",
            "conditions": _coerce_list(row.get("conditions") or row.get("diagnoses") or row.get("diagnosis")),
            "current_medications": _coerce_list(row.get("current_medications") or row.get("medications") or row.get("active_medications")),
            "labs": _coerce_mapping(row.get("labs") or row.get("lab_values") or row.get("lab_results")),
            "vitals": _coerce_mapping(row.get("vitals") or row.get("vital_signs") or row.get("vital_values")),
            "medication_history": [],
            "allergies": row.get("allergies", []),
            "allergy_status": row.get("allergy_status"),
            "allergy_records": row.get("allergy_records", []),
            "measurements": row.get("measurements", []),
            "encounter_date": encounter_date,
        }
        if row.get("medication_history"):
            try:
                history = json.loads(row["medication_history"]) if isinstance(row["medication_history"], str) and row["medication_history"].startswith("[") else row["medication_history"]
                if isinstance(history, list):
                    record["medication_history"] = history
            except Exception:
                pass
        normalized.append(record)
    return normalized


@app.get("/conditions", response_model=List[Condition], tags=["catalog"])
def list_conditions():
    """List every supported condition, endpoint, accepted fields, and a runnable example."""
    return CONDITIONS


@app.post("/ehr/ingest", response_model=EHRIngestionResult, tags=["ehr"])
@_serialize_demo_write
def ingest_ehr(payload: EHRIngestionInput, request: Request):
    """Ingest EHR-style patient data into the longitudinal digital-twin model."""
    result = _import_encounters([payload.model_dump()])
    request.state.audit_patient_ids = result.patient_ids
    return result


@app.post("/ehr/import", response_model=EHRIngestionResult, tags=["ehr"])
@_serialize_demo_write
def import_ehr_records(payload: EHRImportRequest, request: Request):
    """Import multiple patient records from hospital-style CSV or JSON payloads."""
    result = _import_encounters(_parse_ehr_import_records(payload))
    request.state.audit_patient_ids = list(dict.fromkeys(result.patient_ids))
    return result


def _import_encounters(records: list[dict[str, Any]]) -> EHRIngestionResult:
    staged: dict[str, DigitalTwinTimeline] = {}
    imported = []
    for row_number, record in enumerate(records, start=1):
        try:
            if record.get("encounter_date") is not None:
                record = {**record, "encounter_date": parse_encounter_date(record["encounter_date"])}
            incoming = EHRIngestionPipeline.build_timeline(record, register=False)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Invalid data in record {row_number}.") from exc
        patient_id = incoming.patient.patient_id
        timeline = staged.get(patient_id)
        if timeline is None and _hydrate_patient(patient_id) is not None:
            timeline = _convert_to_digital_twin(patient_id)
        digest = sha256(json.dumps(jsonable_encoder(record), sort_keys=True).encode()).hexdigest()
        if timeline is None or not any(
            event.source == "ehr_import" and event.metadata.get("encounter_key") == digest
            for event in timeline.clinical_events
        ):
            timeline = _append_imported_encounter(timeline, incoming, record, digest)
            staged[patient_id] = timeline
        patient = timeline.patient
        imported.append(EHRIngestionSummary(
            patient_id=patient.patient_id,
            display_name=patient.display_name,
            conditions=patient.primary_conditions,
            active_medications=[m.drug_name for m in active_medications(timeline)],
            vital_count=len(timeline.vital_signs),
            event_count=len(timeline.clinical_events),
        ))
    if staged:
        profiles = {patient_id: _profile_for_twin(timeline) for patient_id, timeline in staged.items()}
        save_patient_records([
            (profiles[patient_id].model_dump(mode="json"), _twin_record(timeline))
            for patient_id, timeline in staged.items()
        ])
    return EHRIngestionResult(
        status="success",
        ingested_records=len(imported),
        patient_ids=[item.patient_id for item in imported],
        patients=imported,
        summary={
            "total_patients": len(imported),
            "total_conditions": sum(len(item.conditions) for item in imported),
            "total_active_medications": sum(len(item.active_medications) for item in imported),
        },
    )


def _append_imported_encounter(
    existing: DigitalTwinTimeline | None, incoming: DigitalTwinTimeline, record: dict[str, Any], digest: str
) -> DigitalTwinTimeline:
    encounter_date = parse_encounter_date(record.get("encounter_date") or record.get("date") or incoming.patient.updated_at)
    incoming_profile = incoming.patient
    if existing is None:
        timeline = incoming
        if incoming_profile.allergy_status != "unknown":
            incoming_profile.allergy_status_at = encounter_date
    else:
        timeline = deepcopy(existing)
        profile = timeline.patient
        incoming_name = record.get("display_name") or record.get("patient_name") or record.get("name")
        if incoming_name and incoming_name not in {"Demo patient", "Imported patient"}:
            profile.display_name = incoming.patient.display_name
        profile.age = incoming.patient.age or profile.age
        if incoming.patient.sex != "not_recorded":
            profile.sex = incoming.patient.sex
        profile.primary_conditions = list(dict.fromkeys(profile.primary_conditions + incoming.patient.primary_conditions))
        status_at = profile.allergy_status_at
        if status_at is None and profile.allergy_status != "unknown":
            # Older persisted twins lack the status timestamp. Use the available encounter
            # and allergy dates as a conservative bound before accepting a replacement.
            status_at = max(
                [parse_encounter_date(item.recorded_at) for item in profile.allergy_records]
                + [parse_encounter_date(event.occurred_at) for event in timeline.clinical_events
                   if event.source == "ehr_import" and "encounter_key" in event.metadata],
                default=parse_encounter_date(profile.created_at),
            )
            profile.allergy_status_at = status_at
        status = incoming_profile.allergy_status
        if status != "unknown" and (
            status_at is None or encounter_date > status_at
            or (encounter_date == status_at and status == "known")
        ):
            profile.allergies = (
                list(dict.fromkeys(profile.allergies + incoming_profile.allergies))
                if status == "known" else []
            )
            profile.allergy_status = status
            profile.allergy_status_at = encounter_date
        existing_allergies = {
            (item.substance.casefold(), tuple(reaction.casefold() for reaction in item.reactions), item.recorded_at)
            for item in profile.allergy_records
        }
        for item in incoming.patient.allergy_records:
            identity = (item.substance.casefold(), tuple(reaction.casefold() for reaction in item.reactions), item.recorded_at)
            if identity not in existing_allergies:
                profile.allergy_records.append(item)
                existing_allergies.add(identity)
        profile.updated_at = incoming.patient.updated_at
        for medication in incoming.patient.current_medications:
            duplicate = next((current for current in profile.current_medications if current == medication), None)
            if duplicate is not None:
                continue
            if medication.event_type == EventType.MEDICATION_STOP:
                effective_at = medication.stopped_at or medication.started_at or incoming.patient.updated_at
            else:
                effective_at = medication.started_at or incoming.patient.updated_at
            close_medication_courses(profile.current_medications, medication.drug_name, utc(effective_at))
            profile.current_medications.append(medication)
        for vital in incoming.vital_signs:
            if vital not in timeline.vital_signs:
                timeline.add_vital_sign(vital)
        for event in incoming.clinical_events:
            timeline.add_event(event)
    timeline.add_event(ClinicalEvent(
        event_type=EventType.CLINICAL_NOTE,
        title="Imported EHR encounter",
        occurred_at=encounter_date,
        source="ehr_import",
        metadata={"encounter_key": digest},
    ))
    return timeline


@app.get("/patients", response_model=List[PatientProfile], tags=["digital twin"])
@_read_workspace
def list_patients(request: Request, q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
                  limit: Annotated[int | None, Query(ge=1, le=100)] = None):
    """List all known demo and imported patient profiles."""
    user = getattr(request.state, "user", None)
    allowed = sorted(workspace.assigned_patients(user)) if user and user["role"] != "administrator" else None
    patients = [PatientProfile.model_validate(profile) for profile in get_patient_profiles(allowed)]
    if user and user["role"] == "administrator":
        with postgres_store.state_connection() as connection:
            owned_ids = set(connection.execute(text(
                "SELECT patient_id FROM medtwin_patient_owners"
            )).scalars())
        patients = [patient for patient in patients if patient.patient_id not in owned_ids]
    if q is not None:
        search = q.strip().casefold()
        if not search or not search.isprintable():
            raise HTTPException(422, "Invalid patient search.")
        patients = [patient for patient in patients if search in patient.display_name.casefold()
                    or search in patient.patient_id.casefold()]
    if limit is not None:
        patients = patients[:limit]
    request.state.audit_patient_ids = [patient.patient_id for patient in patients]
    return patients


@app.post("/patients", response_model=PatientProfile, status_code=201, tags=["digital twin"])
@_serialize_demo_write
def create_patient(payload: PatientProfileInput, request: Request):
    """Create a demo-only patient profile for grouping predictions."""
    patient = PatientProfile(
        patient_id=str(uuid4()),
        created_at=datetime.now(timezone.utc),
        **payload.model_dump(),
    )
    save_patient_record(patient.model_dump(mode="json"))
    request.state.audit_patient_ids = [patient.patient_id]
    return patient


class DemographicsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: Annotated[ManualText, Field(max_length=100)] | None = None
    age: Annotated[int, Field(strict=True, ge=0, le=120)] | None = None
    sex: Literal["female", "male", "intersex", "not_recorded"] | None = None
    notes: Annotated[str, Field(max_length=500)] | None = None


def _phase11_actor(request: Request, patient_id: str,
                   role: str | tuple[str, ...] | None = None) -> str:
    """Revalidate the session inside the patient transaction, before reads or writes."""
    if not workspace.AUTH_ENABLED:
        raise HTTPException(401, "An authenticated workspace is required.")
    token = request.cookies.get(workspace.COOKIE)
    if not token:
        raise HTTPException(401, "Sign in to the workspace.")
    with postgres_store.state_connection() as conn:
        actor = conn.execute(text("SELECT * FROM medtwin_lock_session(:digest)"),
                             {"digest": workspace.session_digest(token)}).one_or_none()
        user = getattr(request.state, "user", None)
        if actor is None or user is None or user["username"] != actor.username or user["role"] != actor.role:
            raise HTTPException(401, "Sign in to the workspace.")
        allowed_roles = (role,) if isinstance(role, str) else role
        if allowed_roles is not None and actor.role not in allowed_roles:
            raise HTTPException(403, "This action requires the appropriate workspace role.")
        if actor.role == "clinician_reviewer" and not conn.execute(
                text("SELECT medtwin_lock_assignment(:actor, :patient)"),
                {"actor": actor.username, "patient": patient_id},
        ).scalar_one():
            raise HTTPException(403, "Patient assignment is no longer active.")
        if actor.role == "doctor":
            access = getattr(request.state, "patient_access_event", {})
            if access.get("scope") is None:
                raise HTTPException(403, "Patient-approved clinical scope is required.")
            allowed, _ = patient_access.access_allowed(
                actor.username, actor.role, patient_id, access["scope"],
            )
            if not allowed:
                raise HTTPException(403, "Patient access is no longer active.")
        if actor.role == "patient":
            allowed, _ = patient_access.access_allowed(actor.username, actor.role, patient_id, None)
            if not allowed:
                raise HTTPException(403, "Patient ownership is no longer active.")
    return actor.username


def _validate_manual_patient_id(patient_id: str) -> None:
    if (not patient_id or len(patient_id) > 128 or patient_id != patient_id.strip()
            or not patient_id.isprintable() or "/" in patient_id or chr(92) in patient_id):
        raise HTTPException(422, "Invalid patient identifier.")


@app.patch("/patients/{patient_id}", response_model=PatientProfile, tags=["digital twin"])
@_serialize_demo_write
def update_patient_demographics(patient_id: str, payload: DemographicsPatch, request: Request):
    _phase11_actor(request, patient_id, "administrator")
    _validate_manual_patient_id(patient_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes or any(value is None and key != "notes" for key, value in changes.items()):
        raise HTTPException(422, "Provide permitted demographic fields with non-null values.")
    patient = _hydrate_patient(patient_id)
    if patient is None:
        raise HTTPException(404, "Patient not found.")
    updated = PatientProfile.model_validate({**patient.model_dump(), **changes})
    record = get_twin_record(patient_id)
    if record is not None:
        record = deepcopy(record)
        for key in ("display_name", "age", "sex"):
            if key in changes:
                record["patient"][key] = changes[key]
        record["patient"]["updated_at"] = datetime.now(timezone.utc).isoformat()
    save_patient_record(updated.model_dump(mode="json"), record)
    return updated



@app.get("/patients/{patient_id}", response_model=PatientTimeline, tags=["digital twin"])
@_read_workspace
def get_patient_timeline(patient_id: str):
    patient = _hydrate_patient(patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Demo patient not found.")
    predictions = [_validate_prediction_payload(item) for item in get_patient_predictions(patient_id)]
    return PatientTimeline(patient=patient, predictions=predictions)


# Enhanced Digital Twin Endpoints

def _convert_to_digital_twin(patient_id: str) -> DigitalTwinTimeline:
    """Convert legacy patient to enhanced digital twin if needed."""
    legacy_patient = _hydrate_patient(patient_id)
    if not legacy_patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    record = get_twin_record(patient_id)
    timeline = _twin_adapter.validate_python(record) if record is not None else DigitalTwinTimeline(
        DigitalTwinPatient(
            patient_id=legacy_patient.patient_id,
            display_name=legacy_patient.display_name,
            age=legacy_patient.age,
            sex=legacy_patient.sex,
            created_at=legacy_patient.created_at,
            updated_at=datetime.now(timezone.utc),
        )
    )
    if timeline.patient.allergies and timeline.patient.allergy_status == "unknown":
        timeline.patient.allergy_status = "known"
    if timeline.patient.allergies and not timeline.patient.allergy_records:
        timeline.patient.allergy_records = [
            AllergyRecord(substance=name, source="legacy_record")
            for name in timeline.patient.allergies
        ]
    
    # Migrate existing predictions
    for record in get_patient_predictions(patient_id):
        _add_prediction_to_twin(timeline, _validate_prediction_payload(record))
    return timeline


def _add_prediction_to_twin(timeline: DigitalTwinTimeline, prediction: PredictionResponse | SyntheticDemoResponse) -> None:
    entry = {
        "prediction_id": prediction.prediction_id,
        "condition": prediction.condition.id,
        "risk_category": prediction.prediction.label,
        "confidence": prediction.prediction.confidence_percent,
        "generated_at": prediction.generated_at,
        "top_contributors": [contributor.model_dump() for contributor in prediction.top_contributors],
        "explanation": prediction.clinical_summary,
        "recommendation": prediction.recommendation,
    }
    if isinstance(prediction, PredictionResponse):
        entry.update(prediction.model_dump(
            include={"model_version", "decision_threshold", "inputs_used", "image_input"}, exclude_none=True,
        ))
    timeline.add_prediction(entry)


@app.post("/digital-twin", response_model=DigitalTwinPatientOutput, status_code=201, tags=["digital twin"])
@_serialize_demo_write
def create_digital_twin_endpoint(payload: DigitalTwinPatientInput, request: Request):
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
        allergies=list(dict.fromkeys(payload.allergies + [item.substance for item in payload.allergy_records])),
        allergy_status=payload.allergy_status or ("known" if payload.allergies or payload.allergy_records else "unknown"),
        allergy_records=[
            AllergyRecord(
                substance=item.substance,
                reactions=item.reactions,
                recorded_at=item.recorded_at or datetime.now(timezone.utc),
                source=item.source,
                severity=item.severity,
            )
            for item in payload.allergy_records
        ],
        primary_care_provider=payload.primary_care_provider,
        care_team=payload.care_team,
        language=payload.language,
        timezone=payload.timezone,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    _save_twin(DigitalTwinTimeline(patient))
    request.state.audit_patient_ids = [patient.patient_id]
    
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
        allergy_status=patient.allergy_status,
        allergy_records=patient.allergy_records,
        current_medications=[],
        primary_care_provider=patient.primary_care_provider,
        care_team=patient.care_team,
        language=patient.language,
        timezone=patient.timezone,
        created_at=patient.created_at,
        updated_at=patient.updated_at,
    )


@app.get("/digital-twin/{patient_id}", response_model=DigitalTwinTimelineOutput, tags=["digital twin"])
@_read_workspace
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
            recorded_at=v.recorded_at,
            source=v.source,
            reference_range=v.reference_range,
            is_abnormal=v.is_abnormal,
            notes=v.notes
        ) for v in chart_measurements(timeline)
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
            allergy_status=patient.allergy_status,
            allergy_records=patient.allergy_records,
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
                    notes=m.notes,
                    source=m.source,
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
@_serialize_demo_write
def add_vital_sign(patient_id: str, payload: VitalSignInput):
    """Add a vital sign / lab measurement to the digital twin."""
    timeline = deepcopy(_convert_to_digital_twin(patient_id))
    
    try:
        vital_type = VitalType(payload.vital_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown vital type: {payload.vital_type}")
    
    vital = VitalSign(
        vital_type=vital_type,
        value=payload.value,
        unit=payload.unit,
        measured_at=parse_encounter_date(payload.measured_at or datetime.now(timezone.utc)),
        recorded_at=parse_encounter_date(payload.recorded_at or datetime.now(timezone.utc)),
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
        occurred_at=vital.measured_at,
        source=payload.source,
        severity="info" if not vital.is_abnormal else "warning",
        metadata={"vital_type": vital_type.value, "value": payload.value, "unit": payload.unit}
    )
    timeline.add_event(event)
    
    patient = timeline.patient
    patient.updated_at = datetime.now(timezone.utc)
    _save_twin(timeline)
    
    return VitalSignOutput(
        vital_type=vital.vital_type.value,
        value=vital.value,
        unit=vital.unit,
        measured_at=vital.measured_at,
        recorded_at=vital.recorded_at,
        source=vital.source,
        reference_range=vital.reference_range,
        is_abnormal=vital.is_abnormal,
        notes=vital.notes
    )


@app.post("/digital-twin/{patient_id}/medications", response_model=MedicationEventOutput, tags=["digital twin"])
@_serialize_demo_write
def add_medication_event(patient_id: str, payload: MedicationEventInput):
    """Add a medication event (start/stop/change) to the digital twin."""
    timeline = deepcopy(_convert_to_digital_twin(patient_id))
    
    try:
        event_type = EventType(payload.event_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown event type: {payload.event_type}")
    
    request = workspace.current_request.get()
    user = getattr(request.state, "user", None) if request else None
    med_event = MedicationEvent(
        drug_name=payload.drug_name,
        dose=payload.dose,
        route=payload.route,
        frequency=payload.frequency,
        event_type=event_type,
        started_at=parse_encounter_date(payload.started_at) if payload.started_at else None,
        stopped_at=parse_encounter_date(payload.stopped_at) if payload.stopped_at else None,
        recorded_at=parse_encounter_date(payload.recorded_at or datetime.now(timezone.utc)),
        indication=payload.indication,
        prescriber=user["username"] if user and user["role"] == "clinician_reviewer" else payload.prescriber,
        notes=payload.notes,
        source=payload.source,
    )
    
    if event_type not in {EventType.MEDICATION_START, EventType.MEDICATION_STOP, EventType.MEDICATION_CHANGE}:
        raise HTTPException(422, "Use a medication start, stop, or change event.")
    patient = timeline.patient
    if event_type == EventType.MEDICATION_STOP:
        med_event.stopped_at = med_event.stopped_at or med_event.started_at or med_event.recorded_at
        effective_at = med_event.stopped_at
    else:
        med_event.started_at = med_event.started_at or med_event.recorded_at
        effective_at = med_event.started_at
    if med_event.started_at and med_event.stopped_at and med_event.stopped_at < med_event.started_at:
        raise HTTPException(422, "Medication stop precedes its start.")
    if event_type in {EventType.MEDICATION_STOP, EventType.MEDICATION_CHANGE}:
        close_medication_courses(patient.current_medications, med_event.drug_name, effective_at)
    patient.current_medications.append(med_event)

    # Add clinical event
    event = ClinicalEvent(
        event_type=event_type,
        title=f"Medication {event_type.value.replace('medication_', '')}: {payload.drug_name} {payload.dose} {payload.route} {payload.frequency}",
        description=payload.indication or "",
        occurred_at=effective_at,
        recorded_at=med_event.recorded_at,
        source=med_event.source,
        severity="info",
        metadata={"drug": payload.drug_name, "dose": payload.dose, "route": payload.route, "frequency": payload.frequency}
    )
    timeline.add_event(event)
    
    patient.updated_at = datetime.now(timezone.utc)
    _save_twin(timeline)
    
    return MedicationEventOutput(
        drug_name=med_event.drug_name,
        dose=med_event.dose,
        route=med_event.route,
        frequency=med_event.frequency,
        event_type=med_event.event_type.value,
        started_at=med_event.started_at,
        stopped_at=med_event.stopped_at,
        recorded_at=med_event.recorded_at,
        indication=med_event.indication,
        prescriber=med_event.prescriber,
        notes=med_event.notes,
        source=med_event.source,
    )


@app.post("/digital-twin/{patient_id}/events", response_model=ClinicalEventOutput, tags=["digital twin"])
@_serialize_demo_write
def add_clinical_event(patient_id: str, payload: ClinicalEventInput):
    """Add a clinical event to the digital twin timeline."""
    timeline = deepcopy(_convert_to_digital_twin(patient_id))
    
    try:
        event_type = EventType(payload.event_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown event type: {payload.event_type}")
    
    if event_type in {EventType.CONSULTATION, EventType.PATIENT_REPORT, EventType.MANUAL_ENTRY}:
        raise HTTPException(422, "Use the dedicated medical history submission route.")

    event = ClinicalEvent(
        event_type=event_type,
        title=payload.title,
        description=payload.description,
        occurred_at=parse_encounter_date(payload.occurred_at or datetime.now(timezone.utc)),
        source=payload.source,
        severity=payload.severity,
        metadata=payload.metadata,
        related_prediction_id=payload.related_prediction_id,
        related_drug_safety_id=payload.related_drug_safety_id,
    )
    timeline.add_event(event)
    
    patient = timeline.patient
    patient.updated_at = datetime.now(timezone.utc)
    _save_twin(timeline)
    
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
@_read_workspace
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
@_read_workspace
def simulate_what_if(patient_id: str, payload: WhatIfScenarioInput):
    """Run a what-if simulation for treatment changes."""
    timeline = _convert_to_digital_twin(patient_id)
    
    if payload.vital_changes or payload.condition_changes:
        raise HTTPException(422, "Vital and condition counterfactuals are unsupported.")
    if not payload.medication_changes or len(payload.medication_changes) > 20:
        raise HTTPException(422, "Supply between one and twenty proposed medication additions.")
    assessments = []
    for change in payload.medication_changes:
        drug = change.get("drug")
        if change.get("action") != "add" or not isinstance(drug, str) or not drug.strip() or set(change) - {"action", "drug"}:
            raise HTTPException(422, "Only named medication additions without dose changes are supported.")
        assessments.append(_medication_assessment_response(
            MedicationAssessmentInput(medication_name=drug), patient_id=patient_id,
        ).model_dump(mode="json"))
    chart = _medication_check_context(timeline)
    interaction_check = check_drug_interactions(DrugInteractionCheckInput(
        drugs=[*chart.current_medications, *(change["drug"] for change in payload.medication_changes)],
    )) if len(chart.current_medications) + len(payload.medication_changes) >= 2 else None
    return WhatIfScenarioOutput(
        scenario_id=str(uuid4()),
        name=payload.name,
        description=payload.description,
        created_at=datetime.now(timezone.utc),
        medication_changes=payload.medication_changes,
        vital_changes=[],
        condition_changes=[],
        drug_safety_impact={
            "assessments_against_documented_chart": assessments,
            "proposed_list_interactions": interaction_check.model_dump(mode="json") if interaction_check else None,
        },
        clinical_summary="Experimental catalog check. Treatment effects and disease-risk changes are unavailable.",
    )


@app.get("/digital-twin/{patient_id}/summary", response_model=ClinicalSummaryOutput, tags=["digital twin"])
@_read_workspace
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
        if period_start is None or e.occurred_at >= period_start
    ]
    recent_predictions = [
        p for p in timeline.predictions
        if period_start is None or (p.get("generated_at") and p["generated_at"] >= period_start)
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
    active_meds = active_medications(timeline)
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
        current_manual_entries=[row for row in manual_entries(timeline) if row.superseded_by is None],
        confidence=summary.confidence
    )


class TwinActivity(BaseModel):
    id: str
    kind: str
    occurred_at: datetime
    title: str
    details: dict[str, Any] = Field(default_factory=dict)


@app.get("/digital-twin/{patient_id}/activity", response_model=list[TwinActivity], tags=["digital twin"])
@_read_workspace
def get_twin_activity(patient_id: str, request: Request):
    timeline = _convert_to_digital_twin(patient_id)
    activity = [
        TwinActivity(id=event.event_id, kind=event.event_type.value, occurred_at=event.occurred_at,
                     title=event.title, details={"description": event.description, "source": event.source})
        for event in timeline.clinical_events
    ]
    activity.extend(
        TwinActivity(id=f"vital-{index}", kind="measurement", occurred_at=vital.measured_at,
                     title=vital.vital_type.value.replace("_", " ").title(),
                     details={"value": vital.value, "unit": vital.unit, "source": vital.source})
        for index, vital in enumerate(timeline.vital_signs)
    )
    for index, medication in enumerate(timeline.patient.current_medications):
        for action, timestamp in (("start", medication.started_at), ("stop", medication.stopped_at)):
            if timestamp is not None:
                activity.append(TwinActivity(
                    id=f"medication-{index}-{action}", kind=f"medication_{action}", occurred_at=timestamp,
                    title=f"{medication.drug_name} · {action}", details={"recorded dose": medication.dose},
                ))
    for entry in timeline.predictions:
        prediction = _hydrate_prediction(entry["prediction_id"])
        if prediction is None:
            continue
        activity.append(TwinActivity(
            id=f"prediction-{prediction.prediction_id}", kind="prediction", occurred_at=prediction.generated_at,
            title=f"{prediction.condition.name} · {prediction.prediction.label}",
            details={"model version": getattr(prediction, "model_version", None),
                     "inputs": getattr(prediction, "inputs_used", None),
                     "image input": getattr(prediction, "image_input", None),
                     "model confidence (%)": prediction.prediction.confidence_percent},
        ))
        review = prediction.clinician_review
        if review.reviewed_at is not None:
            activity.append(TwinActivity(
                id=f"review-{prediction.prediction_id}", kind="review", occurred_at=review.reviewed_at,
                title=f"{prediction.condition.name} review · {review.status.replace('_', ' ')}",
                details={"reviewer": review.clinician_id, "note": review.note},
            ))
    user = getattr(request.state, "user", None)
    if user is None or user["role"] != "researcher":
        for entry in timeline.drug_safety_checks:
            if "check_id" in entry and "assessment" in entry:
                assessment = entry["assessment"]
                activity.append(TwinActivity(
                    id=f"check-{entry['check_id']}", kind="medication_check", occurred_at=entry["saved_at"],
                    title=f"Saved medication check · {assessment['resolved_drug_name'] or assessment['medication_name']}",
                    details={"prototype risk": assessment["medication_risk_level"] if assessment["resolved_drug_name"] else None,
                             "catalog coverage": assessment.get("drug_coverage_status"),
                             "recorded allergy matches": assessment.get("recorded_allergy_matches"),
                             "interactions": assessment["interactions"], "contraindications": assessment["contraindications"]},
                ))
    return sorted(activity, key=lambda entry: (parse_encounter_date(entry.occurred_at), entry.id), reverse=True)


class MedicalHistoryEvent(BaseModel):
    patient_id: str
    event_id: str
    event_type: str
    occurred_at: datetime | None
    recorded_at: datetime | None
    source: str
    author: str | None = None
    verification_status: Literal["unverified", "patient_reported", "clinician_recorded"]
    document_reference: UUID | None = None
    corrects_event_id: UUID | None = None
    quality_flags: list[str] = Field(default_factory=list)
    data: dict[str, Any]


class HistorySubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: UUID
    occurred_at: datetime
    title: str = Field(min_length=1, max_length=160)
    document_reference: UUID | None = None
    corrects_event_id: UUID | None = None


class ConsultationSubmission(HistorySubmission):
    diagnoses: list[Annotated[str, Field(min_length=1, max_length=120)]] = Field(default_factory=list, max_length=30)
    notes: str | None = Field(default=None, max_length=2000)


class ReportSubmission(HistorySubmission):
    observation_name: str = Field(min_length=1, max_length=120)
    value: float | None = Field(default=None, allow_inf_nan=False)
    unit: str | None = Field(default=None, max_length=40)


def _submit_history_event(patient_id: str, payload: HistorySubmission, event_type: EventType, request: Request):
    if payload.occurred_at.tzinfo is None or utc(payload.occurred_at) > datetime.now(timezone.utc):
        raise HTTPException(422, "Event timestamp must include a timezone and cannot be in the future.")
    user = getattr(request.state, "user", None)
    if event_type == EventType.CONSULTATION and user and user["role"] not in {
        "clinician_reviewer", "doctor",
    }:
        raise HTTPException(403, "Consultation submission requires the clinician reviewer role.")
    timeline = _convert_to_digital_twin(patient_id)
    metadata = {
        "author": user["username"] if user else None,
        "verification_status": (
            "patient_reported" if event_type == EventType.PATIENT_REPORT else
            "clinician_recorded" if user else "unverified"
        ),
        "document_reference": str(payload.document_reference) if payload.document_reference else None,
        "corrects_event_id": str(payload.corrects_event_id) if payload.corrects_event_id else None,
        "details": payload.model_dump(mode="json", exclude=set(HistorySubmission.model_fields)),
    }
    event_id = str(payload.event_id)
    existing = next((event for event in timeline.clinical_events if event.event_id == event_id), None)
    if existing is not None:
        if (existing.event_type, existing.title, utc(existing.occurred_at), existing.metadata) != (
            event_type, payload.title, utc(payload.occurred_at), metadata,
        ):
            raise HTTPException(409, "Event identifier already exists with different content.")
    else:
        if payload.corrects_event_id and not any(
            event.event_id == str(payload.corrects_event_id) and event.event_type == event_type
            for event in timeline.clinical_events
        ):
            raise HTTPException(422, "Correction must reference an existing event of the same type for this patient.")
        timeline.add_event(ClinicalEvent(
            event_id=event_id, event_type=event_type, title=payload.title,
            occurred_at=utc(payload.occurred_at), recorded_at=datetime.now(timezone.utc),
            source="patient_submission" if event_type == EventType.PATIENT_REPORT else "consultation",
            metadata=metadata,
        ))
        _save_twin(timeline)
    return next(event for event in normalized_history(timeline) if event["event_id"] == event_id)


def _manual_timeline(patient_id: str) -> DigitalTwinTimeline:
    _validate_manual_patient_id(patient_id)
    record = get_twin_record(patient_id)
    if record is None:
        return _convert_to_digital_twin(patient_id)
    timeline = _twin_adapter.validate_python(record)
    if timeline.patient.patient_id != patient_id:
        raise HTTPException(404, "Patient not found.")
    return timeline


@app.post("/patients/{patient_id}/medical-history/entries", response_model=ManualEntryOutput, tags=["medical history"])
@_serialize_demo_write
def create_manual_entry(patient_id: str, payload: ManualEntryInput, request: Request):
    author = _phase11_actor(request, patient_id, ("clinician_reviewer", "doctor"))
    timeline = _manual_timeline(patient_id)
    size = len(timeline.clinical_events)
    try:
        entry = append_entry(timeline, payload, author)
    except ValueError as error:
        if str(error) in {"entry_conflict", "stale_predecessor"}:
            raise HTTPException(409, "Entry identifier or correction predecessor conflicts.") from None
        if str(error) == "invalid_predecessor":
            raise HTTPException(422, "Correction must reference matching evidence in this patient history.") from None
        raise
    if len(timeline.clinical_events) != size:
        _save_twin(timeline)
    return entry


@app.get("/patients/{patient_id}/medical-history/entries", response_model=list[ManualEntryOutput], tags=["medical history"])
@_read_workspace
def list_manual_entries(patient_id: str, request: Request, current_only: bool = False):
    _phase11_actor(request, patient_id)
    rows = manual_entries(_manual_timeline(patient_id))
    return [row for row in rows if row.superseded_by is None] if current_only else rows



@app.get("/patients/{patient_id}/medical-history", response_model=list[MedicalHistoryEvent], tags=["medical history"])
@_read_workspace
def get_medical_history(patient_id: str):
    return normalized_history(_convert_to_digital_twin(patient_id))


@app.post("/patients/{patient_id}/medical-history/patient-reports", response_model=MedicalHistoryEvent, tags=["medical history"])
@_serialize_demo_write
def submit_patient_report(patient_id: str, payload: ReportSubmission, request: Request):
    return _submit_history_event(patient_id, payload, EventType.PATIENT_REPORT, request)


@app.post("/patients/{patient_id}/medical-history/consultations", response_model=MedicalHistoryEvent, tags=["medical history"])
@_serialize_demo_write
def submit_consultation(patient_id: str, payload: ConsultationSubmission, request: Request):
    return _submit_history_event(patient_id, payload, EventType.CONSULTATION, request)


@app.get("/patients/{patient_id}/medication-history", response_model=list[MedicalHistoryEvent], tags=["medical history"])
@_read_workspace
def get_medication_history(patient_id: str):
    return [event for event in normalized_history(_convert_to_digital_twin(patient_id))
            if event["event_type"] in {"medication_start", "medication_stop", "medication_change", "medication_check"}]


@app.get("/digital-twin/{patient_id}/export", tags=["digital twin"])
@_read_workspace
def export_digital_twin(patient_id: str, format: str = "json"):
    """Export digital twin data for clinician handoff or backup."""
    if format.lower() != "json":
        raise HTTPException(status_code=400, detail="Only JSON format supported currently")
    timeline = _convert_to_digital_twin(patient_id)
    predictions = []
    for entry in timeline.predictions:
        prediction = _hydrate_prediction(entry["prediction_id"])
        if prediction is not None:
            entry = {**entry, "clinician_review": prediction.clinician_review.model_dump(mode="json")}
        predictions.append(entry)
    medications = [
        MedicationEventOutput(
            **{**asdict(medication), "event_type": medication.event_type.value}
        ).model_dump(mode="json")
        for medication in timeline.patient.current_medications
    ]
    
    active_courses = active_medications(timeline)
    export_data = {
        "patient": {
            "patient_id": timeline.patient.patient_id,
            "display_name": timeline.patient.display_name,
            "age": timeline.patient.age,
            "sex": timeline.patient.sex,
            "primary_conditions": timeline.patient.primary_conditions,
            "allergies": timeline.patient.allergies,
            "allergy_status": timeline.patient.allergy_status,
            "allergy_records": [
                {
                    "substance": item.substance,
                    "reactions": item.reactions,
                    "recorded_at": item.recorded_at.isoformat(),
                    "source": item.source,
                    "severity": item.severity,
                }
                for item in timeline.patient.allergy_records
            ],
            "current_medications": [
                serialized for item, serialized in zip(timeline.patient.current_medications, medications)
                if item in active_courses
            ],
            "medication_history": medications,
            "care_team": timeline.patient.care_team,
        },
        "vital_signs": [
            {
                "type": v.vital_type.value,
                "value": v.value,
                "unit": v.unit,
                "measured_at": v.measured_at.isoformat(),
                "recorded_at": v.recorded_at.isoformat(),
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
                "recorded_at": e.recorded_at.isoformat(),
                "source": e.source,
                "severity": e.severity,
                "metadata": e.metadata,
            } for e in timeline.clinical_events
        ],
        "risk_trajectories": {
            condition: [
                {
                    "risk_score": p.risk_score,
                    "series_kind": "historical_model_category",
                    "risk_category": p.risk_category,
                    "confidence": p.confidence,
                    "timestamp": p.timestamp.isoformat(),
                    "key_contributors": p.key_contributors,
                } for p in points
            ] for condition, points in timeline.risk_trajectories.items()
        },
        "predictions": predictions,
        "drug_safety_checks": timeline.drug_safety_checks,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "version": "1.0",
    }
    
    return export_data


@app.get("/digital-twin/{patient_id}/medication-summary/export", tags=["digital twin"])
@_read_workspace
def export_medication_summary(patient_id: str):
    """Export clinician-oriented medication review with fit-for-purpose DDI graph context."""
    timeline = _convert_to_digital_twin(patient_id)
    medication_assessments = []
    summary_lines = []

    for med in active_medications(timeline):

        payload = MedicationAssessmentInput(medication_name=med.drug_name)
        assessment = _medication_assessment_response(payload, patient_id=patient_id)
        medication_assessments.append(assessment.model_dump(mode="json"))
        summary_lines.append(
            f"{assessment.medication_name}: risk {assessment.medication_risk_level} ({assessment.medication_risk_score}/100), outcome {assessment.expected_outcome}, DDI edges {assessment.interaction_count}."
        )

    return {
        "patient_id": patient_id,
        "display_name": timeline.patient.display_name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "clinical_summary": "\n".join(summary_lines) if summary_lines else "No active medications available for review.",
        "medications": medication_assessments,
        "disclaimer": "Prototype medication intelligence only; clinician review required before treatment decisions.",
    }


@_serialize_demo_write
def create_prediction_response(
    condition_id: str,
    result: Any,
    patient_id: str | None = None,
    *,
    inputs_used: dict[str, int | float] | None = None,
    image_input: BenchmarkImageInputRecord | None = None,
) -> PredictionResponse | SyntheticDemoResponse:
    if get_model_metadata(condition_id)["status"] == "synthetic_demo":
        return create_synthetic_demo_response(condition_id, result, patient_id)
    if patient_id is not None and _hydrate_patient(patient_id) is None:
        raise HTTPException(status_code=404, detail="Demo patient not found.")
    confidence = result.confidence
    level = "Unvalidated model score"
    prediction = PredictionResponse(
        prediction_id=str(uuid4()),
        generated_at=datetime.now(timezone.utc),
        patient_id=patient_id,
        condition=CONDITION_BY_ID[condition_id],
        model_status=get_model_metadata(condition_id)["status"],
        model_version=get_model_metadata(condition_id)["version"],
        decision_threshold=result.decision_threshold,
        inputs_used=inputs_used,
        image_input=image_input,
        warning=get_model_metadata(condition_id)["warning"],
        prediction=PredictionDetails(label=result.prediction, confidence_percent=confidence),
        trust=TrustSummary(
            score=confidence,
            level=level,
            summary="The assigned-category model score does not quantify diagnostic certainty or clinical reliability.",
        ),
        clinical_summary=result.explanation,
        top_contributors=result.top_contributors,
        recommendation=result.recommendation,
        clinician_review=ClinicianReview(
            status="pending",
            summary="A clinician must review this prototype result before it is used in a care decision.",
        ),
    )
    _save_new_prediction(prediction)
    return prediction


@_serialize_demo_write
def create_synthetic_demo_response(condition_id: str, result: Any, patient_id: str | None = None) -> SyntheticDemoResponse:
    """Create a response for synthetic demo models with explicit warnings."""
    if patient_id is not None and _hydrate_patient(patient_id) is None:
        raise HTTPException(status_code=404, detail="Demo patient not found.")
    confidence = result.confidence
    condition = CONDITION_BY_ID[condition_id]
    prediction = SyntheticDemoResponse(
        prediction_id=str(uuid4()),
        generated_at=datetime.now(timezone.utc),
        patient_id=patient_id,
        condition=condition,
        model_status=get_model_metadata(condition_id)["status"],
        warning=get_model_metadata(condition_id)["warning"],
        prediction=PredictionDetails(label="Demo Result", confidence_percent=confidence),
        trust=TrustSummary(
            score=0,  # Zero trust for synthetic demos
            level="None",
            summary="SYNTHETIC DEMO: This model has no clinical validity. Trust score is zero.",
            disclaimer="SYNTHETIC DEMO ONLY - This model was trained on synthetic data and has NO clinical validity. Results are for UI/workflow demonstration only. Do not use for clinical decision making."
        ),
        clinical_summary=f"SYNTHETIC DEMO: {result.explanation}",
        top_contributors=result.top_contributors,
        recommendation=f"DEMO ONLY: {result.recommendation} (This is a synthetic demo model - not clinically valid)",
        clinician_review=ClinicianReview(
            status="pending",
            summary="SYNTHETIC DEMO: This result is from a synthetic demo model with no clinical validity. It must not be used in clinical decisions.",
        ),
    )
    _save_new_prediction(prediction)
    return prediction


def _save_new_prediction(prediction: PredictionResponse | SyntheticDemoResponse) -> None:
    save_prediction_record(prediction.model_dump(mode="json"))


@app.post("/predictions/{prediction_id}/clinician-review", response_model=PredictionResponse, tags=["clinical review"])
@_serialize_demo_write
def record_clinician_review(prediction_id: str, payload: ClinicianReviewInput, request: Request):
    """Store a demo review with its prediction."""
    prediction = _hydrate_prediction(prediction_id)
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found.")

    user = getattr(request.state, "user", None)
    prediction = prediction.model_copy(update={"clinician_review": ClinicianReview(
        status=payload.decision,
        summary=f"Clinician review recorded as '{payload.decision}'.",
        reviewed_at=datetime.now(timezone.utc),
        clinician_id=user["username"] if user else None,
        note=payload.note,
    )})
    review = prediction.clinician_review
    save_review_revision(prediction.model_dump(mode="json"), {
        "prediction_id": prediction_id,
        "actor": review.clinician_id,
        "decision": review.status,
        "note": review.note,
        "reviewed_at": review.reviewed_at.isoformat(),
    })
    return prediction


@app.post("/predict/heart-disease", response_model=PredictionResponse, tags=["predictions"])
def predict_heart_disease(payload: HeartDiseaseInput):
    values = payload.model_dump()
    inputs = {name: values[name] for name in heart_model.feature_names}
    return create_prediction_response(
        "heart-disease", heart_model.predict(inputs), payload.patient_id, inputs_used=inputs,
    )

@app.post("/predict/diabetes", response_model=PredictionResponse, tags=["predictions"])
def predict_diabetes(payload: DiabetesInput):
    inputs = payload.model_dump(exclude={"patient_id"})
    return create_prediction_response(
        "diabetes", diabetes_model.predict(inputs), payload.patient_id, inputs_used=inputs,
    )

@app.post("/predict/chronic-kidney-disease", response_model=PredictionResponse, tags=["predictions"])
def predict_ckd(payload: CKDInput):
    inputs = payload.model_dump(exclude={"patient_id"})
    return create_prediction_response(
        "chronic-kidney-disease", ckd_model.predict(inputs), payload.patient_id, inputs_used=inputs,
    )

@app.post("/predict/pneumonia", response_model=PredictionResponse, tags=["predictions"])
def predict_pneumonia(payload: PneumoniaInput):
    pixel_digest = sha256(bytes(payload.pixels)).hexdigest()
    return create_prediction_response(
        "pneumonia", pneumonia_model.predict({"pixels": payload.pixels}), payload.patient_id,
        image_input=BenchmarkImageInputRecord(pixel_sha256=pixel_digest),
    )

@app.post("/predict/stroke-risk", response_model=SyntheticDemoResponse, tags=["predictions"])
def predict_stroke(payload: StrokeInput): return create_synthetic_demo_response("stroke-risk", stroke_model.predict(payload.model_dump()), payload.patient_id)

@app.post("/predict/sepsis", response_model=SyntheticDemoResponse, tags=["predictions"])
def predict_sepsis(payload: SepsisInput): return create_synthetic_demo_response("sepsis", sepsis_model.predict(payload.model_dump()), payload.patient_id)

@app.post("/predict/liver-disease", response_model=PredictionResponse, tags=["predictions"])
def predict_liver_disease(payload: LiverDiseaseInput):
    inputs = payload.model_dump(exclude={"patient_id"})
    return create_prediction_response(
        "liver-disease", liver_model.predict(inputs), payload.patient_id, inputs_used=inputs,
    )


@app.post("/analyze/ecg", response_model=ImagingAnalysisResult, tags=["medical imaging"])
def analyze_ecg(payload: ECGInput):
    """Analyze 12-lead ECG signal for cardiac abnormalities."""
    import numpy as np
    model = _require_imaging_model(ecg_model, "ECG analysis")
    ecg_array = np.array(payload.ecg_signal, dtype=np.float32)
    if ecg_array.shape != (12, 1000):
        raise HTTPException(status_code=400, detail="ECG signal must be 12 leads x 1000 samples")
    result = model.predict(ecg_array)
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


def _decode_chest_image(encoded: str):
    from base64 import b64decode
    from binascii import Error
    from PIL import Image

    try:
        with Image.open(io.BytesIO(b64decode(encoded, validate=True)), formats=["PNG", "JPEG"]) as source:
            width, height = source.size
            if width > 4096 or height > 4096 or width * height > 12_000_000:
                raise HTTPException(400, "Chest X-ray image exceeds the decoded size limit.")
            if getattr(source, "n_frames", 1) != 1:
                raise HTTPException(400, "Chest X-ray image must contain a single frame.")
            return source.convert("RGB")
    except (Error, ValueError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise HTTPException(400, "Invalid PNG or JPEG image.") from exc


@app.post("/analyze/chest-xray", response_model=ImagingAnalysisResult, tags=["medical imaging"])
def analyze_chest_xray(payload: ChestXrayInput):
    """Analyze chest X-ray image for pulmonary and cardiac findings."""
    image = _decode_chest_image(payload.image_base64)
    model = _require_imaging_model(cxr_model, "Chest X-ray analysis")
    result = model.predict(image)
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
    ecg_array = np.array(payload.ecg_signal, dtype=np.float32) if payload.ecg_signal is not None else None
    cxr_image = _decode_chest_image(payload.image_base64) if payload.image_base64 is not None else None
    model = _require_imaging_model(fusion_model, "Multimodal prediction")

    result = model.predict(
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
    summarizer = _require_imaging_model(report_summarizer, "Report summarization")
    if payload.report_type == "ecg":
        result = _require_imaging_model(ecg_report_summarizer, "ECG report summarization").summarize(payload.report_text)
    elif payload.report_type == "chest_xray":
        result = _require_imaging_model(radiology_report_summarizer, "Radiology report summarization").summarize(payload.report_text)
    else:
        result = summarizer.summarize(payload.report_text)
    
    return {
        "summary": result.summary,
        "key_findings": result.key_findings,
        "impressions": result.impressions,
        "recommendations": result.recommendations,
        "structured_data": result.structured_data,
        "confidence": result.confidence,
        "model_used": result.model_used,
    }


def _load_tabular_model_artifact(disease_id: str) -> Dict:
    """Load the actual sklearn model artifact from joblib."""
    from pathlib import Path
    
    model_name = disease_id.replace("-", "_")
    model_path = Path(__file__).resolve().parents[2] / 'ai' / 'models' / f'{model_name}_model.joblib'
    
    if not model_path.exists():
        raise FileNotFoundError(f"Model artifact not found: {model_path}")
    
    data = load_verified_joblib(model_path)
    return {
        'model': data['model'],
        'imputer': data.get('imputer'),
        'scaler': data.get('scaler'),
        'feature_names': data.get('feature_names', []),
        'metrics': data.get('metrics', {}),
    }


@app.post("/explain", response_model=dict, tags=["explainable AI"])
def explain_prediction(payload: ExplainabilityInput):
    """Generate explanation for a model prediction using SHAP or LIME."""
    import numpy as np
    
    if payload.model_type == "multimodal":
        _require_imaging_model(fusion_model, "Multimodal explanations")
    
    instance = np.array([list(payload.instance_data.values())], dtype=np.float32)
    feature_names = list(payload.instance_data.keys())
    
    background = None
    if payload.background_data is not None:
        background = np.array(payload.background_data, dtype=np.float32)
    
    if payload.model_type == "tabular":
        # Load the actual sklearn model artifact for proper SHAP explanations
        disease_id = _infer_disease_from_features(feature_names)
        public_model = {
            "heart-disease": heart_model, "diabetes": diabetes_model,
            "chronic-kidney-disease": ckd_model, "liver-disease": liver_model,
        }.get(disease_id)
        if public_model is not None:
            return {
                "method": "Built-in",
                "feature_importance": {
                    item["feature"]: item["value"] for item in public_model.contributions(payload.instance_data)
                },
                "metadata": {"disease_model": disease_id, "units": "log-odds relative to reference"},
            }
        if disease_id:
            artifact = _load_tabular_model_artifact(disease_id)
            sklearn_model = artifact['model']
            imputer = artifact['imputer']
            scaler = artifact['scaler']
            model_feature_names = artifact['feature_names']
            
            # Transform instance through imputer and scaler if available
            transformed_instance = instance.copy()
            if imputer:
                transformed_instance = imputer.transform(transformed_instance)
            if scaler:
                transformed_instance = scaler.transform(transformed_instance)
            
            # Use dedicated tabular explainer (no imaging dependencies)
            explainer = create_tabular_explainer(
                model=sklearn_model,
                feature_names=model_feature_names,
                background_data=background,
            )
            result = explainer.explain_instance(transformed_instance, method=payload.method)
            
            return {
                "method": result.method,
                "feature_importance": result.feature_importance,
                "local_explanation": result.local_explanation,
                "visualization_base64": result.visualization_base64,
                "metadata": {
                    "num_features": len(model_feature_names),
                    "disease_model": disease_id,
                    "sklearn_model_type": type(sklearn_model).__name__,
                },
            }
        else:
            return {"error": "Could not determine disease model from features"}
    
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


def _infer_disease_from_features(feature_names: List[str]) -> Optional[str]:
    """Infer which disease model based on feature names."""
    from ai.diseases.feature_schemas import MODEL_FEATURE_SCHEMAS
    
    feature_set = set(feature_names)
    for disease_id, schema in MODEL_FEATURE_SCHEMAS.items():
        schema_features = set(schema["features"])
        if feature_set == schema_features:
            return disease_id
        # Also check if it's a subset (for partial explanations)
        if feature_set.issubset(schema_features) and len(feature_set) > 3:
            return disease_id
    return None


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
    ecg_signal: ECGSignal | None = None
    image_base64: ImagePayload | None = None
    tabular_data: Optional[Dict[str, float]] = None


class MedicationAssessmentInput(BaseModel):
    medication_name: str = Field(description="Medication generic or brand name")
    patient_id: str | None = Field(default=None, description="Optional patient ID from the digital twin")
    current_medications: List[str] = Field(default_factory=list, description="Current medication list")
    conditions: List[str] = Field(default_factory=list, description="Active diagnoses or conditions")
    labs: Dict[str, float] = Field(default_factory=dict, description="Recent laboratory values")
    vitals: Dict[str, float] = Field(default_factory=dict, description="Recent vital signs")
    allergies: list[str] = Field(default_factory=list)
    previous_response: str | None = Field(default=None, description="Observed prior medication response")
    age: Optional[int] = Field(default=None, ge=0, le=120)
    egfr: Optional[float] = Field(default=None, ge=0, le=200)
    hepatic_impairment: Optional[str] = Field(default=None, description="Mild, moderate, severe, Child-Pugh A/B/C")
    weight_kg: Optional[float] = Field(default=None, ge=1, le=300)


class MedicationInteractionFindingOutput(BaseModel):
    drug_a: str
    drug_b: str
    severity: str
    mechanism: str
    clinical_effect: str
    management: str
    evidence_level: str


class MedicationContraindicationFindingOutput(BaseModel):
    drug: str
    condition: str
    type: str
    reason: str
    severity: str


class MedicationContextMeasurement(BaseModel):
    name: str
    value: float
    unit: str
    measured_at: datetime
    recorded_at: datetime | None = None
    source: str = "unknown"


class MedicationCheckContext(BaseModel):
    current_medications: list[str]
    conditions: list[str]
    measurements: list[MedicationContextMeasurement]
    age: int | None
    missing: list[str]
    measurement_conflicts: list[str] = Field(default_factory=list)
    recorded_allergies: list[str] = Field(default_factory=list)
    allergy_status: Literal["unknown", "none_known", "known"] = "unknown"
    allergy_records: List[AllergyRecordInput] = Field(default_factory=list)


class MedicationAssessmentOutput(BaseModel):
    medication_name: str
    resolved_drug_name: str | None = None
    drug_catalog_version: str = "legacy"
    drug_coverage_status: Literal["covered", "partial", "unsupported"] = "unsupported"
    combination_ingredients: list[str] = Field(default_factory=list)
    ingredients_with_catalog_rules: list[str] = Field(default_factory=list)
    combination_reference: str | None = None
    expected_outcome: str | None
    expected_outcome_score: int | None
    medication_risk_score: int | None
    medication_risk_level: str | None
    interaction_count: int
    interactions: List[MedicationInteractionFindingOutput]
    contraindications: List[MedicationContraindicationFindingOutput]
    longitudinal_signals: Dict[str, Any]
    important_factors: List[str]
    monitoring_recommendations: List[str]
    recommendation: str
    graph_explanation: Dict[str, Any] = Field(default_factory=dict)
    patient_id: str | None = None
    conditions_considered: List[str] = Field(default_factory=list)
    current_medications_considered: List[str] = Field(default_factory=list)
    disclaimer: str
    assessment_basis: Literal["documented_chart", "hypothetical", "legacy"] = "legacy"
    context_warnings: list[str] = Field(default_factory=list)
    saved_record_context: MedicationCheckContext | None = None
    recorded_allergy_matches: list[str] | None = None
    allergy_status: Literal["unknown", "none_known", "known"] | None = None


class SaveMedicationCheckInput(BaseModel):
    check_id: UUID
    medication_name: str = Field(min_length=1, max_length=100)


class SavedMedicationCheck(BaseModel):
    check_id: UUID
    saved_at: datetime
    assessment: MedicationAssessmentOutput


class MedicationIntelligenceInput(BaseModel):
    medication_name: str = Field(description="Medication generic or brand name")
    patient_id: str | None = Field(default=None, description="Optional patient timeline ID")
    current_medications: List[str] = Field(default_factory=list)
    conditions: List[str] = Field(default_factory=list)
    labs: Dict[str, float] = Field(default_factory=dict)
    vitals: Dict[str, float] = Field(default_factory=dict)
    previous_response: str | None = Field(default=None)
    age: Optional[int] = Field(default=None, ge=0, le=120)
    sex: Optional[str] = Field(default=None)
    egfr: Optional[float] = Field(default=None, ge=0, le=200)
    hepatic_impairment: Optional[str] = Field(default=None)
    weight_kg: Optional[float] = Field(default=None, ge=1, le=300)


class MedicationIntelligenceOutput(BaseModel):
    medication_name: str
    resolved_drug_name: str | None = None
    outcome_label: str
    outcome_probabilities: Dict[str, float]
    adr_label: str
    adr_probabilities: Dict[str, float]
    combined_risk_score: int
    interaction_risk: str
    ddi_findings: List[Dict[str, Any]] = Field(default_factory=list)
    top_contributors: List[Dict[str, float]] = Field(default_factory=list)
    clinical_summary: str
    recommendation: str
    determinant_assessment: Dict[str, Any] = Field(default_factory=dict)
    documented_safety: MedicationAssessmentOutput | None = None
    disclaimer: str = "Prototype medication intelligence only; clinician review required before treatment decisions."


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
    ecg_array = np.array(payload.ecg_signal, dtype=np.float32) if payload.ecg_signal is not None else None
    cxr_image = _decode_chest_image(payload.image_base64) if payload.image_base64 is not None else None
    if ecg_model is None or cxr_model is None or fusion_model is None:
        raise HTTPException(status_code=503, detail="Unified imaging prediction is unavailable in this environment.")

    tabular_data = payload.tabular_data
    
    # Default tabular data if not provided
    if tabular_data is None:
        tabular_data = {
            'age': 50, 'bmi': 25, 'systolic_bp': 120, 'diastolic_bp': 80,
            'cholesterol': 200, 'glucose': 100, 'smoking': 0, 'diabetes': 0,
            'hypertension': 0, 'family_history': 0, 'exercise': 1, 'diet': 1, 'stress': 1
        }
    
    results = {"ecg": {}, "cxr": {}, "heart": 0.5}
    
    if ecg_array is not None:
        results["ecg"] = ecg_model.predict(ecg_array).predictions
    if cxr_image is not None:
        results["cxr"] = cxr_model.predict(cxr_image).predictions

    if ecg_array is not None or cxr_image is not None:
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


def _medication_check_context(timeline: DigitalTwinTimeline) -> MedicationCheckContext:
    latest = {}
    conflicts = set()
    for measurement in chart_measurements(timeline):
        name = measurement.vital_type.value
        previous = latest.get(name)
        if previous is not None and measurement.measured_at == previous.measured_at:
            if measurement.value != previous.value or normalized_unit(measurement.unit) != normalized_unit(previous.unit):
                conflicts.add(name)
                if name == "egfr" and normalized_unit(measurement.unit) == normalized_unit(previous.unit):
                    if 0 <= previous.value <= measurement.value:
                        continue
        else:
            conflicts.discard(name)
        latest[name] = measurement
    medications = [med.drug_name for med in active_medications(timeline)]
    conditions = list(timeline.patient.primary_conditions)
    age = timeline.patient.age
    allergy_status = timeline.patient.allergy_status
    if allergy_status == "unknown" and timeline.patient.allergies:
        allergy_status = "known"
    allergy_records = list(timeline.patient.allergy_records)
    if not allergy_records and timeline.patient.allergies:
        allergy_records = [
            AllergyRecord(substance=name, source="legacy_record")
            for name in timeline.patient.allergies
        ]
    active_allergies = timeline.patient.allergies
    if not active_allergies and timeline.patient.allergy_status_at is None:
        active_allergies = [item.substance for item in allergy_records]
    allergies = active_allergies if allergy_status == "known" else []
    allergies = [
        label.strip() for label in allergies
        if label.strip() and label.strip().casefold() not in {
            "none", "none known", "no known allergies", "no known drug allergies", "nkda", "unknown", "n/a",
        }
    ]
    missing = [
        label for label, present in (
            ("current medication list", bool(medications)),
            ("conditions", bool(conditions)),
            ("age", age is not None and age > 0),
            ("measurements", bool(latest)),
            ("usable eGFR", "egfr" in latest and 0 <= latest["egfr"].value <= 200),
            ("allergy entries", allergy_status == "none_known" or (allergy_status == "known" and bool(allergies))),
        ) if not present
    ]
    return MedicationCheckContext(
        current_medications=medications, conditions=conditions, age=age if age and age > 0 else None,
        measurements=[
            MedicationContextMeasurement(
                name=name,
                value=item.value,
                unit=item.unit,
                measured_at=item.measured_at,
                recorded_at=item.recorded_at,
                source=item.source,
            )
            for name, item in sorted(latest.items())
        ],
        missing=missing, measurement_conflicts=sorted(conflicts),
        recorded_allergies=allergies,
        allergy_status=allergy_status,
        allergy_records=[
            AllergyRecordInput(
                substance=item.substance,
                reactions=item.reactions,
                recorded_at=item.recorded_at,
                source=item.source,
                severity=item.severity,
            )
            for item in allergy_records
        ],
    )


def _disabled_contraindication_notice(drug: Drug | None) -> str | None:
    for name, notice in DISABLED_CONTRAINDICATION_NOTICES.items():
        if DRUG_DATABASE[name] is drug:
            return notice
    return None


@app.patch("/digital-twin/{patient_id}/allergy-records/{index}", response_model=MedicationCheckContext, tags=["digital twin"])
@_serialize_demo_write
def correct_allergy_record(patient_id: str, index: int, payload: AllergyRecordCorrection):
    timeline = deepcopy(_convert_to_digital_twin(patient_id))
    records = timeline.patient.allergy_records
    if index < 0 or index >= len(records):
        raise HTTPException(status_code=404, detail="Allergy record not found.")
    record = records[index]
    current = AllergyRecordInput.model_validate(record)
    if current != payload.previous:
        raise HTTPException(status_code=409, detail="The allergy record changed. Reload it before editing.")
    record.reactions = [reaction.strip() for reaction in payload.reactions if reaction.strip()]
    record.severity = payload.severity.strip() or None if payload.severity else None
    record.recorded_at = parse_encounter_date(payload.recorded_at)
    record.source = payload.source.strip()
    if not record.source:
        raise HTTPException(status_code=422, detail="A source is required.")
    _save_twin(timeline)
    return _medication_check_context(timeline)


def _recorded_safety_measurements(context: MedicationCheckContext):
    from math import isfinite

    units = {
        "egfr": {"ml/min/1.73m2"}, "alt": {"u/l", "iu/l"}, "ast": {"u/l", "iu/l"},
        "bilirubin": {"mg/dl"}, "albumin": {"g/dl"}, "creatinine": {"mg/dl"},
    }
    labs = {}
    warnings = [f"Recorded {name} has conflicting values or units at the latest measurement time."
                for name in context.measurement_conflicts]
    now = datetime.now(timezone.utc)
    for item in context.measurements:
        unit = normalized_unit(item.unit)
        if item.name in context.measurement_conflicts and item.name != "egfr":
            continue
        if item.name in units and unit not in units[item.name]:
            warnings.append(f"Recorded {item.name} has a missing or incompatible unit and was excluded.")
            continue
        if not isfinite(item.value) or (item.name == "egfr" and not 0 <= item.value <= 200):
            warnings.append(f"Recorded {item.name} has an unusable value and was excluded.")
            continue
        if item.measured_at > now:
            warnings.append(f"Recorded {item.name} is future-dated and was excluded.")
            continue
        if item.name in units and now - item.measured_at > timedelta(days=30):
            warnings.append(f"Recorded {item.name} is older than 30 days. Verify a current result.")
        labs[item.name] = item.value
    conditions = {value.strip().casefold().replace("_", " ") for value in context.conditions}
    hepatic = next((grade for grade, labels in (
        ("severe", {"severe hepatic impairment", "child-pugh c"}),
        ("moderate", {"moderate hepatic impairment", "child-pugh b"}),
        ("mild", {"mild hepatic impairment", "child-pugh a"}),
    ) if conditions & labels), None)
    if "egfr" not in labs:
        warnings.append("Usable documented eGFR is missing. Renal safety is undetermined.")
    if hepatic is None:
        warnings.append("Documented hepatic impairment grade is missing. Liver tests alone do not establish a grade.")
    if context.allergy_status == "unknown":
        warnings.append("Documented allergy status is unknown.")
    return labs, labs.get("egfr"), hepatic, warnings


def _medication_assessment_response(
    payload: MedicationAssessmentInput,
    patient_id: str | None = None,
) -> MedicationAssessmentOutput:
    if patient_id is not None and payload.patient_id not in (None, patient_id):
        raise HTTPException(422, "The submitted patient identifier does not match the chart route.")
    resolved_patient_id = patient_id or payload.patient_id
    timeline = _convert_to_digital_twin(resolved_patient_id) if resolved_patient_id is not None else None

    current_medications, conditions, age = payload.current_medications, payload.conditions, payload.age
    egfr, hepatic, weight = payload.egfr, payload.hepatic_impairment, payload.weight_kg
    vitals, labs = dict(payload.vitals), dict(payload.labs)
    context = _medication_check_context(timeline) if timeline is not None else None
    warnings = []
    if context is not None:
        current_medications, conditions, age = context.current_medications, context.conditions, context.age
        labs, egfr, hepatic, warnings = _recorded_safety_measurements(context)
        vitals = dict(labs)
        weight = timeline.patient.weight_kg
        expected = {
            "current_medications": current_medications, "conditions": conditions,
            "allergies": context.recorded_allergies, "age": age, "egfr": egfr,
            "hepatic_impairment": hepatic, "weight_kg": weight, "previous_response": None,
        }
        for field, recorded in expected.items():
            if field in payload.model_fields_set and getattr(payload, field) != recorded:
                warnings.append(f"Submitted {field} differs from the chart and was excluded.")
        for field in ("labs", "vitals"):
            for name, value in getattr(payload, field).items():
                if labs.get(name) != value:
                    warnings.append(f"Submitted {field}.{name} differs from the chart and was excluded.")

    disabled_notice = _disabled_contraindication_notice(_find_drug(payload.medication_name))
    if disabled_notice:
        warnings.append(disabled_notice)

    service_input = MedicationAssessmentServiceInput(
        medication_name=payload.medication_name,
        patient_id=resolved_patient_id,
        current_medications=current_medications,
        conditions=conditions,
        labs=labs,
        vitals=vitals,
        previous_response=None if context is not None else payload.previous_response,
        age=age,
        egfr=egfr,
        hepatic_impairment=hepatic,
        weight_kg=weight,
    )
    result = analyze_medication_assessment(service_input, timeline=timeline)
    result_dict = asdict(result)
    ingredients, combination_reference = COMBINATION_PRODUCTS.get(payload.medication_name.strip().casefold(), ((), None))
    allergy_matches = []
    if (context is not None and context.allergy_status == "known") or (context is None and payload.allergies):
        allergy_matches = list(dict.fromkeys(
            label for name in (payload.medication_name, *ingredients)
            for label in _recorded_allergy_matches(name, context.recorded_allergies if context else payload.allergies)
        ))
    result_dict.update(
        {
            "patient_id": resolved_patient_id,
            "conditions_considered": conditions,
            "current_medications_considered": current_medications,
            "assessment_basis": "documented_chart" if context else "hypothetical",
            "context_warnings": warnings,
            "saved_record_context": context,
            "recorded_allergy_matches": allergy_matches if context or payload.allergies else None,
            "allergy_status": context.allergy_status if context is not None else None,
            "drug_catalog_version": DRUG_CATALOG_VERSION,
            "drug_coverage_status": "covered" if result.resolved_drug_name else "unsupported",
        }
    )
    if allergy_matches:
        result_dict["recommendation"] = "Potential allergy match. Review before proceeding."
    elif disabled_notice:
        result_dict["recommendation"] = "Review disabled screening areas before drawing any safety conclusion."
    elif context is not None and (warnings or result.contraindications or result.interactions):
        result_dict["recommendation"] = "Review chart findings and incomplete context before making a medication decision."
    if not result.resolved_drug_name:
        result_dict.update(
            expected_outcome=None, expected_outcome_score=None,
            medication_risk_score=None, medication_risk_level=None,
            interaction_count=0, interactions=[], contraindications=[],
            longitudinal_signals={}, important_factors=[], monitoring_recommendations=[],
            recommendation="This drug is not covered by the versioned catalog. Drug-specific assessment is unavailable.",
        )
        if allergy_matches:
            result_dict["recommendation"] = "Review the recorded allergy match. Drug-specific assessment is unavailable."
    if ingredients:
        ingredient_findings = {}
        contraindications = []
        covered_ingredients = []
        catalog_keys = {id(drug): key for key, drug in DRUG_DATABASE.items()}
        normalized_medications = [catalog_keys.get(id(_find_drug(name)), name) for name in current_medications]
        for ingredient in ingredients:
            drug = _find_drug(ingredient)
            if drug is None:
                continue
            covered_ingredients.append(ingredient)
            assessment = analyze_medication_assessment(
                replace(service_input, medication_name=ingredient, current_medications=normalized_medications)
            )
            for finding in assessment.interactions:
                if any(_find_drug(name) is drug for name in (finding.drug_a, finding.drug_b)):
                    ingredient_findings[finding.drug_a, finding.drug_b] = asdict(finding)
            contraindications.extend(asdict(finding) for finding in assessment.contraindications)
        interactions = list(ingredient_findings.values())
        result_dict.update(
            drug_coverage_status="partial", combination_ingredients=list(ingredients),
            ingredients_with_catalog_rules=covered_ingredients, combination_reference=combination_reference,
            interaction_count=len(interactions), interactions=interactions, contraindications=contraindications,
            recommendation="Review the ingredient findings. Combination-level assessment is unavailable.",
        )
    return MedicationAssessmentOutput(**result_dict)


@app.post("/medications/intelligence", response_model=MedicationIntelligenceOutput, tags=["medication module"])
@_read_workspace
def medication_intelligence(payload: MedicationIntelligenceInput):
    """Run the trained medication outcome and ADR model with patient-specific digital-twin context."""
    patient_id = payload.patient_id
    timeline = _convert_to_digital_twin(patient_id) if patient_id else None

    assessment_payload = MedicationAssessmentInput.model_validate(payload.model_dump(exclude_unset=True))
    assessment = _medication_assessment_response(assessment_payload)
    baseline_payload = payload.model_dump(exclude={"patient_id"})
    if timeline is not None:
        context = _medication_check_context(timeline)
        labs, egfr, hepatic, _ = _recorded_safety_measurements(context)
        baseline_payload.update(
            conditions=context.conditions, current_medications=context.current_medications,
            age=context.age, sex=timeline.patient.sex or "not_recorded",
            labs=labs, vitals=labs, egfr=egfr, hepatic_impairment=hepatic,
            weight_kg=timeline.patient.weight_kg, previous_response=None,
        )
    model_prediction = predict_medication_intelligence(baseline_payload)

    if assessment.contraindications or assessment.recorded_allergy_matches or assessment.interactions:
        recommendation = "Review the catalog findings with a clinician before making a medication decision."
    else:
        recommendation = "Experimental model output. Clinical safety and suitability remain undetermined."

    top_contributors = [
        {str(name): float(value)} for name, value in sorted(model_prediction.feature_importance.items(), key=lambda item: item[1], reverse=True)[:6]
    ]
    summary = (
        f"{payload.medication_name} is predicted to have a {model_prediction.outcome_label} outcome "
        f"with ADR risk {model_prediction.adr_label} and interaction risk {model_prediction.interaction_risk}. "
        f"The combined risk score is {model_prediction.combined_risk_score}/100."
    )

    return MedicationIntelligenceOutput(
        medication_name=payload.medication_name,
        resolved_drug_name=assessment.resolved_drug_name,
        outcome_label=model_prediction.outcome_label,
        outcome_probabilities=model_prediction.outcome_probabilities,
        adr_label=model_prediction.adr_label,
        adr_probabilities=model_prediction.adr_probabilities,
        combined_risk_score=model_prediction.combined_risk_score,
        interaction_risk=model_prediction.interaction_risk,
        ddi_findings=model_prediction.ddi_findings,
        top_contributors=top_contributors,
        clinical_summary=summary,
        recommendation=recommendation,
        documented_safety=assessment if timeline is not None else None,
        determinant_assessment={
            'baseline_risk_level': assessment.medication_risk_level,
            'baseline_outcome': assessment.expected_outcome,
            'monitoring_recommendations': assessment.monitoring_recommendations,
            'important_factors': assessment.important_factors,
        },
    )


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
    names = set()
    for drug in DRUG_DATABASE.values():
        names.add(drug.generic_name)
        names.add(drug.name.lower())
    return sorted(list(names))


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
    
    # Check drug-specific contraindications (substring match)
    for contraindication in drug.contraindications:
        contra_condition = contraindication.condition.lower()
        if any(contra_condition in cond or cond in contra_condition for cond in conditions_lower):
            found_contraindications.append(DrugContraindicationOutput(
                drug=contraindication.drug,
                condition=contraindication.condition,
                type=contraindication.type.value,
                reason=contraindication.reason,
                severity=contraindication.severity
            ))
    
    # Check global drug-disease contraindications (substring match)
    for contraindication in DRUG_DISEASE_CONTRAINDICATIONS:
        if contraindication.drug.lower() == drug.generic_name.lower():
            contra_condition = contraindication.condition.lower()
            if any(contra_condition in cond or cond in contra_condition for cond in conditions_lower):
                # Avoid duplicates
                exists = any(
                    c.condition.lower() == contraindication.condition.lower() 
                    for c in found_contraindications
                )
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
    
    disabled_notice = _disabled_contraindication_notice(drug)
    warnings = [disabled_notice] if disabled_notice else []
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
    
    safety_level = "Undetermined"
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
        "disclaimer": "A missing catalog finding does not establish medication safety. Prototype results require clinician review."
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
    
    metadata = get_model_metadata(payload.condition)
    if metadata["status"] != "validated":
        disease_drug_recommendations = {
            "recommended_additions": [],
            "consider_discontinuing": [],
            "monitor_closely": [],
            "notes": ["Disease-specific medication suggestions are disabled until the model is validated."],
        }
        risk_category = "Demo Result" if metadata["status"] == "synthetic_demo" else disease_result.prediction
        disease_recommendation = "DEMO ONLY: this model output cannot support medication recommendations."
    else:
        disease_drug_recommendations = _get_disease_drug_recommendations(
            payload.condition, disease_result.prediction, payload.current_medications
        )
        risk_category = disease_result.prediction
        disease_recommendation = disease_result.recommendation
    
    return {
        "disease_prediction": {
            "condition": payload.condition,
            "model_status": metadata["status"],
            "warning": metadata["warning"],
            "risk_category": risk_category,
            "confidence": disease_result.confidence,
            "explanation": disease_result.explanation,
            "top_contributors": disease_result.top_contributors,
            "recommendation": disease_recommendation,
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


@app.post("/medications/assess", response_model=MedicationAssessmentOutput, tags=["medication module"])
@_read_workspace
def assess_medication(payload: MedicationAssessmentInput):
    """Assess expected medication outcome, patient-specific medication risk, and interactions."""
    return _medication_assessment_response(payload)


@app.post("/medications/scenario", response_model=MedicationAssessmentOutput, tags=["medication module"])
def assess_medication_scenario(payload: MedicationAssessmentInput):
    if payload.patient_id is not None:
        raise HTTPException(422, "Hypothetical assessments cannot reference a patient record.")
    return _medication_assessment_response(payload)


@app.post("/digital-twin/{patient_id}/medications/assess", response_model=MedicationAssessmentOutput, tags=["medication module"])
@_read_workspace
def assess_medication_for_patient(patient_id: str, payload: MedicationAssessmentInput):
    """Assess medication using the patient digital twin as longitudinal context."""
    return _medication_assessment_response(payload, patient_id=patient_id)


@app.get("/digital-twin/{patient_id}/medications/context", response_model=MedicationCheckContext, tags=["medication module"])
@_read_workspace
def get_medication_check_context(patient_id: str):
    return _medication_check_context(_convert_to_digital_twin(patient_id))


@app.get("/digital-twin/{patient_id}/medications/checks", response_model=list[SavedMedicationCheck], tags=["medication module"])
@_read_workspace
def list_saved_medication_checks(patient_id: str):
    timeline = _convert_to_digital_twin(patient_id)
    return [entry for entry in reversed(timeline.drug_safety_checks) if "check_id" in entry and "assessment" in entry]


@app.post("/digital-twin/{patient_id}/medications/checks", response_model=SavedMedicationCheck, tags=["medication module"])
@_serialize_demo_write
def save_medication_check(patient_id: str, payload: SaveMedicationCheckInput):
    timeline = _convert_to_digital_twin(patient_id)
    name = payload.medication_name.strip()
    for entry in timeline.drug_safety_checks:
        if entry.get("check_id") == str(payload.check_id):
            if entry["assessment"]["medication_name"].casefold() != name.casefold():
                raise HTTPException(status_code=409, detail="This check ID is already in use.")
            return entry

    assessment = _medication_assessment_response(
        MedicationAssessmentInput(medication_name=name), patient_id=patient_id,
    )
    if assessment.drug_coverage_status == "unsupported" and not assessment.recorded_allergy_matches:
        raise HTTPException(status_code=422, detail="Save requires catalog coverage or a recorded allergy match.")
    saved = SavedMedicationCheck(check_id=payload.check_id, saved_at=datetime.now(timezone.utc), assessment=assessment)
    updated = deepcopy(timeline)
    updated.add_drug_safety_check(saved.model_dump(mode="json"))
    _save_twin(updated)
    return saved
