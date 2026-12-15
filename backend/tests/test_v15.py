from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from math import exp
from secrets import token_hex,token_urlsafe

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text

from app import benchmark_api as api, workspace
from app.main import app
from app.postgres_store import migrate,workspace_transaction
from app.seed_safety import seed
from conftest import test_client as scoped_client
from scripts.v15_data import group,landmark
from scripts.v15_verify import score

BASE=dict(landmark="2026-02-01T06:00:00Z",synthetic=True,age=58)
STROKE=dict(**BASE,task="stroke",survey_sex=1,bmi=26.5,hypertension=1)
HOURS=[dict(hour=i,HR=85+i,Resp=18) for i in range(1,7)]
SEPSIS=dict(**BASE,task="sepsis",hours=HOURS)


@pytest.mark.parametrize("schema,data",[(api.Survey,STROKE),(api.ICU,SEPSIS)])
def test_reproducible(schema,data):
    first=api.evaluate(schema(**data))
    assert first["status"]=="research_prediction"
    assert first==api.evaluate(schema(**data))
    assert first["score"]==pytest.approx(1/(1+exp(-first["intercept"]-sum(first["contributions"].values()))))
    assert first["above_threshold"]==(first["score"]>=first["threshold"])
    assert first["evaluation"]=="research_evaluated"
    if schema==api.ICU:
        assert set(first["missing"])=={"Temp","O2Sat","SBP"}


@pytest.mark.parametrize("fields,status",[
    (dict(age=None),"insufficient_information"),(dict(survey_sex=None),"insufficient_information"),
    (dict(bmi=200),"unsupported_input"),(dict(hypertension=2),"unsupported_input"),
    (dict(age=81),"unsupported_input"),(dict(landmark="2999-01-01T01:00:00Z"),"unsupported_input")])
def test_stroke_limits(fields,status):
    assert api.evaluate(api.Survey(**{**STROKE,**fields}))["status"]==status


@pytest.mark.parametrize("hours,status",[
    (HOURS[:-1],"insufficient_information"),(HOURS[::-1],"unsupported_input"),
    ([dict(h,HR=None) for h in HOURS],"insufficient_information"),
    ([*HOURS[:-1],dict(HOURS[-1],Temp=70)],"unsupported_input")])
def test_sepsis_limits(hours,status):
    assert api.evaluate(api.ICU(**dict(SEPSIS,hours=hours)))["status"]==status


def test_untrusted_schema():
    with pytest.raises(ValidationError):
        api.ICU(**dict(SEPSIS,horizon=8))
    with pytest.raises(ValidationError):
        api.Survey(**dict(STROKE,synthetic=1))
    assert api.evaluate(api.ICU(**dict(SEPSIS,hours=HOURS[:5]+[HOURS[4]])))["status"]=="unsupported_input"
    assert api.evaluate(api.ICU(**dict(SEPSIS,landmark="2999-01-02T00:00:00Z")))["status"]=="unsupported_input"
    for bad in (dict(HOURS[-1],SepsisLabel=1),dict(HOURS[-1],HR="100")):
        with pytest.raises(ValidationError):
            api.ICU(**dict(SEPSIS,hours=HOURS[:-1]+[bad]))
    with pytest.raises(ValidationError):
        api.ICU(**dict(SEPSIS,hours=HOURS*500))
    with pytest.raises(ValidationError):
        api.Survey(**dict(STROKE,task="../../model"))


def test_unavailable(monkeypatch,tmp_path):
    with monkeypatch.context() as patch:
        patch.setitem(api.RESEARCH_BENCHMARKS["stroke"],"version","unexpected")
        assert api.evaluate(api.Survey(**STROKE))["status"]=="model_unavailable"
    monkeypatch.setattr(api,"ROOT",tmp_path)
    for schema,data in ((api.Survey,STROKE),(api.ICU,SEPSIS)):
        assert api.evaluate(schema(**data))["status"]=="model_unavailable"
        (tmp_path/(data["task"]+".json")).write_bytes(b"invalid")
        assert api.evaluate(schema(**data))["status"]=="model_unavailable"


def test_landmark_boundary():
    header=["ICULOS","SepsisLabel","Age","HR","O2Sat","Temp","SBP","Resp"]
    raw=np.array([[i,int(i>=10),57,81,95,37,122,19] for i in range(1,19)],float)
    row=landmark(raw,header,Counter())
    assert row[1:3]==(1,10)
    raw[6:,3:]=9999
    raw[6:,1]=0
    after=landmark(raw,header,Counter())
    assert after[0]==row[0] and after[3]==row[3] and after[1]==0
    raw[5:,1]=1
    assert landmark(raw,header,Counter()) is None
    raw[5:,1]=0
    raw[4,0]=4
    assert landmark(raw,header,Counter()) is None
    assert group("B/example")=="test" and group("A/example")!="test"


