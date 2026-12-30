"""Fixed contrast stress experiment only. No training or validation-set selection."""
import numpy as np
import pandas as pd
import torch
from torchvision.transforms import functional as F
from scripts import v163 as b
from scripts.v167_replay import PRIVATE, OUT


def run():
    b.OUT, b.PRIVATE = OUT, PRIVATE
    cx = b.cx
    rows, models = b.inspect()
    frame = pd.read_csv(cx.LABELS)
    frame["Path"] = frame.Path.str.replace("CheXpert-v1.0/", "", regex=False)
    groups = frame.Path.str.extract(r"(patient\d+)", expand=False)
    train = pd.read_csv(cx.DATA_ROOT / "train.csv", usecols=["Path"]).Path.str.extract(
        r"(patient\d+)", expand=False)
    digest = cx.digest_files(frame)[0]
    b.require(digest == b.read("scripts/v163_pins.json")["models"][2]["dataset_sha256"]
              and not groups.isna().any() and not train.isna().any()
              and not set(groups) & set(train), "source or patient split")
    tf = cx.transforms.Compose([
        cx.transforms.Resize((224, 224)), F.autocontrast, cx.transforms.ToTensor(),
        cx.transforms.Normalize([.485, .456, .406], [.229, .224, .225])])
    loader = cx.DataLoader(cx.ValidationImages(frame, tf), batch_size=12)
    scores = np.vstack([models[3](x).numpy() for x, _ in loader])
    labels = rows[3]["labels"]
    result = b.record("cxr_contrast", frame[labels], scores, .5, "CheXpert v1.0",
                      digest, "reused valid", groups, labels, subject_overlap=0)
    result.update(parent=rows[3]["sha256"], transform="PIL autocontrast after resize")
    b.save("cxr_stress.json", result)


if __name__ == "__main__":
    torch.set_num_threads(3)
    with torch.inference_mode():
        run()
