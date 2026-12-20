"""Rear landscape beyond the existing valley. All distances are inferred."""

import bpy
import numpy as np

from study.foliage import _Plant
from study.surfaces import Graph
from .mass import A, FRAME, hit
from .upper.common import ShellBuilder

RANGES = "Rear mountain ranges"

# Left frustum boundary of CAM_REF_BELOW in world XY (origin=(3.88,-202.43),
# outward normal strictly left of u=0), ensuring valley sculpting leaves both
# below.png and above.png 100% untouched while removing the right Rear A wedge.
_BELOW_ORIGIN_XY = np.array([3.8805, -202.4307])
_BELOW_LEFT_NORMAL = np.array([-0.81579, -0.57834])

# Native winter pixels (6356x3256) by depth layer:
#   0: nearer distant-valley wooded foothills (~1040 m)
#   1: mid-slope ridges — distinct shoulder behind HighCone/HighLantern,
#      dropping past eastern needle into the receding wooded valley (~1340 m)
#   2: far skyline — left slope, far saddle beside central shaft (2475..2900),
#      broad massif behind lantern/keep, falling ridge past needle (5035..6356) (~1680 m)
PROFILES = (
    [
        (0, 765),
        (500, 845),
        (1050, 885),
        (1650, 915),
        (2300, 895),
        (2950, 835),
        (3550, 780),
        (4200, 800),
        (4850, 845),
        (5350, 955),
        (5780, 1035),
        (6120, 985),
        (6356, 950),
    ],
    [
        (0, 540),
        (420, 600),
        (840, 670),
        (1250, 730),
        (1680, 750),
        (2150, 680),
        (2560, 525),
        (2760, 450),
        (3000, 510),
        (3280, 465),
        (3520, 248),
        (3660, 198),
        (3820, 222),
        (4020, 270),
        (4220, 336),
        (4440, 398),
        (4680, 462),
        (4920, 530),
        (5140, 610),
        (5380, 700),
        (5620, 760),
        (5860, 770),
        (6100, 725),
        (6356, 688),
    ],
    [
        (0, -88),
        (450, -28),
        (620, 2),
        (880, 148),
        (1160, 278),
        (1450, 338),
        (1850, 292),
        (2180, 228),
        (2475, 226),
        (2545, 239),
        (2630, 162),
        (2715, 98),
        (2815, 34),
        (2915, -6),
        (3250, -50),
        (3800, -64),
        (4400, -54),
        (4850, -28),
        (5040, 4),
        (5200, 50),
        (5360, 102),
        (5520, 148),
        (5680, 194),
        (5840, 248),
        (5990, 294),
        (6110, 307),
        (6240, 319),
        (6356, 310),
    ],
)


def _ease(x):
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def valley_wedge_z(x, y, z):
    """Lower TER_DistantValley's climbing right wedge behind the outshot into a
    receding wooded valley, staying strictly outside below.png and above.png."""
    dist_outside_below = (
        (x - _BELOW_ORIGIN_XY[0]) * _BELOW_LEFT_NORMAL[0]
        + (y - _BELOW_ORIGIN_XY[1]) * _BELOW_LEFT_NORMAL[1]
    )
    mask = _ease((-205.0 - x) / 38.0) * _ease((dist_outside_below - 6.0) / 26.0)
    undul = 3.8 * np.sin(0.022 * x + 0.031 * y) + 2.4 * np.cos(
        0.041 * x - 0.027 * y + 0.8
    )
    valley_cap = (
        26.0
        + 10.0 * _ease((y - 95.0) / 80.0)
        + 5.0 * _ease((-370.0 - x) / 110.0)
        + undul
    )
    return np.where(z > valley_cap, z - mask * (z - valley_cap), z)


def sculpt_valley_wedge(scene):
    """Apply the receding right-valley sculpt to TER_DistantValley in place."""
    valley = scene.objects.get("TER_DistantValley")
    if valley is None:
        return
    mw = valley.matrix_world
    local = mw.inverted()
    verts = valley.data.vertices
    world_vecs = [mw @ v.co for v in verts]
    world = np.array([(p.x, p.y, p.z) for p in world_vecs], dtype=float)
    z_new = valley_wedge_z(world[:, 0], world[:, 1], world[:, 2])
    changed = np.where(np.abs(z_new - world[:, 2]) > 1e-4)[0]
    for idx in changed:
        p = world_vecs[idx].copy()
        p.z = float(z_new[idx])
        verts[idx].co = local @ p
    if len(changed):
        valley.data.update()


