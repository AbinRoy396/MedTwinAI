"""All eight stages on generated DICOMs and artificial test values only."""
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
import numpy as np
import pydicom
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid
from scripts.v34_offline import GATES, LOCK, Gate, digest, image, run, store


def fixture(path,pixels,**changes):
    meta=FileMetaDataset()
    meta.TransferSyntaxUID=ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID=SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID=generate_uid()
    ds=FileDataset(str(path),{},file_meta=meta,preamble=bytes(128))
    for k,v in dict(Rows=32,Columns=32,BitsAllocated=16,BitsStored=16,HighBit=15,
                    PixelRepresentation=0,PhotometricInterpretation="MONOCHROME2",
                    Modality="DX",ViewPosition="PA",SamplesPerPixel=1,PatientOrientation=["L","F"],
                    BurnedInAnnotation="NO").items():
        setattr(ds,k,v)
    for k,v in changes.items():
        setattr(ds,k,v)
    ds.PixelData=pixels.tobytes()
    ds.save_as(path)


def run_fixture():
    with TemporaryDirectory() as temp:
        root=Path(temp).resolve()
        data=root/"input"/"vindr-pcxr-1.0.0"
        out=root/"private"
        out.mkdir()
        (data/"test").mkdir(parents=True)
        (data/"train").mkdir()
        x=np.arange(1024,dtype="<u2")
        p=data/"train/a.dcm"
        p.write_bytes(b"bad")
        assert image(p)=="decode"
        fixture(p,x,Modality="CT")
        assert image(p)=="modality"
        for name in ("Eligibility", "Freeze", "Evaluate"):
            try:
                run(name, data, out, "16,25,cnn", out/"protocol.json", out/"eligibility.json", name=="Evaluate")
                raise AssertionError("underpowered confirmation")
            except Gate as e:
                assert "89 below required 139" in str(e)
                assert not (out/"attempt.json").exists()
        fixture(p,x*0)
        assert image(p)=="range"
        fixture(p,x,ViewPosition="AP")
        assert image(p)=="unsupported"
        fixture(p,x,WindowCenter=1)
        assert image(p)=="window_review"
        fixture(p,x*64,PhotometricInterpretation="MONOCHROME1")
        assert image(p)=="accepted"
        files=[p]
        for i in range(500):
            p=data/"test"/f"{i}.dcm"
            fixture(p,x+i)
            files.append(p)
        (data/"SHA256SUMS.txt").write_text("".join(
            digest(p)+"  "+p.relative_to(data).as_posix()+"\n" for p in files))
        lock={}
        for k,v in LOCK.items():
            path=out/("artifact-"+k)
            path.write_bytes(k.encode())
            lock[k]=dict(v,sha256=digest(path))
        store(out,"protocol.json",lock)
        roster=[dict(subject=f"s{i}",image=digest(p))
                for i,p in enumerate(files[1:])]
        store(out,"eligibility.json",dict(roster=roster,previous_subjects=["prior"],**dict.fromkeys(GATES,True)))

        def stage(name,allow=False):
            return run(name,data.parent,out,"16,25,cnn",out/"protocol.json",out/"eligibility.json",
                       allow,expected=(501,1,500),lock=lock)

        for folder in (data, data.parent):
            marker = folder / "evaluation.started"
            marker.touch()
            for supplied in (data, data.parent):
                try:
                    run("Preflight", supplied, out, "16,25,cnn", out/"protocol.json",
                        out/"eligibility.json", expected=(501,1,500), lock=lock)
                    raise AssertionError("prior attempt overlooked")
                except Gate as exc:
                    assert str(exc) == "prior scope"
            marker.unlink()
        for name in ["Preflight","Integrity","Quality"]:
            stage(name)
        saved = (out/"quality.json").read_bytes()
        (out/"quality.json").write_text('{"accepted":[]}')
        try:
            stage("Eligibility")
            raise AssertionError("unqualified roster")
        except Gate as exc:
            assert str(exc) == "quality"
        (out/"quality.json").write_bytes(saved)
        assert stage("Eligibility")["eligible"] == 500
        stage("Freeze")
        try:
            stage("Evaluate")
            raise AssertionError("implicit opening")
        except Gate:
            assert not (out/"attempt.json").exists()
        store(out,"reviews.json",{r["image"]:dict(review=f"review{i}",reference=
              "pneumonia" if i<150 else "verified_absent") for i,r in enumerate(roster)})
        scores=[{k:(i%10)/10 for k in lock} for i in range(len(roster))]
        with patch("scripts.v25_transfer.LOCK",lock),patch("scripts.v34_offline.infer",return_value=scores):
            stage("Evaluate",True)
            assert stage("Aggregate")["aggregate_verified"]
            try:
                stage("Evaluate",True)
                raise AssertionError("repeat")
            except FileExistsError:
                pass
