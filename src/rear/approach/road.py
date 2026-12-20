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
        w_lin.extend(
            np.linspace(
                arr[i, 3], arr[i + 1, 3], samples_per_seg, endpoint=False
            ).tolist()
        )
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
            res[i, 2] = min(
                71.00,
                max(
                    res[i - 1, 2], min(res[i, 2], res[i - 1, 2] + max_slope * ds[i - 1])
                ),
            )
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


# Native winter lamp heads (px, top left). Stations are fractional indices
# along the surveyed line. Keep the poles outside the full paved section.
_LAMPS = (
    (8.46, -1, (487, 2211)),
    (8.39, 1, (496, 2264)),
    (17.0, -1, (1056, 1990)),
    (16.98, 1, (1237, 1984)),
    (26.5, -1, (1125, 1760)),
    (25.8, 1, (1357, 1758)),
    (31.35, -1, (1068, 1622)),
    (32.3, 1, (1257, 1583)),
    (39.15, -1, (1145, 1476)),
)


def _lamp(b, i, p, z):
    """Socketed iron standard with a tapered glazed cage and a folded cap."""

    # The two short lights at the woodland entry are roughly half-height.
    def elevation(h):
        return z + (h - 1.35 if i < 2 and h > 2 else h)

    def profile(part, stages, material=MAT_TRIM):
        b.profile_tower(
            f"ApproachRoad_{part}{i}",
            *xy(*p),
            [(elevation(h), r, r) for h, r in stages],
            8,
            VIEW_ANGLE,
            mat=material,
            group=GROUP,
        )

    profile("Socket", [(-1.15, 0.26), (0.12, 0.24), (0.21, 0.19)], MAT_RETAINING)
    profile(
        "IronStem",
        [
            (0.17, 0.152),
            (0.35, 0.15),
            (0.49, 0.088),
            (0.56, 0.092),
            (0.63, 0.063),
            (2.47, 0.047),
            (2.53, 0.104),
            (2.60, 0.17),
        ],
    )
    profile("Lamp", [(2.58, 0.141), (2.96, 0.199)])
    profile("IronCap", [(2.94, 0.228), (2.99, 0.228), (3.16, 0.043), (3.25, 0.025)])
    for j in range(4):
        angle = np.deg2rad(VIEW_ANGLE + j * 90)
        u = np.array([np.cos(angle), np.sin(angle)])
        b.loft_chain(
            f"ApproachRoad_IronRib{i}_{j}",
            [
                [
                    (*xy(*(p + r * u + (a, c))), elevation(h))
                    for a, c in (
                        (-0.016, -0.016),
                        (0.016, -0.016),
                        (0.016, 0.016),
                        (-0.016, 0.016),
                    )
                ]
                for h, r in ((2.57, 0.141), (2.97, 0.199))
            ],
            MAT_TRIM,
            GROUP,
        )


