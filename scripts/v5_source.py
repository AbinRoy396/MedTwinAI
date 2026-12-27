"""Check published workbook headers only. Never score an incompatible schema."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

URL="https://archive.ics.uci.edu/static/public/412/z+alizadeh+sani.zip"
PIN="48210a6623fa6112423d9bc357f72fe3fca12ae77866e63e08632e15d95b724e"
MAX_ARCHIVE_BYTES=8_000_000


def audit(path, *, offline=False):
    if not path.exists():
        if offline:
            raise FileNotFoundError(path)
        with urlopen(URL,timeout=30) as response:
            data=response.read(MAX_ARCHIVE_BYTES+1)
        verify(data)
        with ZipFile(BytesIO(data)) as archive:
            if archive.testzip():
                raise ValueError("archive")
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as out:
            out.write(data)
    with path.open("rb") as stream:
        data=stream.read(MAX_ARCHIVE_BYTES+1)
    verify(data)
    import openpyxl
    with ZipFile(BytesIO(data)) as archive:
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
    return dict(source=URL,license="CC BY 4.0",sha256=PIN,
                sheet_rows_excluding_header=n,columns=headers,eligible=False,scored=False,
                unresolved=["chol","restecg","cp harmonization","patient exclusion"])


def verify(data):
    if len(data)>MAX_ARCHIVE_BYTES or sha256(data).hexdigest()!=PIN:
        raise ValueError("archive does not match registered source")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,default=Path("D:/MedTwinAI-v5/412.zip"))
    parser.add_argument("--receipt",type=Path,default=Path("ai/evaluation/v5/source412.json"))
    parser.add_argument("--offline",action="store_true")
    args=parser.parse_args()
    if args.receipt.exists():
        raise FileExistsError(args.receipt)
    if args.receipt.resolve()==args.archive.resolve():
        raise ValueError("archive and receipt must differ")
    result=audit(args.archive,offline=args.offline)
    args.receipt.parent.mkdir(parents=True,exist_ok=True)
    with args.receipt.open("x",encoding="utf8") as out:
        json.dump(result,out,indent=2)


if __name__=="__main__":
    main()
