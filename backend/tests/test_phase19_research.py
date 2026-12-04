import numpy as np
import pandas as pd
import pytest

from scripts.phase19_ptbxl import LEADS, decode, select
from scripts.phase19_segmentation import ct_slice, dice_iou
from scripts.phase19_tabular import choose_threshold, partitions


def test_ptbxl_unit_scaling_and_shape_validation():
    header = ("sample 12 100 1000\n" +
              "\n".join(f"sample.dat 16 1000(100)/mV 16 0 0 0 0 {lead}" for lead in LEADS)).encode()
    samples = np.full((1000, 12), 1100, dtype="<i2")
    result = decode(header, samples.tobytes())
    assert result.shape == (12, 1000)
    np.testing.assert_allclose(result, 1.)
    with pytest.raises(ValueError, match="ten-second"):
        decode(header, samples[:999].tobytes())


def test_ptbxl_reproducible_selection_fails_on_cross_fold_patients(monkeypatch):
    monkeypatch.setattr("scripts.phase19_ptbxl.LIMITS", {"train": ((1,), 1), "test": ((10,), 1)})
    rows = [{"strat_fold": fold, "patient_id": f"{fold}-{label}", "scp_codes": repr({label: 100.}),
             "filename_lr": "records100/00000/00001_lr"}
            for fold in (1, 10) for label in ("N", "A")]
    classes = {"N": "NORM", "A": "MI"}
    assert select(rows, classes) == select(rows, classes)
    rows[2]["patient_id"] = rows[0]["patient_id"]
    with pytest.raises(ValueError, match="multiple partitions"):
        select(rows, classes)


def test_tabular_partitions_reproducible_and_disjoint():
    frame = pd.DataFrame({"target": np.tile([0, 1], 80)})
    split = partitions(frame)
    assert [list(part.index) for part in split] == [list(part.index) for part in partitions(frame)]
    assert len(set().union(*(set(part.index) for part in split))) == len(frame)
    assert sum(map(len, split)) == len(frame)
    assert choose_threshold([0, 1, 0, 1], np.array([.1, .9, .2, .8])) > .2


@pytest.mark.parametrize("task", ["kidney_tumor", "liver_lesion"])
def test_segmentation_slice_contract_and_empty_mask(task):
    hu = np.array([[-1000, 0], [100, 1000]], dtype=np.int16)
    mask = np.array([[0, 1], [2, 2]], dtype=np.uint8)
    image, labels = ct_slice(hu, mask, task=task, size=4)
    assert image.shape == (1, 4, 4) and labels.shape == (4, 4)
    assert set(np.unique(labels)) == {0, 1, 2}
    assert dice_iou(labels, labels, 2) == (1., 1.)
    assert dice_iou(labels, labels, 99) == (None, None)


def test_torch_cpu_contract_and_optional_cuda(monkeypatch):
    torch = pytest.importorskip("torch")
    from scripts.phase19_imaging import device_for, network
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    assert str(device_for("auto")) == "cpu"
    with pytest.raises(RuntimeError, match="CUDA was requested"):
        device_for("cuda")
    assert network("cxr")(torch.zeros(2, 1, 28, 28)).shape == (2, 1)
    assert network("ecg")(torch.zeros(2, 12, 1000)).shape == (2, 1)