def _edges(b, normals, layout=False):
    """Retain the drops in short runs, leaving room for broken rock and turf."""
    pts = ROAD_CENTRELINE
    rng = np.random.default_rng(881)
    for side, runs in (
        (1, ((0, 11, 0.39), (13, 21, 0.55), (23, 29, 0.40), (33, 38, 0.28))),
        (-1, ((21, 26, 0.28), (30, 34, 0.36), (37, 41, 0.32))),
    ):
        edge = pts[:, :2] + normals * side * ROAD_WIDTHS[:, None] / 2
        bank = side * normals

        def station(t, setback):
            j = min(int(t), len(pts) - 2)
            f = t - j
            point = (1 - f) * edge[j] + f * edge[j + 1]
            outward = (1 - f) * bank[j] + f * bank[j + 1]
            return point + outward * setback, (1 - f) * pts[j, 2] + f * pts[j + 1, 2]

        if not layout:
            for k, (t, sign, _) in enumerate(_LAMPS):
                if side == sign:
                    _lamp(b, k, *station(t, 0.46))

        for start, stop, height in runs:
            # A restrained batter and sloped ends run out into the bank.
            def section(t, cap=False):
                h = height * min(1, t - start, stop - t)
                flare = 0.065 * np.sin(t * 1.7)
                if cap:
                    profile = (
                        (0.02, h - 0.052),
                        (0.66 + flare, h - 0.052),
                        (0.63 + flare, h + 0.105),
                        (0.04, h + 0.105),
                    )
                else:
                    profile = (
                        (-0.025, -4.8),
                        (0.87 + flare, -4.8),
                        (0.57 + flare, h),
                        (0.09, h),
                    )
                row = []
                for offset, dz in profile:
                    p, z = station(t, offset)
                    row.append((*xy(*p), z + dz))
                return row

            tag = f"{side}_{start}"
            b.loft_chain(
                f"ApproachRoad_Wall{tag}",
                [section(j) for j in range(start, stop + 1)],
                MAT_RETAINING,
                GROUP,
            )
            if layout:
                b.loft_chain(
                    f"ApproachRoad_GuardCap{tag}",
                    [section(j, True) for j in range(start, stop + 1)],
                    MAT_TRIM,
                    GROUP,
                )
                continue
            for j in range(start, stop):
                length = np.linalg.norm(edge[j + 1] - edge[j])
                n = max(1, round(length / 1.16))
                for k in range(n):
                    a, c = j + k / n + 0.007 / length, j + (k + 1) / n - 0.007 / length
                    b.loft(
                        f"ApproachRoad_Coping{tag}_{j}_{k}",
                        section(a, True),
                        section(c, True),
                        MAT_TRIM,
                        GROUP,
                    )

        if layout:
            continue
        # Tilted beds outside the carriageway. Let the continuous bench
        # show through between outcrops instead of lining both sides.
        for j in range(5, 42):
            wall = any(a <= j < c for a, c, _ in runs)
            if wall and rng.random() < 0.52:
                continue
            for k in range(rng.integers(2, 5)):
                t = j + rng.uniform(0.20, 0.80)
                half = rng.uniform(0.14, 0.40)
                inner = rng.uniform(0.68, 1.2) if wall else rng.uniform(0.04, 0.37)
                width = rng.uniform(0.48, 1.65)
                h = rng.uniform(0.04, 0.51) - 0.26 * inner
                top, foot = [], []
                for dt, r in (
                    (-1, 0.18),
                    (-0.63, 0),
                    (0.56, 0.05),
                    (1, 0.42),
                    (0.47, 1),
                    (-0.8, 0.85),
                ):
                    p, z = station(t + dt * half, inner + r * width)
                    top.append((*xy(*p), z + h - r * 0.32 + rng.uniform(-0.085, 0.085)))
                    foot.append((*xy(*p), z - 2.45))
                b.loft(
                    f"ApproachRoad_CragVerge{side}_{j}_{k}", foot, top, MAT_CRAG, GROUP
                )


def _landing(b, rows, layout=False):
    """Splay the level paving into the two plinths, stopping at a low parapet."""
    # Preserve the entire surveyed Z71 strip. Beyond the inner cone the
    # original narrow deck left an exposed vertical edge on three sides.
    for i, (_, d, z) in enumerate(ROAD_CENTRELINE):
        # Run the inside edge into the cone before its widest section.
        # Waiting until the level turn leaves a raised wedge at the foot.
        for k, limit, start in ((0, -86.24, 223.0), (2, -79.37, 226.5)):
            if d < start:
                continue
            f = min(1.0, (d - start) / 3.5)
            end = np.array([*xy(limit, d), z])
            rows[i][k] = tuple((1 - f) * np.array(rows[i][k]) + f * end)
    rows.append([(*xy(s, 233.24), 71.0) for s in (-86.24, -82.2, -79.37)])
    # Close the small gap between the round plinth and the hipped return.
    sd_box(
        b,
        "ApproachRoad_Cheek",
        -87.36,
        -85.98,
        227.12,
        229.57,
        66.0,
        71.48,
        MAT_RETAINING,
        GROUP,
    )
    sd_box(
        b,
        "ApproachRoad_CheekCap",
        -87.42,
        -85.91,
        227.06,
        229.63,
        71.45,
        71.63,
        MAT_TRIM,
        GROUP,
    )
    sd_box(
        b,
        "ApproachRoad_Stop",
        -86.14,
        -79.34,
        232.92,
        233.56,
        66.0,
        71.80,
        MAT_RETAINING,
        GROUP,
    )
    for i in range(1 if layout else 6):
        s = -86.14 + i * 1.14
        sd_box(
            b,
            f"ApproachRoad_StopCap{i}",
            s,
            -79.31 if layout else s + 1.13,
            232.85,
            233.63,
            71.78,
            71.96,
            MAT_TRIM,
            GROUP,
        )
    for i, s in enumerate((-85.69, -79.79)):
        sd_box(
            b,
            f"ApproachRoad_StopPier{i}",
            s - 0.4,
            s + 0.4,
            232.76,
            233.72,
            66,
            72.09,
            MAT_RETAINING,
            GROUP,
        )
        sd_box(
            b,
            f"ApproachRoad_StopHood{i}",
            s - 0.46,
            s + 0.46,
            232.70,
            233.78,
            72.07,
            72.28,
            MAT_TRIM,
            GROUP,
        )


