"""Exercise real clinician screens and history on an isolated local demo database."""
import argparse
import os
from secrets import token_hex, token_urlsafe
from tempfile import TemporaryFile

from playwright.sync_api import sync_playwright

from app import postgres_store, workspace
from app.database import engine
from app.seed_safety import seed
from scripts.verify_live_safety import API, ROOT, WEB, services


def verify():
    if (engine.url.host not in ("localhost","127.0.0.1") or engine.url.query
            or not workspace.AUTH_ENABLED or os.getenv("MEDTWIN_STORAGE")!="postgres"):
        raise RuntimeError("Use isolated loopback PostgreSQL with authentication enabled")
    postgres_store.migrate()
    user,owner = "med-"+token_hex(5),"patient-"+token_hex(5)
    password = token_urlsafe(24)
    workspace.create_account(user,"clinician_reviewer",password)
    workspace.create_account(owner,"patient",token_urlsafe(24))
    patient = seed(user,owner,"stenosis")
    base = API+"/digital-twin/"+patient
    endpoint = base+"/experimental-medication-screen"
    with TemporaryFile() as log, sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (1280,390):
            with services(log):
                page = browser.new_page(viewport={"width":width,"height":960})
                assert page.request.get(endpoint).status==401
                page.goto(WEB)
                page.get_by_label("Username").fill(user)
                page.get_by_label("Password").fill(password)
                page.get_by_role("button",name="Sign in").click()
                heading = page.get_by_text("Medication safety · Evidence review",exact=True)
                heading.press("Enter")
                panel = heading.locator("..")
                panel.get_by_text("amlodipine",exact=True).first.wait_for()
                if width==390:
                    panel.get_by_role("button",name="Open screen").first.click()
                    panel.get_by_text("Historical analysis",exact=False).wait_for()
                for i, name in enumerate(("simvastatin","digoxin"),1):
                    panel.get_by_role("button",name="Add hypothetical medication").click()
                    panel.get_by_label(f"Name or RxCUI {i}").fill(name)
                panel.get_by_role("button",name="Run medication screen").click()
                panel.get_by_text("Scenario preview",exact=True).wait_for()
                panel.get_by_text("documented interaction · exposure",exact=True).wait_for()
                panel.get_by_text("No documented interaction was identified",exact=False).wait_for()
                panel.get_by_text("insufficient information",exact=True).wait_for()
                panel.get_by_text("amlodipine · precaution",exact=True).wait_for()
                assert panel.get_by_role("link",name="DailyMed").count()==3
                panel.get_by_role("button",name="Save reviewed analysis").click()
                panel.get_by_text("Saved analysis",exact=True).wait_for()
                assert panel.evaluate("node=>node.scrollWidth<=node.clientWidth+1")
                panel.screenshot(path=ROOT/"docs"/f"medication-{width}.png")
                rows=page.request.get(endpoint).json()
                assert len(rows["history"])==(1 if width==1280 else 2)
                assert len(rows["chart"]["medications"])==1
                heading.click()
                ecg=page.get_by_text("ECG · Waveform analysis",exact=True)
                ecg.click()
                ecg.locator("..").get_by_text("Analyze and save ECG").click()
                page.get_by_text("75 bpm",exact=True).wait_for()
                record=page.request.get(base+"/experimental-ecg").json()[0]
                assert record["classification_status"]=="withheld"
                page.close()
        browser.close()
        log.seek(0)
        output=log.read().decode(errors="replace")
        assert all(s not in output for s in (password,patient,"Traceback","simvastatin"))
    print("Desktop/mobile preview, save, restart, evidence, anonymous denial, unchanged chart and ECG passed")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--disposable",action="store_true",required=True)
    parser.parse_args()
    verify()
