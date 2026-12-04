"""Exact input adapters for the seven pinned research artifacts."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, create_model, model_validator

from ai.diseases.feature_schemas import CKDFeatures, LiverDiseaseFeatures
from ai.phase25_sepsis import FEATURES as SEPSIS_FEATURES, MAX_HOURS, MEASUREMENTS, causal_features

DIABETES_FIELDS = ("age", "gender", "polyuria", "polydipsia", "sudden_weight_loss", "weakness",
                   "polyphagia", "genital_thrush", "visual_blurring", "itching", "irritability",
                   "delayed_healing", "partial_paresis", "muscle_stiffness", "alopecia", "obesity")
LEADS = ("I", "II", "III", "AVR", "AVL", "AVF", "V1", "V2", "V3", "V4", "V5", "V6")
STROKE_FIELDS = ("RIDAGEYR", "BMXBMI", "RIAGENDR", "BPQ020")
Finite = Annotated[float, Field(allow_inf_nan=False)]
Age = Annotated[int, Field(ge=0, le=120)]
YesNo = Literal["yes", "no"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


Diabetes = create_model("SurveyInput", __base__=Strict, age=(Age, ...),
                        gender=(Literal["male", "female"], ...),
                        **{name: (YesNo, ...) for name in DIABETES_FIELDS[2:]})


class StrokeStatus(Strict):
    RIDAGEYR: Annotated[int, Field(ge=20, le=80)]
    BMXBMI: Annotated[float, Field(ge=10, le=100)] | None
    RIAGENDR: Literal[1, 2]
    BPQ020: Literal[1, 2] | None


class ECG(Strict):
    sampling_hz: Literal[100]
    unit: Literal["mV"]
    lead_order: list[str] = Field(min_length=12, max_length=12)
    leads: list[Annotated[list[Annotated[float, Field(ge=-20, le=20)]], Field(min_length=1000, max_length=1000)]] = (
        Field(min_length=12, max_length=12)
    )

    @model_validator(mode="after")
    def order(self):
        if tuple(self.lead_order) != LEADS:
            raise ValueError("unsupported ECG lead order")
        return self


class CXR(Strict):
    pixels: list[Annotated[int, Field(ge=0, le=255)]] = Field(min_length=784, max_length=784)


class ICUHour(Strict):
    hour: Annotated[int, Field(ge=1, le=MAX_HOURS)]
    HR: Annotated[float, Field(ge=0, le=350)] | None
    O2Sat: Annotated[float, Field(ge=0, le=100)] | None
    Temp: Annotated[float, Field(ge=20, le=50)] | None
    SBP: Annotated[float, Field(ge=0, le=350)] | None
    MAP: Annotated[float, Field(ge=0, le=300)] | None
    Resp: Annotated[float, Field(ge=0, le=150)] | None
    WBC: Annotated[float, Field(ge=0, le=500)] | None
    Lactate: Annotated[float, Field(ge=0, le=60)] | None


class ICU(Strict):
    age: Age
    hours: list[ICUHour] = Field(min_length=1, max_length=MAX_HOURS)

    @model_validator(mode="after")
    def time_order(self):
        if [row.hour for row in self.hours] != list(range(1, len(self.hours)+1)):
            raise ValueError("expected consecutive ICU hours beginning at hour one")
        if all(getattr(self.hours[-1], name) is None for name in MEASUREMENTS):
            raise ValueError("at least one current measurement is required")
        return self


# model ID -> training task identifier, modality, request schema, ordered fitted features.
CONTRACTS = {
    "phase22-ckd-extratrees": ("ckd", "uci_ckd_tabular", CKDFeatures, tuple(CKDFeatures.model_fields)),
    "phase22-diabetes-529-extratrees": ("diabetes_529", "uci_529_symptom_survey", Diabetes, DIABETES_FIELDS),
    "phase22-ilpd-extratrees": ("liver", "ilpd_tabular", LiverDiseaseFeatures, tuple(LiverDiseaseFeatures.model_fields)),
    "phase22-ptbxl-ecg": ("ecg", "ptbxl_12_lead_100hz_mv", ECG, LEADS),
    "phase22-pneumoniamnist-cxr": ("cxr", "pediatric_grayscale_28x28", CXR, ("row_major_pixels",)),
    "sepsis_research_v1": ("sepsis_research_v1", "physionet_hourly_icu", ICU, SEPSIS_FEATURES),
    "stroke_status_research_v1": ("stroke_status_research_v1", "nhanes_cross_sectional", StrokeStatus, STROKE_FIELDS),
}


class RequestBody(Strict):
    modality: str = Field(max_length=64)
    inputs: dict


def validate_inputs(model_id, body):
    _, modality, schema, _ = CONTRACTS[model_id]
    payload = RequestBody.model_validate(body)
    if payload.modality != modality:
        raise ValueError("unsupported modality")
    return schema.model_validate(payload.inputs, strict=True)


def features_for(task, values, columns):
    import numpy as np
    import pandas as pd

    if task == "sepsis_research_v1":
        data = np.array([[getattr(hour, field) for field in MEASUREMENTS] for hour in values.hours], dtype=float)
        return causal_features(data, [values.age]*len(data))[-1:]
    return pd.DataFrame([values.model_dump()], columns=columns)
