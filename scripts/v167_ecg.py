"""Retry only previously unscored PTB-XL subjects. No changes to older locks."""
from concurrent.futures import ThreadPoolExecutor
import json
import joblib
from threadpoolctl import threadpool_limits
from scripts import v166_ecg as ecg
from scripts.v166_fetch import prev
from scripts.v167_replay import OUT, PRIVATE


def run():
    report = json.loads((OUT.parent / "v166/ecg_robustness.json").read_text())
    path = ecg.ROOT / "v166_ecg.joblib"
    picked, manifest = ecg.cohort()
    _, _, digest, people, seen, _ = ecg.waves(False)
    if digest != report["training"] or ecg.sha(path) != report["model"]:
        raise ValueError("Frozen model or development changed")
    for f in ("9", "10", "10late"):
        seen.update((ecg.ROOT / ("fold" + f + ".lock")).read_text().splitlines())
    remaining = [(r, labels) for r, labels in picked if manifest[r["filename_lr"] + ".dat"] not in seen]
    if len(remaining) != 33:
        raise ValueError("Prior membership changed")
    ecg.ROOT = PRIVATE
    PRIVATE.mkdir(exist_ok=True)

    def fetch(item):
        k = item[0]["filename_lr"]
        try:
            prev.pt.decode(*(prev.pt.payload(PRIVATE, k + e, 30000, manifest[k + e])
                             for e in (".hea", ".dat")))
            return 1
        except OSError:
            return 0

    for url in (prev.pt.BASE, "https://physionet.org/files/ptb-xl/1.0.3/"):
        prev.pt.BASE = url
        with ThreadPoolExecutor(6) as pool:
            count = sum(pool.map(fetch, remaining))
        print(count, flush=True)
        if count == 33:
            break
    result = ecg.evaluate(PRIVATE, remaining, people, seen, manifest,
                          joblib.load(path)["model"], ecg.previous("ecg"))
    result.update(candidate=report["model"], training=digest)
    (OUT / "additional_ecg.json").write_text(json.dumps(
        result, indent=2, allow_nan=False, default=lambda v: v.tolist()) + "\n")


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
