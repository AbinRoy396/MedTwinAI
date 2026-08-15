"""
MedTwinAI Feature Schemas
Exact feature definitions matching saved model artifacts.
These MUST match the model's feature_names exactly - no defaults, no aliases.
"""

from typing import Dict, List, Literal
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum


class DataSource(str, Enum):
    REAL = "real-data"
    SYNTHETIC = "synthetic-demo"
    UNVALIDATED = "unvalidated"


# Exact feature names from saved model artifacts (joblib dict['feature_names'])
# ORDER MATTERS - must match artifact feature_names exactly
MODEL_FEATURE_SCHEMAS: Dict[str, Dict] = {
    "heart-disease": {
        "source": DataSource.UNVALIDATED,
        "dataset": "UCI Heart Disease (Cleveland)",
        "target": "num (0=no disease, 1-4=disease severity)",
        "features": [
            "age",        # Age in years
            "cp",         # Chest pain type (0-3: typical angina, atypical, non-anginal, asymptomatic)
            "thal",       # Thalassemia (0-3: normal, fixed defect, reversible defect, unknown)
            "restecg",    # Resting ECG results (0-2: normal, ST-T abnormality, LVH)
            "trestbps",   # Resting blood pressure (mmHg)
            "oldpeak",    # ST depression induced by exercise relative to rest
            "chol",       # Serum cholesterol (mg/dl)
            "thalach",    # Maximum heart rate achieved
            "fbs",        # Fasting blood sugar > 120 mg/dl (1=true, 0=false)
            "slope",      # Slope of peak exercise ST segment (0-2)
            "sex",        # Sex (1=male, 0=female)
            "ca",         # Number of major vessels colored by fluoroscopy (0-3)
            "exang",      # Exercise induced angina (1=yes, 0=no)
        ],
        "feature_descriptions": {
            "age": "Age in years",
            "sex": "Sex (1=male, 0=female)",
            "cp": "Chest pain type: 0=typical angina, 1=atypical angina, 2=non-anginal pain, 3=asymptomatic",
            "trestbps": "Resting blood pressure in mmHg",
            "chol": "Serum cholesterol in mg/dl",
            "fbs": "Fasting blood sugar > 120 mg/dl (1=true, 0=false)",
            "restecg": "Resting ECG: 0=normal, 1=ST-T wave abnormality, 2=left ventricular hypertrophy",
            "thalach": "Maximum heart rate achieved",
            "exang": "Exercise induced angina (1=yes, 0=no)",
            "oldpeak": "ST depression induced by exercise relative to rest",
            "slope": "Slope of peak exercise ST segment: 0=upsloping, 1=flat, 2=downsloping",
            "ca": "Number of major vessels (0-3) colored by fluoroscopy",
            "thal": "Thalassemia: 0=normal, 1=fixed defect, 2=reversible defect, 3=unknown",
        },
        "required": [
            "age", "cp", "thal", "restecg", "trestbps", "oldpeak", "chol",
            "thalach", "fbs", "slope", "sex", "ca", "exang"
        ],
    },
    "diabetes": {
        "source": DataSource.SYNTHETIC,
        "dataset": "Pima Indians Diabetes (UCI) - synthetic demo",
        "target": "Outcome (1=diabetes, 0=no diabetes)",
        "features": [
            "pregnancies",           # Number of pregnancies
            "glucose",               # Plasma glucose concentration (mg/dl)
            "blood_pressure",        # Diastolic blood pressure (mmHg)
            "skin_thickness",        # Triceps skin fold thickness (mm)
            "insulin",               # 2-Hour serum insulin (mu U/ml)
            "bmi",                   # Body mass index (weight in kg/(height in m)^2)
            "diabetes_pedigree",     # Diabetes pedigree function
            "age",                   # Age in years
        ],
        "feature_descriptions": {
            "pregnancies": "Number of pregnancies",
            "glucose": "Plasma glucose concentration 2 hours in an oral glucose tolerance test (mg/dl)",
            "blood_pressure": "Diastolic blood pressure (mmHg)",
            "skin_thickness": "Triceps skin fold thickness (mm)",
            "insulin": "2-Hour serum insulin (mu U/ml)",
            "bmi": "Body mass index (weight in kg/(height in m)^2)",
            "diabetes_pedigree": "Diabetes pedigree function",
            "age": "Age in years",
        },
        "required": [
            "pregnancies", "glucose", "blood_pressure", "skin_thickness",
            "insulin", "bmi", "diabetes_pedigree", "age"
        ],
    },
    "chronic-kidney-disease": {
        "source": DataSource.SYNTHETIC,
        "dataset": "UCI Chronic Kidney Disease (synthetic demo)",
        "target": "class (ckd/notckd)",
        "features": [
            "age", "bp", "sg", "al", "su", "rbc", "pc", "pcc", "ba",
            "bgr", "bu", "sc", "sod", "pot", "hemo", "pcv", "wc", "rc",
            "htn", "dm", "cad", "appet", "pe", "ane"
        ],
        "feature_descriptions": {
            "age": "Age in years",
            "bp": "Blood pressure (mmHg)",
            "sg": "Specific gravity",
            "al": "Albumin (0-5)",
            "su": "Sugar (0-5)",
            "rbc": "Red blood cells (normal/abnormal)",
            "pc": "Pus cells (normal/abnormal)",
            "pcc": "Pus cell clumps (present/notpresent)",
            "ba": "Bacteria (present/notpresent)",
            "bgr": "Blood glucose random (mg/dl)",
            "bu": "Blood urea (mg/dl)",
            "sc": "Serum creatinine (mg/dl)",
            "sod": "Sodium (mEq/L)",
            "pot": "Potassium (mEq/L)",
            "hemo": "Hemoglobin (gms)",
            "pcv": "Packed cell volume",
            "wc": "White blood cell count (cells/cumm)",
            "rc": "Red blood cell count (millions/cmm)",
            "htn": "Hypertension (yes/no)",
            "dm": "Diabetes mellitus (yes/no)",
            "cad": "Coronary artery disease (yes/no)",
            "appet": "Appetite (good/poor)",
            "pe": "Pedal edema (yes/no)",
            "ane": "Anemia (yes/no)",
        },
        "required": [
            "age", "bp", "sg", "al", "su", "rbc", "pc", "pcc", "ba",
            "bgr", "bu", "sc", "sod", "pot", "hemo", "pcv", "wc", "rc",
            "htn", "dm", "cad", "appet", "pe", "ane"
        ],
    },
    "liver-disease": {
        "source": DataSource.SYNTHETIC,
        "dataset": "Indian Liver Patient Dataset (synthetic demo)",
        "target": "Dataset (1=liver disease, 2=no disease)",
        "features": [
            "age", "gender", "total_bilirubin", "direct_bilirubin",
            "alkaline_phosphotase", "sgpt", "sgot", "total_proteins",
            "albumin", "ag_ratio"
        ],
        "feature_descriptions": {
            "age": "Age in years",
            "gender": "Gender (1=male, 0=female)",
            "total_bilirubin": "Total bilirubin (mg/dl)",
            "direct_bilirubin": "Direct bilirubin (mg/dl)",
            "alkaline_phosphotase": "Alkaline phosphotase (IU/L)",
            "sgpt": "SGPT/ALT (IU/L)",
            "sgot": "SGOT/AST (IU/L)",
            "total_proteins": "Total proteins (g/dl)",
            "albumin": "Albumin (g/dl)",
            "ag_ratio": "Albumin/Globulin ratio",
        },
        "required": [
            "age", "gender", "total_bilirubin", "direct_bilirubin",
            "alkaline_phosphotase", "sgpt", "sgot", "total_proteins",
            "albumin", "ag_ratio"
        ],
    },
    "pneumonia": {
        "source": DataSource.SYNTHETIC,
        "dataset": "Pneumonia clinical features (synthetic demo)",
        "target": "pneumonia (1=yes, 0=no)",
        "features": [
            "age", "fever", "cough", "shortness_of_breath",
            "oxygen_saturation", "chest_pain", "smoking",
            "immunocompromised", "wbc", "crp"
        ],
        "feature_descriptions": {
            "age": "Age in years",
            "fever": "Fever present (1=yes, 0=no)",
            "cough": "Cough present (1=yes, 0=no)",
            "shortness_of_breath": "Shortness of breath (1=yes, 0=no)",
            "oxygen_saturation": "Oxygen saturation (%)",
            "chest_pain": "Chest pain (1=yes, 0=no)",
            "smoking": "Smoking history (1=yes, 0=no)",
            "immunocompromised": "Immunocompromised (1=yes, 0=no)",
            "wbc": "White blood cell count",
            "crp": "C-reactive protein",
        },
        "required": [
            "age", "fever", "cough", "shortness_of_breath",
            "oxygen_saturation", "chest_pain", "smoking",
            "immunocompromised", "wbc", "crp"
        ],
    },
    "stroke-risk": {
        "source": DataSource.SYNTHETIC,
        "dataset": "Stroke risk factors (synthetic demo)",
        "target": "stroke (1=yes, 0=no)",
        "features": [
            "age", "bmi", "systolic_bp", "smoking", "diabetes",
            "heart_disease", "exercise", "family_history",
            "atrial_fib", "cholesterol"
        ],
        "feature_descriptions": {
            "age": "Age in years",
            "bmi": "Body mass index",
            "systolic_bp": "Systolic blood pressure (mmHg)",
            "smoking": "Smoking (1=yes, 0=no)",
            "diabetes": "Diabetes (1=yes, 0=no)",
            "heart_disease": "Heart disease (1=yes, 0=no)",
            "exercise": "Regular exercise (1=yes, 0=no)",
            "family_history": "Family history of stroke (1=yes, 0=no)",
            "atrial_fib": "Atrial fibrillation (1=yes, 0=no)",
            "cholesterol": "Total cholesterol (mg/dl)",
        },
        "required": [
            "age", "bmi", "systolic_bp", "smoking", "diabetes",
            "heart_disease", "exercise", "family_history",
            "atrial_fib", "cholesterol"
        ],
    },
    "sepsis": {
        "source": DataSource.SYNTHETIC,
        "dataset": "Sepsis clinical criteria (synthetic demo)",
        "target": "sepsis (1=yes, 0=no)",
        "features": [
            "age", "temperature", "heart_rate", "respiratory_rate",
            "wbc_count", "oxygen_saturation", "map", "lactate",
            "sepsis_history", "immunocompromised"
        ],
        "feature_descriptions": {
            "age": "Age in years",
            "temperature": "Body temperature (Celsius)",
            "heart_rate": "Heart rate (bpm)",
            "respiratory_rate": "Respiratory rate (breaths/min)",
            "wbc_count": "White blood cell count",
            "oxygen_saturation": "Oxygen saturation (%)",
            "map": "Mean arterial pressure (mmHg)",
            "lactate": "Serum lactate (mmol/L)",
            "sepsis_history": "Prior sepsis (1=yes, 0=no)",
            "immunocompromised": "Immunocompromised (1=yes, 0=no)",
        },
        "required": [
            "age", "temperature", "heart_rate", "respiratory_rate",
            "wbc_count", "oxygen_saturation", "map", "lactate",
            "sepsis_history", "immunocompromised"
        ],
    },
}


