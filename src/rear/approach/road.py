"""Left approach road, stone embankments, parapets and rocky road bench.

Replaces Pass 2's faceted Ctx_ApproachRoad, Ctx_RockRoadBench and Ctx_RockGateSeat
with a smoothly curved architectural carriage approach climbing from Z=57.0 to Z=71.0:
- Smoothly interpolated S-curve tracking winter's road edge cues through the bend (1200, 1460)
- Passes cleanly between WestCone (left, S=-92.76, D=228.5) and LeftLantern (right, D=204.5)
- Leaves the concealed upper arrival terrace (Z=71.0, D=226..232) open without inventing a
  gate passage or hidden destination
- Framed by battered stone retaining embankments, low stone parapets with coping stones,
  and sculpted rock road shoulders grounded into RockHill down to Z=15 m.
"""

import numpy as np

from .common import (
    MAT_CRAG,
    MAT_PAVING,
    MAT_RETAINING,
    MAT_ROCK,
    MAT_TRIM,
    VIEW_ANGLE,
    hit,
    sd_box,
    xy,
)

GROUP = "ApproachRoad"

# Refined road control points in Camera A (S, D, Z) frame + surface width (m).
# Lower & mid bend tracks winter's exact curve (40,2360)->(1240,1900)->(1155,1680)->(1200,1460).
# Upper arrival shifts gently right (+2.5 m vs Pass 2) to align with winter's sunlit road
# between WestCone (left) and LeftLantern (right), allowing WestCone to hit (1150, 910) cleanly
# while maintaining >= 4.0 m clear road width and max grade <= 15.8%.
_CONTROL = [
    # (S, D, Z, width)
    (-89.50, 123.00, 57.00, 5.80),
    (-87.70, 128.00, 57.40, 5.80),
    (-77.10, 135.00, 58.15, 5.80),
    (-67.10, 142.00, 59.30, 5.80),
    (-63.10, 148.00, 60.40, 5.80),
    (-62.50, 155.00, 61.50, 5.80),
    (-65.10, 166.00, 63.00, 5.80),
    (-72.80, 181.00, 64.75, 5.80),
    (-80.20, 194.00, 66.65, 5.80),
    (-84.20, 205.00, 68.35, 5.40),
    (-85.60, 215.50, 69.80, 4.85),
    (-84.20, 221.50, 70.65, 4.35),
    (-82.50, 226.50, 71.00, 4.00),
    (-82.20, 232.00, 71.00, 4.00),
]


def _catmull_rom(pts, samples_per_seg=4):
    """Smooth centripetal Catmull-Rom subdivision for gentle horizontal & vertical curves."""
    arr = np.asarray(pts, dtype=float)
    n = len(arr)
    ext = np.vstack([arr[0] * 2 - arr[1], arr, arr[-1] * 2 - arr[-2]])
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        ts = np.linspace(0.0, 1.0, samples_per_seg, endpoint=False)
        for t in ts:
            t2, t3 = t * t, t * t * t
            val = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(val)
    out.append(arr[-1])
    res = np.array(out, dtype=float)
    # Linearly interpolate width cleanly (avoiding spline overshoot below 4.00 m)
    w_lin = []
    for i in range(n - 1):
        w_lin.extend(np.linspace(arr[i, 3], arr[i + 1, 3], samples_per_seg, endpoint=False).tolist())
    w_lin.append(float(arr[-1, 3]))
    res[:, 3] = w_lin
    # Enforce smooth, gentle grade <= 15.5% up to the flat Z=71.0 arrival terrace (D >= 226.5)
    # Use a 2-pass monotonic max-grade limiter backwards from the Z=71.0 arrival landing.
    for i in range(len(res)):
        if res[i, 1] >= 226.5:
            res[i, 2] = 71.00
    # Compute horizontal step lengths in world XY
    w_xy = np.array([xy(s, d) for s, d in res[:, :2]])
    ds = np.linalg.norm(np.diff(w_xy, axis=0), axis=1)
    max_slope = 0.148  # <= 14.8% everywhere (well below Pass 2's 15.72%)
    # Backward pass: prevent steep jumps up to Z=71.0
    for i in range(len(res) - 2, -1, -1):
        res[i, 2] = max(res[i, 2], res[i + 1, 2] - max_slope * ds[i])
    # Forward pass: guarantee monotonic ascent and cap any local steep ramp
    for i in range(1, len(res)):
        if res[i, 1] >= 226.5:
            res[i, 2] = 71.00
        else:
            res[i, 2] = min(71.00, max(res[i - 1, 2], min(res[i, 2], res[i - 1, 2] + max_slope * ds[i - 1])))
    return res