def build(b, layout=False):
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

    _landing(b, deck_rows, layout=layout)
    b.grid_solid(
        "ApproachRoad_Deck", deck_rows, base_z=53.0, mat=MAT_PAVING, group=GROUP
    )
    b.grid_solid(
        "ApproachRoad_RockBench", bench_rows, base_z=15.0, mat=MAT_ROCK, group=GROUP
    )

    _edges(b, normals, layout=layout)

    # Sculpted rocky arrival shoulder supporting the upper road bend, WestCone, InnerCone
    # and EastWingReturn without exposing a rectangular cube left of WestCone.
    def _seat_ring(pts_sdz):
        return [(*xy(s_v, d_v), float(z_v)) for s_v, d_v, z_v in pts_sdz]

    seat_rings = [
        _seat_ring(
            [
                (-104.5, 221.0, 48.0),
                (-93.0, 220.5, 48.0),
                (-77.5, 221.5, 48.0),
                (-77.5, 237.5, 48.0),
                (-95.0, 240.5, 48.0),
                (-105.0, 232.0, 48.0),
            ]
        ),
        _seat_ring(
            [
                (-101.0, 222.5, 59.5),
                (-93.2, 222.2, 62.5),
                (-78.5, 222.8, 63.0),
                (-78.5, 236.5, 63.0),
                (-94.2, 238.5, 62.0),
                (-101.8, 231.5, 59.0),
            ]
        ),
        _seat_ring(
            [
                (-97.5, 224.2, 66.2),
                (-93.4, 223.8, 68.8),
                (-79.2, 223.8, 69.2),
                (-79.2, 235.5, 69.2),
                (-93.8, 236.8, 68.4),
                (-97.8, 231.0, 65.8),
            ]
        ),
        _seat_ring(
            [
                (-94.6, 225.8, 69.6),
                (-92.8, 224.8, 70.15),
                (-80.0, 224.5, 70.15),
                (-80.0, 234.6, 70.15),
                (-93.2, 235.2, 70.15),
                (-94.8, 230.8, 69.4),
            ]
        ),
    ]
    b.loft_chain("ApproachRoad_ArrivalSeat", seat_rings, mat=MAT_ROCK, group=GROUP)

    if layout:
        return
    # Sculpted rock crag outcrops hugging the bend below LeftLantern and receding road shoulder
    for cname, sc, dc, rx, ry, zb, zm, zp, yaw_off in [
        (
            "ApproachRoad_CragLanternFoot",
            -74.0,
            198.0,
            6.2,
            4.8,
            48.0,
            61.5,
            65.4,
            12.0,
        ),
        ("ApproachRoad_CragBendOuter", -69.5, 173.0, 6.8, 5.2, 42.0, 58.0, 62.0, -18.0),
        ("ApproachRoad_CragWestSlope", -95.0, 214.0, 6.4, 5.0, 44.0, 61.0, 66.8, 8.0),
        (
            "ApproachRoad_CragShoulderMid",
            -98.2,
            222.5,
            5.2,
            4.4,
            46.0,
            62.0,
            67.2,
            -12.0,
        ),
        (
            "ApproachRoad_CragShoulderFar",
            -103.5,
            219.5,
            5.6,
            4.6,
            44.0,
            58.5,
            64.2,
            16.0,
        ),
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
