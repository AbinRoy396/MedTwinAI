"""V1.5 synthetic scenario timeline. Never infer from routine patient records."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import text

from ai.model_registry import RESEARCH_BENCHMARKS
from ai.v15_features import NAMES, window, sufficient, supported
from . import postgres_store, workspace

BASE="/digital-twin/{patient_id}/experimental-v15"
ROOT=Path(__file__).resolve().parents[2]/"ai"/"v15"
NOTICE="Research scenario only. Scores are uncalibrated. No diagnosis, triage, treatment or causal inference."


class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True,allow_inf_nan=False)


class Scenario(Strict):
    synthetic: Literal[True]
    landmark: str = Field(min_length=10,max_length=40)
    age: float | None = None

    @field_validator("synthetic", mode="before")
    @classmethod
    def explicit(cls, value):
        if value is not True:
            raise ValueError("Synthetic scenarios only")
        return value


class Survey(Scenario):
    task: Literal["stroke"]
    survey_sex: int | None = None
    bmi: float | None = None
    hypertension: int | None = None


class Hour(Strict):
    hour: int
    HR: float | None = None
    Resp: float | None = None
    SBP: float | None = None
    Temp: float | None = None
    O2Sat: float | None = None


class ICU(Scenario):
    task: Literal["sepsis"]
    hours: list[Hour] = Field(max_length=6)


def bundle(task):
    if task not in NAMES:
        return None
    try:
        entry=RESEARCH_BENCHMARKS[task]
        path=ROOT/(task+".json")
        if path.is_symlink() or path.stat().st_size>100000:
            return None
        raw=path.read_bytes().replace(b"\r\n",b"\n")
        if sha256(raw).hexdigest()!=entry["sha256"]:
            return None
        model=json.loads(raw)
        if (model["features"]!=NAMES[task] or model["version"]!=entry["version"]
                or model["task"]!=task or entry["status"]!="research_evaluated"):
            return None
        return model
    except (KeyError,OSError,ValueError):
        return None


def evaluate(payload):
    task=payload.task
    def fail(status,reason):
        return dict(status=status,reason=reason,task=task,notice=NOTICE)
    try:
        when=datetime.fromisoformat(payload.landmark.replace("Z","+00:00"))
        if when.tzinfo is None or when>datetime.now(timezone.utc):
            raise ValueError
        when.astimezone(timezone.utc)
    except (ValueError,OverflowError):
        return fail("unsupported_input","Provide a past timestamp including UTC offset.")
    if payload.age is None:
        return fail("insufficient_information","Age is required.")
    if task=="stroke":
        if payload.survey_sex is None:
            return fail("insufficient_information","Survey sex code is required.")
        if not 20<=payload.age<=80 or not payload.age.is_integer():
            return fail("unsupported_input","Use integer survey age codes 20–80.")
        x=[payload.age,payload.survey_sex,payload.bmi,payload.hypertension]
    else:
        hours=[h.model_dump() for h in payload.hours]
        if [h["hour"] for h in hours]!=list(range(1,len(hours)+1)):
            return fail("unsupported_input","Use consecutive one-hour bins ending at the landmark.")
        if len(hours)<6 or not sufficient(hours):
            return fail("insufficient_information","Six bins with at least two pulse and two respiration readings required.")
        try:
            x=window(payload.age,hours)
        except ValueError:
            return fail("unsupported_input","Measurement outside the research envelope.")
    if any(v is not None and not supported(k,v) for k,v in zip(NAMES[task],x)):
        return fail("unsupported_input","Unsupported measurement or code.")
    m=bundle(task)
    if not m:
        return fail("model_unavailable","Research artifact unavailable or integrity check failed.")
    missing=[name for name,v in zip(NAMES[task],x) if v is None]
    values=[v if v is not None else med for v,med in zip(x,m["median"])]+[float(v is None) for v in x]
    names=NAMES[task]+[k+" missing" for k in NAMES[task]]
    contributions={k:(v-u)/s*w for k,v,u,s,w in zip(names,values,m["center"],m["scale"],m["weights"],strict=True)}
    logit=m["intercept"]+sum(contributions.values())
    p=1/(1+math.exp(-logit))
    return dict(task=task,status="research_prediction",evaluation="research_evaluated",
                model_version=m["version"],threshold=m["threshold"],score=p,above_threshold=p>=m["threshold"],
                input_summary=dict(zip(NAMES[task],x)),missing=missing,contributions=contributions,
                intercept=m["intercept"],notice=NOTICE,landmark=payload.landmark,
                target=RESEARCH_BENCHMARKS[task]["target"],provenance="manual synthetic scenario")


def mount_benchmarks(app,actor):
    router=APIRouter(tags=["v1.5 research"])
    def permit(conn,request,patient_id):
        user=actor(request,patient_id,"clinician_reviewer")
        if not conn.execute(text("""SELECT 1 FROM medtwin_benchmark_permission c
            JOIN medtwin_safety_charts s USING(patient_id)
            WHERE c.patient_id=:p AND c.allowed AND s.synthetic"""),dict(p=patient_id)).scalar():
            raise HTTPException(403,"Synthetic research permission required.")
        return user

    @router.get(BASE)
    def timeline(patient_id:str,request:Request,offset:int=Query(0,ge=0,le=100000)):
        with postgres_store.workspace_transaction(False,patient_id) as conn:
            permit(conn,request,patient_id)
            history=conn.execute(text("""SELECT r.run_id,r.created_at,r.scenario,r.result,v.reviewed_at
                FROM medtwin_benchmark_runs r LEFT JOIN medtwin_benchmark_reviews v USING(patient_id,run_id)
                WHERE r.patient_id=:p ORDER BY r.created_at DESC,r.run_id DESC LIMIT 11 OFFSET :n"""),
                dict(p=patient_id,n=offset)).mappings().all()
            return dict(models={k:dict(**RESEARCH_BENCHMARKS[k],available=bundle(k) is not None)
                                for k in NAMES},history=history[:10],more=len(history)>10,notice=NOTICE)

    @router.post(BASE)
    def create(patient_id:str,request:Request,payload:Annotated[Survey|ICU,Field(discriminator="task")]):
        with postgres_store.workspace_transaction(True,patient_id) as conn:
            user=permit(conn,request,patient_id)
            result=evaluate(payload)
            if result["status"]=="research_prediction":
                run_id=uuid4()
                conn.execute(text("""INSERT INTO medtwin_benchmark_runs
                    (run_id,patient_id,requested_by,task,model_version,scenario,result)
                    VALUES (:id,:p,:user,:task,:version,CAST(:scenario AS jsonb),CAST(:result AS jsonb))"""),
                    dict(id=run_id,p=patient_id,user=user,task=payload.task,version=result["model_version"],
                         scenario=payload.model_dump_json(),result=json.dumps(result)))
                result["run_id"]=str(run_id)
            workspace.audit_mutation(request,conn)
            return result

    @router.post(BASE+"/{run_id}/review")
    def review(patient_id:str,run_id:UUID,request:Request):
        with postgres_store.workspace_transaction(True,patient_id) as conn:
            user=permit(conn,request,patient_id)
            saved=conn.execute(text("""INSERT INTO medtwin_benchmark_reviews(run_id,patient_id,reviewed_by)
                SELECT run_id,patient_id,:u FROM medtwin_benchmark_runs WHERE patient_id=:p AND run_id=:id
                ON CONFLICT DO NOTHING RETURNING reviewed_at"""),dict(u=user,p=patient_id,id=run_id)).scalar()
            if not saved:
                raise HTTPException(404,"No pending scenario available.")
            workspace.audit_mutation(request,conn)
            return dict(reviewed_at=saved)
    app.include_router(router)
