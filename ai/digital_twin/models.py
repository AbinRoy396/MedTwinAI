"""
MedTwinAI Digital Twin Models
Longitudinal patient data models for digital twin functionality.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4


class EventType(Enum):
    """Types of clinical events in the timeline."""
    VITALS = "vitals"
    LAB_RESULT = "lab_result"
    MEDICATION_START = "medication_start"
    MEDICATION_STOP = "medication_stop"
    MEDICATION_CHANGE = "medication_change"
    DIAGNOSIS = "diagnosis"
    HOSPITALIZATION = "hospitalization"
    PROCEDURE = "procedure"
    PREDICTION = "prediction"
    DRUG_SAFETY_CHECK = "drug_safety_check"
    CLINICAL_NOTE = "clinical_note"
    VACCINATION = "vaccination"
    ALLERGY = "allergy"


class VitalType(Enum):
    """Standard vital sign types."""
    HEART_RATE = "heart_rate"
    BLOOD_PRESSURE_SYSTOLIC = "blood_pressure_systolic"
    BLOOD_PRESSURE_DIASTOLIC = "blood_pressure_diastolic"
    TEMPERATURE = "temperature"
    RESPIRATORY_RATE = "respiratory_rate"
    OXYGEN_SATURATION = "oxygen_saturation"
    WEIGHT = "weight"
    HEIGHT = "height"
    BMI = "bmi"
    GLUCOSE = "glucose"
    HbA1c = "hba1c"
    CREATININE = "creatinine"
    eGFR = "egfr"
    TOTAL_CHOLESTEROL = "total_cholesterol"
    LDL_CHOLESTEROL = "ldl_cholesterol"
    HDL_CHOLESTEROL = "hdl_cholesterol"
    TRIGLYCERIDES = "triglycerides"
    POTASSIUM = "potassium"
    SODIUM = "sodium"
    ALT = "alt"
    AST = "ast"
    BILIRUBIN = "bilirubin"
    ALBUMIN = "albumin"
    INR = "inr"
    WBC = "wbc"
    HEMOGLOBIN = "hemoglobin"
    PLATELETS = "platelets"


@dataclass
class VitalSign:
    """A single vital sign / lab measurement."""
    vital_type: VitalType
    value: float
    unit: str
    measured_at: datetime
    source: str = "manual"  # manual, device, lab, calculated
    reference_range: Optional[str] = None
    is_abnormal: bool = False
    notes: Optional[str] = None
    recorded_at: datetime = field(default_factory=datetime.now)


@dataclass
class AllergyRecord:
    """A patient-reported or imported allergy with its recorded reactions."""
    substance: str
    reactions: List[str] = field(default_factory=list)
    recorded_at: datetime = field(default_factory=datetime.now)
    source: str = "manual"


@dataclass
class MedicationEvent:
    """Medication start/stop/change event."""
    drug_name: str
    dose: str
    route: str
    frequency: str
    event_type: EventType  # MEDICATION_START, MEDICATION_STOP, MEDICATION_CHANGE
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    indication: Optional[str] = None
    prescriber: Optional[str] = None
    notes: Optional[str] = None
    source: str = "manual"
    recorded_at: datetime = field(default_factory=datetime.now)


@dataclass
class ClinicalEvent:
    """Generic clinical event in the timeline."""
    event_id: str = field(default_factory=lambda: str(uuid4()))
    event_type: EventType = EventType.CLINICAL_NOTE
    title: str = ""
    description: str = ""
    occurred_at: datetime = field(default_factory=datetime.now)
    recorded_at: datetime = field(default_factory=datetime.now)
    source: str = "manual"  # manual, prediction, drug_safety, import
    severity: str = "info"  # info, warning, critical
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Links to related entities
    related_prediction_id: Optional[str] = None
    related_drug_safety_id: Optional[str] = None
    related_vital_signs: List[str] = field(default_factory=list)  # vital sign IDs


@dataclass
class RiskTrajectoryPoint:
    """A single point in a disease risk trajectory."""
    condition: str
    risk_score: float  # 0-1
    risk_category: str  # Low/Moderate/High
    confidence: float
    timestamp: datetime
    prediction_id: Optional[str] = None
    key_contributors: Dict[str, float] = field(default_factory=dict)


@dataclass
class DigitalTwinPatient:
    """Enhanced digital twin patient profile."""
    patient_id: str
    display_name: str
    date_of_birth: Optional[datetime] = None
    sex: Optional[str] = None  # female, male, intersex, not_recorded
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Demographics
    age: Optional[int] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    
    # Clinical context
    primary_conditions: List[str] = field(default_factory=list)
    allergies: List[str] = field(default_factory=list)
    allergy_status: str = "unknown"
    allergy_records: List[AllergyRecord] = field(default_factory=list)
    allergy_status_at: Optional[datetime] = None
    current_medications: List[MedicationEvent] = field(default_factory=list)
    
    # Care team
    primary_care_provider: Optional[str] = None
    care_team: List[str] = field(default_factory=list)
    
    # Preferences
    language: str = "en"
    timezone: str = "UTC"
    
    # Consent (placeholder for future)
    consent_research: bool = False
    consent_sharing: bool = False


@dataclass
class DigitalTwinTimeline:
    """Complete digital twin timeline with all longitudinal data."""
    patient: DigitalTwinPatient
    vital_signs: List[VitalSign] = field(default_factory=list)
    clinical_events: List[ClinicalEvent] = field(default_factory=list)
    risk_trajectories: Dict[str, List[RiskTrajectoryPoint]] = field(default_factory=dict)  # condition -> points
    predictions: List[Dict[str, Any]] = field(default_factory=list)
    drug_safety_checks: List[Dict[str, Any]] = field(default_factory=list)
    
    def add_vital_sign(self, vital: VitalSign) -> None:
        self.vital_signs.append(vital)
        self.vital_signs.sort(key=lambda v: v.measured_at)
    
    def add_event(self, event: ClinicalEvent) -> None:
        self.clinical_events.append(event)
        self.clinical_events.sort(key=lambda e: e.occurred_at)
    
    def add_risk_point(self, condition: str, point: RiskTrajectoryPoint) -> None:
        if condition not in self.risk_trajectories:
            self.risk_trajectories[condition] = []
        self.risk_trajectories[condition].append(point)
        self.risk_trajectories[condition].sort(key=lambda p: p.timestamp)
    
    def add_prediction(self, prediction: Dict[str, Any]) -> None:
        self.predictions.append(prediction)
        # Also add to risk trajectory
        if "condition" in prediction and "risk_category" in prediction:
            risk_map = {"Low Risk": 0.2, "Moderate Risk": 0.5, "High Risk": 0.8, "Very High Risk": 0.9}
            risk_score = risk_map.get(prediction.get("risk_category", ""), 0.5)
            point = RiskTrajectoryPoint(
                condition=prediction["condition"],
                risk_score=risk_score,
                risk_category=prediction.get("risk_category", "Unknown"),
                confidence=prediction.get("confidence", 0) / 100.0,
                timestamp=prediction.get("generated_at", datetime.now()),
                prediction_id=prediction.get("prediction_id"),
                key_contributors={c["feature"]: c["value"] for c in prediction.get("top_contributors", [])}
            )
            self.add_risk_point(prediction["condition"], point)
    
    def add_drug_safety_check(self, check: Dict[str, Any]) -> None:
        self.drug_safety_checks.append(check)
    
    def get_latest_vitals(self, vital_type: VitalType, hours: int = 24) -> Optional[VitalSign]:
        """Get the most recent vital sign of a type within the time window."""
        cutoff = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        # Simple implementation - would use timedelta in production
        relevant = [v for v in self.vital_signs if v.vital_type == vital_type]
        return relevant[-1] if relevant else None
    
    def get_risk_trend(self, condition: str, points: int = 10) -> List[RiskTrajectoryPoint]:
        """Get the recent risk trajectory for a condition."""
        trajectory = self.risk_trajectories.get(condition, [])
        return trajectory[-points:] if trajectory else []
    
    def get_active_medications(self) -> List[MedicationEvent]:
        """Get currently active medications."""
        active = []
        for med in self.patient.current_medications:
            if med.event_type == EventType.MEDICATION_START and med.stopped_at is None:
                active.append(med)
        return active


@dataclass
class WhatIfScenario:
    """What-if simulation scenario."""
    scenario_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    description: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    # Changes to simulate
    medication_changes: List[Dict[str, Any]] = field(default_factory=list)  # add/remove/change
    vital_changes: List[Dict[str, Any]] = field(default_factory=list)  # hypothetical values
    condition_changes: List[str] = field(default_factory=list)  # add/remove conditions
    
    # Results
    predicted_risk_changes: Dict[str, float] = field(default_factory=dict)  # condition -> delta
    drug_safety_impact: Optional[Dict[str, Any]] = None
    clinical_summary: Optional[str] = None


@dataclass
class ClinicalSummary:
    """AI-generated clinical summary for the digital twin."""
    summary_id: str = field(default_factory=lambda: str(uuid4()))
    patient_id: str = ""
    generated_at: datetime = field(default_factory=datetime.now)
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None
    
    # Summary sections
    overview: str = ""
    active_issues: List[str] = field(default_factory=list)
    risk_summary: Dict[str, str] = field(default_factory=dict)  # condition -> risk level
    medication_review: str = ""
    monitoring_recommendations: List[str] = field(default_factory=list)
    follow_up_actions: List[str] = field(default_factory=list)
    
    # Metadata
    model_version: str = "1.0"
    confidence: float = 0.0


# In-memory storage (replace with database in Phase 2)
DIGITAL_TWINS: Dict[str, DigitalTwinTimeline] = {}
WHAT_IF_SCENARIOS: Dict[str, WhatIfScenario] = {}
CLINICAL_SUMMARIES: Dict[str, ClinicalSummary] = {}


def create_digital_twin(patient: DigitalTwinPatient) -> DigitalTwinTimeline:
    """Create a new digital twin timeline for a patient."""
    timeline = DigitalTwinTimeline(patient=patient)
    DIGITAL_TWINS[patient.patient_id] = timeline
    return timeline


def get_digital_twin(patient_id: str) -> Optional[DigitalTwinTimeline]:
    """Retrieve a digital twin timeline."""
    return DIGITAL_TWINS.get(patient_id)


def update_patient_profile(patient_id: str, updates: Dict[str, Any]) -> Optional[DigitalTwinPatient]:
    """Update patient profile information."""
    timeline = DIGITAL_TWINS.get(patient_id)
    if not timeline:
        return None
    
    patient = timeline.patient
    for key, value in updates.items():
        if hasattr(patient, key):
            setattr(patient, key, value)
    patient.updated_at = datetime.now()
    return patient
