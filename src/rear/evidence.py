"""Native structural comparisons from evaluated, reopened scenes. No shader changes."""

import json
import sys
import numpy as np
from PIL import Image, ImageFilter
from src.greybox.plate_visibility import visible_edges, raster_faces
from src.verify.plate_camera import PlateCamera
from .mass import DEST, ROOT, VIEWS, xy
from .calibrate import W, H, View, PICKS
from . import shelves, high, placements

TARGET = PICKS["holdout"]


def look(p, q, lens=24):
    delta = np.subtract(q, p)
    bearing = np.degrees(np.arctan2(-delta[0], -delta[1]))
    pitch = np.degrees(np.arctan2(-delta[2], np.linalg.norm(delta[:2])))
    return View(p, bearing, pitch, lens)


def views():
    for title, camera in VIEWS.items():
        yield title, camera, W, H, "rear-winter"
    for title in ["above", "below"]:
        cam = PlateCamera(title)
        r, d, f = cam.axes
        axes = np.stack(
            [r * cam.focal_px / cam.centre[0], -d * cam.focal_px / cam.centre[1], f, f]
        )
        mat = np.column_stack((axes, -axes @ cam.origin))
        cam.clip = lambda mat=mat: mat
        yield title, cam, *map(int, 2 * cam.centre), title
    yield "garden", View([-40, 70, 67.05], -138, -16, 32), 1589, 814, None
    yield "up", View([-40, 70, 67.05], -138, -31, 25), 1589, 814, None
    yield (
        "arch",
        look([*high.point(15.795, 3.7), 65.65], [*high.point(15.795, -14), 69], 18),
        1589,
        814,
        None,
    )
    for title, path, i, j, lift in [
        ("road", shelves.ROAD, -5, -1, 8),
        ("climb", shelves.FLIGHT, -1, 0, 4),
        ("descent", shelves.FLIGHT, 0, -1, 0),
        ("path", shelves.LOWER, -1, 0, 3),
    ]:
        p, q = path[i], path[j]
        cam = look([*xy(*p[:2]), p[2] + 1.65], [*xy(*q[:2]), q[2] + lift], 21)
        yield title, cam, 1589, 814, None


def palette(name):
    if name.startswith(("TER_", "P2_Rock")):
        return [161, 178, 167]
    if name.startswith("P2_"):
        if name.endswith(("Roof", "Ridge", "Peak", "Cap")):
            return [181, 120, 87]
        if name.endswith(("Steps", "Road", "Shelf", "Landing", "Apron")):
            return [250, 220, 157]
        return [248, 193, 137]
    return [189, 204, 218]


def clay(data, cam, depth, edges):
    """Normal shading with local depth contrast, matching the Pass 1 diagnostic."""
    h, w = depth.shape
    faces, _ = raster_faces(data, cam.clip(), w, h)
    tri = data["v"][data["f"]]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    sun = cam.axes[0] * -0.74 - cam.axes[2] * 0.36 + [0, 0, 0.66]
    light = np.maximum(0, n @ (sun / np.linalg.norm(sun)))
    shade = (0.61 + 0.12 * n[:, 2] + 0.45 * light)[faces].astype(np.float32)
    z = 1 / np.maximum(depth, 1e-5)
    for step in [2, 6, 16, 40]:
        for axis in (0, 1):
            for direction in [-1, 1]:
                dz = z - np.roll(z, direction * step, axis)
                shade *= 1 - 0.09 * np.clip(dz * 15 / step, 0, 1) * np.clip(
                    1 - dz / (2 + 0.7 * step), 0, 1
                )
    shade[edges] *= 0.71
    colors = np.array([palette(name) for name in data["names"]], np.uint8)[data["ids"]]
    rgb = np.empty((*depth.shape, 3), np.uint8)
    for i in range(3):
        rgb[:, :, i] = np.clip(shade * colors[:, i][faces] + (2, 7, 11)[i], 0, 255)
    rgb[faces < 0] = [231, 238, 242]
    return Image.fromarray(rgb)


def inventory(data, cam, ids):
    # Unoccluded bounds as well as the actual visible extent. This distinguishes
    # a hidden building, a building outside the crop, and one behind the lens.
    names = data["names"]
    start = np.searchsorted(data["ids"], np.arange(len(names) + 1))
    count = np.bincount(ids.ravel() + 1, minlength=len(names) + 1)[1:]
    index = {}
    for i, (name, start_i, end_i) in enumerate(zip(names, start, start[1:])):
        if not name.startswith(("STR_", "STUDY_", "P2_", "TER_")):
            continue
        points = data["v"][data["f"][start_i:end_i].ravel()]
        if np.any((points - cam.origin) @ cam.axes[2] <= 0):
            index[name] = {
                "pixels": int(count[i]),
                "frame": "crosses camera plane or behind",
            }
            continue
        uv = cam.project(points)
        a, b = np.floor(uv.min(0)).astype(int)
        c, d = np.ceil(uv.max(0)).astype(int)
        bounds = None
        if count[i]:
            x0, y0 = max(a, 0), max(b, 0)
            y, x = np.where(ids[y0 : d + 1, x0 : c + 1] == i)
            bounds = [x.min() + x0, y.min() + y0, x.max() + x0, y.max() + y0]
        index[name] = dict(projected=[a, b, c, d], visible=bounds, pixels=int(count[i]))
    return index