def test_rank_ties_and_threshold():
    r=score(np.array([0,1,0,1]),np.array([.1,.5,.5,.9]),.5)
    assert r["matrix"]==[[1,1],[0,2]]
    assert r["roc_auc"]==.875


def test_frozen_preprocessing(tmp_path):
    from scripts.v15_data import cohort
    from scripts.v15_train import fit
    (tmp_path/"inputs.json").write_text("{}")
    with pytest.raises(ValueError,match="manifest"):
        cohort(tmp_path,"stroke")
    with pytest.raises(ValueError,match="header"):
        landmark(np.zeros((18,2)),["Age","Age"],Counter())
    rows=[(str(i),[20+i,1+i%2,20+i,i%2],int(i>=5),None,None) for i in range(10)]
    future=[(str(i+10),[70+i,2,90,0],int(i>=5),None,None) for i in range(10)]
    m=fit("stroke",dict(train=rows,validation=future),"fixture")
    assert m["median"]==[24.5,1.5,24.5,.5]
    assert m["center"][:4]==[24.5,1.5,24.5,.5]
    assert {group("survey/example") for _ in range(3)}=={group("survey/example")}


@pytest.mark.skipif(not workspace.AUTH_ENABLED,reason="Authenticated PostgreSQL required")
def test_research_boundary(monkeypatch):
    migrate()
    with ExitStack() as stack:
        def create(role):
            name,pw="run-"+token_hex(6),token_urlsafe(24)
            workspace.create_account(name,role,pw)
            client=stack.enter_context(scoped_client(app,source="192.0.2.15",base_url="https://testserver"))
            assert client.post("/auth/login",json=dict(username=name,password=pw)).is_success
            return name,client
        user,c=create("clinician_reviewer")
        owner,patient=create("patient")
        _,other=create("clinician_reviewer")
        pid=seed(user,owner)
        second=seed(user,create("patient")[0])
        path=api.BASE.format(patient_id=pid)
        assert TestClient(app).get(path).status_code==401
        assert c.post(path,json=STROKE).status_code==403
        with workspace_transaction(True) as db:
            for p in (pid,second):
                db.execute(text("INSERT INTO medtwin_benchmark_permission(patient_id,allowed) VALUES (:p,true)"),dict(p=p))
        for denied in (patient,other):
            assert denied.get(path).status_code==denied.post(path,json=STROKE).status_code==403
        bad=c.post(path,json=dict(STROKE,task="private-marker"))
        assert bad.status_code==422 and "private-marker" not in bad.text
        assert c.post(path,json=dict(SEPSIS,hours=HOURS*200)).status_code==422
        with monkeypatch.context() as patch:
            def fail(*args):
                raise RuntimeError("simulated audit failure")
            patch.setattr(workspace,"audit_mutation",fail)
            with pytest.raises(RuntimeError):
                c.post(path,json=STROKE)
        assert not c.get(path).json()["history"]
        with ThreadPoolExecutor(2) as pool:
            runs=list(pool.map(lambda body:c.post(path,json=body).json(),[STROKE,SEPSIS]))
        assert len({r["run_id"] for r in runs})==2
        old=path+"/"+runs[0]["run_id"]+"/review"
        assert c.post(old.replace(pid,second)).status_code==404
        assert c.post(old).is_success
        assert len(c.get(path).json()["history"])==2
        assert not c.get(path.replace(pid,second)).json()["history"]
        with workspace_transaction(True,pid) as db:
            assert db.execute(text("""SELECT count(*) FROM medtwin_access_audit WHERE patient_id=:p
                AND username=:u AND action LIKE 'POST %experimental-v15' AND status=200"""),
                dict(p=pid,u=user)).scalar_one()>=2
            db.execute(text("UPDATE medtwin_benchmark_permission SET allowed=false WHERE patient_id=:p"),dict(p=pid))
        assert c.get(path).status_code==403
        with workspace_transaction(True,pid) as db:
            db.execute(text("UPDATE medtwin_benchmark_permission SET allowed=true WHERE patient_id=:p"),dict(p=pid))
            db.execute(text("DELETE FROM medtwin_assignments WHERE patient_id=:p"),dict(p=pid))
        assert c.get(path).status_code==403
