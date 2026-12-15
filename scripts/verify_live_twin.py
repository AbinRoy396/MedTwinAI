"""Verify the production dashboard and persisted run across fresh HTTP processes."""
import argparse
from getpass import getpass
from datetime import datetime, timedelta, timezone
import os
from secrets import token_hex, token_urlsafe
from tempfile import TemporaryFile

from playwright.sync_api import sync_playwright

from ai.digital_twin.models import VitalSign, VitalType
from app import main, postgres_store, workspace
from app.database import engine
from app.seed_safety import seed
from scripts.verify_live_safety import API, WEB, ROOT, services


def verify(*, provision_only: bool = False) -> None:
    if (engine.url.host not in ("localhost", "127.0.0.1") or engine.url.query
            or not workspace.AUTH_ENABLED or os.getenv("MEDTWIN_STORAGE") != "postgres"):
        raise RuntimeError("Use an isolated authenticated loopback database.")
    postgres_store.migrate()
    password = getpass("Choose a disposable reviewer password (16–128 characters): ") if provision_only else token_urlsafe(24)
    if not 16 <= len(password.strip()) <= 128 or len(password) > 128:
        raise ValueError("Use 16–128 characters for this demo account.")
    user, owner = "review-"+token_hex(6), "patient-"+token_hex(6)
    workspace.create_account(user, "clinician_reviewer", password)
    workspace.create_account(owner, "patient", token_urlsafe(24))
    pid = seed(user, owner)
    with postgres_store.workspace_transaction(True, pid):
        timeline = main._convert_to_digital_twin(pid)
        for i, value in enumerate([88, 85, 86, 81, 80]):
            t = datetime(2025, 1, 1, tzinfo=timezone.utc) + timedelta(days=30*i)
            timeline.vital_signs.append(VitalSign(VitalType.eGFR, value, "mL/min/1.73m2", t, recorded_at=t))
        main._save_twin(timeline)
    if provision_only:
        print("Synthetic reviewer username", user)
        return
    endpoint = API+"/digital-twin/"+pid+"/experimental-simulation"
    with TemporaryFile() as log, sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (1280, 390):
            with services(log):
                page = browser.new_page(viewport={"width": width, "height": 900})
                page.goto(WEB)
                page.get_by_label("Username").fill(user)
                page.get_by_label("Password").fill(password)
                page.get_by_role("button", name="Sign in").click()
                heading = page.get_by_text("Digital twin · Experimental trends", exact=True)
                heading.click()
                panel = heading.locator("..")
                if width == 1280:
                    panel.get_by_text("Compare and save").click()
                    panel.get_by_text("5 usable observations", exact=False).wait_for()
                    saved = page.request.get(endpoint).json()[0]["simulation_id"]
                else:
                    panel.get_by_role("button", name="experimental").first.click()
                    panel.get_by_text("5 usable observations", exact=False).wait_for()
                    assert page.request.get(endpoint+"/"+saved).json()["simulation_id"] == saved
                panel.get_by_label("Projection date").select_option(index=1)
                assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                panel.screenshot(path=ROOT/"docs"/f"twin-{width}.png")
                panel.get_by_role("combobox", name="Indicator").select_option("alt")
                panel.get_by_text("Compare and save").click()
                panel.get_by_text("Insufficient data", exact=False).first.wait_for()
                page.close()
        browser.close()
        log.seek(0)
        output = log.read().decode(errors="replace")
        assert all(value not in output for value in (password, pid, "Traceback"))
        print("Desktop, mobile, insufficient data, restart and log checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--disposable", required=True, action="store_true")
    parser.add_argument("--provision-only", action="store_true",
                        help="Create a reviewer and populated synthetic twin for manual sign-in, then exit.")
    verify(provision_only=parser.parse_args().provision_only)
