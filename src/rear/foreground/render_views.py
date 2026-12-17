"""Full-resolution shaded renders, depth-tested cyan overlays and metrics for Pass 5."""

import json
import sys
import numpy as np
from PIL import Image, ImageFilter

from src.greybox.plate_visibility import raster_faces, visible_edges
from src.verify.plate_camera import PlateCamera
from ..calibrate import H, PICKS, View, W
from .. import placements
from ..upper import terrain as p3_terrain
from ..approach import road as p4_road
from ..approach.common import P4_DATUMS
from .common import DEST, P5_DATUMS, ROOT, VIEWS, point, xy
from . import descent

TARGET = PICKS["holdout"]


def look(p, q, lens=24.0):
    delta = np.subtract(q, p)
    bearing = float(np.degrees(np.arctan2(-delta[0], -delta[1])))
    pitch = float(np.degrees(np.arctan2(-delta[2], np.linalg.norm(delta[:2]))))
    return View(p, bearing, pitch, lens)


def views(variant="revision"):
    """All Pass 5 evaluation views: 2 frozen rear, 2 locked originals, 2 aerial, 4 close, 6 eye-level."""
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

    # Elevated oblique aerials showing the unified Pass 3 + Pass 4 + Pass 5 rear exterior
    yield (
        "aerial_ne",
        look([128.0, 224.0, 128.0], [44.0, 134.0, 62.0], 25.0),
        1800,
        1012,
        None,
    )
    yield (
        "aerial_descent",
        look([72.0, 258.0, 108.0], [18.0, 178.0, 52.0], 26.0),
        1800,
        1012,
        None,
    )

    # Close architectural views of Pass 5 enclosure joints & descent masonry
    yield (
        "close_drum_wall",
        look([110.0, 166.0, 78.0], [78.0, 128.0, 64.0], 32.0),
        1600,
        1000,
        None,
    )
    yield (
        "close_clusters",
        look([92.0, 186.0, 78.0], [60.0, 144.0, 64.0], 32.0),
        1600,
        1000,
        None,
    )
    yield (
        "close_retaining_arcade",
        look([52.0, 198.0, 74.0], [20.0, 154.0, 58.0], 34.0),
        1600,
        1000,
        None,
    )
    yield (
        "close_lower_steps",
        look([34.0, 240.0, 66.0], [8.0, 195.0, 47.0], 30.0),
        1600,
        1000,
        None,
    )

    from ..geometry.steps import UPPER_FLIGHT

    x, d, z = UPPER_FLIGHT[-1]
    yield (
        "lantern_stair",
        look([*xy(x, d), z + 1.65], [*xy(33, 206), 65.3], 19.0),
        1589,
        965,
        None,
    )
    yield (
        "terrace_plan",
        look([*xy(45, 163), 126], [*xy(45, 199), 67], 29.5),
        1589,
        965,
        None,
    )

    # 1.65 m eye-level inspections
    # 1. Foreground enclosure seen from outer rock approach looking up at Drum, FrontWall, ChimneyGable & Projection
    # Highest face hit by a downward ray through this station after the relief revision.
    ground = 53.4615
    yield (
        "enclosure_front",
        look([*xy(-22.0, 152.0), ground + 1.65], [*xy(-18.0, 172.0), 63.0], 22.0),
        1589,
        814,
        None,
    )
    # 2. Inside the resolved ~1.8 m walk between FrontWall (left) and ChimneyGable (right) at Z=50.0 m
    yield (
        "enclosure_walk",
        look([*xy(-24.0, 171.05), 51.65], [*xy(-6.0, 170.5), 57.0], 20.0),
        1589,
        814,
        None,
    )
    # 3. Top landing of LowerSteps looking down the 28-step descent (both directions required by rear_study.md)
    lp0, lp1 = descent.LOWER_FLIGHT[0], descent.LOWER_FLIGHT[-1]
    yield (
        "lower_descent_down",
        look([*xy(*lp0[:2]), lp0[2] + 1.65], [*xy(*lp1[:2]), lp1[2] + 0.5], 21.0),
        1589,
        814,
        None,
    )
    # 4. Foot of LowerSteps looking back up the stone-parapeted flights toward LowerShelf & Pass 3 HighBlock
    yield (
        "lower_descent_up",
        look([*xy(*lp1[:2]), lp1[2] + 1.65], [*xy(*lp0[:2]), lp0[2] + 4.5], 21.0),
        1589,
        814,
        None,
    )
    # 5. Along LowerShelf terrace looking toward LowerSteps & the buttressed retaining parapet
    yield (
        "lower_shelf_eye",
        look([*xy(110.0, 173.2), 50.55], [*xy(82.0, 172.5), 52.0], 21.0),
        1589,
        814,
        None,
    )
    # 6. Pass 4 road bend regression check
    r_bend = p4_road.ROAD_CENTRELINE[41]
    r_arr = p4_road.ROAD_CENTRELINE[-1]
    yield (
        "road_bend",
        look(
            [*xy(r_bend[0], r_bend[1]), r_bend[2] + 1.65],
            [*xy(r_arr[0], r_arr[1]), r_arr[2] + 4.0],
            20.0,
        ),
        1589,
        814,
        None,
    )


