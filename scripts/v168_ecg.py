"""Score only the new fold 10 panel. No training and no threshold adjustments."""
import numpy as np
import torch
from scripts import v166_ecg as ecg, v163 as b
from scripts.v168_fetch import ROOT, cohort
from scripts.v168_recovery import OUT, save, v, threadpool_limits


def run():
    picked, manifest = cohort()
    _,_,digest,people,seen,_ = ecg.waves(False)
    report = b.read(OUT.parent / "v166/ecg_robustness.json")
    v.require(digest==report["training"],"development")
    model = v.verified(ecg.ROOT/"v166_ecg.joblib",report["model"])
    ecg.ROOT = ROOT
    result = ecg.evaluate(ROOT,picked,people,seen,manifest,model["model"],ecg.previous("ecg"))
    v.require(result["subjects"]==192,"incomplete")
    row = v.ROWS["26"]
    v.require(b.sha(row["artifact"])==row["sha256"],"checkpoint")
    net = b.network("ecg")
    net.load_state_dict(torch.load(row["artifact"],map_location="cpu",weights_only=True))
    net.eval()
    x = np.stack([b.pt.decode(*[(ROOT/(r["filename_lr"]+e)).read_bytes()
                                for e in (".hea",".dat")]) for r,_ in picked])
    y = np.array([int("NORM" not in labs) for _,labs in picked])
    result.update(training=digest,candidate=report["model"],original=row["sha256"])
    for name,z in ecg.stress(x):
        p = net(torch.tensor(z,dtype=torch.float32)).sigmoid().numpy().ravel()
        result["conditions"][name]["phase22"] = v.score(y,p,.5)
    save("new_ecg",result)


if __name__ == "__main__":
    with threadpool_limits(1), torch.inference_mode():
        run()
