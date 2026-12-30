from collections import Counter
from scripts.v169_report import build,load


def test_original_decisions_and_hashes():
    rows=build()
    assert rows==load("decisions")
    assert len(rows)==len(set(r["sha256"] for r in rows.values()))==28
    assert Counter(r["status"] for r in rows.values())=={"FAIL":14,"BLOCKED":14}
    assert sum(r["verified"] for r in rows.values())==6
    assert sum(r["inference"] for r in rows.values())==21
    assert sum(bool(r["panels"]) for r in rows.values())==20
    assert rows["6"]["status"]=="BLOCKED" and rows["26"]["status"]=="FAIL"
    assert not any(r["accepted"] for r in rows.values())


def test_identical_profiles_do_not_prove_patient_separation():
    evidence=load("dataset_provenance")
    assert evidence==load("../v168/dataset_provenance")
    for k in ("2","5","8","16","22","24"):
        assert not evidence[k]["patient_ids"]
        assert not load("decisions")[k]["verified"]
    assert load("heart_transfer")["patient_overlap"] is None
    assert load("profile_trials")["23"]["patient_keys"] is False


def test_research_migration_replay():
    env=load("environment")
    assert len(env["pins"])==59
    assert not env["audits"]["requirements-v168"]["skips"]
    assert len(env["comparison"])==21
    assert all(v["changes"]==0 for v in env["comparison"].values())


def test_no_carryover_from_prior_ecg_acceptance():
    old=load("../v168/confirmation")
    rep=load("ecg_replication")
    ext=load("ecg_external")
    assert rep["digest"]==old["digest"]
    assert rep["subject_overlap"]==rep["waveform_overlap"]==0
    assert ext["candidate"]==old["lock"]["weights"]
    assert ext["threshold"]==old["lock"]["threshold"]
    assert ext["patient_overlap"] is None
    assert ext["requested"]==ext["eligible"]+sum(ext["excluded"].values())
    for m in ext["conditions"].values():
        assert m["all"]["sample_count"]==ext["eligible"]
        if m["screened"]:
            assert m["screened"]["sample_count"]==m["retained"]


def test_exposed_benchmarks_and_leakage_controls():
    for i in ("20","27"):
        assert load("sepsis")[i]["exposed_test"]
    for v in load("selection").values():
        assert v["patient_ids"] is None and "target" not in v["features"]
        assert len(v["oof"])==5
        assert v["status"]!="PASS"
    assert "permutation_control" in load("selection")["ckd"]["ablation"]
    assert load("prior_stroke")["person_linkage"] is None
    assert not load("decisions")["18"]["panels"]