def _relief():
    rng = np.random.default_rng(4608)
    # Wide azimuthal & radial extent with smooth underground edge tapers so A, B,
    # wing, low, lower, below, and above never see an exposed edge or vertical end cap.
    angle = np.linspace(-1.75, 2.75, 1351)
    radius = np.linspace(820.0, 1950.0, 105)[:, None]
    plane = A.origin[:2] + radius[..., None] * (
        np.column_stack((np.sin(angle), np.cos(angle))) @ FRAME
    )
    z = np.full(plane.shape[:2], -26.0)
    end_fade = _ease((angle + 1.75) / 0.35) * _ease((2.75 - angle) / 0.35)
    rad_fade = _ease((radius - 820.0) / 130.0) * _ease((1950.0 - radius) / 130.0)
    right_calm = _ease((angle - 0.62) / 0.55)
    left_calm = _ease((-0.62 - angle) / 0.55)

    for idx, (profile, distance, rough, spur_amp) in enumerate(
        zip(PROFILES, (1040.0, 1340.0, 1680.0), (1.0, 0.68, 0.16), (42.0, 54.0, 46.0))
    ):
        bearings, heights = [], []
        for u, v in profile:
            s, d, h = hit(u, v, distance)
            bearings.append(np.arctan2(s, d))
            heights.append((h - A.origin[2]) * np.cos(bearings[-1]) / distance)
        # Bend each watershed organically with multi-frequency spurs and cross-valleys.
        divide = (
            distance
            + spur_amp * np.sin(angle * 8.5 + distance * 0.017)
            + 0.48 * spur_amp * np.cos(angle * 21.0 - distance * 0.029)
            + 0.22 * spur_amp * np.sin(angle * 43.0 + 1.3 * idx)
        )
        peak = A.origin[2] + divide * np.interp(angle, bearings, heights)
        # Beyond A's frame edges, settle smoothly into gentle rolling distant hills
        # (keeping wing.png continuous and below.png sky above row 190 100% clear).
        wing_base = (48.0, 64.0, 82.0)[idx]
        wing_target = (
            wing_base
            + 14.0 * np.sin(5.2 * angle + idx * 1.7)
            + 8.0 * np.cos(11.3 * angle)
        )
        peak = peak * (1.0 - right_calm) + wing_target * right_calm
        peak = peak * (1.0 - left_calm) + (wing_target + 22.0) * left_calm
        for count, scale in ((44, 9.5), (128, 4.6), (340, 2.0), (720, 0.9)):
            peak += rough * np.interp(
                angle,
                np.linspace(angle[0], angle[-1], count),
                rng.uniform(-scale, scale, count),
            )
        # Round the crest while carving diagonal ribs and gullies on the flanks
        # to break smooth uniform bands without jagged teeth on the far skyline.
        run = (radius - divide) / (155.0 + 25.0 * idx)
        flank = np.sqrt(run**2 + 0.022) - np.sqrt(0.022)
        rib = (
            np.sin(angle * 29.0 + radius * 0.0085 + idx)
            + 0.65 * np.cos(angle * 53.0 - radius * 0.012)
            + 0.40 * np.sin(angle * 97.0 + radius * 0.018)
        )
        gully = (
            (10.0 if idx < 2 else 6.0)
            * rib
            * np.minimum(1.0, 3.2 * flank)
            * _ease((1.3 - flank) / 0.8)
        )
        relief = rng.normal(0.0, 2.0, run.shape) * np.minimum(1.0, 4.5 * flank)
        layer_z = peak - flank * (peak + 32.0) + gully + relief
        layer_z = -26.0 + (layer_z + 26.0) * end_fade * rad_fade
        z = np.maximum(z, layer_z)
    return np.dstack((plane, z))


def _hillside(leaves=False):
    # The study air volume stops before these slopes. Blend toward the
    # overcast sky for camera rays only, preserving illumination elsewhere.
    mat = bpy.data.materials.new(
        "Study • Outer woodland" if leaves else "Study • Outer valley"
    )
    g = Graph(mat)
    geo = g.node("NewGeometry", -5)
    pos = geo.outputs["Position"]
    stand = g.noise(pos, 0.025)
    tint = g.mix(
        g.spread(stand, 0.30, 0.7), (0.041, 0.079, 0.062, 1), (0.18, 0.235, 0.16, 1)
    )
    if leaves:
        source = bpy.data.materials["STUDY_Foliage_Evergreen_Spray"]
        atlas = next(n.image for n in source.node_tree.nodes if n.type == "TEX_IMAGE")
        tex = g.node("TexImage", -4, image=atlas)
        channels = g.node("SeparateColor", -3)
        g.link(channels, 0, tex.outputs[0])
        g.link(g.bsdf, "Alpha", channels.outputs[0])
        tint = g.mix(0.72, tint, channels.outputs[1], mode="MULTIPLY")
    else:
        g.bump(g.noise(pos, 0.26), 1.7)
    g.finish(tint, 0.95)
    light = g.node("LightPath", -4)
    depth = g.spread(g.node("CameraData", -4).outputs["View Distance"], 350, 1780)
    air = g.mix(depth, (0.19, 0.24, 0.27, 1), (0.64, 0.68, 0.72, 1))
    g.link(g.bsdf, "Emission Color", air)
    g.link(
        g.bsdf,
        "Emission Strength",
        g.scalar("MULTIPLY", depth, light.outputs["Is Camera Ray"]),
    )
    return mat


