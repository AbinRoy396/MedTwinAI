from scripts import v165_fetch as prev

ROOT = prev.ROOT.parent / "MedTwinAI-v170"


def cohort():
    prior, manifest = prev.cohort()
    records = (
        prev.Path(prev.os.getenv("V163_PARENT", "D:/"))
        / "MedTwinAI-phase19/data/ptbxl/ptbxl_database.csv"
    )
    rows = list(prev.csv.DictReader(records.read_text(encoding="utf8").splitlines()))
    codes = records.with_name("scp_statements.csv")
    classes = {
        next(iter(r.values())): r["diagnostic_class"]
        for r in prev.csv.DictReader(codes.read_text().splitlines())
        if r["diagnostic_class"]
    }
    names = {r["filename_lr"] for r, _ in prior}
    names.update(
        k for group in prev.pt.select(rows, classes).values() for k, _ in group
    )
    for directory in [prev.Path("ai/data/raw/ptbxl"), prev.PRIOR, prev.ROOT]:
        names.update(
            p.relative_to(directory).with_suffix("").as_posix()
            for p in directory.rglob("*.dat")
        )
    from scripts.v168_fetch import cohort as prior168

    names.update(r["filename_lr"] for r, _ in prior168()[0])
    from scripts.v166_fetch import cohort as prior166

    names.update(r["filename_lr"] for r, _ in prior166()[0])
    from scripts.v168_confirm_fetch import cohort as confirmation

    names.update(r["filename_lr"] for r, _ in confirmation()[0])
    people = {r["patient_id"] for r in rows if r["filename_lr"] in names}
    seen = {manifest[k + ".dat"] for k in names}
    prev.random.Random(170).shuffle(rows)
    result = []
    for r in rows:
        k = r["filename_lr"]
        h = manifest[k + ".dat"]
        labs = {
            classes[t] for t in prev.ast.literal_eval(r["scp_codes"]) if t in classes
        }
        if (
            r["strat_fold"] != "10"
            or r["patient_id"] in people
            or h in seen
            or not labs
            or ("NORM" in labs and len(labs) > 1)
        ):
            continue
        people.add(r["patient_id"])
        seen.add(h)
        result.append((r, labs))
        if len(result) == 400:
            return result, manifest
    raise ValueError("Incomplete cohort")


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor

    rows, manifest = cohort()

    def acquire(item):
        k = item[0]["filename_lr"]
        for _ in range(3):
            try:
                prev.pt.decode(
                    *(
                        prev.pt.payload(ROOT, k + ext, 30000, manifest[k + ext])
                        for ext in (".hea", ".dat")
                    )
                )
                return 1
            except OSError:
                continue
        return 0

    for url in [prev.pt.BASE, "https://physionet.org/files/ptb-xl/1.0.3/"]:
        prev.pt.BASE = url
        with ThreadPoolExecutor(8) as pool:
            n = sum(pool.map(acquire, rows))
        print(n, flush=True)
        if n == 400:
            break
