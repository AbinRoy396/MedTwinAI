"""Inspect published schemas only. No evaluation on incompatible substitutions."""
from urllib.request import urlopen
from zipfile import ZipFile
from openpyxl import load_workbook
from pathlib import Path
import csv
import json
from hashlib import sha256
from scripts.v169_fetch import ROOT

def run():
    result={}
    for number in [857,412,571]:
        url=f"https://archive.ics.uci.edu/static/public/{number}/data.csv"
        path=ROOT/f"uci{number}.csv"
        try:
            if not path.exists():
                with urlopen(url,timeout=25) as r:
                    data=r.read(4000001)
                if len(data)>4000000 or data.startswith(b"<"):
                    raise ValueError("unexpected payload")
                path.write_bytes(data)
            with path.open(encoding="utf-8-sig") as f:
                rows=csv.DictReader(f)
                counts={k:set() for k in rows.fieldnames}
                n=0
                for row in rows:
                    n+=1
                    for k in counts:
                        counts[k].add(row[k])
            result[number]=dict(source=url,sha256=sha256(path.read_bytes()).hexdigest(),
                                n=n,distinct_values={k:len(x) for k,x in counts.items()})
        except (OSError,ValueError) as ex:
            result[number]=dict(source=url,error=type(ex).__name__)
    url="https://archive.ics.uci.edu/static/public/412/z+alizadeh+sani.zip"
    path=ROOT/"heart412.zip"
    if "error" in result[412]:
        try:
            if not path.exists():
                with urlopen(url,timeout=45) as r:
                    data=r.read(5000000)
                if len(data)>=5000000:
                    raise ValueError("unexpected archive size")
                path.write_bytes(data)
            with ZipFile(path) as z:
                sheet=next(x for x in z.infolist() if x.filename.endswith(".xlsx") and x.file_size<5000000)
                with z.open(sheet) as file:
                    wb=load_workbook(file,read_only=True,data_only=True)
                    fields=next(wb.active.values)
                    result[412].update(zip_url=url,sha256=sha256(path.read_bytes()).hexdigest(),
                                       headers=fields,n=wb.active.max_row-1)
        except (OSError,StopIteration,ValueError) as ex:
            result[412]["fallback_error"]=type(ex).__name__
    Path("ai/evaluation/v169/source_search.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    run()
