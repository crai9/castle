"""Supporting terrain, foundations, retaining walls, crag outcrops, and upper stair.

Supports two ground configurations for direct Pass 3 comparison:
- ground_mode="altA": Pass 3 architecture over Alternative A's provisional supporting ground
  (slab to Y=66, deep arcade footing Z=-9, Pass 2's broad rock shelf).
- ground_mode="refined": Alternative B's foundation & plateau strategy (eastern slab
  shortened 14 m to Y=52, garden arcade footing shortened 65 m to Z=56) combined with
  sculpted northern hillside rock formations, crag outcrops beneath HighBlock, buttressed
  retaining bends matching winter (4364, 1465) & (4977, 1523), graded intermediate terrace
  between the garden arcade and high range, and an improved upper stair landing.
"""

import numpy as np

from .. import shelves
from .common import (
    DATUMS,
    GALLERY_ANGLE,
    MAT_CRAG,
    MAT_DARK,
    MAT_PAVING,
    MAT_RETAINING,
    MAT_ROCK,
    MAT_TRIM,
    MAT_WALL,
    VIEW_ANGLE,
    point,
    rect_ring,
    xy,
)

GROUP = "Terrain"


def _steps(top, foot, counts, rise, landing=3.2, end=3.2):
    """Cross section from upper to lower landing with explicit nosings."""
    top = np.asarray(top, float)
    delta = np.asarray(foot) - top[:2]
    line = delta / np.linalg.norm(delta)
    tread = (np.linalg.norm(delta) - (len(counts) - 1) * landing) / sum(counts)
    assert tread >= 0.30 and 0 < rise <= 0.19, (tread, rise)
    z = top[2]
    spans = [(-end, 0.0, z)]
    pos = 0.0
    for i, count in enumerate(counts):
        if i:
            spans.append((pos, pos + landing, z))
            pos += landing
        for _ in range(count):
            z -= rise
            spans.append((pos, pos + tread, z))
            pos += tread
    spans.append((pos, pos + end, z))
    centres = [[*(top[:2] + line * ((a + b) / 2.0)), z] for a, b, z in spans]
    return np.array(centres), spans, tread


# Improved upper flight: compact rectangular lantern shaft (N=32.7, 8.6x8.2 m at Z=64)
# allows D=209.5 with >= 2.17 m clear landing distance (more than double Alt A's 0.95 m)
# and reduces the winter stair-head discrepancy from 35 px to ~33 px without violating Z=64.
# Two flights of 21 rises at 180 mm (Z=64.00 -> 56.44), ~344 mm treads, 3.4 m width.
UPPER_FLIGHT, UPPER_PROFILE, UPPER_TREAD = _steps(
    [31.80, 209.50, 64.00], [29.41, 192.00], [21, 21], 0.18, landing=3.2, end=3.2
)


def _stair_solid(b, name, centres, spans, base_z, width=3.4, mat=MAT_PAVING):
    axis = centres[-1, :2] - centres[0, :2]
    axis /= np.linalg.norm(axis)
    side = np.array([-axis[1], axis[0]]) * width / 2.0
    origin = centres[0, :2] - axis * spans[0][0] / 2.0
    profile = [(spans[0][0], base_z)]
    for a, c, z in spans:
        if not np.isclose(profile[-1][1], z):
            profile.append((a, z))
        profile.append((c, z))
    profile.append((spans[-1][1], base_z))
    verts = [
        (*xy(*(origin + axis * p + sign * side)), z)
        for sign in (-1.0, 1.0)
        for p, z in profile
    ]
    n = len(profile)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    b.solid(name, verts, faces, mat=mat, group=GROUP)