def winter(data, cam, ids):
    names = list(data["names"]) + ["sky"]

    def first(name):
        indices = np.flatnonzero(ids[:, 4250] == names.index(name))
        return int(indices.min()) if len(indices) else None

    def sample(uv):
        x, y = np.rint(uv).astype(int)
        return names[ids[y, x]] if 0 <= x < W and 0 <= y < H else "outside"

    def mark(point, pick):
        p = cam.project(point)
        return dict(uv=p, delta=p - pick, at_pick=sample(pick), at_projection=sample(p))

    picks = {
        "BellPeakCap": TARGET["bell_tip"],
        "LeftLanternCap": TARGET["lantern"],
        "WestConeCap": TARGET["left_cones"][0],
        "InnerConeCap": TARGET["left_cones"][1],
        "MiddleSpireCap": TARGET["middle_tip"],
        "HighConeCap": TARGET["right_cone"],
        "HighNeedleCap": TARGET["right_needle"],
        "HighLanternCap": TARGET["projecting_lantern"],
        "HighFarPeakCap": TARGET["distant_tip"],
        "Drum": TARGET["drum"],
        "ChimneyGableRoof": TARGET["gable"],
        "Cluster0": TARGET["turrets"][0],
        "Cluster3": TARGET["turrets"][1],
    }
    marks = {}
    for n, pick in picks.items():
        if "P2_" + n not in names:
            continue
        vs = data["v"][np.unique(data["f"][data["ids"] == names.index("P2_" + n)])]
        top = vs[vs[:, 2] == vs[:, 2].max()]
        p = (
            top.mean(0)
            if len(top) != 2
            else top[np.argmin((top - cam.origin) @ cam.axes[2])]
        )
        marks[n] = mark(p, pick)
    if marks:
        for n, (s, d, z), pick in [
            ("road", shelves.ROAD[-2], TARGET["road"]),
            ("head", [31.73, 209, 64], TARGET["stairs"][0]),
            ("foot", [29.41, 192, 56.44], TARGET["stairs"][1]),
            ("bend1", [49, 204, 73.6], TARGET["bends"][0]),
            ("bend2", [74.8, 204, 71.2], TARGET["bends"][1]),
            ("middleL", [-57.1, 226.5, 89.9], TARGET["middle_ridge"][0]),
            ("middleR", [-32.4, 226.5, 89.9], TARGET["middle_ridge"][1]),
            ("middleEave", [-44.75, 221, 82.05], TARGET["middle_eave"]),
        ]:
            marks[n] = mark([*xy(s, d), z], pick)
    structure = np.array([not s.startswith(("TER_", "P2_Rock", "sky")) for s in names])
    return dict(
        landmarks=marks,
        gallery_x4250=[
            first("P2_" + n) for n in ("HighRidge", "HighLowerRow", "HighRange")
        ]
        if marks
        else [],
        gallery_eave_x4250=first("P2_HighUpperRow") if marks else None,
        gallery_surface=[sample([4250, v]) for v in [670, 777, 874]],
        gallery_span_v673=placements.spans(data, ids, 673, ["P2_HighRidge"]),
        shaft=placements.spans(data, ids, 100, placements.SHAFT),
        bridge=placements.spans(data, ids, 710, placements.SPAN),
        sky_percent=[
            round(100 * structure[ids[t:b, left:r]].mean(), 3)
            for left, t, r, b in TARGET["open_sky_boxes"]
        ],
    )


def render(key, title, cam, w, h, plate, data):
    out = DEST / key
    edges, ids, depth = visible_edges(data, cam.clip(), w, h, with_depth=True)
    report = dict(origin=cam.origin.tolist(), size=[w, h], axes=cam.axes.tolist())
    names = list(data["names"]) + ["sky"]
    if plate:
        report["objects"] = inventory(data, cam, ids)
        mask = Image.fromarray(edges.astype(np.uint8) * 255)
        mask.save(out / f"{title}_mask.png")
        im = Image.open(ROOT / f"reference/{plate}.png").convert("RGB")
        im.paste(
            (6, 32, 45),
            mask=mask.filter(ImageFilter.MaxFilter(5 if w > 2000 else 3)).point(
                lambda p: p * 0.55
            ),
        )
        im.paste(
            (0, 245, 255),
            mask=(mask.filter(ImageFilter.MaxFilter(3)) if w > 2000 else mask).point(
                lambda p: p * 0.88
            ),
        )
        im.save(out / f"{title}_edges.jpg", quality=91, subsampling=0)
        if title in VIEWS:
            report.update(winter(data, cam, ids))
    if title not in VIEWS:
        ref = DEST / "base" / (title + ".npy")
        if key == "base":
            np.save(ref, ids.astype(np.int16))
        original = np.load(ref)
        before = list(np.load(DEST / "base/scene.npz")["names"]) + ["sky"]
        new = np.array([n.startswith("P2_") for n in names])[ids]
        counts = np.bincount(original[new] + 1, minlength=len(before))
        report["replaced_by_additions"] = {
            before[i - 1]: int(n) for i, n in enumerate(counts) if n
        }
        if title == "below":
            report["bridge_daylight"] = int(np.sum(ids[140:190, 1005:1042] == -1))
            report["new_sky_loss_above_v190"] = int(
                ((original[:190] < 0) & (ids[:190] >= 0)).sum()
            )
        if title == "above":
            for x, y in [(279, 462), (516, 462), (308, 694), (541, 694)]:
                ring = np.s_[y - 12 : y + 13, x - 12 : x + 13]
                assert np.array_equal(
                    np.array(before)[original[ring]], np.array(names)[ids[ring]]
                )
    clay(data, cam, depth, edges).save(out / f"{title}.jpg", quality=92, subsampling=0)
    (out / f"{title}.json").write_text(
        json.dumps(report, indent=2, default=lambda a: np.asarray(a).round(4).tolist())
        + "\n"
    )
    print(key, title, flush=True)


if __name__ == "__main__":
    for key in sys.argv[1:] or ["base", "A", "B", "C"]:
        data = dict(np.load(DEST / key / "scene.npz"))
        for view in views():
            render(key, *view, data)
