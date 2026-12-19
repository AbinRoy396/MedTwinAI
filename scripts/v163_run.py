"""Compute baselines before fitting any candidates."""

from scripts.v163 import *


def imaging(i, o, row):
    if i == 3:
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
                cx.transforms.Resize((224, 224)),
                cx.transforms.ToTensor(),
                cx.transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ]
        )
        loader = cx.DataLoader(cx.ValidationImages(frame, tf), batch_size=12)
        p = np.vstack([o(x).numpy() for x, _ in loader])
        return record(
            i,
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
    if i in (16, 25):
        path = D / "pneumoniamnist.npz"
        z = np.load(path)
        if i == 16:
            x = z["test_images"]
            seen = {a.tobytes() for a in z["train_images"]}
            keep = [a.tobytes() not in seen for a in x]
            y = z["test_labels"].ravel()[keep]
            p = positive(o, x[keep].reshape(-1, 784) / 255)
        else:
            parts, _ = cxr_parts(z)
            x, y = parts["test"]
            p = o(torch.tensor(x)).sigmoid().numpy().ravel()
        return record(
            i,
            y,
            p,
            o["threshold"] if i == 16 else 0.5,
            "PneumoniaMNIST 28",
            sha(path),
            "official test vs train exact bytes"
            if i == 16
            else "official test dHash distance >2 from retained train/validation",
            excluded=len(z["test_images"]) - len(y),
            train_matches=0,
        )
    path = D / "ptbxl/benchmark-subset-v1.npz"
    rec, classes, manifest = ecg_source()
    selected = pt.select(rec, classes)
    parts, _ = ecg_parts(np.load(path))
    by = {r["filename_lr"]: r for r in rec}
    seen = set()
    for part, pairs in selected.items():
        x, y = parts[part]
        for j, (name, label) in enumerate(pairs):
            raw = [
                pt.payload(path.parent, name + ext, 24000, manifest[name + ext])
                for ext in (".hea", ".dat")
            ]
            require(
                np.array_equal(pt.decode(*raw), x[j])
                and y[j] == label
                and manifest[name + ".dat"] not in seen,
                "waveform mismatch",
            )
            seen.add(manifest[name + ".dat"])
    x, y = parts["test"]
    people = [by[k]["patient_id"] for k, _ in selected["test"]]
    p = o(torch.tensor(x))
    if i == 6:
        labels = row["labels"]
        y = [
            [
                int(
                    c
                    in {
                        classes.get(code)
                        for code in ast.literal_eval(by[name]["scp_codes"])
                    }
                )
                for c in labels
            ]
            for name, _ in selected["test"]
        ]
        return record(
            i,
            y,
            p.numpy(),
            0.5,
            "PTB-XL 1.0.3",
            sha(path),
            "fold 10 diagnostic probe only",
            people,
            labels,
            subject_overlap=None,
        )
    return record(
        i,
        y,
        p.sigmoid().numpy().ravel(),
        0.5,
        "PTB-XL 1.0.3",
        sha(path),
        "fold 10 vs 1-9 balanced subset",
        people,
        subject_overlap=0,
        waveform_overlap=0,
    )


BLOCK = {
    6: "PTB-XL training IDs and exact preprocessing run absent. The five-class fold 10 probe may overlap training. Recover a verified exclusion manifest or use an external cohort with the same SCP labels.",
    7: "train_multimodal truncates unrelated sources by position. No verified same-person, same-time ECG, CXR and tabular keys. Rebuild with linked modalities and locked subjects.",
    12: "Synthetic ADR severity. Spontaneous reports lack adjudicated severity and matched non-events with this history. Obtain graded exposure outcomes.",
    13: "Synthetic four-level DDI graph risk. Rule labels are circular. Obtain adjudicated co-exposures, severity and contraindications for serious miss counts.",
    14: "Synthetic response categories without follow-up definition. Obtain linked treatment changes and timed adjudicated outcomes.",
    15: "Synthetic symptoms and labs. PneumoniaMNIST and CheXpert lack the ten tabular inputs. Obtain paired presentation data and adjudication.",
    17: "Synthetic static label without onset, window or horizon. PhysioNet lacks required history fields. Define a timed endpoint and retrain on grouped stays.",
    18: "Synthetic score without dated incident or historical status endpoint. NHANES prior stroke lacks matching predictors and timing. Define outcome and retrain.",
}


def run():
    require(
        not PRIVATE.is_relative_to(Path.cwd()),
        "private output must be outside checkout",
    )
    PRIVATE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(3)
    rows, models = inspect()
    save(
        "reproducibility_manifest.json",
        dict(
            start=datetime.now(timezone.utc).isoformat(),
            commit=subprocess.check_output(
                ["git", "rev-parse", "HEAD"], text=True
            ).strip(),
            versions=[
                platform.python_version(),
                np.__version__,
                pd.__version__,
                sklearn.__version__,
                joblib.__version__,
                torch.__version__,
            ],
            code={p.name: sha(p) for p in Path("scripts").glob("v163*.py")},
        ),
    )
    with torch.inference_mode(), threadpool_limits(3):
        for i, row in rows.items():
            try:
                row.update(status="BLOCKED", reason=BLOCK.get(i))
                if i not in BLOCK or i == 6:
                    evaluate = imaging if i in (3, 6, 16, 25, 26) else baseline
                    row.update(evaluate(i, models[i], row))
                    require(
                        row["dataset_sha256"]
                        == read("scripts/v163_pins.json")["models"][i - 1][
                            "dataset_sha256"
                        ],
                        "dataset changed",
                    )
                    m = row["metrics"]
                    if i != 6:
                        ok = (
                            not row["checks"].get("full_medians_match")
                            and m["balanced_accuracy"] > 0.5
                            and m["auroc"] > 0.5
                            and min(m["sensitivity"], m["specificity"]) > 0
                            and not row["checks"].get("train_matches")
                        )
                        row.update(status="PASS" if ok else "FAIL")
            except Exception:
                traceback.print_exc()
                row["status"] = "EVALUATION ERROR"
            print(i, row["status"], row.get("metrics", {}).get("accuracy"), flush=True)
            save("fresh_evaluation_results.json", rows)
    require(
        all(r["status"] != "EVALUATION ERROR" for r in rows.values()),
        "incomplete baseline",
    )


if __name__ == "__main__":
    run()
