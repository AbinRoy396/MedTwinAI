"""Run the legacy suite outside the checkout in one of two isolated locations."""
import argparse
from scripts import v163 as base, v163_run as runner
from scripts.v168_fetch import ROOT


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--isolated", action="store_true")
    args = parser.parse_args()
    runner.PRIVATE = base.PRIVATE = ROOT / "isolated" if args.isolated else ROOT
    runner.OUT = base.OUT = base.PRIVATE / "baseline"
    runner.run()
