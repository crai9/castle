"""Full-resolution shaded renders, depth-tested cyan overlays and metrics for Pass 3."""

import json
import sys
import numpy as np
from PIL import Image, ImageFilter

from src.greybox.plate_visibility import raster_faces, visible_edges
from src.verify.plate_camera import PlateCamera
from ..calibrate import H, PICKS, View, W
from .. import placements
from .common import DEST, ROOT, VIEWS, point, xy
from . import terrain

TARGET = PICKS["holdout"]


def look(p, q, lens=24.0):
    delta = np.subtract(q, p)
    bearing = float(np.degrees(np.arctan2(-delta[0], -delta[1])))
    pitch = float(np.degrees(np.arctan2(-delta[2], np.linalg.norm(delta[:2]))))
    return View(p, bearing, pitch, lens)


def views():
    """All Pass 3 evaluation views: 2 frozen rear, 2 locked originals, 2 aerial, 2 close, 7 eye-level."""
    for title, cam in VIEWS.items():
        yield title, cam, W, H, "rear-winter"

    for title in ("above", "below"):
        cam = PlateCamera(title)
        r, d, f = cam.axes
        axes = np.stack(
            [r * cam.focal_px / cam.centre[0], -d * cam.focal_px / cam.centre[1], f, f]
        )
        mat = np.column_stack((axes, -axes @ cam.origin))
        cam.clip = lambda mat=mat: mat
        yield title, cam, *map(int, 2 * cam.centre), title

    # Elevated oblique aerials showing the new high range & relationship to existing campus
    yield "aerial_ne", look([75.0, 215.0, 148.0], [-12.0, 128.0, 82.0], 26.0), 1800, 1012, None
    yield "aerial_sw", look([-92.0, 62.0, 138.0], [-6.0, 126.0, 84.0], 28.0), 1800, 1012, None

    # Close architectural views of tower/roof junctions & right-hand block
    yield "close_lantern", look([48.0, 168.0, 114.0], [2.0, 127.0, 108.0], 34.0), 1600, 1000, None
    yield "close_block", look([34.0, 206.0, 104.0], [-19.0, 156.0, 96.0], 34.0), 1600, 1000, None

    # 1.65 m eye-level inspections
    # 1. Upper garden (exact Pass 1/2 eye)
    yield "garden", View([-40.0, 70.0, 67.05], -138.0, -16.0, 32.0), 1589, 814, None
    # 2. Upper garden looking up over the arcade (exact Pass 2 eye)
    yield "up", View([-40.0, 70.0, 67.05], -138.0, -31.0, 25.0), 1589, 814, None
    # 3. Through the third open garden arch (exact Pass 2 eye)
    yield "arch", look([*point(15.795, 3.7), 65.65], [*point(15.795, -14.0), 69.0], 18.0), 1589, 814, None
    # 4. Inside the 11.65 m space between the existing Garden Arcade and the new High Range
    yield "between", look([*point(-18.0, 12.2), 65.65], [*point(14.0, 12.2), 77.0], 20.0), 1589, 814, None
    # 5. Upper terrace beside the projecting lantern base looking across the stair head & grand arcade
    yield "lantern_eye", look([*xy(23.5, 202.5), 65.65], [*point(-12.0, 32.5), 76.0], 21.0), 1589, 814, None
    # 6. Upper stair landing looking down the descent
    p0, p1 = terrain.UPPER_FLIGHT[0], terrain.UPPER_FLIGHT[-1]
    yield "descent", look([*xy(*p0[:2]), p0[2] + 1.65], [*xy(*p1[:2]), p1[2] + 0.0], 21.0), 1589, 814, None
    # 7. Foot of upper stair looking back up to the landing, lantern and high gallery
    yield "climb", look([*xy(*p1[:2]), p1[2] + 1.65], [*xy(*p0[:2]), p0[2] + 8.0], 20.0), 1589, 814, None


