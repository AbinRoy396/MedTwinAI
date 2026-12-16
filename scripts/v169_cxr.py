from scripts.v163 import *
from scripts import v163 as b
from scripts.v169_recovery import ROOT, OUT as DEST, save as publish


def run():
    b.PRIVATE=ROOT
    row=read(DEST/"fresh_evaluation_results.json")["3"]
    require(sha(row["artifact"])==row["sha256"],"checkpoint")
    o=cx.ChestXrayModel(model_path=Path(row["artifact"]),device="cpu").model
    o.eval()
    with torch.inference_mode():
        frame = pd.read_csv(cx.LABELS)
        frame["Path"] = frame.Path.str.replace("CheXpert-v1.0/", "", regex=False)
        groups = frame.Path.str.extract(r"(patient\d+)", expand=False)
        train = pd.read_csv(
            cx.DATA_ROOT / "train.csv", usecols=["Path"]
        ).Path.str.extract(r"(patient\d+)", expand=False)
        require(
            not groups.isna().any()
            and not train.isna().any()
            and not set(groups) & set(train),
            "patient overlap",
        )
        tf = cx.transforms.Compose(
            [
                cx.transforms.Resize(256), cx.transforms.CenterCrop(224),
                cx.transforms.ToTensor(),
                cx.transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ]
        )
        loader = cx.DataLoader(cx.ValidationImages(frame, tf), batch_size=12)
        p = np.vstack([o(x).numpy() for x, _ in loader])
        result = record(
            "cxr_center",
            frame[row["labels"]],
            p,
            0.5,
            "CheXpert v1.0",
            cx.digest_files(frame)[0],
            "official valid",
            groups,
            row["labels"],
            subject_overlap=0,
            images_duplicated=len(frame)
            - len({sha(cx.DATA_ROOT / v) for v in frame.Path}),
            studies=frame.Path.str.rsplit("/", n=1).str[0].nunique(),
        )
    require(result["dataset_sha256"]==row["dataset_sha256"],"dataset")
    result.update(transform="short edge 256, center crop 224",weights=row["sha256"])
    publish("cxr_stress",result)


if __name__=="__main__":
    torch.set_num_threads(3)
    run()