def _stair_cheeks(b, centres, spans, base_z, width=3.4, cheek_w=0.48, parapet_h=0.92):
    """Add architectural stone cheek walls / parapets flanking both sides of the upper stair."""
    axis = centres[-1, :2] - centres[0, :2]
    axis /= np.linalg.norm(axis)
    normal = np.array([-axis[1], axis[0]])
    origin = centres[0, :2] - axis * spans[0][0] / 2.0
    # Smooth raked profile along upper landing, first flight, mid landing, second flight, foot
    s_top = spans[0][0]
    s_f1_start = spans[1][0]
    s_mid_a = spans[22][0]
    s_mid_b = spans[22][1]
    s_f2_end = spans[-2][1]
    s_foot = spans[-1][1]
    z_top = spans[0][2]
    z_mid = spans[22][2]
    z_bot = spans[-1][2]
    pts_pz = [
        (s_top, base_z),
        (s_top, z_top + parapet_h),
        (s_f1_start, z_top + parapet_h),
        (s_mid_a, z_mid + parapet_h),
        (s_mid_b, z_mid + parapet_h),
        (s_f2_end, z_bot + parapet_h),
        (s_foot, z_bot + parapet_h),
        (s_foot, base_z),
    ]
    for side_name, sign in (("L", -1.0), ("R", 1.0)):
        in_off = sign * (width / 2.0)
        out_off = sign * (width / 2.0 + cheek_w)
        verts = [
            (*xy(*(origin + axis * p + normal * off)), z)
            for off in (in_off, out_off)
            for p, z in pts_pz
        ]
        n = len(pts_pz)
        faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, j + n, i + n))
        b.solid(f"TerraceSteps_Cheek_{side_name}", verts, faces, mat=MAT_TRIM, group=GROUP)


def _wall_seg(b, name, p, q, base_z, top_z, width=1.8, mat=MAT_RETAINING):
    a, c = xy(*p), xy(*q)
    yaw = float(np.degrees(np.arctan2(*(c - a)[::-1])))
    b.box(name, *((a + c) / 2.0), float(np.linalg.norm(c - a)) + 0.35, width, base_z, top_z, yaw, mat=mat, group=GROUP)
    # Stone coping cap
    b.box(
        name + "_Coping",
        *((a + c) / 2.0),
        float(np.linalg.norm(c - a)) + 0.45,
        width + 0.24,
        top_z,
        top_z + 0.26,
        yaw,
        mat=MAT_TRIM,
        group=GROUP,
    )


