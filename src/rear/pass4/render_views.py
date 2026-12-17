"""Full-resolution shaded renders, depth-tested cyan overlays and metrics for Pass 4."""

import json
import sys
import numpy as np
from PIL import Image, ImageFilter

from src.greybox.plate_visibility import raster_faces, visible_edges
from src.verify.plate_camera import PlateCamera
from ..calibrate import H, PICKS, View, W
from .. import placements
from ..pass3 import terrain as p3_terrain
from .common import DEST, P4_DATUMS, ROOT, VIEWS, point, xy
from . import road

TARGET = PICKS["holdout"]


def look(p, q, lens=24.0):
    delta = np.subtract(q, p)
    bearing = float(np.degrees(np.arctan2(-delta[0], -delta[1])))
    pitch = float(np.degrees(np.arctan2(-delta[2], np.linalg.norm(delta[:2]))))
    return View(p, bearing, pitch, lens)


def views():
    """All Pass 4 evaluation views: 2 frozen rear, 2 locked originals, 2 aerial, 4 close, 6 eye-level."""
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

    # Elevated oblique aerials covering Left Approach + Middle Roofs + High Range + existing campus
    yield "aerial_ne", look([140.0, 185.0, 145.0], [42.0, 68.0, 82.0], 26.0), 1800, 1012, None
    yield "aerial_sw", look([10.0, -55.0, 148.0], [56.0, 64.0, 82.0], 28.0), 1800, 1012, None

    # Close architectural junction views (Pass 4 core scope)
    # 1. Left cones, East Wing blind northern return & upper road arrival
    yield "close_left_return", look([126.0, 74.0, 96.0], [92.0, 38.0, 82.0], 32.0), 1600, 1000, None
    # 2. LeftLantern, crow-stepped LeftGable & LeftShoulder into Middle
    yield "close_left_lantern", look([134.0, 118.0, 102.0], [84.0, 58.0, 86.0], 32.0), 1600, 1000, None
    # 3. 7-bay Middle frontage, BackRoof dormers & Tall Grand Tower separation
    yield "close_middle", look([96.0, 134.0, 102.0], [56.0, 68.0, 84.0], 32.0), 1600, 1000, None
    # 4. MiddleSpire, Cross, EndGable & RightLink junction into HighCone
    yield "close_spire", look([62.0, 146.0, 106.0], [20.0, 96.0, 92.0], 32.0), 1600, 1000, None

    # 1.65 m eye-level inspections
    # 1. Road climb looking up the curved stone parapet approach toward LeftLantern & WestCone
    r_mid = road.ROAD_CENTRELINE[26]  # Around mid-climb curve D~172
    r_up = road.ROAD_CENTRELINE[42]  # Around upper bend D~216
    yield "road_climb", look([*xy(r_mid[0], r_mid[1]), r_mid[2] + 1.65], [*xy(r_up[0], r_up[1]), r_up[2] + 8.5], 22.0), 1589, 814, None
    # 2. Road bend at 1.65 m eye height looking directly into the (1200,1460) arrival between WestCone & LeftLantern
    r_bend = road.ROAD_CENTRELINE[41]  # Near D=215
    r_arr = road.ROAD_CENTRELINE[-1]  # Concealed arrival at D=232
    yield "road_bend", look([*xy(r_bend[0], r_bend[1]), r_bend[2] + 1.65], [*xy(r_arr[0], r_arr[1]), r_arr[2] + 4.0], 20.0), 1589, 814, None
    # 3. Middle terrace / 4 m service alley between 7-bay Middle and BackRoof looking toward MiddleSpire & HighCone
    yield "middle_terrace", look([*xy(-54.0, 234.0), 65.65], [*xy(-20.0, 234.0), 82.0], 20.0), 1589, 814, None
    # 4. High terrace looking along the 7-bay Middle frontage & LeftShoulder from the front rock shelf
    yield "middle_front_eye", look([*xy(-34.0, 212.0), 65.65], [*xy(-60.0, 222.0), 79.0], 21.0), 1589, 814, None
    # 5. Formal garden looking up (Pass 3 regression check)
    yield "up", View([-40.0, 70.0, 67.05], -138.0, -31.0, 25.0), 1589, 814, None
    # 6. Inside 11.65 m intermediate court (Pass 3 regression check)
    yield "between", look([*point(-18.0, 12.2), 65.65], [*point(14.0, 12.2), 77.0], 20.0), 1589, 814, None


