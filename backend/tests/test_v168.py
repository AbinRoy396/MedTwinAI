from collections import Counter
from scripts.v168_report import build, load, MISSING
from scripts.v167_policy import assess


def test_v168_decision_lineage():
    rows = build()
    assert rows == load("decisions")
    assert Counter(r["status"] for r in rows.values()) == {"FAIL":14, "BLOCKED":14}
    assert len({r["sha256"] for r in rows.values()}) == 28
    assert sum(r["inference"] for r in rows.values()) == 21
    assert sum(r["verified"] for r in rows.values()) == 6
    assert {int(k) for k,v in rows.items() if not v["panels"]} == MISSING
    assert all(not r["accepted"] for r in rows.values())


def test_v168_profile_identity_is_not_patient_identity():
    rows = load("decisions")
    for k in ("2","5","8","16","22","24"):
        assert not load("dataset_provenance")[k]["patient_ids"]
        assert rows[k]["status"] == "BLOCKED"
        assert not any(rows[k]["failures"].values())
    assert load("dataset_provenance")["16"]["intersections"]["train_val"] == 8


def test_v168_ecg_confirmation():
    c = load("confirmation")
    assert c["lock"] == load("ecg_lock")
    assert c["subjects"] == 256 and load("new_ecg")["subjects"] == 192
    assert c["subject_overlap"] == c["waveform_overlap"] == 0
    clean = c["conditions"]["clean"]
    assert clean["raw"]["threshold"] == c["lock"]["threshold"]
    assert c["failures"] == assess(26,clean["raw"])+assess(26,clean["screened"])
    assert load("decisions")["6"]["status"] == "BLOCKED"


def test_v168_security_replay():
    r = load("security")
    assert r["lock"]["skipped"] == []
    assert len(r["comparison"])==28
    assert all(item["loaded"] and item["legacy_status_equal"]
               and item.get("changed_decisions",0)==0 for item in r["comparison"].values())


def test_v168_survey_and_heart_are_not_patient_verified():
    assert load("prior_stroke")["person_linkage"] is None
    assert all(s["patient_overlap"] is None for s in load("exposed_sites").values())
    assert load("stroke_selection")["sha256"] == load("prior_stroke")["candidate_sha256"]
    assert load("decisions")["18"]["panels"] == []


def test_binary_replacement_fails_closed_without_changing_parent():
    from scripts.v168_report import ecg_status
    c = load("confirmation")
    assert ecg_status(c) == load("candidate_decision")["status"] == "PASS"
    assert load("candidate_decision")["clinical_approval"] is False
    assert load("decisions")["26"]["status"] == "FAIL"
    assert ecg_status(dict(c, subject_overlap=1)) == "BLOCKED"
    assert ecg_status(dict(c, waveform_overlap=None)) == "BLOCKED"
    c["conditions"]["clean"]["raw"]["sensitivity"] = 0.84
    assert ecg_status(c) == "FAIL"
