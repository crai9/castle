"""Read both saved scenes in a disposable background Blender process. Never save."""

import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from greybox.plate_visibility import evaluated_triangles  # noqa: E402

OUT = ROOT / "build/study/rear"
OUT.mkdir(exist_ok=True)
OMIT = (
    "FOL_",
    "STUDY_Foliage_",
    "STUDY_Ground_ValleyCanopy",
    "STUDY_ValleyAir",
    "STUDY_Slate_",
    "STUDY_Ascent_FOL_",
)


def extract(key):
    scene = bpy.context.scene
    print(bpy.data.filepath, len(scene.objects), "objects")
    for o in scene.objects:
        if o.type == "CAMERA":
            print(o.name, tuple(o.location), o.data.lens)
    objects = [o for o in scene.objects if not o.name.startswith(OMIT)]
    data = evaluated_triangles(
        SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get()
    )
    np.savez(OUT / key, **data)
    starts = np.searchsorted(data["ids"], np.arange(len(data["names"]) + 1))
    with (OUT / f"{key}.txt").open("w") as report:
        for name, i, j in zip(data["names"], starts, starts[1:]):
            v = data["v"][data["f"][i:j].ravel()]
            print(name, v.min(0).round(2), v.max(0).round(2), j - i, file=report)


if Path(bpy.data.filepath) != ROOT / "build/castle_greybox.blend":
    raise ValueError("Start with the saved greybox")
extract("base")
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "build/study/rear_campus/castle_study.blend"))
extract("study")
