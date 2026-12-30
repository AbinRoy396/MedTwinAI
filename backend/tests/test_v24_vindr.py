import hashlib
import numpy as np
import pytest
from scripts.v24_vindr import decode, manifest, features, screen, verified


def test_synthetic_transfer():
    class Fixture:
        Rows = Columns = 32
        SamplesPerPixel = 1
        ViewPosition = "PA"
        BurnedInAnnotation = "NO"
        PhotometricInterpretation = "MONOCHROME2"
        pixel_array = np.arange(1024).reshape(32, 32)

        def __contains__(self, key):
            return hasattr(self, key)

    ds = Fixture()
    a = decode(ds)
    ds.PhotometricInterpretation = "MONOCHROME1"
    b = decode(ds)
    np.testing.assert_allclose(a + b, 1, atol=0.01)
    assert features(a, 16).shape == (1, 784)
    assert features(a, 25).shape == (1, 1, 28, 28)
    assert screen([a, a]) == (1, 1)
    ds.ViewPosition = "LAT"
    with pytest.raises(ValueError):
        decode(ds)
    ds.ViewPosition = "PA"
    ds.pixel_array = np.ones((32, 32))
    with pytest.raises(ValueError):
        decode(ds)


def test_manifest(tmp_path):
    sample = tmp_path / "sample"
    sample.write_bytes(b"fixture")
    h = hashlib.sha256(b"fixture").hexdigest()
    assert verified(sample, h)
    assert not verified(sample, "0" * 64)
    assert len(manifest(h + "  train/file.dicom")) == 1
    for path in ["../bad", "/bad", "train/../x", "a:b", "a\\b"]:
        with pytest.raises(ValueError):
            manifest(h + " " + path)


def test_dicom_roundtrip():
    d = pytest.importorskip("pydicom")
    import io

    ds = d.Dataset()
    ds.file_meta = d.Dataset()
    ds.file_meta.TransferSyntaxUID = d.uid.ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = d.uid.SecondaryCaptureImageStorage
    ds.file_meta.MediaStorageSOPInstanceUID = d.uid.generate_uid()
    ds.Rows = ds.Columns = 32
    ds.BitsAllocated = ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 0
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.SamplesPerPixel = 1
    ds.ViewPosition = "PA"
    ds.BurnedInAnnotation = "NO"
    ds.PixelData = np.arange(1024, dtype="<u2").tobytes()
    stream = io.BytesIO()
    d.dcmwrite(stream, ds, enforce_file_format=True)
    stream.seek(0)
    assert decode(d.dcmread(stream)).shape == (28, 28)


def test_wrong_transfer_weights_and_threshold(tmp_path):
    from scripts.v24_vindr import check_artifact

    f = tmp_path / "fixture"
    f.write_bytes(b"unregistered")
    for t in [0.73, 0.5]:
        with pytest.raises(ValueError):
            check_artifact(f, t, "16")


def test_manifest_only_never_fetches_labels(monkeypatch, tmp_path):
    import io
    from scripts import v24_vindr as v
    from types import SimpleNamespace
    from unittest.mock import Mock

    monkeypatch.setattr(v, "ROOT", tmp_path.resolve())
    monkeypatch.setattr(v.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setattr("builtins.input", lambda prompt: "example")
    monkeypatch.setattr(v, "getpass", lambda prompt: "fixture")
    stream = io.BytesIO(b"a" * 64 + b"  image_labels_test.csv\n")
    response = SimpleNamespace(status=200, getheader=lambda *args: "", read=stream.read)
    conn = Mock()
    conn.getresponse.return_value = response
    monkeypatch.setattr(v, "HTTPSConnection", lambda *args, **kw: conn)
    v.acquire(tmp_path.resolve(), "manifest")
    assert conn.request.call_count == 1
    assert conn.request.call_args.args[1].endswith("/SHA256SUMS.txt")
    assert not (tmp_path / "image_labels_test.csv").exists()
