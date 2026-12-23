"""Check published workbook headers only. Never score an incompatible schema."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
import openpyxl

URL="https://archive.ics.uci.edu/static/public/412/z+alizadeh+sani.zip"


def audit(path):
    if not path.exists():
        data=urlopen(URL,timeout=30).read(8_000_000)
        with ZipFile(BytesIO(data)) as archive:
            if archive.testzip():
                raise ValueError("archive")
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as out:
            out.write(data)
    with ZipFile(path) as archive:
        name,=archive.namelist()
        book=openpyxl.load_workbook(BytesIO(archive.read(name)),read_only=True,keep_links=False)
        try:
            sheet=book.active
            headers=next(sheet.values)
            n=sheet.max_row-1
        finally:
            book.close()
    if n!=303 or len(set(headers))!=len(headers) or headers[-1]!="Cath":
        raise ValueError("unexpected revision")
    return dict(source=URL,license="CC BY 4.0",sha256=sha256(path.read_bytes()).hexdigest(),
                sheet_rows_excluding_header=n,columns=headers,eligible=False,scored=False,
                unresolved=["chol","restecg","cp harmonization","patient exclusion"])


if __name__=="__main__":
    result=audit(Path("D:/MedTwinAI-v5/412.zip"))
    with Path("ai/evaluation/v5/source412.json").open("x") as out:
        json.dump(result,out,indent=2)