def _rock_hill_refined(b):
    """Sculpted northern hillside formation replacing Pass 2's flat broad tabletop.

    Preserves solid support beneath all campus structures, the intermediate courtyard
    (N=6.35..18), the high range, the right-hand block, and Pass 2 context shelves,
    while sculpting natural rock slopes, crag shoulders under HighBlock, and clean
    terrain transitions into TER_MainCliffCampus and TER_DistantValley.
    """
    # Shortened eastern slab shoulder (Y=52, matching Alt B's cut)
    b.loft(
        "RockSlabShoulder",
        [(-11, 32, -9), (147, 32, -9), (147, 74, -9), (-11, 74, -9)],
        [(-4, 42, 58), (132, 42, 58), (132, 52, 58), (-4, 52, 58)],
        mat=MAT_ROCK,
        group=GROUP,
    )

    # Refined elevation grid in Camera A (S, D) frame:
    # - Sculpted natural crag rise under HighBlock (S=50..102, D=206..226 -> Z=64..71)
    # - Steeper natural drop-off outside building footprints (no artificial flat plateau!)
    # - Clean Z=64 terrace under HighRange, HighLantern, HighCone, intermediate slot, and middle context
    # - Clean Z=50 shelf under Pass 2 foreground context (S=-41..14, D=161..194)
    # fmt: off
    stations = [-118, -103, -90, -82, -70, -58, -48, -41, -23, -6, 14, 21, 25, 36, 48, 65, 80, 91, 101, 113, 122]
    rows = [
        (86,  [-7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7]),
        (118, [-7, 17, 32, 42, 40, 32,  1,  5,  8, 20, 21, 20, 18, 15, 19, 26, 32, 37, 41, 43, 45]),
        (135, [ 1, 31, 48, 54, 54, 49, 16, 17, 29, 31, 31, 25, 23, 24, 27, 32, 36, 39, 41, 47, 48]),
        (151, [ 1, 24, 46, 51, 56, 54, 19, 36, 39, 44, 42, 38, 31, 31, 33, 37, 40, 41, 43, 47, 48]),
        (161, [ 5, 19, 46, 51, 54, 55, 28, 50, 50, 50, 50, 50, 36, 38, 41, 41, 44, 45, 45, 46, 46]),
        (175, [12, 29, 50, 58, 59, 47, 34, 50, 50, 50, 50, 50, 42, 43, 46, 46, 48, 48, 47, 45, 39]),
        (188, [19, 44, 59, 61, 61, 53, 39, 50, 50, 50, 50, 50, 53, 54, 54, 56, 55, 51, 47, 42, 34]),
        (194, [22, 52, 61, 62, 62, 57, 43, 50, 50, 50, 50, 50, 54, 55, 56, 58, 57, 55, 49, 41, 31]),
        (201, [32, 56, 62, 64, 64, 60, 54, 53, 55, 57, 54, 53, 55, 56, 60, 62, 62, 58, 50, 38, 28]),
        (207, [44, 59, 64, 64, 64, 62, 58, 56, 58, 58, 59, 59, 58, 60, 64, 67, 68, 65, 53, 38, 26]),
        (212, [51, 60, 64, 64, 64, 64, 60, 58, 60, 60, 61, 62, 64, 64, 64, 68, 69, 66, 55, 40, 27]),
        (219, [56, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 66, 67, 65, 56, 42, 24]),
        (234, [56, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 50, 30, 14]),
        (250, [51, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 62, 42, 18,  4]),
        (264, [37, 51, 54, 56, 59, 61, 64, 64, 64, 64, 64, 64, 64, 64, 64, 50, 40, 32, 18,  4, -5]),
        (277, [24, 32, 41, 48, 50, 53, 57, 64, 64, 64, 64, 64, 60, 52, 34, 24, 18, 12,  6, -4, -7]),
        (290, [ 1, 12, 26, 27, 33, 42, 48, 51, 52, 55, 52, 46, 40, 32, 22, 12,  6,  1, -4, -7, -8]),
    ]
    # fmt: on
    world_rows = [
        [(*xy(s, d), z) for s, z in zip(stations, levels, strict=True)]
        for d, levels in rows
    ]
    b.grid_solid("RockHill", world_rows, base_z=-9.0, mat=MAT_ROCK, group=GROUP)

    # Sculpted stratified rock crag outcrops beneath HighBlock, its lower outshot, and the retaining walls
    # Built as irregular multi-faceted rock strata formations (not rectangular plinths).
    def _crag_spur(cname, cu, cn, rx, ry, z_bed, z_mid, z_peak, yaw_off=0.0):
        cx, cy = point(cu, cn)
        angles = np.deg2rad([0, 42, 95, 148, 200, 255, 308])
        r_mult = [1.05, 0.88, 1.12, 0.92, 1.08, 0.85, 0.98]
        rot = np.deg2rad(GALLERY_ANGLE + yaw_off)
        c, s = np.cos(rot), np.sin(rot)
        rmat = np.array([[c, s], [-s, c]])

        def ring(scale, z_val, z_jit):
            pts = []
            for idx, (ang, m) in enumerate(zip(angles, r_mult)):
                lx = np.cos(ang) * rx * m * scale
                ly = np.sin(ang) * ry * m * scale
                wx, wy = np.array([cx, cy]) + np.array([lx, ly]) @ rmat
                pts.append((float(wx), float(wy), float(z_val + z_jit[idx])))
            return pts

        r0 = ring(1.35, z_bed, [0.0] * 7)
        r1 = ring(0.95, z_mid, [0.8, -1.2, 1.4, -0.6, 0.9, -1.0, 0.5])
        r2 = ring(0.42, z_peak, [0.6, -0.8, 0.9, -0.4, 0.5, -0.6, 0.2])
        b.loft_chain(cname, [r0, r1, r2], mat=MAT_CRAG, group=GROUP)

    _crag_spur("RockCrag_BlockPromontory", -44.0, 34.5, 9.5, 5.8, 50.0, 68.5, 76.0, 8.0)
    _crag_spur("RockCrag_OutshotSpur", -56.2, 33.8, 8.5, 6.4, 42.0, 64.5, 73.5, -12.0)
    _crag_spur("RockCrag_FarTurretFoot", -62.5, 29.2, 7.2, 6.8, 40.0, 60.5, 69.0, 15.0)
    _crag_spur("RockCrag_GalleryRib", -24.5, 34.8, 6.5, 4.8, 50.0, 65.5, 71.5, -6.0)
    _crag_spur("RockCrag_LowerSlope", -49.0, 41.5, 9.0, 5.5, 40.0, 58.0, 66.0, 18.0)


