"""Pass 2 placement probes on the saved study. Only apply() alters a disposable Blender copy."""

import json

import numpy as np

from .calibrate import BELL, FIT, H, OUT, PICKS, ROUND, SPEC, TALL, W, View
from src.greybox.plate_visibility import raster_faces
from src.verify.plate_camera import PlateCamera

# Pivot on the eastern drum of the round tower. Leave that drum, its parent
# and the spiral doorway fixed. The springings and curtain follow the span.
HINGE = np.array([17.6, 28.5, 0])
C_ANGLE = 6.0
SHAFT = ("STR_TallGrandTower", "STUDY_Skyline_ButtressedTower")
SPAN = ("STR_SkybridgeArch", "STUDY_Skyline_Bridge", "STUDY_Skyline_Curtain")


def apply(scene):
    """Alternative C only. Use a rigid world transform even on local meshes."""
    from mathutils import Matrix

    p = Matrix.Translation(HINGE)
    move = p @ Matrix.Rotation(np.radians(C_ANGLE), 4, "Z") @ p.inverted()
    # The curtain carries two small slate caps, omitted only from raster probes.
    caps = tuple(o.name for o in scene.objects if o.name.startswith("STUDY_Slate_" + SPAN[2]))
    for name in SHAFT + SPAN + caps:
        obj = scene.objects[name]
        obj.matrix_world = move @ obj.matrix_world
        obj.scale = (1, 1, 1)


# Each trial is independent of new roofs and supports. The study mesh combines
# all three lanterns in one object, so split that object's isolated islands.
CLOCK = ("STR_ClockBellTower", "STUDY_Skyline_ClockAndLanterns")
BELL_WING = CLOCK + ("STR_ArchedGalleryWing", "STUDY_Skyline_Gallery", "STR_BellTowerTurret")
EAST_WING = (
    "STR_EastConicalTower",
    "STR_EastSpireTower",
    "STR_EastGothicWing",
    "STUDY_Skyline_EastRange",
)
PAIR = ("STR_RoundGrandTower", "STUDY_Skyline_RoundTower") + SPAN + SHAFT
LANTERNS = "STUDY_Skyline_EastLanterns"
CONE = np.array([88.55, 20, 108.64])
SPIRE = np.array([120.8, 20, 116.14])
VIEWS = {k: View(**v) for k, v in json.loads((SPEC / "cameras.json").read_text()).items()}
LAWN = PlateCamera("below")
AERIAL = PlateCamera("above")
DAYLIGHT = [1005, 140, 1042, 190]
TARGET = PICKS["holdout"]


def trials():
    """Group, pivot, change in pivot XYZ, CCW yaw, horizontal scale."""
    yield "baseline", (), TALL, [0, 0, 0], 0, 1
    for angle in (C_ANGLE, 20, 37.5):
        yield f"pivot_{angle:g}", SHAFT + SPAN, HINGE, [0, 0, 0], angle, 1
    for scale in (346 / 313, 346 / 456):
        yield f"shaft_scale_{scale:.3f}", SHAFT, TALL, [0, 0, 0], 0, scale
    # Shift in plan along the lawn bearing, keeping feet at plateau Z64.
    for label, group, point, dy in [
        ("bell_south", BELL_WING, BELL, -5),
        ("bell_north", BELL_WING, BELL, 5),
        ("pair_south", PAIR, TALL, -5),
        ("pair_north", PAIR, TALL, 25.58),
    ]:
        x, y = (point - LAWN.origin)[:2]
        yield label, group, point, [dy * x / y, dy, 0], 0, 1
    # Exact intersection of the two axis rays in plan.
    a, b = LAWN.ray([1097, 100]), VIEWS["A"].ray(FIT["shaft_axis"])
    t = np.linalg.solve(np.stack([a[:2], -b[:2]], axis=1), (VIEWS["A"].origin - LAWN.origin)[:2])[0]
    shift = LAWN.origin + t * a - TALL
    shift[2] = 0
    yield "pair_crossing", PAIR, TALL, shift, 0, 1
    centre = (CONE + SPIRE) / 2
    yield "east_square", EAST_WING, centre, [0, 0, 0], 17, 1
    # Two possible depth orders for the short cone and left lantern.
    # Solve in plan at fixed mean optical depth and original tower spacing.
    cam = VIEWS["A"]
    r, s = [cam.ray(p) for p in (TARGET["left_cones"][1], TARGET["lantern"])]
    d = (centre - cam.origin) @ cam.axes[2]
    v, u = d * (r - s)[:2], (r + s)[:2]
    length = SPIRE[0] - CONE[0]
    for k in np.roots([u @ u, 2 * v @ u, v @ v - length**2]):
        start, end = cam.origin + r * (d + k), cam.origin + s * (d - k)
        move = (start + end) / 2 - centre
        move[2] = 0
        yaw = np.degrees(np.arctan2(*(end - start)[1::-1]))
        yield f"east_{yaw:+.1f}", EAST_WING, centre, move, yaw, 1