def get_model_schema(disease_id: str) -> Dict:
    """Get the feature schema for a disease model."""
    return MODEL_FEATURE_SCHEMAS.get(disease_id, {})


def validate_features(disease_id: str, input_data: Dict) -> List[str]:
    """Validate that all required features are present. Returns missing features."""
    schema = get_model_schema(disease_id)
    required = schema.get("required", [])
    missing = [f for f in required if f not in input_data or input_data[f] is None]
    return missing


def get_feature_descriptions(disease_id: str) -> Dict[str, str]:
    """Get human-readable feature descriptions."""
    schema = get_model_schema(disease_id)
    return schema.get("feature_descriptions", {})


# Pydantic models that EXACTLY match model features (no extra, no missing)
class HeartDiseaseFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")
    age: int = Field(ge=0, le=120)
    sex: int = Field(ge=0, le=1)
    cp: int = Field(ge=0, le=3)
    trestbps: int = Field(ge=50, le=250)
    chol: int = Field(ge=50, le=600)
    fbs: int = Field(ge=0, le=1)
    restecg: int = Field(ge=0, le=2)
    thalach: int = Field(ge=50, le=250)
    exang: int = Field(ge=0, le=1)
    oldpeak: float = Field(ge=0, le=10)
    slope: int = Field(ge=0, le=2)
    ca: int = Field(ge=0, le=3)
    thal: int = Field(ge=0, le=3)


class DiabetesFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pregnancies: int = Field(ge=0, le=20)
    glucose: int = Field(ge=20, le=500)
    blood_pressure: int = Field(ge=30, le=200)
    skin_thickness: int = Field(ge=0, le=100)
    insulin: int = Field(ge=0, le=1000)
    bmi: float = Field(ge=10, le=80)
    diabetes_pedigree: float = Field(ge=0, le=3)
    age: int = Field(ge=0, le=120)


class CKDFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")
    age: int = Field(ge=0, le=120)
    bp: int = Field(ge=50, le=200)
    sg: float = Field(ge=1.0, le=1.05)
    al: int = Field(ge=0, le=5)
    su: int = Field(ge=0, le=5)
    rbc: int = Field(ge=0, le=1)
    pc: int = Field(ge=0, le=1)
    pcc: int = Field(ge=0, le=1)
    ba: int = Field(ge=0, le=1)
    bgr: int = Field(ge=20, le=500)
    bu: int = Field(ge=1, le=300)
    sc: float = Field(ge=0.1, le=50)
    sod: int = Field(ge=100, le=200)
    pot: float = Field(ge=2.0, le=8.0)
    hemo: float = Field(ge=3.0, le=20.0)
    pcv: int = Field(ge=10, le=60)
    wc: int = Field(ge=1000, le=50000)
    rc: float = Field(ge=1.0, le=8.0)
    htn: int = Field(ge=0, le=1)
    dm: int = Field(ge=0, le=1)
    cad: int = Field(ge=0, le=1)
    appet: int = Field(ge=0, le=1)
    pe: int = Field(ge=0, le=1)
    ane: int = Field(ge=0, le=1)


class LiverDiseaseFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")
    age: int = Field(ge=0, le=120)
    gender: int = Field(ge=0, le=1)
    total_bilirubin: float = Field(ge=0.1, le=50)
    direct_bilirubin: float = Field(ge=0.1, le=30)
    alkaline_phosphotase: int = Field(ge=20, le=2000)
    sgpt: int = Field(ge=5, le=2000)
    sgot: int = Field(ge=5, le=2000)
    total_proteins: float = Field(ge=2.0, le=10.0)
    albumin: float = Field(ge=0.5, le=6.0)
    ag_ratio: float = Field(ge=0.1, le=3.0)


class PneumoniaFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")
    age: int = Field(ge=0, le=120)
    fever: int = Field(ge=0, le=1)
    cough: int = Field(ge=0, le=1)
    shortness_of_breath: int = Field(ge=0, le=1)
    oxygen_saturation: int = Field(ge=50, le=100)
    chest_pain: int = Field(ge=0, le=1)
    smoking: int = Field(ge=0, le=1)
    immunocompromised: int = Field(ge=0, le=1)
    wbc: float = Field(ge=1.0, le=100)
    crp: float = Field(ge=0.1, le=500)


class StrokeFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")
    age: int = Field(ge=0, le=120)
    bmi: float = Field(ge=10, le=80)
    systolic_bp: int = Field(ge=80, le=250)
    smoking: int = Field(ge=0, le=1)
    diabetes: int = Field(ge=0, le=1)
    heart_disease: int = Field(ge=0, le=1)
    exercise: int = Field(ge=0, le=1)
    family_history: int = Field(ge=0, le=1)
    atrial_fib: int = Field(ge=0, le=1)
    cholesterol: int = Field(ge=50, le=600)


class SepsisFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")
    age: int = Field(ge=0, le=120)
    temperature: float = Field(ge=30, le=45)
    heart_rate: int = Field(ge=20, le=300)
    respiratory_rate: int = Field(ge=5, le=80)
    wbc_count: float = Field(ge=0.1, le=200)
    oxygen_saturation: int = Field(ge=50, le=100)
    map: int = Field(ge=30, le=200)
    lactate: float = Field(ge=0.1, le=20)
    sepsis_history: int = Field(ge=0, le=1)
    immunocompromised: int = Field(ge=0, le=1)


# Mapping for dynamic access
FEATURE_MODELS = {
    "heart-disease": HeartDiseaseFeatures,
    "diabetes": DiabetesFeatures,
    "chronic-kidney-disease": CKDFeatures,
    "liver-disease": LiverDiseaseFeatures,
    "pneumonia": PneumoniaFeatures,
    "stroke-risk": StrokeFeatures,
    "sepsis": SepsisFeatures,
}