def _rock_hill_altA(b):
    """Reproduce Alternative A's provisional supporting ground for side-by-side Pass 3 comparison."""
    b.loft(
        "RockSlabShoulder",
        [(-11, 32, -9), (147, 32, -9), (147, 88, -9), (-11, 88, -9)],
        [(-4, 42, 58), (132, 42, 58), (132, 66, 58), (-4, 66, 58)],
        mat=MAT_ROCK,
        group=GROUP,
    )
    # Use Pass 2's exact RockHill table
    # fmt: off
    stations = [-118, -103, -90, -82, -70, -58, -48, -41, -23, -6, 14, 21, 25, 36, 48, 65, 80, 91, 101, 113, 122]
    rows = [
        (86,  [-7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7, -7]),
        (118, [-7, 17, 32, 42, 40, 32,  1,  5,  8, 20, 21, 20, 18, 15, 19, 26, 32, 37, 41, 43, 45]),
        (135, [ 1, 31, 48, 54, 54, 49, 16, 17, 29, 31, 31, 25, 23, 24, 27, 32, 36, 39, 41, 47, 48]),
        (151, [ 1, 24, 46, 51, 56, 54, 19, 36, 39, 44, 42, 38, 31, 31, 33, 37, 40, 41, 43, 47, 48]),
        (161, [ 5, 19, 46, 51, 54, 55, 28, 50, 50, 50, 50, 50, 36, 38, 41, 41, 44, 45, 45, 46, 46]),
        (175, [12, 29, 50, 58, 59, 47, 34, 50, 50, 50, 50, 50, 42, 43, 46, 45, 47, 47, 47, 46, 41]),
        (188, [19, 44, 59, 61, 61, 53, 39, 50, 50, 50, 50, 50, 54, 54, 53, 54, 53, 49, 47, 44, 39]),
        (194, [22, 52, 61, 62, 62, 57, 43, 50, 50, 50, 50, 50, 54, 54, 55, 55, 55, 54, 49, 43, 36]),
        (201, [32, 56, 62, 64, 64, 60, 54, 53, 55, 57, 54, 53, 54, 54, 59, 59, 59, 57, 48, 39, 32]),
        (208, [44, 59, 64, 64, 64, 62, 58, 56, 58, 58, 59, 59, 54, 54, 64, 64, 64, 64, 51, 40, 30]),
        (211, [51, 60, 64, 64, 64, 64, 60, 57, 59, 59, 60, 61, 64, 64, 64, 64, 64, 64, 52, 41, 33]),
        (219, [56, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 54, 44, 28]),
        (238, [56, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 48, 28, 17]),
        (255, [51, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 41, 17,  7]),
        (267, [37, 51, 54, 56, 59, 61, 64, 64, 64, 64, 64, 64, 64, 64, 64, 50, 43, 37, 24,  9, -1]),
        (279, [24, 32, 41, 48, 50, 53, 57, 64, 64, 64, 64, 64, 60, 55, 38, 33, 26, 20, 14,  1, -6]),
        (290, [ 1, 12, 26, 27, 33, 42, 48, 51, 52, 55, 54, 51, 47, 40, 31, 20, 15, 10,  2, -6, -7]),
    ]
    # fmt: on
    world_rows = [
        [(*xy(s, d), z) for s, z in zip(stations, levels, strict=True)]
        for d, levels in rows
    ]
    b.grid_solid("RockHill", world_rows, base_z=-9.0, mat=MAT_ROCK, group=GROUP)