def crop(data, cam, right, bottom):
    """Native top-left subframe. Keep the principal point and pixel scale."""
    r, d, f = cam.axes
    if isinstance(cam, View):
        x, y, focal = W / 2, H / 2, cam.focal
    else:
        (x, y), focal = cam.centre, cam.focal_px
    rows = np.stack(
        [2 * (focal * r + x * f) / right - f, f - 2 * (focal * d + y * f) / bottom, f, f]
    )
    faces, _ = raster_faces(data, np.column_stack([rows, -rows @ cam.origin]), right, bottom)
    return np.r_[data["ids"], -1][faces]


def spans(data, mask, row, names):
    xs = np.where(np.isin(mask[row], np.flatnonzero(np.isin(data["names"], names))))[-1]
    return None if not len(xs) else [int(xs.min()), int(xs.max()), int(np.ptp(xs) + 1)]


def joint(data, height, names):
    """Sample XY overlap in a horizontal cut on a 50 mm grid by signed winding."""
    from .sections import segment_sets

    subset = np.isin(data["names"], names)[data["ids"]]
    cuts = segment_sets(
        dict(
            v=data["v"][:, [2, 0, 1]],
            f=data["f"][subset],
            ids=data["ids"][subset],
            names=data["names"],
        ),
        height,
    )
    a, b = [cuts[name] for name in names]
    lo = np.maximum(a.min((0, 1)), b.min((0, 1)))
    hi = np.minimum(a.max((0, 1)), b.max((0, 1)))
    step = 0.05
    x, y = [np.arange(start + step / 2, end, step) for start, end in zip(lo, hi)]

    def inside(segments):
        p, q = segments.transpose(1, 0, 2)
        i, j = np.where((p[:, 1, None] > y) != (q[:, 1, None] > y))
        dx, dy = (q[i] - p[i]).T
        at = p[i, 0] + dx * (y[j] - p[i, 1]) / dy
        count = np.zeros((len(y), len(x) + 1))
        np.add.at(count, (j, np.searchsorted(x, at)), np.sign(dy))
        return np.cumsum(count[:, :-1], axis=1) != 0

    return round(np.count_nonzero(inside(a) & inside(b)) * step**2, 4)


