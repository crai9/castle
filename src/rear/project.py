"""Native rear evidence from the unchanged, evaluated second study."""

import json

import numpy as np
from PIL import Image, ImageFilter

from src.greybox.plate_visibility import raster_faces, visible_edges
from src.verify.plate_camera import PlateCamera
from .calibrate import ROOT, OUT, SPEC, W, H, PICKS, FIT, View, TALL, ROUND, EAST

TARGET = PICKS["holdout"]
ARCADE = "STUDY_Range_GardenArcade"
ANGLE = np.radians(56.188)
U = np.array([np.cos(ANGLE), -np.sin(ANGLE), 0])
N = np.array([-U[1], U[0], 0])
FRONT = np.array([-17.25, 106.73, 0])
BACK = FRONT + 6.35 * N


def gallery(cam):
    """Test unaltered back plane. Retain out-of-bounds stations as extrapolations."""

    def hit(pixel):
        r = cam.ray(pixel)
        world = cam.origin + r * ((BACK - cam.origin) @ N / (r @ N))
        return dict(
            station=(world - BACK) @ U,
            z=world[2],
            above=PlateCamera("above").project(world),
            below=PlateCamera("below").project(world),
        )

    levels = [93.49, 89.68, 83.37, 79.32, 71.9, 64]
    results = {
        "ends": {
            z: cam.project([BACK + i * U + [0, 0, z] for i in (44, -2.65)])
            for z in levels
        }
    }
    for p in [
        *TARGET["gallery_clip"],
        [4250, 670],
        *[[4250, v] for v in TARGET["gallery_bands"]],
        TARGET["projecting_lantern"],
        TARGET["right_cone"],
        TARGET["right_needle"],
    ]:
        results[str(p)] = hit(p)
    return results


def bounds(mask):
    y, x = np.nonzero(mask)
    if not len(x):
        return None
    return [int(x.min()), int(y.min()), int(x.max()), int(y.max())]


def measure(data, cam, ids, depth):
    names = data["names"].tolist() + ["sky"]
    title = np.array(names)
    structure = ~np.char.startswith(title, "TER_") & (title != "sky")
    boxes = {}
    for left, t, r, b in TARGET["open_sky_boxes"]:
        pixels = ids[t:b, left:r]
        boxes[str((left, t, r, b))] = round(100 * structure[pixels].mean(), 2)
    lookup = {}
    for n in np.unique(ids):
        if n < 0:
            continue
        mask = ids == n
        lookup[names[n]] = dict(pixels=int(mask.sum()), bounds=bounds(mask))
    spans = {}
    for key, row, parts in [
        ("shaft", 100, ("STR_TallGrandTower", "STUDY_Skyline_ButtressedTower")),
        ("bell_body", 755, ("STR_ClockBellTower", "STUDY_Skyline_ClockAndLanterns")),
        (
            "bell_lip",
            slice(685, 725),
            ("STR_ClockBellTower", "STUDY_Skyline_ClockAndLanterns"),
        ),
        ("bridge", 710, ("STR_SkybridgeArch", "STUDY_Skyline_Bridge")),
    ]:
        x = np.where(np.isin(title[ids[row]], parts))[-1]
        spans[key] = (
            [int(x.min()), int(x.max()), int(np.ptp(x) + 1)] if len(x) else None
        )

    hits = {}
    for label, pixel in TARGET.items():
        if isinstance(pixel, list) and len(pixel) == 2 and isinstance(pixel[0], int):
            x, y = pixel
            hits[label] = [
                names[ids[y, x]],
                float(1 / depth[y, x]) if depth[y, x] else None,
            ]

    def axis_points(point, levels):
        return cam.project([[*point[:2], z] for z in levels])

    # The closest points to each shaft-axis ray in plan need not lie on it.
    r = cam.ray(FIT["shaft_axis"])[:2]
    distance = TALL[:2] - cam.origin[:2]
    lateral = np.linalg.norm(distance - r * (r @ distance) / (r @ r))
    return dict(
        spans=spans,
        sky_percent_occupied=boxes,
        winter_samples=hits,
        gallery=gallery(cam),
        shaft_plan_miss=lateral,
        tall_courses=axis_points(TALL, [134, 120, 106, 92, 78]),
        bell_courses=axis_points([65, 21.2], [107, 99.9]),
        round_tip=axis_points(ROUND, [142.14]),
        east_tip=axis_points(EAST, [116.14]),
        cone_tip=cam.project([88.55, 20, 108.64]),
        visible=lookup,
    )


def relief(data, cam, depth):
    """Diffuse diagnostic with local depth contrast. No material or RGB fitting."""
    h, w = depth.shape
    faces, _ = raster_faces(data, cam.clip(), w, h)
    tri = data["v"][data["f"]]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    light = np.maximum(0, n @ np.array([0.83, -0.16, 0.53]))
    tone = (0.48 + 0.09 * n[:, 2] + 0.39 * light)[faces].astype(np.float32)
    sky = faces < 0
    z = 1 / np.maximum(depth, 0.00001)
    # Bias only the far side of a nearby step in depth.
    for step in (2, 6, 16, 40, 100):
        for axis in (0, 1):
            for sign in (-1, 1):
                dz = z - np.roll(z, sign * step, axis)
                tone *= 1 - 0.095 * np.clip(dz * 15 / step, 0, 1) * np.clip(
                    1 - dz / (2 + 0.7 * step), 0, 1
                )
    rgb = np.empty((h, w, 3), np.uint8)
    for i, c in enumerate((221, 219, 210)):
        rgb[:, :, i] = np.clip(tone * c + (3, 10, 16)[i], 0, 255)
    rgb[sky] = [218, 229, 232]
    return Image.fromarray(rgb)


def native(key, cam, data):
    edges, ids, depth = visible_edges(data, cam.clip(), W, H, with_depth=True)
    print(key, "depth-tested", flush=True)
    metrics = measure(data, cam, ids, depth)
    (OUT / f"{key}.json").write_text(
        json.dumps(metrics, indent=2, default=lambda a: a.round(4).tolist()) + "\n"
    )
    mask = Image.fromarray(edges.astype(np.uint8) * 255)
    mask.save(OUT / f"{key}_mask.png")
    plate = Image.open(ROOT / "reference" / PICKS["image"]).convert("RGB")
    halo = mask.filter(ImageFilter.MaxFilter(5))
    plate.paste((9, 30, 45), mask=halo.point(lambda p: p * 0.52))
    plate.paste(
        (0, 240, 250),
        mask=mask.filter(ImageFilter.MaxFilter(3)).point(lambda p: p * 0.83),
    )
    plate.save(OUT / f"{key}_edges.png")
    clay = relief(data, cam, depth)
    clay.paste((16, 40, 52), mask=mask.point(lambda p: p * 0.4))
    clay.save(OUT / f"{key}_clay.png")


if __name__ == "__main__":
    data = dict(np.load(OUT / "study.npz"))
    for key, pose in json.loads((SPEC / "cameras.json").read_text()).items():
        native(key, View(**pose), data)
