"""Provision an explicitly opted-in fictional chart in a loopback sandbox."""
import argparse
from getpass import getpass
import os
from secrets import token_hex,token_urlsafe
from tempfile import TemporaryFile
from sqlalchemy import text
from playwright.sync_api import sync_playwright

from app import postgres_store,workspace
from app.database import engine
from app.seed_safety import seed
from scripts.verify_live_safety import API,ROOT,WEB,services


def verify(provision):
    if (engine.url.host not in ("localhost","127.0.0.1") or engine.url.query
            or not workspace.AUTH_ENABLED or os.getenv("MEDTWIN_STORAGE")!="postgres"):
        raise RuntimeError("Use isolated authenticated PostgreSQL on loopback")
    postgres_store.migrate()
    user,owner="lab-"+token_hex(6),"patient-"+token_hex(6)
    password=getpass("Temporary password, 16 to 128 characters ") if provision else token_urlsafe(24)
    if not 16<=len(password.strip())<=128:
        raise ValueError("Invalid length")
    workspace.create_account(user,"clinician_reviewer",password)
    workspace.create_account(owner,"patient",token_urlsafe(24))
    patient=seed(user,owner,"stenosis")
    with postgres_store.workspace_transaction(True,patient) as c:
        c.execute(text("INSERT INTO medtwin_benchmark_permission(patient_id,allowed) VALUES (:p,true)"),dict(p=patient))
    if provision:
        print("Synthetic reviewer",user)
        return
    base=API+"/digital-twin/"+patient
    with TemporaryFile() as log,sync_playwright() as pw:
        browser=pw.chromium.launch()
        for width in (1280,390):
            with services(log):
                page=browser.new_page(viewport={"width":width,"height":960})
                assert page.request.get(base+"/experimental-v15").status==401
                page.goto(WEB)
                page.get_by_label("Username").fill(user)
                page.get_by_label("Password").fill(password)
                page.get_by_role("button",name="Sign in").click()
                heading=page.get_by_text("Research lab · Stroke and sepsis",exact=True)
                heading.press("Enter")
                panel=heading.locator("..")
                panel.get_by_text("Stroke history",exact=True).wait_for()
                if width==390:
                    panel.get_by_text("Reviewed ·",exact=False).first.wait_for()
                for task in ("stroke","sepsis"):
                    if task=="sepsis":
                        panel.get_by_role("button",name="ICU label transition").click()
                    panel.get_by_role("button",name="Score and save scenario").click()
                    panel.get_by_text("Saved to research timeline",exact=True).wait_for()
                    item=panel.locator("article").first
                    item.get_by_text(task+"-1.5.0",exact=False).wait_for()
                    item.get_by_text("Explain score",exact=True).click()
                    item.get_by_text("Signed log-odds",exact=False).wait_for()
                    assert panel.evaluate("x=>x.scrollWidth<=x.clientWidth+1")
                    panel.screenshot(path=ROOT/"docs"/f"v15-{task}-{width}.png")
                    item.get_by_role("button",name="Mark scenario reviewed").click()
                    panel.get_by_text("Scenario reviewed",exact=True).wait_for()
                rows=page.request.get(base+"/experimental-v15").json()["history"]
                assert len(rows)==(2 if width==1280 else 4) and all(r["reviewed_at"] for r in rows)
                heading.click()
                med=page.get_by_text("Medication safety · Evidence review",exact=True)
                med.click()
                med.locator("..").get_by_text("amlodipine",exact=True).first.wait_for()
                ecg=page.get_by_text("ECG · Waveform analysis",exact=True)
                ecg.click()
                ecg.locator("..").get_by_text("Analyze and save ECG").click()
                page.get_by_text("75 bpm",exact=True).wait_for()
                assert page.request.get(base+"/experimental-ecg").json()[0]["classification_status"]=="withheld"
                page.close()
        browser.close()
        log.seek(0)
        output=log.read().decode(errors="replace")
        assert all(s not in output for s in (patient,password,"Traceback","survey_sex"))
    print("Both viewports, tasks, explanations, review, restart, scope, medication and ECG passed")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--disposable",action="store_true",required=True)
    parser.add_argument("--provision-only",action="store_true")
    verify(parser.parse_args().provision_only)