def probe(data, group, pivot, shift, yaw, scale):
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    transform = np.array([[c * scale, s * scale, 0], [-s * scale, c * scale, 0], [0, 0, 1]])

    def moved(p):
        return (p - pivot) @ transform + pivot + shift

    def point(name, p):
        return moved(np.asarray(p)) if name in group else np.asarray(p)

    ids = data["ids"]
    names = data["names"]
    v = data["v"].copy()
    selected = np.isin(ids, np.flatnonzero(np.isin(names, group)))
    if group in (BELL_WING, EAST_WING):
        rows = np.flatnonzero(ids == names.tolist().index(LANTERNS))
        west = v[data["f"][rows], 0] < 75
        assert np.array_equal(west.any(1), west.all(1))
        selected[rows] = west.all(1) == (group == BELL_WING)
    indices = np.unique(data["f"][selected])
    v[indices] = moved(v[indices])
    data = dict(data, v=v)
    result = dict(group=group, pivot=pivot, delta_xyz=shift, yaw=yaw, scale_xy=scale)
    anchors = {
        "bell": (CLOCK[0], BELL),
        "shaft": (SHAFT[0], TALL),
        "bridge": (SPAN[0], [24.5, 26, 109]),
        "round": (PAIR[0], ROUND),
        "cone": (EAST_WING[0], CONE),
        "spire": (EAST_WING[1], SPIRE),
    }
    result["offsets_m"] = {key: point(n, p) - p for key, (n, p) in anchors.items() if n in group}
    tips = np.array([point(EAST_WING[0], CONE), point(EAST_WING[1], SPIRE)])
    result["contact_m2"] = {
        "gallery_shaft_z70": joint(data, 70, ["STR_ArchedGalleryWing", SHAFT[0]]),
        "round_span_z98": joint(data, 98, [PAIR[0], SPAN[1]]),
        "span_shaft_z98": joint(data, 98, [SPAN[1], SHAFT[0]]),
    }
    for key, cam in VIEWS.items():
        ids = crop(data, cam, 3450, 920)
        tower = spans(data, ids, 100, SHAFT)
        ray = cam.ray(FIT["shaft_axis"])
        axis = point(SHAFT[0], TALL)
        # At fixed v, the vertical-axis intersection has a known optical depth.
        depth = (axis - cam.origin)[:2] @ cam.axes[2, :2] / (ray[:2] @ cam.axes[2, :2])
        axis_x = cam.project([*axis[:2], cam.origin[2] + ray[2] * depth])[0]
        is_structure = np.r_[~np.char.startswith(names, "TER_"), False]
        sky = [100 * is_structure[ids[y:b, x:r]].mean() for x, y, r, b in TARGET["open_sky_boxes"]]
        result[key] = dict(
            axis_dx=round(float(axis_x - FIT["shaft_axis"][0]), 3),
            shaft=tower,
            shaft_dw=None if tower is None else tower[2] - 346,
            lip=spans(data, ids, slice(685, 725), CLOCK),
            lip_delta=cam.project(point(CLOCK[0], BELL)) - [1578, 703],
            sky_occupied_pct=np.round(sky, 3),
            span=spans(data, ids, 710, SPAN),
            east_tip_deltas=cam.project(tips) - [TARGET["left_cones"][1], TARGET["lantern"]],
        )
    ids = crop(data, LAWN, 1683, 300)
    x, y, r, b = DAYLIGHT
    # Last solid above a point in the aperture avoids mistaking sky above
    # a displaced parapet for sky beneath the arch.
    soffit = np.flatnonzero(ids[:161, 1014] != -1)
    result["below"] = dict(
        shaft=spans(data, ids, 100, SHAFT),
        daylight=int(np.count_nonzero(ids[y:b, x:r] == -1)),
        arch_dv=None if not len(soffit) or soffit[-1] == 160 else int(soffit[-1] + 1 - 118),
        dial_delta=LAWN.project(point(CLOCK[0], [65, 10.8, 103])) - [1264, 86],
        eave_deltas=LAWN.project(point(EAST_WING[0], [[88.55, 20, 100], [120.8, 20, 107.07]]))
        - [[1392, 122], [1577, 80]],
    )
    ids = crop(data, AERIAL, 4280, 310)
    result["above_dx"] = []
    for y, x in [(150, 3868), (300, 3850)]:
        span = spans(data, ids, y, SHAFT)
        result["above_dx"].append(None if span is None else span[1] - x)
    return result


def courses():
    """Separate cadence from rigid motion. No assignment to a particular floor.

    Winter tests the same axis as Pass 1. For the lawn use the earlier
    representative south face. Only vertical intervals enter the comparison.
    """
    result = {}
    for key, cam in {**VIEWS, "below": LAWN}.items():
        rear = key != "below"
        x, y = TALL[:2] if rear else (39.7, 20.5)
        picks = FIT["shaft_bands"][0][1:] if rear else [70, 119, 161]
        levels = [134, 120, 106, 92] if rear else [120, 106, 92]
        rows = cam.project([[x, y, z] for z in levels])[:, 1]
        heights = []
        for row in picks:
            ray = cam.ray([0, row])
            t = ([x, y] - cam.origin[:2]) @ cam.axes[2, :2] / (ray[:2] @ cam.axes[2, :2])
            heights.append(cam.origin[2] + t * ray[2])
        result[key] = dict(
            sample_xy=[x, y],
            pick_rows=picks,
            inferred_z=heights,
            inferred_spacing_m=-np.diff(heights),
            current_spacing_px=np.diff(rows),
            interval_delta_px=np.diff(rows) - np.diff(picks),
        )
    return result


def run():
    data = dict(np.load(OUT / "study.npz"))
    report = dict(
        scope="Independent rigid and proportion probes on the original structural snapshot. Only pivot_6 in C.",
        interpretation="Native signed deltas are model minus pick. Spans are first, last and inclusive extent. Null means not visible. Contact is shared section area at 50 mm sampling, not load capacity.",
        targets=dict(
            above_tentative_shaft_right=[[3868, 150], [3850, 300]],
            above_reading_error=10,
            below_shaft=[1050, 1143],
            below_row=100,
            daylight=DAYLIGHT,
            below_arch=[1014, 118],
            below_dial=[1264, 86],
            below_eaves=[[1392, 122], [1577, 80]],
            below_reading_error=3,
            rear_sky_boxes=TARGET["open_sky_boxes"],
            rear_east=[TARGET["left_cones"][1], TARGET["lantern"]],
        ),
        course_spacing=courses(),
        trials={key: probe(data, *args) for key, *args in trials()},
    )
    out = OUT.parent / "layout" / "trials.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2, default=lambda x: np.round(x, 4).tolist()) + "\n")
    print(out)


if __name__ == "__main__":
    run()