def _retaining_and_terrace(b, ground_mode):
    """Upper terrace, intermediate courtyard apron, buttressed retaining bends, and upper stair."""
    # 1. Upper stair (2 flights of 21 rises, 180 mm rise, 369 mm tread, 3.4 m width)
    _stair_solid(b, "TerraceSteps", UPPER_FLIGHT, UPPER_PROFILE, base_z=48.0, width=3.4, mat=MAT_PAVING)
    _stair_cheeks(b, UPPER_FLIGHT, UPPER_PROFILE, base_z=48.0, width=3.4)

    # Tapered rock seat beneath the foot of the upper stair (Z=56.40)
    lo = rect_ring(*xy(30, 189), 15.0, 13.0, VIEW_ANGLE)
    hi = rect_ring(*xy(30, 189), 10.0, 8.0, VIEW_ANGLE)
    b.loft("RockStepFoot", [(x, y, 36.0) for x, y in lo], [(x, y, 56.40) for x, y in hi], MAT_ROCK, GROUP)

    _court_and_landing(b, ground_mode)

    # 3. Buttressed upper retaining wall bends matching winter (4364, 1465) & (4977, 1523)
    bends = [(37.0, 207.0), (49.0, 204.0), (60.0, 206.0), (74.8, 204.0), (88.0, 207.5)]
    heights = [73.60, 73.60, 71.20, 71.20]
    for i, (p, q, z) in enumerate(zip(bends, bends[1:], heights)):
        _wall_seg(b, f"RetainingBend{i}", p, q, 50.0, z, width=1.9)
        # Projecting masonry buttresses along the retaining face (matching winter_terrain.jpg!)
        pa, qa = np.array(p), np.array(q)
        for t in (0.28, 0.72):
            bp = pa * (1.0 - t) + qa * t
            yaw = float(np.degrees(np.arctan2(*(xy(*q) - xy(*p))[::-1])))
            # Shift slightly outward (lower D) so buttress projects cleanly downslope
            b.box(f"RetainingButtress_{i}_{int(t*100)}", *xy(bp[0], bp[1] - 0.95), 1.45, 1.55, 50.0, z - 0.25, yaw, MAT_WALL, GROUP)

    # Prominent tall central bastion buttress right at bend 1 (winter x=4480..4560, v=1465..1710)
    b.box("RetainingBastionPier", *xy(53.5, 203.2), 2.80, 2.60, 48.0, 73.75, VIEW_ANGLE, MAT_WALL, GROUP)
    b.box("RetainingBastionCap", *xy(53.5, 203.2), 3.05, 2.85, 73.75, 74.05, VIEW_ANGLE, MAT_TRIM, GROUP)

    # Stepped rock & masonry terrace fill tucked cleanly behind the retaining bends
    fill_bends = [(38.2, 207.2), (49.0, 204.5), (60.0, 206.5), (74.8, 204.5), (87.2, 207.8)]
    top_row = [(*xy(*p), z) for p, z in zip(fill_bends, [68.8, 71.8, 70.0, 69.8, 69.2])]
    back_row = [(*xy(s, 211.5), 65.5 if i < 2 else 68.0) for i, (s, _) in enumerate(fill_bends)]
    b.grid_solid("RockUpperBend", [top_row, back_row], base_z=50.0, mat=MAT_CRAG, group=GROUP)

    # Retaining wall wing beside the stair head (framing the landing cleanly)
    _wall_seg(b, "RetainingStairWing", (34.4, 208.5), (37.4, 207.0), 50.0, 66.20, width=1.4)

    # Lower retaining spur & toe terraces below the upper retaining wall (preserving Pass 2 footprint)
    _wall_seg(b, "RetainingSpur", (40.0, 196.0), (52.0, 193.0), 49.0, 60.20, width=1.6)
    _wall_seg(b, "RetainingToe", (52.0, 193.0), (69.0, 191.0), 46.0, 58.50, width=1.6)


def _court_and_landing(b, ground_mode, *, landing_start=209.25):
    # Paved upper landing terrace around the stair head & lantern base (Z=64.00)
    # Deep masonry skirt to Z=52.0 embeds solidly into the descending cliff slope.
    b.box("UpperLandingTerrace", *xy(32.5, (landing_start + 218.75) / 2), 11.5, 218.75 - landing_start, 52.0, 64.00, VIEW_ANGLE, MAT_PAVING, GROUP)

    # 2. Graded open stone courtyard in the 11.65 m separation between Garden Arcade and HighRange
    # Plausible outdoor circulation/maintenance terrace (Z=64.0), foundation skirt to Z=56.0.
    b.gbox(
        "IntermediateCourtyard",
        -25.50,
        14.00,
        DATUMS["arcade_back_n"] - 0.15,
        DATUMS["range_back_n"] + 0.15,
        56.00,
        64.00,
        MAT_PAVING,
        GROUP,
    )
    # Low kerb edge at the NW end of the intermediate courtyard (U=-25.5) where ground steps toward the outer slope
    b.gbox("IntermediateKerbNW", -25.80, -25.20, 7.50, 17.80, 63.60, 64.55, MAT_TRIM, GROUP)

    # Outdoor level landing apron through the third garden arch toward the blind NW wall
    # Oriented along gallery N (-11.7..+0.3, 3.6 m wide along U) so the entire walk stays level at Z=64.06.
    if ground_mode == "refined":
        c_arch = point(15.795, -5.70)
        b.box("NWLanding", c_arch[0], c_arch[1], 3.60, 12.00, 56.00, 64.06, GALLERY_ANGLE, MAT_PAVING, GROUP)
        b.box("NWApron", -17.70, 86.70, 4.60, 4.40, 56.00, 64.06, 0.0, MAT_PAVING, GROUP)


