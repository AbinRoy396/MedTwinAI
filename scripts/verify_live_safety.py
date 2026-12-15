"""Run the isolated academic scenarios against real loopback HTTP and PostgreSQL."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
from secrets import token_hex, token_urlsafe
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import httpx
from playwright.sync_api import sync_playwright
from sqlalchemy import text

from app import workspace
from app.database import engine
from app.postgres_store import migrate
from app.seed_safety import seed

ROOT = Path(__file__).resolve().parents[1]
API = "http://localhost:8373"
WEB = "http://localhost:3373"
SCENARIOS = {"declining": "renal_review", "dual": "interaction", "allergy": "allergy",
             "symptom": "possible_event", "missing": "data_gap"}
PRIVATE_NOTE = "Synthetic reviewer note for live verification"


@contextmanager
def services(log):
    children = []
    env = dict(os.environ, BACKEND_CORS_ORIGINS=WEB, MEDTWIN_AUTH_COOKIE_SECURE="1")
    web_env = {k: v for k, v in env.items() if k.upper() in {
        "PATH", "SYSTEMROOT", "TEMP", "TMP", "USERPROFILE", "COMSPEC", "LOCALAPPDATA", "APPDATA"
    }}
    web_env.update(NEXT_PUBLIC_API_URL=API, NEXT_TELEMETRY_DISABLED="1")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        for args, cwd, settings, url in [
            ([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8373",
              "--no-access-log", "--no-proxy-headers"], ROOT, env, API + "/health"),
            (["node", "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", "3373"],
             ROOT / "frontend", web_env, WEB),
        ]:
            child = subprocess.Popen(args, cwd=cwd, env=settings, creationflags=flags,
                                     stdout=log, stderr=subprocess.STDOUT)
            children.append(child)
            with httpx.Client(trust_env=False, timeout=2) as client:
                for _ in range(120):
                    if child.poll() is not None:
                        raise RuntimeError("Service failed to start on " + url)
                    try:
                        if client.get(url).status_code == 200:
                            break
                    except httpx.HTTPError:
                        pass
                    time.sleep(.5)
                else:
                    raise RuntimeError("Readiness timeout")
        print("HTTP services ready", [p.pid for p in children], flush=True)
        yield
    finally:
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=15)


def verify():
    if (not workspace.AUTH_ENABLED or os.getenv("MEDTWIN_STORAGE") != "postgres"
            or engine.url.host not in {"127.0.0.1", "localhost"} or engine.url.query):
        raise RuntimeError("Requires an authenticated disposable loopback workspace")
    migrate()
    suffix = token_hex(5)
    reviewer = "review-" + suffix
    password = token_urlsafe(24)
    workspace.create_account(reviewer, "clinician_reviewer", password)
    patients = {}
    owners = {}
    for case in SCENARIOS:
        owner = case + "-" + suffix
        owners[case] = (owner, token_urlsafe(24))
        workspace.create_account(owner, "patient", owners[case][1])
        patients[case] = seed(reviewer, owner, case)
    output = ROOT / "docs" / "safety-v11"
    output.mkdir(exist_ok=True)

    def login(page, username, secret):
        page.goto(WEB)
        page.get_by_label("Username").fill(username)
        page.get_by_label("Password").fill(secret)
        page.get_by_role("button", name="Sign in").click()

    with TemporaryDirectory() as tmp, sync_playwright() as runner:
        browser = runner.chromium.launch()
        with open(Path(tmp)/"services.log", "w+b") as log:
            with services(log):
                page = browser.new_page()
                page.set_default_timeout(12000)
                login(page, reviewer, password)
                page.get_by_text("Medication safety review", exact=True).wait_for()
                assert any(c["secure"] and c["httpOnly"] for c in page.context.cookies())
                assert page.request.post(API+"/predict/diabetes", data={
                    "patient_id": patients["declining"], "pregnancies": 0, "glucose": 148,
                    "blood_pressure": 72, "skin_thickness": 35, "insulin": 0, "bmi": 33.6,
                    "diabetes_pedigree": 0.627, "age": 56}).status == 200
                page.reload()
                page.get_by_text("Medication safety review", exact=True).wait_for()
                for case, expected in SCENARIOS.items():
                    url = API + "/patients/" + patients[case] + "/safety"
                    assert httpx.get(url, trust_env=False).status_code == 401
                    page.get_by_role("button", name="Synthetic · " + case).click()
                    page.get_by_text("Synthetic · " + case + " · 56 years", exact=True).wait_for()
                    data = page.request.get(url).json()
                    alert = next(a for a in data["alerts"] if a["finding"]["alert_type"] == expected)
                    finding = alert["finding"]
                    item = page.get_by_role("article").filter(has_text=finding["explanation"]).first
                    item.get_by_text(finding["evidence"].split(" / ")[0], exact=True).wait_for()
                    if case == "declining":
                        page.get_by_text("65 → 39", exact=False).first.wait_for()
                        assert "uacr" in finding["missing_information"]
                        page.get_by_text("Look up label").click()
                        page.get_by_text("US DailyMed v103", exact=False).wait_for()
                    if case == "dual":
                        page.get_by_label("Medication reference").fill("Cozaar")
                        page.get_by_text("Look up label").click()
                        page.get_by_text("US DailyMed v9", exact=False).wait_for()
                    if case == "missing":
                        page.get_by_label("Medication reference").fill("unsupported")
                        page.get_by_text("Look up label").click()
                        page.get_by_text("Medication evidence unavailable", exact=False).first.wait_for()
                    panel = page.locator("section").filter(has_text="Medication safety review").last
                    panel.screenshot(path=output / (case + ".png"))
                    with engine.connect() as conn:
                        stored = conn.execute(text("""SELECT finding FROM medtwin_medication_safety_alerts
                            WHERE patient_id=:p AND alert_id=:id"""), dict(p=patients[case], id=alert["alert_id"])).scalar_one()
                        assert stored == finding
                        assert conn.execute(text("""SELECT count(*) FROM medtwin_access_audit WHERE
                            username=:u AND patient_id=:p AND action='GET /patients/{patient_id}/safety'
                            AND status=200"""), dict(u=reviewer, p=patients[case])).scalar_one()
                    if case == "declining":
                        assert item.get_by_label("Review decision").input_value() == ""
                        item.get_by_label("Review decision").select_option("reviewed")
                        item.get_by_label("Review reason").fill(PRIVATE_NOTE)
                        item.get_by_text("Save review").click()
                        item.get_by_text(PRIVATE_NOTE, exact=False).wait_for()
                        assert page.request.post(url+"/reviews", data={
                            "alert_id": alert["alert_id"], "revision": 0,
                            "decision": "reviewed", "reason": "stale attempt"}).status == 409
                    if case == "missing":
                        page.get_by_text("Record synthetic measurement").click()
                        form = page.locator("form").filter(has_text="Save measurement")
                        form.locator('select[name="code"]').select_option("uacr")
                        form.get_by_label("Value").fill("14")
                        form.get_by_label("Unit").fill("unsupported")
                        form.get_by_label("Measured").fill("2026-05-01")
                        form.locator('select[name="quality"]').select_option("verified")
                        form.get_by_text("Save measurement").click()
                        page.get_by_text("Check the entry", exact=False).wait_for()
                        form.get_by_label("Unit").fill("mg/g")
                        form.get_by_text("Save measurement").click()
                        page.get_by_text("14 mg/g", exact=True).wait_for()
                        assert page.request.get(url).json()["trend_quality"]["uacr"] == "single"
                    print(case, "verified", flush=True)
                page.close()
            with services(log):
                page = browser.new_context(viewport={"width":390, "height":844}).new_page()
                login(page, *owners["declining"])
                page.get_by_text("My safety report").wait_for()
                page.get_by_text("benefit-risk", exact=False).wait_for()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                assert not page.get_by_text("Save review").count()
                assert page.request.get(API+"/medications/search?q=metformin").status == 403
                url = API+"/patients/"+patients["declining"]+"/safety"
                released = page.request.get(url).json()
                assert len(released["alerts"]) == 1 and not released["review_log"]
                assert PRIVATE_NOTE not in str(released)
                assert page.request.post(url+"/reviews", data={}).status == 403
                for case in list(SCENARIOS)[1:]:
                    assert page.request.get(API+"/patients/"+patients[case]+"/safety").status in (403,404)
                page.locator("section").filter(has_text="My safety report").last.screenshot(path=output/"released.png")
                with engine.connect() as conn:
                    assert conn.execute(text("""SELECT count(*) FROM medtwin_access_audit WHERE
                        username=:u AND patient_id=:p AND action='POST /patients/{patient_id}/safety/reviews'
                        AND status=200"""), dict(u=reviewer, p=patients["declining"])).scalar_one() == 1
                page.get_by_text("Prediction history (1)", exact=True).first.click()
                assert released["predictions"][0]["model_version"]
                denied = page.context.new_page()
                assert denied.goto(API+"/patients/"+patients["dual"]+"/safety").status == 403
                assert "alerts" not in denied.locator("body").inner_text()
                denied.screenshot(path=output/"denied.png")
                admin_name, doctor_name = "admin-" + suffix, "doctor-" + suffix
                workspace.create_account(admin_name, "administrator", password)
                admin = browser.new_context().request
                doctor = browser.new_context().request
                assert admin.post(API+"/auth/login", data=dict(username=admin_name, password=password)).ok
                assert doctor.post(API+"/auth/register/doctor", data=dict(username=doctor_name,
                    display_name="Synthetic Doctor", jurisdiction="Demo Region", password=password)).ok
                assert admin.put(API+f"/v2/admin/doctors/{doctor_name}/verification", data=dict(
                    status="verified", verification_reference="synthetic-review")).ok
                assert doctor.get(url).status == 403
                challenge = page.request.post(API+"/v2/me/sharing-challenges").json()["challenge"]
                scopes = ["records:read"]
                rid = doctor.post(API+"/v2/doctors/access-requests", data=dict(
                    sharing_challenge=challenge, scopes=scopes)).json()["request_id"]
                gid = page.request.post(API+f"/v2/me/access-requests/{rid}/decision", data=dict(
                    approved=True, scopes=scopes)).json()["grant_id"]
                assert doctor.get(url).status == 200
                assert page.request.post(API+f"/v2/me/grants/{gid}/revoke").ok
                assert doctor.get(url).status == 403
                with engine.begin() as conn:
                    assert conn.execute(text("""SELECT count(*) FROM medtwin_access_audit
                        WHERE username=:u AND patient_id=:p AND status=403"""),
                        dict(u=owners["declining"][0], p=patients["dual"])).scalar_one()
                    conn.execute(text("""UPDATE medtwin_sessions SET expires_at=now()-interval '1 minute'
                        WHERE username=:u"""), dict(u=owners["declining"][0]))
                assert page.request.get(url).status == 401
                review = browser.new_page()
                login(review, reviewer, password)
                review.get_by_role("button", name="Synthetic · declining").click()
                review.get_by_text("Recent review history (1)", exact=True).click()
                restored = review.request.get(url).json()
                assert restored["review_log"][0]["decision"] == "reviewed"
                review.locator("section").filter(has_text="Medication safety review").last.screenshot(
                    path=output/"restart.png")
                print("Restart, release, expiry and patient isolation verified", flush=True)
            browser.close()
            log.seek(0)
            recorded = log.read().decode(errors="replace")
            assert all(v not in recorded for v in [password, PRIVATE_NOTE, *patients.values(), *[x[1] for x in owners.values()]])
            assert "Traceback" not in recorded
            print("Service log checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--disposable", action="store_true", required=True)
    parser.parse_args()
    verify()