def _face_colors(data):
    """Readable architectural role shading across existing campus and Pass 3/4/5 shells."""
    names = list(data["names"])
    mat_names = list(data["mat_names"]) if "mat_names" in data else []
    tri_mats = data["tri_mats"] if "tri_mats" in data else None
    ids = data["ids"]

    obj_rgb = np.zeros((len(names), 3), dtype=np.uint8)
    for i, n in enumerate(names):
        if n.startswith(("TER_", "P3_Rock", "P4_ApproachRockBench", "P5_Rock")):
            obj_rgb[i] = [152, 168, 158]
        elif n.startswith("P2Ctx_"):
            obj_rgb[i] = [194, 152, 118]
        elif n.startswith(("P3_", "P4_", "P5_")):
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
        is_arch = np.array([n.startswith(("P3_", "P4_", "P5_")) for n in names])[ids]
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
        if not name.startswith(
            ("STR_", "STUDY_", "P3_", "P4_", "P5_", "P2Ctx_", "TER_")
        ):
            continue
        pts = data["v"][data["f"][s0:s1].ravel()]
        if np.any((pts - cam.origin) @ cam.axes[2] <= 0):
            index[name] = {
                "pixels": int(count[i]),
                "frame": "crosses camera plane or behind",
            }
            continue
        uv = cam.project(pts)
        a, b = np.floor(uv.min(0)).astype(int)
        c, d = np.ceil(uv.max(0)).astype(int)
        bounds = None
        if count[i]:
            x0, y0 = max(a, 0), max(b, 0)
            y, x = np.where(ids[y0 : d + 1, x0 : c + 1] == i)
            bounds = [
                int(x.min() + x0),
                int(y.min() + y0),
                int(x.max() + x0),
                int(y.max() + y0),
            ]
        index[name] = dict(
            projected=[int(a), int(b), int(c), int(d)],
            visible=bounds,
            pixels=int(count[i]),
        )
    return index