def _face_colors(data):
    """Readable architectural role shading distinguishing stone, trim, dark recesses, slate, crags & context."""
    names = list(data["names"])
    mat_names = list(data["mat_names"]) if "mat_names" in data else []
    tri_mats = data["tri_mats"] if "tri_mats" in data else None
    ids = data["ids"]

    # Default per-object fallback
    obj_rgb = np.zeros((len(names), 3), dtype=np.uint8)
    for i, n in enumerate(names):
        if n.startswith(("TER_", "P3_Rock", "P3_Ctx_Rock")):
            obj_rgb[i] = [152, 168, 158]
        elif n.startswith("P2Ctx_"):
            obj_rgb[i] = [190, 146, 114] if n.endswith(("Roof", "Cap", "Peak")) else [224, 188, 148]
        elif n.startswith("P3_Ctx_"):
            obj_rgb[i] = [218, 198, 152]
        elif n.startswith("P3_"):
            obj_rgb[i] = [218, 199, 172]
        else:
            obj_rgb[i] = [184, 199, 214]

    colors = obj_rgb[ids].copy()

    if tri_mats is not None and len(mat_names):
        mat_rgb = {
            "MAT_Greybox_Stone_Warm": [216, 196, 168],
            "MAT_Greybox_Stone_Trim": [232, 220, 198],
            "MAT_Greybox_Stone_Dark": [74, 82, 92],
            "MAT_Greybox_Roof_Slate": [92, 108, 124],
            "MAT_GB_TerrainRock": [146, 162, 152],
            "MAT_GB_CragOutcrop": [122, 132, 126],
            "MAT_Greybox_Paving": [218, 206, 178],
            "MAT_GB_StoneWall": [184, 170, 148],
        }
        is_p3 = np.array([n.startswith("P3_") and not n.startswith("P3_Ctx_") for n in names])[ids]
        for mi, mname in enumerate(mat_names):
            if mname in mat_rgb:
                mask = is_p3 & (tri_mats == mi)
                if mask.any():
                    colors[mask] = mat_rgb[mname]
    return colors


def shade_render(data, cam, depth, edges):
    """Architectural normal + directional sun + multi-scale depth AO shaded render."""
    h, w = depth.shape
    faces, _ = raster_faces(data, cam.clip(), w, h)
    tri = data["v"][data["f"]]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    # Crisp raking architectural key light
    sun = cam.axes[0] * -0.72 - cam.axes[2] * 0.34 + np.array([0.0, 0.0, 0.68])
    sun /= np.linalg.norm(sun)
    light = np.maximum(0.0, n @ sun)
    shade = (0.58 + 0.12 * n[:, 2] + 0.48 * light)[faces].astype(np.float32)

    z = 1.0 / np.maximum(depth, 1e-5)
    for step in (2, 6, 16, 40):
        for axis in (0, 1):
            for direction in (-1, 1):
                dz = z - np.roll(z, direction * step, axis)
                shade *= 1.0 - 0.085 * np.clip(dz * 15.0 / step, 0.0, 1.0) * np.clip(
                    1.0 - dz / (2.0 + 0.7 * step), 0.0, 1.0
                )
    shade[edges] *= 0.72

    colors = _face_colors(data)
    rgb = np.empty((h, w, 3), dtype=np.uint8)
    for i in range(3):
        rgb[:, :, i] = np.clip(shade * colors[:, i][faces] + (2, 6, 10)[i], 0, 255)
    rgb[faces < 0] = [230, 237, 242]
    return Image.fromarray(rgb)


def inventory(data, cam, ids):
    names = data["names"]
    start = np.searchsorted(data["ids"], np.arange(len(names) + 1))
    count = np.bincount(ids.ravel() + 1, minlength=len(names) + 1)[1:]
    index = {}
    for i, (name, s0, s1) in enumerate(zip(names, start, start[1:])):
        if not name.startswith(("STR_", "STUDY_", "P3_", "P2Ctx_", "TER_")):
            continue
        pts = data["v"][data["f"][s0:s1].ravel()]
        if np.any((pts - cam.origin) @ cam.axes[2] <= 0):
            index[name] = {"pixels": int(count[i]), "frame": "crosses camera plane or behind"}
            continue
        uv = cam.project(pts)
        a, b = np.floor(uv.min(0)).astype(int)
        c, d = np.ceil(uv.max(0)).astype(int)
        bounds = None
        if count[i]:
            x0, y0 = max(a, 0), max(b, 0)
            y, x = np.where(ids[y0 : d + 1, x0 : c + 1] == i)
            bounds = [int(x.min() + x0), int(y.min() + y0), int(x.max() + x0), int(y.max() + y0)]
        index[name] = dict(projected=[int(a), int(b), int(c), int(d)], visible=bounds, pixels=int(count[i]))
    return index