def _pass2_context_ground(b):
    """Retain Pass 2 road bench, lower path & lower shelf as optional non-Pass-3 context."""
    # Approach road & road bench (Pass 4 scope — kept unchanged for context)
    road = shelves.ROAD
    widths = shelves.WIDTH
    tangents = np.diff(road[:, :2], axis=0)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    normal = tangents[:, ::-1] * [1, -1]
    normals = np.vstack((normal[0], normal)) + np.vstack((normal, normal[-1]))
    normals /= (normals * np.vstack((normal[0], normal))).sum(1)[:, None]
    deck, shoulders = [], []
    for (s, d, z), n, w in zip(road, normals, widths):
        def at(t, h):
            p = np.array([s, d]) + n * t
            return (*xy(p[0], p[1]), h)
        deck.append([at(-w / 2.0, z), at(w / 2.0, z)])
        r = w / 2.0
        extra = min(5.5, max(1.0, (215.0 - d) * 0.2))
        shoulders.append(
            [
                at(-r - 3 - extra, z - 2 - extra * 2.4),
                at(-r - 3, z - 1.4),
                at(-r - 0.8, z - 0.15),
                at(r + 0.8, z - 0.15),
                at(r + 3, z - 2.7),
                at(r + 3 + extra, z - 2 - extra * 2.4),
            ]
        )
    b.grid_solid("Ctx_RockRoadBench", shoulders, base_z=15.0, mat=MAT_ROCK, group="Context")
    b.grid_solid("Ctx_ApproachRoad", deck, base_z=53.0, mat=MAT_PAVING, group="Context")
    b.box("Ctx_RockGateSeat", *xy(-92, 229), 16, 8, 61, 70.85, VIEW_ANGLE, MAT_ROCK, "Context")

    # Lower steps & shelf (Pass 5 scope — kept unchanged for context)
    _stair_solid(b, "Ctx_LowerSteps", shelves.LOWER, shelves.LOW_PROFILE, base_z=36.0, width=3.4, mat=MAT_PAVING)
    b.groups["Ctx_LowerSteps"] = "Context"
    lo = rect_ring(*xy(62, 160), 13.0, 11.0, VIEW_ANGLE + 31.0)
    hi = rect_ring(*xy(62, 160), 8.0, 6.0, VIEW_ANGLE + 31.0)
    b.loft("Ctx_RockLowerFoot", [(x, y, 30.0) for x, y in lo], [(x, y, 43.68) for x, y in hi], MAT_ROCK, "Context")
    b.box("Ctx_LowerShelf", *xy(98.5, 173), 27, 3.4, 39, 48.9, VIEW_ANGLE, MAT_PAVING, "Context")
    _wall_seg(b, "Ctx_LowerRetaining", (86, 171), (110, 171), 38, 49.55, width=0.9, mat=MAT_RETAINING)
    b.groups["Ctx_LowerRetaining"] = "Context"
    b.groups["Ctx_LowerRetaining_Coping"] = "Context"


def build(b, ground_mode="refined", include_context=True):
    """Build Pass 3 supporting terrain, retaining structures, and upper stair."""
    if ground_mode == "altA":
        _rock_hill_altA(b)
    elif ground_mode == "refined":
        _rock_hill_refined(b)
    else:
        raise ValueError(f"Unknown ground_mode: {ground_mode}")
    _retaining_and_terrace(b, ground_mode)
    if include_context:
        _pass2_context_ground(b)
