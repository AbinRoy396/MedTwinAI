"""Authenticated browser checks on a dedicated local synthetic database."""
import argparse
import os
from secrets import token_hex, token_urlsafe
from tempfile import TemporaryFile

from playwright.sync_api import sync_playwright

from app import postgres_store, workspace
from app.database import engine
from app.ecg_signal import synthetic
from app.seed_safety import seed
from scripts.verify_live_safety import API, ROOT, WEB, services


def verify() -> None:
    if (engine.url.host not in ("localhost", "127.0.0.1") or engine.url.query
            or not workspace.AUTH_ENABLED or os.getenv("MEDTWIN_STORAGE") != "postgres"):
        raise RuntimeError("Requires disposable authenticated PostgreSQL on loopback")
    postgres_store.migrate()
    user, owner = "ecg-"+token_hex(6), "patient-"+token_hex(6)
    password = token_urlsafe(24)
    workspace.create_account(user, "clinician_reviewer", password)
    workspace.create_account(owner, "patient", token_urlsafe(24))
    patient = seed(user, owner)
    endpoint = API+"/digital-twin/"+patient+"/experimental-ecg"
    with TemporaryFile() as log, sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (1280, 390):
            with services(log):
                page = browser.new_page(viewport={"width":width,"height":960})
                assert page.request.get(endpoint).status == 401
                page.goto(WEB)
                page.get_by_label("Username").fill(user)
                page.get_by_label("Password").fill(password)
                page.get_by_role("button", name="Sign in").click()
                summary = page.get_by_text("ECG · Waveform analysis", exact=True)
                summary.press("Enter")
                panel = summary.locator("..")
                save = panel.get_by_text("Analyze and save ECG")
                if width == 1280:
                    save.click()
                else:
                    panel.get_by_role("button",name="synthetic · usable").first.click()
                panel.get_by_text("75 bpm",exact=True).wait_for()
                assert panel.get_by_text("800 ms",exact=True).count() == 2
                panel.get_by_label("ECG window").select_option("2")
                slider = panel.get_by_label("ECG start time")
                slider.press("ArrowRight")
                assert float(slider.input_value()) > 0
                assert panel.locator("svg circle").count() > 0
                panel.get_by_role("checkbox").uncheck()
                assert panel.locator("svg circle").count() == 0
                panel.get_by_role("checkbox").check()
                assert panel.evaluate("node => node.scrollWidth<=node.clientWidth+1")
                panel.screenshot(path=ROOT/"docs"/f"ecg-{width}.png")
                panel.get_by_label("Recording source").select_option("csv")
                panel.locator('[name="recorded"]').fill("2025-03-01T10:00")
                panel.locator('[name="hz"]').fill("250")
                panel.locator('[name="lead"]').select_option("II")
                panel.locator('[name="unit"]').select_option("mV")
                panel.locator('[name="waveform"]').set_input_files(dict(
                    name="bad.csv", mimeType="text/csv", buffer=b"sample,value\n2,invalid"))
                save.click()
                panel.get_by_text("Invalid waveform",exact=False).wait_for()
                samples = "sample,value\n"+"".join(f"{i},0\n" for i in range(2500))
                panel.locator('[name="waveform"]').set_input_files(dict(
                    name="flat.csv", mimeType="text/csv", buffer=samples.encode()))
                save.click()
                panel.get_by_text("Insufficient quality",exact=False).wait_for()
                assert not panel.get_by_text("Mean rate",exact=True).count()
                panel.get_by_label("Recording source").select_option("wfdb")
                x = (synthetic(250,10)[0]*1000).round().astype("<i2")
                checksum=(int(x.sum())+32768)%65536-32768
                header=f"demo 1 250 2500\ndemo.dat 16 1000/mV 16 0 {x[0]} {checksum} 0 II"
                for key, name, data in [("header","demo.hea",header.encode()),("waveform","demo.dat",x.tobytes())]:
                    panel.locator(f'[name="{key}"]').set_input_files(dict(
                        name=name, mimeType="application/octet-stream", buffer=data))
                save.click()
                panel.get_by_text("75 bpm",exact=True).wait_for()
                panel.get_by_text("Mean rate on this page",exact=False).wait_for()
                rows=page.request.get(endpoint).json()
                assert len(rows)==(3 if width == 1280 else 5)
                assert len({r["analysis_id"] for r in rows}) == len(rows)
                assert {r["source_format"] for r in rows}=={"synthetic","csv","wfdb"}
                page.close()
        browser.close()
        log.seek(0)
        data=log.read().decode(errors="replace")
        assert all(s not in data for s in (patient,password,"waveform_b64","Traceback"))
    print("Synthetic, CSV abstention, WFDB, rate trend, markers, zoom, persistence and mobile passed")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--disposable",action="store_true",required=True)
    parser.parse_args()
    verify()