def winter_metrics(data, cam, ids):
    names = list(data["names"]) + ["sky"]

    def sample(uv):
        x, y = np.rint(uv).astype(int)
        return names[ids[y, x]] if 0 <= x < W and 0 <= y < H else "outside"

    def mark(pt, pick):
        p = cam.project(pt)
        return dict(uv=p, delta=p - pick, at_pick=sample(pick), at_projection=sample(p))

    cap_picks = {
        "P3_HighConeCap": TARGET["right_cone"],
        "P3_HighFarPeakCap": TARGET["distant_tip"],
        "P3_HighLanternCap": TARGET["projecting_lantern"],
        "P3_HighNeedleCap": TARGET["right_needle"],
    }
    marks = {}
    for obj_name, pick in cap_picks.items():
        if obj_name not in names:
            continue
        vs = data["v"][np.unique(data["f"][data["ids"] == names.index(obj_name)])]
        top = vs[vs[:, 2] == vs[:, 2].max()]
        marks[obj_name] = mark(top.mean(0), pick)

    # Key gallery, retaining and stair landmarks
    extra = [
        ("head", [*xy(*terrain.UPPER_FLIGHT[0, :2]), terrain.UPPER_FLIGHT[0, 2]], TARGET["stairs"][0]),
        ("foot", [*xy(*terrain.UPPER_FLIGHT[-1, :2]), terrain.UPPER_FLIGHT[-1, 2]], TARGET["stairs"][1]),
        ("bend1", [*xy(49.0, 204.0), 73.6], TARGET["bends"][0]),
        ("bend2", [*xy(74.8, 204.0), 71.2], TARGET["bends"][1]),
    ]
    for label, pt, pick in extra:
        marks[label] = mark(pt, pick)

    # Check exact gallery ridge & row levels at x=4250 using geometry projection
    ray_4250_r = cam.ray([4250, 670])
    # Intersect with ridge plane N=23.0 and front face N=28.0
    from .common import N_VEC, U_VEC
    t23 = ((point(0, 23.0) - cam.origin[:2]) @ N_VEC) / (ray_4250_r[:2] @ N_VEC)
    p23 = cam.origin + t23 * ray_4250_r
    u23 = float((p23[:2] - point(0, 0)) @ U_VEC)
    t28 = ((point(0, 28.0) - cam.origin[:2]) @ N_VEC) / (ray_4250_r[:2] @ N_VEC)
    p28 = cam.origin + t28 * ray_4250_r
    u28 = float((p28[:2] - point(0, 0)) @ U_VEC)

    gallery_proj_x4250 = [
        float(cam.project([*point(u23, 23.0), 107.00])[1]),
        float(cam.project([*point(u28, 28.0), 102.15])[1]),
        float(cam.project([*point(u28, 28.0), 97.90])[1]),
    ]
    eave_proj_x4250 = float(cam.project([*point(u28, 28.0), 104.70])[1])
    pitch_270_px = float(
        abs(cam.project([*point(u28 + 2.70, 28.0), 100.0])[0] - cam.project([*point(u28, 28.0), 100.0])[0])
    )
    # Visible pixel counts for key Pass 3 landmarks (e.g. independent distant peak silhouette!)
    far_peak_cap_px = int(np.sum(ids == names.index("P3_HighFarPeakCap"))) if "P3_HighFarPeakCap" in names else 0
    far_peak_total_px = far_peak_cap_px + (int(np.sum(ids == names.index("P3_HighFarPeak"))) if "P3_HighFarPeak" in names else 0)

    # First visible row of P3_HighRidge at x=4250
    ridge_col = np.flatnonzero(ids[:, 4250] == names.index("P3_HighRidge")) if "P3_HighRidge" in names else np.array([])
    ridge_v_raster = int(ridge_col.min()) if len(ridge_col) else None

    # Pier x-projections at Z=100.0 on N=28.0 vs winter pier picks [4156, 4216, 4278, 4342, 4405]
    pier_proj_x = [float(cam.project([*point(u, 28.0), 100.0])[0]) for u in (-13.50, -16.20, -18.90, -21.60, -24.30)]

    structure = np.array([not s.startswith(("TER_", "P3_Rock", "P3_Ctx_Rock", "sky")) for s in names])
    return dict(
        landmarks=marks,
        gallery_x4250_projected=gallery_proj_x4250,
        gallery_ridge_x4250_raster=ridge_v_raster,
        gallery_eave_x4250_projected=eave_proj_x4250,
        gallery_pitch_270_px=pitch_270_px,
        gallery_pier_x_projected=pier_proj_x,
        gallery_pier_x_delta=[round(a - b, 2) for a, b in zip(pier_proj_x, TARGET["gallery_piers"])],
        far_peak_cap_pixels=far_peak_cap_px,
        far_peak_total_pixels=far_peak_total_px,
        gallery_span_v673=placements.spans(data, ids, 673, ["P3_HighRidge"]),
        shaft=placements.spans(data, ids, 100, placements.SHAFT),
        bridge=placements.spans(data, ids, 710, placements.SPAN),
        sky_percent=[
            round(100.0 * float(structure[ids[t:b, left:r]].mean()), 3)
            for left, t, r, b in TARGET["open_sky_boxes"]
        ],
    )


