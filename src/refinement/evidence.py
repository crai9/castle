"""Host-side native-pixel reference crops and matched structural evidence."""
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

from src.greybox.plate_visibility import visible_edges
from src.rear.foreground.render_views import shade_render
from src.verify.plate_camera import PlateCamera

ROOT = Path(__file__).resolve().parents[2]


def plate_matrix(name):
    camera = PlateCamera(name)
    return camera.clip_matrix(), tuple(map(int, camera.size))


def check_registered_camera(view, matrix):
    if "pose_roll_deg" in view:
        fit = {"roll_deg": view["pose_roll_deg"], "principal_offset_px": [0, 0]}
        locked = PlateCamera.from_inspection(dict(view, inspection=fit)).clip_matrix()
    elif not view.get("reference"):
        return
    elif "inspection" in view:
        locked = PlateCamera.from_inspection(view).clip_matrix()
    elif view["camera"] == "CAM_REAR_A":
        from src.rear.mass import VIEWS
        locked = VIEWS["A"].clip()
    else:
        locked, _ = plate_matrix(view["camera"].split("_")[-1].lower())
    # Depth mapping depends on the Blender clipping planes. X, Y and W
    # together determine native-pixel projection and must remain locked.
    rows = [0, 1, 3]
    np.testing.assert_allclose(np.array(matrix)[rows], locked[rows], atol=0.001, rtol=0,
                               err_msg=f"Registered camera moved: {view['name']}")


def protected_skyline(work):
    """Compare protected lawn and aerial patches with the accepted scene."""
    results = {}
    for plate in ("below", "above"):
        matrix, size = plate_matrix(plate)
        ids = {}
        for side in ("before", "after"):
            with np.load(work / side / "geometry.npz") as archive:
                data = dict(archive)
            _, owner = visible_edges(data, matrix, *size)
            ids[side] = (owner, np.asarray(list(data["names"]) + ["sky"]))
        before, before_names = ids["before"]
        after, after_names = ids["after"]
        if plate == "below":
            loss = (before[:190] < 0) & (after[:190] >= 0)
            names, counts = np.unique(after_names[after[:190][loss]], return_counts=True)
            results["new_lawn_sky_loss"] = dict(zip(names.tolist(), counts.tolist()))
            results["bridge_clear_pixels"] = {
                side: int((image[140:190, 1005:1042] < 0).sum())
                for side, (image, _) in ids.items()
            }
        else:
            changes = {}
            for x, y in ((279, 462), (516, 462), (308, 694), (541, 694)):
                patch = np.s_[y-12:y+13, x-12:x+13]
                changes[f"{x},{y}"] = int(
                    (before_names[before[patch]] != after_names[after[patch]]).sum()
                )
            results["aerial_crown_owner_changes"] = changes
    (work / "protected-skyline.json").write_text(json.dumps(results, indent=2) + "\n")
    print("Protected skyline:", results)


def evidence(work, phase, recipe):
    before = json.loads((work / f"before/{phase}-cameras.json").read_text())
    after = json.loads((work / f"after/{phase}-cameras.json").read_text())
    (work / "reference").mkdir(exist_ok=True)
    for view in recipe["views"]:
        name = view["name"]
        np.testing.assert_allclose(before[name], after[name], atol=1e-5, rtol=0,
                                   err_msg=f"Camera changed in {name}")
        check_registered_camera(view, before[name])
        if view.get("reference"):
            with Image.open(ROOT / view["reference"]) as reference:
                reference.convert("RGB").crop(view["crop"]).save(work / f"reference/{name}.png")
        if phase == "cycles":
            x, y, right, bottom = view["crop"]
            for side in ("before", "after"):
                with Image.open(work / f"{side}/cycles-{name}.png") as image:
                    if image.size != (right - x, bottom - y):
                        raise ValueError(f"Incorrect crop size: {side}/{name}: {image.size}")
    if phase != "solid":
        return
    for side, matrices in (("before", before), ("after", after)):
        with np.load(work / side / "geometry.npz") as archive:
            geometry = dict(archive)
        for view in recipe["views"]:
            name = view["name"]
            w, h = view["size"]
            matrix = np.array(matrices[name])
            # The first and last rows of Blender's perspective clip matrix
            # contain camera right and forward in world coordinates.
            right, forward = matrix[0, :3], matrix[3, :3]
            # A shifted principal point adds a forward component to row zero.
            right = right - forward * (right @ forward) / (forward @ forward)
            right = right / np.linalg.norm(right)
            forward = forward / np.linalg.norm(forward)
            cam = SimpleNamespace(clip=lambda: matrix, axes=[right, None, forward])
            edges, _, depth = visible_edges(geometry, matrix, w, h, with_depth=True)
            shade_render(geometry, cam, depth, edges).crop(view["crop"]).save(
                work / side / f"solid-{name}.png")
            if view.get("reference"):
                with Image.open(ROOT / view["reference"]) as reference:
                    pixels = np.asarray(reference.convert("RGB")).copy()
                pixels[edges] = (0, 232, 245)
                Image.fromarray(pixels).crop(view["crop"]).save(work / side / f"trace-{name}.png")

    if recipe.get("rear_probes", False):
        protected_skyline(work)
