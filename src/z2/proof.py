"""Cross-check the saved Windows and Mac rebuild receipts against the frozen study."""
from pathlib import Path
import subprocess

from src.incremental.store import ROOT, STEMS, Study, read, require
from src.verify.walk_evidence import walk
from src.z2.package import HOME, digest


def verify(folder, worker):
    meta = read(folder / "package.json")
    mac = folder / "mac"
    require(digest(folder / "Z2.bundle") == meta["sha256"], "Private bundle changed")
    require(subprocess.check_output(["git", "-C", mac, "rev-parse", "HEAD"], text=True).strip() == meta["commit"]
            and not subprocess.check_output(["git", "-C", mac, "status", "--porcelain"]), "Changed Mac checkout")
    log = (worker / "worker.log").read_text()
    for marker in ("CLEAN " + meta["commit"], "CYCLES OPTIX GPU NVIDIA GeForce RTX 4080", "PASS " + meta["commit"]):
        require(marker in log.splitlines(), "Missing Windows evidence " + marker)
    db = Study()
    row = db.manifest("Z2")
    spec = read(ROOT / "specs/masterplan.json")
    for platform, home in (("darwin", mac / "model/Z2"), ("win32", worker)):
        report = read(home / "verified.json")
        require(report["platform"] == platform and report["build"] == "6dba84d904e6"
                and report["inputs"] == meta["inputs"] and report["revision"] == row["sha256"],
                "Different rebuild inputs")
        for stem in STEMS:
            m = report["models"][stem]
            ref = row["models"][stem]
            require(m["original"] == ref["reference_sha256"] and m["base"] == ref["base_sha256"]
                    and m["signature"] == ref["signature"] and m["exact_triangles"]
                    and m["max_world_error_m"] <= .0001 and m["max_transform_error_m"] == 0,
                    f"Geometry difference on {platform} {stem}")
            if platform == "darwin":
                require(m["geometry"] == ref["geometry_sha256"] and digest(home / (stem + ".blend")) == m["sha256"],
                        "Reference machine mismatch")
            require(m["inspection"]["checks"] == 420 and m["inspection"]["views"] == 28
                    and m["inspection"]["max_error_px"] < .01, "Camera drift")
            walk(spec, read(home / (stem + "-walk.json")))
            print(platform, stem, m["objects"], "objects,", m["triangles"], "triangles,",
                  round(m["max_world_error_m"] * 1000, 6), "mm max. PASS")


if __name__ == "__main__":
    import sys
    directory = (HOME / sys.argv[1]).resolve()
    require(directory.parent == HOME and Path(sys.argv[2]).name == sys.argv[2], "Expected version and job ID")
    verify(directory, directory / sys.argv[2])