def winter_metrics(data, cam, ids, variant="revision"):
    names = list(data["names"]) + ["sky"]

    def sample(uv):
        x, y = np.rint(uv).astype(int)
        return names[ids[y, x]] if 0 <= x < W and 0 <= y < H else "outside"

    def mark(pt, pick):
        p = cam.project(pt)
        return dict(uv=p, delta=p - pick, at_pick=sample(pick), at_projection=sample(p))

    cap_picks = {
        # Pass 4 & 3 regression guards
        "P4_WestConeCap": TARGET["left_cones"][0],
        "P4_InnerConeCap": TARGET["left_cones"][1],
        "P4_LeftLanternCap": TARGET["lantern"],
        "P4_MiddleSpireCap": TARGET["middle_tip"],
        "P3_HighConeCap": TARGET["right_cone"],
        "P3_HighFarPeakCap": TARGET["distant_tip"],
        "P3_HighLanternCap": TARGET["projecting_lantern"],
        "P3_HighNeedleCap": TARGET["right_needle"],
        # Pass 5 projection peak
        "P5_ProjectionCap": [3015, 1755],
    }
    marks = {}
    for obj_name, pick in cap_picks.items():
        if obj_name not in names:
            continue
        vs = data["v"][np.unique(data["f"][data["ids"] == names.index(obj_name)])]
        top = vs[vs[:, 2] == vs[:, 2].max()]
        marks[obj_name] = mark(top.mean(0), pick)

    # Pass 5 enclosure & descent landmarks
    extra = [
        (
            "drum_crown",
            [*xy(P5_DATUMS["drum_s"], P5_DATUMS["drum_d"]), P5_DATUMS["drum_crown_z"]],
            TARGET["drum"],
        ),
        (
            "chimney_gable_apex",
            [
                *xy(-17.50, P5_DATUMS["chimney_gable_d0"]),
                P5_DATUMS["chimney_gable_ridge_z"],
            ],
            TARGET["gable"],
        ),
        (
            "chimney_cap",
            [
                *xy(-17.50, P5_DATUMS["chimney_gable_d0"] + 0.32),
                P5_DATUMS["chimney_cap_z"],
            ],
            [2680, 1530],
        ),
        ("cluster0", [*xy(-4.72, 173.50), 71.45], TARGET["turrets"][0]),
        ("cluster3", [*xy(7.96, 171.50), 71.40], TARGET["turrets"][1]),
        (
            "lower_steps_top",
            [*xy(*descent.LOWER_FLIGHT[0, :2]), descent.LOWER_FLIGHT[0, 2]],
            [5510, 2245],
        ),
        (
            "lower_steps_foot",
            [*xy(*descent.LOWER_FLIGHT[-1, :2]), descent.LOWER_FLIGHT[-1, 2]],
            [5030, 2460],
        ),
        # Pass 3 upper stair & bends regression guard
        (
            "head",
            [*xy(*p3_terrain.UPPER_FLIGHT[0, :2]), p3_terrain.UPPER_FLIGHT[0, 2]],
            TARGET["stairs"][0],
        ),
        ("bend1", [*xy(49.0, 204.0), 73.6], TARGET["bends"][0]),
        ("bend2", [*xy(74.8, 204.0), 71.2], TARGET["bends"][1]),
    ]
    from ..geometry.enclosure import CAP, GABLE, GATE, YAW
    from ..geometry import banks, steps, curtain

    angle = np.radians(YAW)

    def corner(u, v):
        return (
            *xy(
                GATE[0] + u * np.cos(angle) - v * np.sin(angle),
                GATE[1] + u * np.sin(angle) + v * np.cos(angle),
            ),
            71.14,
        )

    positions = {
        "head": (*xy(*steps.UPPER_FLIGHT[0, :2]), steps.UPPER_FLIGHT[0, 2]),
        "bend1": (*xy(*banks.CORNER[4][:2]), banks.CORNER[4][2]),
        "bend2": (*xy(*curtain.CORNER), 71.9),
        "chimney_cap": (*xy(*CAP[:2]), CAP[2]),
        "chimney_gable_apex": (*xy(*GABLE[:2]), GABLE[2]),
        "cluster0": corner(0, 9.6),
        "cluster3": corner(9.2, 0),
    }
    extra = [(key, positions.get(key, pt), pick) for key, pt, pick in extra]
    for label_k, pt, pick in extra:
        marks[label_k] = mark(pt, pick)

    # Pass 4 7-bay pier regression check
    pier_ss = [
        P4_DATUMS["middle_pier0_s"] + k * P4_DATUMS["middle_bay_pitch"]
        for k in range(8)
    ]
    middle_pier_x = [
        float(cam.project([*xy(s, P4_DATUMS["middle_d0"]), 79.0])[0]) for s in pier_ss
    ]
    middle_pier_delta = [
        round(a - b, 2) for a, b in zip(middle_pier_x, TARGET["middle_piers"])
    ]

    # Pass 3 HighRange gallery regression check
    from .common import N_VEC, U_VEC

    ray_4250 = cam.ray([4250, 670])
    from ..geometry.ranges import station, SKEW, RIDGE

    normal = N_VEC - SKEW * U_VEC
    ridge = RIDGE

    def row_at(n, z):
        offset = point(0, station(0, n)) - cam.origin[:2]
        t = (offset @ normal) / (ray_4250[:2] @ normal)
        xy_at_row = cam.origin[:2] + t * ray_4250[:2]
        return float(cam.project([*xy_at_row, z])[1])

    gallery_proj_x4250 = [row_at(23, ridge), row_at(28, 102.15), row_at(28, 97.90)]
    far_peak_cap_px = (
        int(np.sum(ids == names.index("P3_HighFarPeakCap")))
        if "P3_HighFarPeakCap" in names
        else 0
    )

    structure = np.array(
        [
            not s.startswith(
                ("TER_", "P3_Rock", "P4_ApproachRockBench", "P5_Rock", "sky")
            )
            for s in names
        ]
    )
    return dict(
        landmarks=marks,
        middle_pier_x_delta=middle_pier_delta,
        gallery_x4250_projected=gallery_proj_x4250,
        far_peak_cap_pixels=far_peak_cap_px,
        shaft=placements.spans(data, ids, 100, placements.SHAFT),
        bridge=placements.spans(data, ids, 710, placements.SPAN),
        sky_percent=[
            round(100.0 * float(structure[ids[t:b, left:r]].mean()), 3)
            for left, t, r, b in TARGET["open_sky_boxes"]
        ],
    )