def render_variant(variant):
    out = DEST / variant
    data = dict(np.load(out / "scene.npz"))
    names = list(data["names"]) + ["sky"]
    base_dir = ROOT / "build/study/layout/base"
    base_names = list(np.load(base_dir / "scene.npz")["names"]) + ["sky"]

    for title, cam, w, h, plate in views():
        edges, ids, depth = visible_edges(data, cam.clip(), w, h, with_depth=True)
        report = dict(origin=cam.origin.tolist(), size=[w, h], axes=cam.axes.tolist())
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
                report.update(winter_metrics(data, cam, ids))

        # Check preservation against base scene on locked plates and shared garden views
        ref_npy = base_dir / f"{title}.npy"
        if title not in VIEWS and ref_npy.is_file():
            original = np.load(ref_npy)
            if original.shape == ids.shape:
                new_mask = np.array([n.startswith(("P3_", "P2Ctx_")) for n in names])[ids]
                counts = np.bincount(original[new_mask] + 1, minlength=len(base_names))
                report["replaced_by_additions"] = {
                    base_names[i - 1]: int(n) for i, n in enumerate(counts) if n
                }
                if title == "below":
                    report["bridge_daylight"] = int(np.sum(ids[140:190, 1005:1042] == -1))
                    report["new_sky_loss_above_v190"] = int(
                        ((original[:190] < 0) & (ids[:190] >= 0)).sum()
                    )
                if title == "above":
                    crown_ok = True
                    for x, y in [(279, 462), (516, 462), (308, 694), (541, 694)]:
                        ring = np.s_[y - 12 : y + 13, x - 12 : x + 13]
                        if not np.array_equal(
                            np.array(base_names)[original[ring]], np.array(names)[ids[ring]]
                        ):
                            crown_ok = False
                    report["four_aerial_crowns_identical"] = crown_ok
                    assert crown_ok, "One of the four measured aerial arcade crowns changed!"

        shade_render(data, cam, depth, edges).save(out / f"{title}.jpg", quality=92, subsampling=0)
        (out / f"{title}.json").write_text(
            json.dumps(report, indent=2, default=lambda a: np.asarray(a).round(4).tolist()) + "\n"
        )
        print(f"pass3/{variant} {title}", flush=True)


if __name__ == "__main__":
    for v in sys.argv[1:] or ["refined", "groundA"]:
        render_variant(v)
