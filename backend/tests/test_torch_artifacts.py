"""Exercise the optional imaging loaders using generated network weights only."""

import json
from hashlib import sha256

import pytest

from ai import model_artifacts


def test_optional_imaging_verifies_synthetic_checkpoint_bytes(tmp_path, monkeypatch):
    import numpy as np
    from PIL import Image

    torch = pytest.importorskip("torch")
    pytest.importorskip("torchvision")
    from ai.imaging.chest_xray.chest_xray_model import CHEXPERT_TARGET_CLASSES, ChestXrayClassifier, ChestXrayModel
    from ai.imaging.ecg import ecg_model

    monkeypatch.setattr(model_artifacts, "MODEL_ROOT", tmp_path)
    monkeypatch.setattr(model_artifacts, "MANIFEST", tmp_path / "manifest.json")
    ecg = ecg_model.ECGModel()
    ecg_path = tmp_path / "ecg-synthetic.pt"
    torch.save({"model_state_dict": ecg.model.state_dict()}, ecg_path)
    cxr_path = tmp_path / "cxr-synthetic.pt"
    cxr = ChestXrayClassifier(num_classes=len(CHEXPERT_TARGET_CLASSES), pretrained=False)
    torch.save({"model_state_dict": cxr.state_dict()}, cxr_path)
    model_artifacts.MANIFEST.write_text(json.dumps({
        path.name: sha256(path.read_bytes()).hexdigest() for path in (ecg_path, cxr_path)
    }), encoding="utf-8")

    approved_ecg = ecg_model.ECGModel(model_path=ecg_path)
    approved_cxr = ChestXrayModel(model_path=cxr_path)
    assert not approved_ecg.model.training
    assert not approved_cxr.model.training
    signal = np.tile(np.sin(np.linspace(0, 4 * np.pi, 1000)), (12, 1))
    image = Image.new("RGB", (224, 224), (30, 50, 70))
    for model, fixture, expected in (
        (approved_ecg, signal, approved_ecg.classes),
        (approved_cxr, image, CHEXPERT_TARGET_CLASSES),
    ):
        predictions = model.predict(fixture).predictions
        assert set(predictions) == set(expected)
        assert all(np.isfinite(score) and 0 <= score <= 1 for score in predictions.values())
        assert predictions == pytest.approx(model.predict(fixture).predictions)
    with cxr_path.open("ab") as artifact:
        artifact.write(b"synthetic integrity check")
    with pytest.raises(model_artifacts.ArtifactVerificationError, match="integrity"):
        ChestXrayModel(model_path=cxr_path)