def render_variant(variant="revision"):
    out = DEST / variant
    data = dict(np.load(out / "scene.npz"))
    names = list(data["names"]) + ["sky"]
    base = dict(np.load(ROOT / "build/study/rear/study.npz"))
    base_names = list(base["names"]) + ["sky"]
    for title, cam, w, h, plate in views(variant):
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
                mask=(
                    mask.filter(ImageFilter.MaxFilter(3)) if w > 2000 else mask
                ).point(lambda p: p * 0.88),
            )
            im.save(out / f"{title}_edges.jpg", quality=91, subsampling=0)
            if title in VIEWS:
                report.update(winter_metrics(data, cam, ids, variant))

        if title in ("above", "below"):
            base_edges, original, _ = visible_edges(
                base, cam.clip(), w, h, with_depth=True
            )
            Image.fromarray(base_edges.astype(np.uint8) * 255).save(
                out / f"campus_{title}_mask.png"
            )
            if original.shape == ids.shape:
                new_mask = np.array(
                    [n.startswith(("P3_", "P4_", "P5_", "P2Ctx_")) for n in names]
                )[ids]
                counts = np.bincount(original[new_mask] + 1, minlength=len(base_names))
                report["replaced_by_additions"] = {
                    base_names[i - 1]: int(n) for i, n in enumerate(counts) if n
                }
                if title == "below":
                    report["new_sky_loss_total"] = int(
                        ((original < 0) & (ids >= 0)).sum()
                    )
                    report["bridge_daylight"] = int(
                        np.sum(ids[140:190, 1005:1042] == -1)
                    )
                    report["new_sky_loss_above_v190"] = int(
                        ((original[:190] < 0) & (ids[:190] >= 0)).sum()
                    )
                if title == "above":
                    crown_ok = True
                    for x, y in [(279, 462), (516, 462), (308, 694), (541, 694)]:
                        ring = np.s_[y - 12 : y + 13, x - 12 : x + 13]
                        if not np.array_equal(
                            np.array(base_names)[original[ring]],
                            np.array(names)[ids[ring]],
                        ):
                            crown_ok = False
                    report["four_aerial_crowns_identical"] = crown_ok
                    assert crown_ok, (
                        "One of the four measured aerial arcade crowns changed!"
                    )

        shade_render(data, cam, depth, edges).save(
            out / f"{title}.jpg", quality=92, subsampling=0
        )
        (out / f"{title}.json").write_text(
            json.dumps(
                report, indent=2, default=lambda a: np.asarray(a).round(4).tolist()
            )
            + "\n"
        )
        print(f"pass5/{variant} {title}", flush=True)


if __name__ == "__main__":
    for v in sys.argv[1:] or ["refined"]:
        render_variant(v)
