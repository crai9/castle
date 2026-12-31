"""Capture independent comparison values from the two frozen Z2 scenes on the Mac."""
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np

# ruff: noqa: E402
# Blender needs the project path before importing local modules.
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.incremental import blender as replay
from src.incremental.store import STEMS, Study, canonical, fingerprint, geometry_hash, require

REVISION = "a28c7d1df0c8c79a1bb194ee074aef51f43f2f50b0cd4c1481116062a76301a3"


def inventory(scene):
    rows = {}
    for obj in scene.objects:
        item = dict(matrix=np.asarray(obj.matrix_world).tolist(), appearance=replay.appearance(obj))
        if obj.type == 'MESH':
            mesh = obj.data
            item["vertices"] = sha256(replay.fetch(mesh.vertices, "co", 3, "f")).hexdigest()
            item["indices"] = sha256(replay.fetch(mesh.loops, "vertex_index", 1, "i")).hexdigest()
        if obj.type == 'LIGHT':
            item["light"] = [obj.data.type, obj.data.energy, list(obj.data.color)]
        rows[obj.name] = item
    return rows


def capture():
    db = Study()
    row = db.manifest("Z2")
    require(row["sha256"] == REVISION, "Unexpected revision")
    gpu = replay.gpu()
    out = dict(revision=REVISION, device=gpu, models={})
    for stem in STEMS:
        path = db.study / "Z2" / (stem + ".blend")
        model = row["models"][stem]
        require(db.digest(path) == model["reference_sha256"], "Original Z2 changed")
        scene = replay.open_file(path)
        geo = replay.structural(scene, stem)
        require(geometry_hash(geo) == model["geometry_sha256"], "Original structural drift")
        require(fingerprint({o.name: replay.signature(o) for o in scene.objects}) == model["signature"],
                "Original object drift")
        out["models"][stem] = dict(original=model["reference_sha256"], locks=replay.locks(scene),
                                  objects=inventory(scene), triangles=len(geo["f"]))
        del geo
    with (ROOT / "build/z2-portable/original.json").open("xb") as f:
        f.write(canonical(out))


if __name__ == "__main__":
    capture()