_SAMPLED = _catmull_rom(_CONTROL, samples_per_seg=4)
ROAD_CENTRELINE = _SAMPLED[:, :3].copy()  # (N, 3) in Camera A (S, D, Z)
ROAD_WIDTHS = _SAMPLED[:, 3].copy()  # (N,) road carriageway width in metres


def road_metrics():
    """Return plan length, max grade %, min width and bend coordinates for unit tests & QA."""
    world_pts = np.array([[*xy(s, d), z] for s, d, z in ROAD_CENTRELINE])
    diffs = np.diff(world_pts, axis=0)
    horiz = np.linalg.norm(diffs[:, :2], axis=1)
    grades = np.abs(diffs[:, 2]) / np.maximum(horiz, 1e-6) * 100.0
    return dict(
        length_m=float(horiz.sum()),
        max_grade_pct=float(grades.max()),
        min_width_m=float(ROAD_WIDTHS.min()),
        max_width_m=float(ROAD_WIDTHS.max()),
        start_z=float(ROAD_CENTRELINE[0, 2]),
        end_z=float(ROAD_CENTRELINE[-1, 2]),
    )


def _ribbon_normals(pts_sd):
    """Mitred right-hand unit normals (+normal points toward +S / outer downslope side)."""
    tangents = np.diff(pts_sd, axis=0)
    tangents /= np.maximum(np.linalg.norm(tangents, axis=1, keepdims=True), 1e-9)
    # tangent = (ds, dd); right-hand normal in (S, D) pointing right (+S when dd>0) is (dd, -ds)
    normal = np.column_stack([tangents[:, 1], -tangents[:, 0]])
    n0 = np.vstack([normal[0], normal])
    n1 = np.vstack([normal, normal[-1]])
    mitre = n0 + n1
    denom = np.sum(mitre * n0, axis=1, keepdims=True)
    mitre /= np.maximum(denom, 0.35)
    return mitre


def _build_ribbon_wall(b, name, pts_sdz, normals, offset_in, offset_out, z_bot_fn, z_top_fn, mat, group):
    """Build a continuous closed masonry retaining wall or coping parapet along a curve."""
    m = len(pts_sdz)
    assert m >= 2
    ring_in_top, ring_out_top = [], []
    ring_in_bot, ring_out_bot = [], []
    for i, ((s, d, z), n) in enumerate(zip(pts_sdz, normals)):
        pi = np.array([s, d]) + n * offset_in(i)
        po = np.array([s, d]) + n * offset_out(i)
        zt = float(z_top_fn(i, z))
        zb = float(z_bot_fn(i, z))
        ring_in_top.append((*xy(pi[0], pi[1]), zt))
        ring_out_top.append((*xy(po[0], po[1]), zt))
        ring_in_bot.append((*xy(pi[0], pi[1]), zb))
        ring_out_bot.append((*xy(po[0], po[1]), zb))

    # Vertices: 0..m-1 in_bot, m..2m-1 out_bot, 2m..3m-1 out_top, 3m..4m-1 in_top
    verts = ring_in_bot + ring_out_bot + ring_out_top + ring_in_top
    faces = []
    # Start & end caps
    faces.append((0, 3 * m, 2 * m, m))
    faces.append((m - 1, 2 * m - 1, 3 * m - 1, 4 * m - 1))
    for i in range(m - 1):
        # Bottom
        faces.append((i, m + i, m + i + 1, i + 1))
        # Outer side
        faces.append((m + i, 2 * m + i, 2 * m + i + 1, m + i + 1))
        # Top
        faces.append((2 * m + i, 3 * m + i, 3 * m + i + 1, 2 * m + i + 1))
        # Inner side
        faces.append((3 * m + i, i, i + 1, 3 * m + i + 1))
    b.solid(name, verts, faces, mat=mat, group=group)


