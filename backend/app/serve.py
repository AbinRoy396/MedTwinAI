"""Container entry point for the local API."""

import os
import argparse
import sys

import uvicorn

from app.deployment_readiness import ReadinessError, check_workspace, clinical_foundation_blockers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    checks = parser.add_mutually_exclusive_group()
    checks.add_argument("--check", action="store_true")
    checks.add_argument("--check-clinical-foundation", action="store_true")
    args = parser.parse_args()
    try:
        if args.check_clinical_foundation:
            print("\n".join(clinical_foundation_blockers()), file=sys.stderr)
            return 1
        check_workspace()
    except ReadinessError as error:
        print(str(error), file=sys.stderr)
        return 1
    if args.check:
        return 0
    host = "0.0.0.0" if os.getenv("MEDTWIN_CONTAINER_BIND") == "1" else "127.0.0.1"
    uvicorn.run("app.main:app", host=host, port=8000, proxy_headers=False, access_log=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
