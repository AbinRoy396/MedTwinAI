"""Locked PTB-XL replication and paired subject-level error changes."""

from hashlib import sha256
import json
import numpy as np
import torch
from threadpoolctl import threadpool_limits
from scripts import v166_ecg as e, v163 as b, v164 as v
from scripts.v170_fetch import ROOT, cohort
from scripts.v167_policy import assess
from pathlib import Path

OUT = Path("ai/evaluation/v170")


def paired(y, original, candidate):
    result = {}
    rng = np.random.default_rng(170)
    for label, key in ((0, "specificity"), (1, "sensitivity")):
        a = original[y == label]
        c = candidate[y == label]
        diff = (c == label).astype(int) - (a == label).astype(int)
        boot = rng.choice(diff, (2000, len(diff))).mean(axis=1)
        result[key] = dict(
            delta=diff.mean(),
            ci95=np.quantile(boot, [0.025, 0.975]),
            fixed=int((diff == 1).sum()),
            introduced=int((diff == -1).sum()),
        )
    return result


def run():
    lock = b.read(OUT.parent / "v168/ecg_lock.json")
    picked, manifest = cohort()
    _, _, digest, people, seen, _ = e.waves(False)
    b.require(digest == lock["training"] and len(picked) == 400, "contract")
    model = v.verified(e.ROOT / "v166_ecg.joblib", lock["weights"])["model"]
    row = v.ROWS["26"]
    b.require(b.sha(row["artifact"]) == row["sha256"], "weights")
    net = b.network("ecg")
    net.load_state_dict(
        torch.load(row["artifact"], map_location="cpu", weights_only=True)
    )
    net.eval()
    signals, hashes = [], []
    for r, _ in picked:
        k = r["filename_lr"]
        raw = [(ROOT / (k + ext)).read_bytes() for ext in (".hea", ".dat")]
        hs = [sha256(binary).hexdigest() for binary in raw]
        b.require(hs == [manifest[k + ext] for ext in (".hea", ".dat")], "record")
        b.require(r["patient_id"] not in people and hs[1] not in seen, "overlap")
        people.add(r["patient_id"])
        seen.add(hs[1])
        signals.append(e.pt.decode(*raw))
        hashes.extend(hs)
    x = np.stack(signals)
    y = np.array([int("NORM" not in labs) for _, labs in picked])
    keep = np.array([e.accept(a) for a in x])
    original = net(torch.tensor(x, dtype=torch.float32)).sigmoid().numpy().ravel()
    candidate = model.predict_proba(e.summary(e.clean(x)))[:, 1]
    t = lock["threshold"]
    result = dict(
        source="PTB-XL 1.0.3 fold 10",
        protocol="bd33900",
        subjects=len(y),
        subject_overlap=0,
        waveform_overlap=0,
        original=row["sha256"],
        candidate=lock["weights"],
        digest=sha256("".join(hashes).encode()).hexdigest(),
        panels={},
    )
    masks = {"all": np.ones(len(y), bool), "retained": keep}
    for field in ("site", "device"):
        vals = np.array([r[field] for r, _ in picked])
        for j, key in enumerate(sorted(set(vals))):
            mask = vals == key
            if key and min(np.bincount(y[mask], minlength=2)) >= 5:
                masks[field + str(j)] = mask
    for name, mask in masks.items():
        a, c = original[mask], candidate[mask]
        panel = result["panels"][name] = dict(
            original=v.score(y[mask], a, 0.5),
            candidate=v.score(y[mask], c, t),
            retained=int(keep[mask].sum()),
            precision_target=bool(min(np.bincount(y[mask], minlength=2)) >= 97),
            paired=paired(y[mask], a >= 0.5, c >= t),
        )
        for key in ("original", "candidate"):
            panel[key]["failed_floors"] = assess(26, panel[key])
    np.savez(
        ROOT / "replication.npz",
        truth=y,
        original=original,
        candidate=candidate,
        keep=keep,
    )
    OUT.mkdir(exist_ok=True)
    (OUT / "ecg.json").write_text(
        json.dumps(result, indent=2, allow_nan=False, default=lambda v: v.tolist())
        + "\n"
    )


if __name__ == "__main__":
    with threadpool_limits(1), torch.inference_mode():
        run()