def build(b):
    """Build the Pass 4 approach road, masonry embankments, parapets and rock bench."""
    pts = ROAD_CENTRELINE
    widths = ROAD_WIDTHS
    normals = _ribbon_normals(pts[:, :2])

    # 1. Paved carriageway deck (solid down to Z=53.0 for deep embedding in the bench)
    deck_rows = []
    bench_rows = []
    for (s, d, z), n, w in zip(pts, normals, widths):
        r = w / 2.0

        def at(t, h):
            p = np.array([s, d]) + n * t
            return (*xy(p[0], p[1]), float(h))

        # Subtle cambered stone road surface (edge -0.02 m, crown at z)
        deck_rows.append([at(-r, z - 0.02), at(0.0, z), at(r, z - 0.02)])

        # Sculpted rocky road bench shoulders widening smoothly on the steeper lower ridge
        extra = min(5.8, max(1.2, (218.0 - d) * 0.21))
        bench_rows.append(
            [
                at(-r - 3.4 - extra, z - 2.4 - extra * 2.5),
                at(-r - 2.8, z - 1.6),
                at(-r - 0.65, z - 0.16),
                at(r + 0.65, z - 0.16),
                at(r + 3.0, z - 2.6),
                at(r + 3.6 + extra, z - 2.4 - extra * 2.5),
            ]
        )

    b.grid_solid("ApproachRoad_Deck", deck_rows, base_z=53.0, mat=MAT_PAVING, group=GROUP)
    b.grid_solid("ApproachRoad_RockBench", bench_rows, base_z=15.0, mat=MAT_ROCK, group=GROUP)

    # 2. Outer (right / downslope, +normal) stone retaining embankment & low parapet wall
    # Runs continuously from bottom-left of frame up to LeftLantern's rock shoulder (D <= 212)
    outer_mask = pts[:, 1] <= 213.5
    o_pts = pts[outer_mask]
    o_norm = normals[outer_mask]
    o_w = widths[outer_mask]

    # Battered masonry retaining wall supporting the outer road edge
    _build_ribbon_wall(
        b,
        "ApproachRoad_OuterRetaining",
        o_pts,
        o_norm,
        offset_in=lambda i: o_w[i] / 2.0 - 0.05,
        offset_out=lambda i: o_w[i] / 2.0 + 0.85,
        z_bot_fn=lambda i, z: z - 4.80,
        z_top_fn=lambda i, z: z + 0.02,
        mat=MAT_RETAINING,
        group=GROUP,
    )
    # Low stone parapet wall (0.72 m high) visible along the winter bend
    _build_ribbon_wall(
        b,
        "ApproachRoad_OuterParapet",
        o_pts,
        o_norm,
        offset_in=lambda i: o_w[i] / 2.0 + 0.06,
        offset_out=lambda i: o_w[i] / 2.0 + 0.62,
        z_bot_fn=lambda i, z: z - 0.20,
        z_top_fn=lambda i, z: z + 0.70,
        mat=MAT_RETAINING,
        group=GROUP,
    )
    # Dressed stone coping cap along the outer parapet
    _build_ribbon_wall(
        b,
        "ApproachRoad_OuterCoping",
        o_pts,
        o_norm,
        offset_in=lambda i: o_w[i] / 2.0 + 0.01,
        offset_out=lambda i: o_w[i] / 2.0 + 0.68,
        z_bot_fn=lambda i, z: z + 0.68,
        z_top_fn=lambda i, z: z + 0.84,
        mat=MAT_TRIM,
        group=GROUP,
    )

    # 3. Inner (left / upslope, -normal) stone kerb & low parapet along the upper rocky curve
    # Visible in winter from D=162 up to InnerCone/WestCone plinth (D=221.0)
    inner_mask = (pts[:, 1] >= 162.0) & (pts[:, 1] <= 221.0)
    i_pts = pts[inner_mask]
    i_norm = normals[inner_mask]
    i_w = widths[inner_mask]

    _build_ribbon_wall(
        b,
        "ApproachRoad_InnerRetaining",
        i_pts,
        i_norm,
        offset_in=lambda i: -(i_w[i] / 2.0 + 0.75),
        offset_out=lambda i: -(i_w[i] / 2.0 - 0.05),
        z_bot_fn=lambda i, z: z - 4.20,
        z_top_fn=lambda i, z: z + 0.02,
        mat=MAT_RETAINING,
        group=GROUP,
    )
    _build_ribbon_wall(
        b,
        "ApproachRoad_InnerParapet",
        i_pts,
        i_norm,
        offset_in=lambda i: -(i_w[i] / 2.0 + 0.54),
        offset_out=lambda i: -(i_w[i] / 2.0 + 0.06),
        z_bot_fn=lambda i, z: z - 0.20,
        z_top_fn=lambda i, z: z + 0.56,
        mat=MAT_RETAINING,
        group=GROUP,
    )
    _build_ribbon_wall(
        b,
        "ApproachRoad_InnerCoping",
        i_pts,
        i_norm,
        offset_in=lambda i: -(i_w[i] / 2.0 + 0.60),
        offset_out=lambda i: -(i_w[i] / 2.0 + 0.01),
        z_bot_fn=lambda i, z: z + 0.54,
        z_top_fn=lambda i, z: z + 0.68,
        mat=MAT_TRIM,
        group=GROUP,
    )

    # 4. Upper arrival terrace rock & masonry seat (Z=70.15 cleanly below the Z=71.0 arrival deck)
    # Supports the upper road bend and WestCone/InnerCone approach without breaking the cambered deck.
    sd_box(b, "ApproachRoad_ArrivalSeat", -98.0, -78.5, 223.0, 235.0, 56.0, 70.15, mat=MAT_ROCK, group=GROUP)

    # 5. Sculpted rock crag outcrops hugging the bend below LeftLantern and WestCone
    for cname, sc, dc, rx, ry, zb, zm, zp, yaw_off in [
        ("ApproachRoad_CragLanternFoot", -74.0, 198.0, 6.2, 4.8, 48.0, 61.5, 65.4, 12.0),
        ("ApproachRoad_CragBendOuter", -69.5, 173.0, 6.8, 5.2, 42.0, 58.0, 62.0, -18.0),
        ("ApproachRoad_CragWestSlope", -95.0, 214.0, 6.4, 5.0, 44.0, 61.0, 66.8, 8.0),
    ]:
        cx, cy = xy(sc, dc)
        angles = np.deg2rad([0, 48, 102, 154, 208, 260, 314])
        rmult = [1.04, 0.90, 1.10, 0.92, 1.06, 0.86, 0.98]
        rot = np.deg2rad(VIEW_ANGLE + yaw_off)
        c, s = np.cos(rot), np.sin(rot)
        rmat = np.array([[c, s], [-s, c]])

        def ring(scale, z_val, z_jit):
            out = []
            for idx, (ang, m) in enumerate(zip(angles, rmult)):
                lx = np.cos(ang) * rx * m * scale
                ly = np.sin(ang) * ry * m * scale
                wx, wy = np.array([cx, cy]) + np.array([lx, ly]) @ rmat
                out.append((float(wx), float(wy), float(z_val + z_jit[idx])))
            return out

        r0 = ring(1.30, zb, [0.0] * 7)
        r1 = ring(0.92, zm, [0.6, -0.9, 1.0, -0.5, 0.7, -0.8, 0.4])
        r2 = ring(0.42, zp, [0.4, -0.5, 0.6, -0.3, 0.3, -0.4, 0.2])
        b.loft_chain(cname, [r0, r1, r2], mat=MAT_CRAG, group=GROUP)