def _wood(group, name, points, height, mat, rng):
    """Layer irregular boughs around a leader. Use the packed oak and yew masks."""
    plant = _Plant(group, name, rng, {1: mat, 4: mat}, [], twigs=True)
    fir = rng.random(len(points)) < 0.56
    for step in range(16):
        t = (step + rng.random(len(points))) / 16
        phase = rng.uniform(0, 2 * np.pi, len(points))
        spread = np.where(fir, 0.42 - 0.32 * t, 0.42 * np.sin(np.pi * t) ** 0.6)
        start = points.copy()
        start[:, 2] += height * (0.72 * t - 0.03)
        axis = np.column_stack(
            (spread * np.cos(phase), spread * np.sin(phase), 0.11 + 0.24 * t)
        )
        plant.spray(
            start,
            height * np.linalg.norm(axis, axis=1),
            np.where(fir, 1, 4),
            1.13,
            axis,
        )
    plant.finish()


def build_bare(group):
    """Build only the bare distant mountain relief mesh (`RANGES`) into `group`."""
    rows = _relief()
    if RANGES in bpy.data.objects:
        return rows
    b = ShellBuilder()
    b.grid_solid("Ranges", rows, base_z=-65)
    vertices, faces = b.parts["Ranges"]
    mesh = bpy.data.meshes.new(RANGES)
    mesh.from_pydata(vertices.tolist(), [], faces)
    mesh.materials.append(_hillside())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.update()
    group.objects.link(bpy.data.objects.new(mesh.name, mesh))
    return rows


def build(group):
    rows = build_bare(group)

    # Scatter irregular woodland over the actual triangulation of the near and
    # mid mountain flanks. Vary treeline height and stand clearings so the slopes
    # read as receding wooded valleys rather than uniform horizontal tree bands,
    # and keep crowns seated inside the slope with zero floating ridge cards.
    rng = np.random.default_rng(4286)
    mat = _hillside(leaves=True)
    # Local crest heights per azimuth column for keeping crowns off exposed tips.
    col_max_z = rows.max(axis=0)[:, 2]
    for j, (k_lo, k_hi, count, prob_scale, h_lo, h_hi) in enumerate(
        (
            (7, 24, 17000, 1.00, 6.0, 16.5),
            (26, 51, 16000, 0.48, 5.5, 14.5),
        )
    ):
        i = rng.integers(220, 860, count)
        k = rng.integers(k_lo, k_hi, count)
        u, v = rng.random((2, count, 1))
        origin = rows[k, i]
        along = np.where(u > v, rows[k, i + 1], rows[k + 1, i])
        points = (
            origin
            + abs(u - v) * (along - origin)
            + np.minimum(u, v) * (rows[k + 1, i + 1] - origin)
        )
        x, y, z = points.T
        # Multi-scale stand/clearing modulation breaks uniform horizontal stripes.
        stand = (
            0.55
            + 0.32 * np.sin(x / 52.0 + y / 71.0)
            + 0.24 * np.cos(x / 23.0 - y / 31.0 + 1.1 * j)
            + 0.18 * np.sin(x / 11.0 + y / 17.0)
        )
        # Keep upper exposed snow/mist crests clear of isolated silhouettes;
        # allow taller wooded tongues up sheltered gullies.
        gully_boost = 18.0 * np.sin(i * 0.045 + 1.4 * j) + 9.0 * np.cos(i * 0.11)
        treeline = (210.0 if j == 0 else 235.0) + gully_boost
        crest_margin = (col_max_z[i] - z) > (8.0 if j == 0 else 14.0)
        keep = (
            (z > 12.0)
            & (z < treeline)
            & crest_margin
            & (stand > 0.26)
            & (rng.random(count) < np.clip(stand, 0.0, 1.0) * prob_scale)
        )
        points = points[keep]
        points[:, 2] -= 0.85
        _wood(group, f"Mountain{j}", points, rng.uniform(h_lo, h_hi, len(points)), mat, rng)
