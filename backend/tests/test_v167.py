from collections import Counter
from scripts.v167_report import decisions, read
from scripts.v167_policy import assess


def test_recompute_original_decisions():
    rows = decisions()
    assert rows == read("decisions")
    assert len({r["sha256"] for r in rows.values()}) == 28
    assert Counter(r["status"] for r in rows.values()) == {"FAIL":14,"BLOCKED":14}
    assert sum(bool(r["panels"]) for r in rows.values()) == 20
    assert sum(r["subject_split_replay"] for r in rows.values()) == 6
    assert all(r["panels"] for r in rows.values() if r["historical"]=="PASS")
    assert rows["6"]["status"] == "BLOCKED"
    assert all(len(rows[i]["panels"]) == 2 for i in ["9","19","21","28"])


def test_accuracy_cannot_override_task_or_missing_evidence():
    m = dict(accuracy=.99, sensitivity=.8, specificity=.7, auroc=.78,
             auprc=.31, prevalence=.3)
    assert assess(5,m) == []
    assert assess(2,m)
    assert assess(12,m)
    assert assess(3,{"per_label":{"bad":m}})
    assert assess(5,dict(m,auprc=.3))
    assert assess(5,dict(m,sensitivity=float("nan")))


def test_frozen_ecg_and_stroke_panels():
    a = read("additional_ecg")
    assert a["candidate"] == read("../v166/ecg_robustness")["model"]
    assert a["subjects"] == a["requested"] == 33
    assert a["subject_overlap"] == a["waveform_overlap"] == 0
    assert a["conditions"]["noise"]["retained"] == 0
    survey = read("prior_stroke")
    assert survey["respondent_key_overlap"] == 0
    assert survey["person_linkage"] is None
    assert {v["all"]["sample_count"] for v in survey["panels"].values()} == {6053}
