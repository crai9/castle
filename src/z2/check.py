"""Read-only working selection. Never install a layout or rewrite a study."""
from src.incremental.store import ROOT, STEMS, Study, read, require


def check():
    active = read(ROOT / "specs/study/working.json")
    db = Study()
    row = db.manifest(active["working"])
    require(row["name"] == "Z2" and row["sha256"] == active["revision"], "Unexpected working revision")
    for stem in STEMS:
        path = db.study / "Z2" / (stem + ".blend")
        rig = db.study / "review/linked" / ("Z2-" + stem + "-link.blend")
        receipt = read(rig.with_suffix(".json"))
        require(receipt["source_sha256"] == row["models"][stem]["reference_sha256"]
                and len(receipt["views"]) == 28, "Unexpected camera source")
        for file, expected in ((path, receipt["source_sha256"]), (rig, receipt["sha256"])):
            require(db.digest(file) == active["files"][file.relative_to(ROOT).as_posix()] == expected,
                    f"Working file changed: {file}")
            print(file)
    for ref in read(ROOT / "studies/lake/reconstruction/requirements.json")["cameras"]:
        require(db.digest(ROOT / ref["path"]) == ref["sha256"], "Changed image " + ref["path"])
    print("Z2 working files, camera rigs and photographs verified")


if __name__ == "__main__":
    check()
