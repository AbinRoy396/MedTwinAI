"""Train public research benchmarks for diabetes, CKD, liver disease and pneumonia."""

import hashlib
import io
import json
from http.client import IncompleteRead
from urllib.error import URLError
from urllib.request import urlopen

import joblib
import numpy as np
import pandas as pd
from scipy.io import arff
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, confusion_matrix, roc_auc_score
from sklearn.model_selection import train_test_split

from ai.diseases.feature_schemas import CKDFeatures, DiabetesFeatures, LiverDiseaseFeatures
from ai.train_heart_benchmark import MODELS, build_pipeline

PIMA_URL = "https://openml.org/data/v1/download/37/diabetes.arff"
CKD_URL = "https://archive.ics.uci.edu/static/public/336/data.csv"
LIVER_URL = "https://archive.ics.uci.edu/static/public/225/data.csv"
PNEUMONIA_URL = "https://zenodo.org/records/10519652/files/pneumoniamnist.npz?download=1"


def download(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as response:
                data = response.read()
        except (IncompleteRead, URLError, TimeoutError):
            if attempt == 2:
                raise
        else:
            return data, {"url": url, "sha256": hashlib.sha256(data).hexdigest()}


def diabetes():
    raw, source = download(PIMA_URL)
    records, _ = arff.loadarff(io.StringIO(raw.decode()))
    frame = pd.DataFrame(records)
    frame.columns = [*DiabetesFeatures.model_fields, "target"]
    frame["target"] = frame["target"].map({b"tested_positive": 1, b"tested_negative": 0})
    columns = ["glucose", "blood_pressure", "skin_thickness", "insulin", "bmi"]
    frame[columns] = frame[columns].replace(0, np.nan)
    return frame, source, []


def kidney():
    raw, source = download(CKD_URL)
    frame = pd.read_csv(io.BytesIO(raw), na_values="?").rename(columns={"wbcc": "wc", "rbcc": "rc", "class": "target"})
    encodings = {
        "rbc": {"normal": 0, "abnormal": 1}, "pc": {"normal": 0, "abnormal": 1},
        "pcc": {"notpresent": 0, "present": 1}, "ba": {"notpresent": 0, "present": 1},
        "appet": {"poor": 0, "good": 1},
        **dict.fromkeys(["htn", "dm", "cad", "pe", "ane"], {"no": 0, "yes": 1}),
        "target": {"notckd": 0, "ckd": 1},
    }
    for name, encoding in encodings.items():
        frame[name] = frame[name].astype("string").str.strip().map(encoding)
    for name in CKDFeatures.model_fields:
        frame[name] = pd.to_numeric(frame[name], errors="coerce")
    return frame[[*CKDFeatures.model_fields, "target"]], source, [name for name in encodings if name != "target"]


def liver():
    raw, source = download(LIVER_URL)
    frame = pd.read_csv(io.BytesIO(raw))
    frame.columns = [*LiverDiseaseFeatures.model_fields, "target"]
    frame["gender"] = frame["gender"].str.strip().str.lower().map({"female": 0, "male": 1})
    frame["target"] = frame["target"].map({1: 1, 2: 0})
    return frame, source, ["gender"]


def metrics(labels, probabilities):
    predicted = probabilities >= 0.5
    return {
        "rows": len(labels), "positives": int(np.sum(labels)), "roc_auc": roc_auc_score(labels, probabilities),
        "brier": brier_score_loss(labels, probabilities), "accuracy": accuracy_score(labels, predicted),
        "confusion_matrix": confusion_matrix(labels, predicted, labels=[0, 1]).tolist(),
    }


def train_tabular(name, loader):
    frame, source, categorical = loader()
    if frame["target"].isna().any():
        raise ValueError(f"Unexpected {name} target labels.")
    features = frame.columns.drop("target").tolist()
    # Drop ambiguous feature-identical groups together, then keep one copy of each duplicate.
    conflicts = frame.groupby(features, dropna=False)["target"].transform("nunique").gt(1)
    unique = frame.loc[~conflicts].drop_duplicates(features)
    train, test = train_test_split(unique, test_size=0.25, stratify=unique["target"], random_state=42)
    model = build_pipeline([name for name in features if name not in categorical], categorical)
    model.fit(train[features], train["target"].astype(int))
    reference = {key: float(train[key].mode().iloc[0] if key in categorical else train[key].median())
                 for key in features}
    joblib.dump({"model": model, "feature_names": features, "reference": reference},
                MODELS / f"{name}_public.joblib", compress=3)
    return {**source, "training_rows": len(train), "excluded_duplicates_or_conflicts": len(frame) - len(unique),
            "evaluation": metrics(test["target"].astype(int), model.predict_proba(test[features])[:, 1])}


def train_pneumonia():
    raw, source = download(PNEUMONIA_URL)
    if hashlib.md5(raw).hexdigest() != "28209eda62fecd6e6a2d98b1501bb15f":
        raise ValueError("PneumoniaMNIST archive checksum mismatch.")
    with np.load(io.BytesIO(raw), allow_pickle=False) as data:
        train = data["train_images"]
        test = data["test_images"]
        train_labels = data["train_labels"].ravel()
        test_labels = data["test_labels"].ravel()
    training_images = {image.tobytes() for image in train}
    keep = np.array([image.tobytes() not in training_images for image in test])
    model = LogisticRegression(max_iter=1000)
    model.fit(train.reshape(-1, 784) / 255, train_labels)
    joblib.dump({"model": model}, MODELS / "pneumonia_public.joblib", compress=3)
    return {**source, "training_rows": len(train), "excluded_exact_training_image_matches": int((~keep).sum()),
            "evaluation": metrics(test_labels[keep], model.predict_proba(test[keep].reshape(-1, 784) / 255)[:, 1])}


def main():
    report = {name: train_tabular(name, loader)
              for name, loader in [("diabetes", diabetes), ("ckd", kidney), ("liver_disease", liver)]}
    report["pneumonia"] = train_pneumonia()
    (MODELS / "public_disease_metrics.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
