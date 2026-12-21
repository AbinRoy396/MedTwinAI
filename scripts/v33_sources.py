"""Profile public UCI archives only. Do not unpack records into the repository."""
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path("D:/MedTwinAI-v33")
OUT = Path("ai/evaluation/v33")


def acquire():
    ROOT.mkdir(exist_ok=True)
    result = {}
    for key, slug in [(857, "risk+factor+prediction+of+chronic+kidney+disease"),
                      (519, "heart+failure+clinical+records")]:
        url = f"https://archive.ics.uci.edu/static/public/{key}/{slug}.zip"
        path = ROOT / f"{key}.zip"
        if not path.exists():
            with urlopen(url, timeout=40) as response:
                raw = response.read(5000000)
            with ZipFile(io.BytesIO(raw)) as z:
                if z.testzip():
                    raise ValueError("corrupt source")
            with path.open("xb") as out:
                out.write(raw)
        with ZipFile(path) as z:
            name, = [s for s in z.namelist() if s.lower().endswith(".csv")]
            data = list(csv.reader(io.StringIO(z.read(name).decode("utf-8-sig"))))
        header, rows = data[0], data[1:]
        if any(len(x) != len(header) for x in rows):
            raise ValueError("ragged data")
        raw_count = len(rows)
        if key == 857:
            rows = [r for r in rows if r[4] in ("ckd", "notckd")]
            if len(rows) != 200:
                raise ValueError("unexpected class roster")
        result[key] = dict(url=url, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                           excluded_metadata=raw_count-len(rows),
                           duplicate_target=sum(r[27] == str(int(r[4]=="ckd")) for r in rows) if key==857 else None,
                           rows=len(rows), columns=header, license="CC BY 4.0",
                           duplicate_rows=len(rows)-len(set(map(tuple, rows))),
                           distinct=[len(set(v)) for v in zip(*rows)], eligible=False)
    with (OUT/"eligible_rows.json").open("x") as out:
        json.dump(result, out, indent=2)


if __name__ == "__main__":
    acquire()