def _face_colors(data):
    """Readable architectural role shading distinguishing stone, trim, dark recesses, slate, rock & context."""
    names = list(data["names"])
    mat_names = list(data["mat_names"]) if "mat_names" in data else []
    tri_mats = data["tri_mats"] if "tri_mats" in data else None
    ids = data["ids"]

    obj_rgb = np.zeros((len(names), 3), dtype=np.uint8)
    for i, n in enumerate(names):
        if n.startswith(("TER_", "P3_Rock", "P3_Ctx_Rock", "P4_ApproachRockBench")):
            obj_rgb[i] = [152, 168, 158]
        elif n.startswith("P2Ctx_"):
            # Distinct warm ochre for retained Pass 5 foreground context so it never blends with Pass 4
            obj_rgb[i] = [194, 152, 118] if n.endswith(("Roof", "Cap", "Peak")) else [226, 190, 150]
        elif n.startswith("P3_Ctx_"):
            obj_rgb[i] = [218, 198, 152]
        elif n.startswith(("P3_", "P4_")):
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
        is_arch = np.array(
            [(n.startswith("P3_") and not n.startswith("P3_Ctx_")) or n.startswith("P4_") for n in names]
        )[ids]
        for mi, mname in enumerate(mat_names):
            if mname in mat_rgb:
                mask = is_arch & (tri_mats == mi)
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
        if not name.startswith(("STR_", "STUDY_", "P3_", "P4_", "P2Ctx_", "TER_")):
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
        # Pass 4 targets
        "P4_WestConeCap": TARGET["left_cones"][0],
        "P4_InnerConeCap": TARGET["left_cones"][1],
        "P4_LeftLanternCap": TARGET["lantern"],
        "P4_MiddleSpireCap": TARGET["middle_tip"],
        # Pass 3 retained targets (regression guard)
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

    # Pass 4 key geometric edge & gable landmarks
    d_mid = (P4_DATUMS["middle_d0"] + P4_DATUMS["middle_d1"]) / 2.0
    extra = [
        ("road_bend", [*xy(-85.60, 215.50), 69.80], TARGET["road"]),
        ("left_gable_apex", [*xy(-72.50, P4_DATUMS["left_gable_d0"]), P4_DATUMS["left_gable_ridge"]], [1505, 995]),
        ("middle_ridge_L", [*xy(P4_DATUMS["middle_s0"] + 0.55, d_mid), P4_DATUMS["middle_ridge_z"]], TARGET["middle_ridge"][0]),
        ("middle_ridge_R", [*xy(P4_DATUMS["middle_s1"] - 0.55, d_mid), P4_DATUMS["middle_ridge_z"]], TARGET["middle_ridge"][1]),
        ("middle_eave", [*xy(-44.13, P4_DATUMS["middle_d0"]), P4_DATUMS["middle_eave_z"]], TARGET["middle_eave"]),
        ("middle_parapet", [*xy(-44.09, P4_DATUMS["middle_d0"]), P4_DATUMS["middle_parapet_z"]], TARGET["snow_lip"]),
        ("cross_apex", [*xy(-17.00, P4_DATUMS["cross_d0"]), P4_DATUMS["cross_ridge_z"]], [2805, 1120]),
        ("end_gable_apex", [*xy(3.80, P4_DATUMS["end_gable_d0"]), P4_DATUMS["end_gable_ridge_z"]], [3265, 925]),
        # Pass 3 retained landmarks
        ("head", [*xy(*p3_terrain.UPPER_FLIGHT[0, :2]), p3_terrain.UPPER_FLIGHT[0, 2]], TARGET["stairs"][0]),
        ("bend1", [*xy(49.0, 204.0), 73.6], TARGET["bends"][0]),
        ("bend2", [*xy(74.8, 204.0), 71.2], TARGET["bends"][1]),
    ]
    for label_k, pt, pick in extra:
        marks[label_k] = mark(pt, pick)

    # 7-bay Middle pier projections vs winter middle_piers [1920..2453]
    pier_ss = [P4_DATUMS["middle_pier0_s"] + k * P4_DATUMS["middle_bay_pitch"] for k in range(8)]
    middle_pier_x = [float(cam.project([*xy(s, P4_DATUMS["middle_d0"]), 79.0])[0]) for s in pier_ss]
    middle_pier_delta = [round(a - b, 2) for a, b in zip(middle_pier_x, TARGET["middle_piers"])]

    # Pass 3 HighRange gallery projections (regression check)
    from .common import N_VEC, U_VEC
    ray_4250 = cam.ray([4250, 670])
    t23 = ((point(0, 23.0) - cam.origin[:2]) @ N_VEC) / (ray_4250[:2] @ N_VEC)
    p23 = cam.origin + t23 * ray_4250
    u23 = float((p23[:2] - point(0, 0)) @ U_VEC)
    t28 = ((point(0, 28.0) - cam.origin[:2]) @ N_VEC) / (ray_4250[:2] @ N_VEC)
    p28 = cam.origin + t28 * ray_4250
    u28 = float((p28[:2] - point(0, 0)) @ U_VEC)
    gallery_proj_x4250 = [
        float(cam.project([*point(u23, 23.0), 107.00])[1]),
        float(cam.project([*point(u28, 28.0), 102.15])[1]),
        float(cam.project([*point(u28, 28.0), 97.90])[1]),
    ]
    far_peak_cap_px = int(np.sum(ids == names.index("P3_HighFarPeakCap"))) if "P3_HighFarPeakCap" in names else 0

    structure = np.array(
        [not s.startswith(("TER_", "P3_Rock", "P3_Ctx_Rock", "P4_ApproachRockBench", "sky")) for s in names]
    )
    return dict(
        landmarks=marks,
        middle_pier_x_projected=middle_pier_x,
        middle_pier_x_delta=middle_pier_delta,
        middle_pitch_340_px=round(float(np.mean(np.diff(middle_pier_x))), 2),
        gallery_x4250_projected=gallery_proj_x4250,
        far_peak_cap_pixels=far_peak_cap_px,
        shaft=placements.spans(data, ids, 100, placements.SHAFT),
        bridge=placements.spans(data, ids, 710, placements.SPAN),
        sky_percent=[
            round(100.0 * float(structure[ids[t:b, left:r]].mean()), 3)
            for left, t, r, b in TARGET["open_sky_boxes"]
        ],
    )


def render_variant(variant="refined"):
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

        ref_npy = base_dir / f"{title}.npy"
        if title not in VIEWS and ref_npy.is_file():
            original = np.load(ref_npy)
            if original.shape == ids.shape:
                new_mask = np.array([n.startswith(("P3_", "P4_", "P2Ctx_")) for n in names])[ids]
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
        print(f"pass4/{variant} {title}", flush=True)


if __name__ == "__main__":
    for v in sys.argv[1:] or ["refined"]:
        render_variant(v)
