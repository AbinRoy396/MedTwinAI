"""Seed the disposable authenticated browser fixture on a loopback API."""

import argparse
import getpass
import sys
from urllib.parse import urlsplit

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--password-stdin", action="store_true", help="Read the synthetic administrator password from stdin.")
    args = parser.parse_args()
    parsed = urlsplit(args.api)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("Use a loopback API URL.")

    with httpx.Client(base_url=args.api, timeout=15, trust_env=False) as client:
        def send(method: str, path: str, payload: dict) -> None:
            client.request(method, path, json=payload).raise_for_status()

        send("POST", "/auth/login", {
            "username": "fixture-administrator",
            "password": sys.stdin.readline().rstrip("\r\n") if args.password_stdin else
            getpass.getpass("Synthetic administrator password: "),
        })
        patient = "fixture-browser-1"
        send("POST", "/ehr/import", {"records": [
            {"patient_id": patient, "display_name": "Synthetic Browser Record", "age": 50,
             "encounter_date": "2026-09-01T09:00:00Z", "vitals": {"heart_rate": 70, "egfr": 25},
             "conditions": ["synthetic fixture"]},
            {"patient_id": "fixture-browser-2", "display_name": "Unassigned Browser Record", "age": 50,
             "encounter_date": "2026-09-01T09:00:00Z"},
        ]})
        for role in ("clinician-reviewer", "researcher"):
            send("PUT", f"/auth/patients/{patient}/assignments", {"username": f"fixture-{role}", "allowed": True})
        send("PUT", f"/auth/patients/{patient}/research-consent", {
            "purpose": "longitudinal_measurements", "research_allowed": True,
        })
        send("POST", "/auth/logout", {})
    print("Synthetic records, assignments, and research purpose are ready.")


if __name__ == "__main__":
    main()
