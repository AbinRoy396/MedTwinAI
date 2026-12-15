"""Optional online provenance audit. Only public reference terms leave this process."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from threading import Lock
from time import sleep
from urllib.parse import urlencode
from urllib.request import urlopen
from uuid import UUID
from xml.etree import ElementTree

from app.medication_screen import FILE, validate
from datetime import date
from backend.scripts.evaluate_medication_safety import BENCHMARK, cases

RX = "https://rxnav.nlm.nih.gov/REST/"
SPL = "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/"
pace = Lock()


def fetch(url):
    with pace:
        sleep(0.1)
    with urlopen(url, timeout=40) as response:
        return response.read()


def label(s):
    record = str(UUID(s["set_id"]))
    raw = fetch(SPL+record+".xml")
    if sha256(raw).hexdigest() != s["sha256"]:
        raise ValueError("Label bytes changed. Review archived SPL "+record)
    root = ElementTree.fromstring(raw)
    if (root.find("{*}setId").get("root") != record or
            int(root.find("{*}versionNumber").get("value")) != s["version"]):
        raise ValueError("Unexpected SPL identity")


def lookup(name):
    return json.loads(fetch(RX+"rxcui.json?"+urlencode(dict(name=name,search=0))))["idGroup"]["rxnormId"]


def term(item):
    name, row = item
    if lookup(name) != [row["rxcui"]]:
        raise ValueError("Review ingredient "+name)
    if row.get("brand"):
        brand, = lookup(row["brand"])
        groups = json.loads(fetch(RX+f"rxcui/{brand}/related.json?tty=IN"))["relatedGroup"]["conceptGroup"]
        if {v["rxcui"] for g in groups for v in g.get("conceptProperties",[])} != {row["rxcui"]}:
            raise ValueError("Review brand "+name)


if __name__ == "__main__":
    runtime = validate(json.loads(FILE.read_text()),date(2026,12,15))
    bench = json.loads(BENCHMARK.read_text())
    for row in cases():
        for m in row["medications"]:
            if m["identifier"] != runtime["terms"][m["ingredient"]]["rxcui"]:
                raise ValueError("Benchmark identifier mismatch")
    labels = [*runtime["sources"].values(), *bench["sources"].values()]
    print("Current RxNorm",json.loads(fetch(RX+"version.json"))["version"],"snapshot",runtime["rxnorm"])
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(label, labels))
        print(len(labels),"SPL identities, versions and SHA-256 checks passed")
        list(pool.map(term,runtime["terms"].items()))
        print(len(runtime["terms"]),"ingredient mappings and selected brand links passed")
