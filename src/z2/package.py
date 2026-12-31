"""Export only the private Z2 inputs into a new single-commit Git bundle."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

from src.incremental.store import ROOT, STEMS, Study, canonical, geometry_hash, read, require
from src.storage import preflight, Estimate

SOURCES = """
specs/masterplan.json studies/lake/reconstruction/landmarks.json
src/greybox/__init__.py src/greybox/build_greybox.py src/greybox/plate_visibility.py
src/study/__init__.py src/study/roofing.py src/study/surfaces.py src/receipts.py
src/refinement/__init__.py src/refinement/render_worker.py
src/verify/audit_phase1.py src/verify/linked_cameras.py src/verify/linked_blender.py src/verify/plate_camera.py
src/incremental/__init__.py src/incremental/store.py src/incremental/blender.py
src/z2/reference.py src/z2/rebuild.py
""".split()
HOME = ROOT / "build/z2-portable"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def export(stage):
    db = Study()
    row = db.manifest("Z2")
    study = db.study
    files = {name: ROOT / name for name in SOURCES}
    files["README.md"] = ROOT / "src/z2/PORTABLE.md"
    files["data/original.json"] = HOME / "original.json"
    files["data/delta.json"] = db.folder("Z2") / "delta.json"
    (stage / "data").mkdir()
    for stem, model in row["models"].items():
        with np.load(study / "Z2" / (STEMS[stem] + ".npz"), allow_pickle=False) as z:
            geo = dict(z)
        require(geometry_hash(geo) == model["geometry_sha256"], "Changed measurement oracle")
        np.savez_compressed(stage / "data" / (stem + "-check.npz"), names=geo["names"],
                            ids=geo["ids"], v=geo["v"], faces=hashlib.sha256(geo["f"].tobytes()).hexdigest())
        del geo
        files[f"data/{stem}.npz"] = HOME / (stem + ".npz")
        files[f"model/inputs/Q/{stem}.blend"] = db.control(stem, "blend")
        for op in model["write"].values():
            if "blob" in op:
                path = db.pool(op["blob"])
                require(digest(path) == op["blob"], "Damaged mesh input")
                files["data/objects/" + path.name] = path
        rig = study / "review/linked" / f"Z2-{stem}-link.blend"
        receipt = read(rig.with_suffix(".json"))
        require(digest(rig) == receipt["sha256"] and model["reference_sha256"] == receipt["source_sha256"],
                "Wrong linked cameras")
        files["model/review/linked/" + rig.name] = rig
    deck = {}
    for name in ("inputs/poses.json", "measure/closer.json", "measure/study-cameras.json", "measure/auxiliary-poses.json"):
        if (study / name).is_file():
            deck.update(read(study / name))
    poses = {k: deck[k] for k in receipt["views"]}
    for v in poses.values():
        path = study / "inputs/ref" / v["source"]
        require(path.name == v["source"] and digest(path) == v["sha256"], "Changed reference")
        files["model/inputs/ref/" + path.name] = path
    for key, src in files.items():
        dst = stage / key
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    (stage / "data/poses.json").write_bytes(canonical(poses))
    (stage / ".gitattributes").write_bytes(b"* -text\n")
    (stage / ".gitignore").write_bytes(b"/model/Z2/\n__pycache__/\n")
    pins = {p.relative_to(stage).as_posix(): digest(p) for p in stage.rglob("*") if p.is_file()}
    (stage / "inputs.json").write_bytes(canonical(pins))


def pack(destination):
    require(not destination.exists(), "Existing package")
    preflight(ROOT, "Private Z2 checkout", Estimate(copies=4_000_000_000))
    destination.mkdir()
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        stage = Path(tmp)
        export(stage)

        def git(*args):
            return subprocess.check_output(["git", "-C", str(stage), "-c", "core.hooksPath=/dev/null",
                                            "-c", "commit.gpgsign=false", "-c", "core.compression=0", "-c", "user.name=Castle",
                                            "-c", "user.email=private@localhost", *args], text=True).strip()

        git("init", "-q", "-b", "main")
        git("add", "-f", ".")
        git("commit", "-q", "-m", "Z2 private reconstruction baseline")
        bundle = destination / "Z2.bundle"
        git("-c", "pack.compression=0", "-c", "pack.window=0", "bundle", "create", str(bundle), "HEAD", "refs/heads/main")
        manifest = dict(commit=git("rev-parse", "HEAD"), inputs=digest(stage / "inputs.json"),
                        files=len(git("ls-files").splitlines()), bytes=bundle.stat().st_size, sha256=digest(bundle))
        (destination / "package.json").write_bytes(canonical(manifest))
        print(destination, manifest)


if __name__ == "__main__":
    require(re.fullmatch("v[0-9]+", sys.argv[1]), "Use a package version like v1")
    pack(HOME / sys.argv[1])
