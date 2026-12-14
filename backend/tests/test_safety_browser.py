"""Optional production bundle smoke test without opening a web listener."""
import os
from pathlib import Path
from secrets import token_hex, token_urlsafe
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient

from app import workspace
from app.main import app
from app.seed_safety import seed


@pytest.mark.skipif(not workspace.AUTH_ENABLED or os.getenv("SAFETY_BROWSER") != "1",
                    reason="Opt in on a migrated synthetic workspace after building Next.js")
def test_browser():
    browser_api = pytest.importorskip("playwright.sync_api")
    bundle = Path(__file__).resolve().parents[2] / "frontend" / ".next"
    password = token_urlsafe(22)
    reviewer, owner = "review-" + token_hex(6), "owner-" + token_hex(6)
    workspace.create_account(reviewer, "clinician_reviewer", password)
    workspace.create_account(owner, "patient", password)
    pid = seed(reviewer, owner)
    # Populate the same prediction history used by the patient and clinician reports.
    with TestClient(app, base_url="https://testserver") as setup:
        assert setup.post("/auth/login", json=dict(username=reviewer, password=password)).is_success
        assert setup.post("/predict/diabetes", json={
            "patient_id": pid, "pregnancies": 0, "glucose": 148, "blood_pressure": 72,
            "skin_thickness": 35, "insulin": 0, "bmi": 33.6, "diabetes_pedigree": 0.627, "age": 56,
        }).is_success
        assert setup.post("/auth/logout").is_success
    client = TestClient(app, base_url="https://testserver")
    origin = "http://localhost:3000"

    def bridge(route):
        req = route.request
        url = urlsplit(req.url)
        if url.hostname not in {"localhost", "127.0.0.1"}:
            return route.abort()
        if url.port == 3000:
            path = bundle / "server/app/index.html" if url.path == "/" else bundle / url.path.removeprefix("/_next/")
            if not path.resolve().is_relative_to(bundle.resolve()) or not path.is_file():
                return route.fulfill(status=404)
            mime = {".js": "application/javascript", ".css": "text/css", ".html": "text/html"}
            return route.fulfill(path=path, content_type=mime.get(path.suffix, "application/octet-stream"))
        headers = {"origin": origin}
        for key in ("content-type", "access-control-request-method", "access-control-request-headers"):
            if key in req.headers:
                headers[key] = req.headers[key]
        response = client.request(req.method, url.path + ("?" + url.query if url.query else ""),
                                  content=req.post_data_buffer, headers=headers)
        return route.fulfill(status=response.status_code, body=response.content,
                             headers={k:v for k,v in response.headers.items()
                                      if k.startswith("access-control") or k=="content-type"})

    with browser_api.sync_playwright() as runner:
        browser = runner.chromium.launch(channel=os.getenv("SAFETY_CHROMIUM_CHANNEL"))
        page = browser.new_page()
        page.set_default_timeout(7000)
        page.route("**/*", bridge)
        page.goto(origin)

        def login(user):
            page.get_by_label("Username").fill(user)
            page.get_by_label("Password").fill(password)
            page.get_by_role("button", name="Sign in").click()

        login(reviewer)
        page.get_by_text("65 → 39", exact=False).first.wait_for()
        page.get_by_text("Prediction history (1)").click()
        page.get_by_text("Look up label").click()
        page.get_by_text("US DailyMed v103", exact=False).wait_for()
        if os.getenv("SAFETY_CAPTURE") == "1":
            output = bundle.parents[1] / "docs" / "safety-demo"
            output.mkdir(exist_ok=True)
            panel = page.locator("section").filter(has=page.get_by_role("heading", name="Medication safety review")).last
            panel.locator("summary").filter(has_text="egfr").first.click()
            panel.screenshot(path=output / "clinician.png")
        page.get_by_text("Add synthetic medication or symptom").click()
        page.get_by_label("Symptom", exact=True).fill("nausea")
        page.get_by_label("Onset day").fill("2026-04-25")
        page.get_by_text("Record symptom").click()
        page.get_by_text("nausea · onset 2026-04-25", exact=True).wait_for()
        page.get_by_label("recorded name").fill("topiramate")
        page.get_by_text("Record course").click()
        page.get_by_role("heading", name="interaction", exact=True).wait_for()
        item = page.get_by_role("article").filter(has_text="benefit-risk")
        item.get_by_label("Review decision").select_option("reviewed")
        item.get_by_label("Review reason").fill("Synthetic clinician note")
        item.get_by_text("Save review").click()
        item.get_by_text("Synthetic clinician note", exact=False).wait_for()
        page.get_by_role("button", name="Sign out").click()
        page.set_viewport_size({"width": 390, "height": 844})
        login(owner)
        page.get_by_text("My safety report").wait_for()
        page.get_by_text("Prediction history (1)").click()
        page.get_by_text("benefit-risk", exact=False).wait_for()
        assert not page.get_by_text("Save review").count()
        assert not page.get_by_text("Synthetic clinician note", exact=False).count()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if os.getenv("SAFETY_CAPTURE") == "1":
            page.locator("section").filter(has_text="My safety report").last.screenshot(path=output / "patient.png")
        browser.close()
