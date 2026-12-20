"""Lantern stair and open apron. S and D in metres, rising away from A."""

import numpy as np
from ..mass import xy
from ..upper.common import MAT_DARK, MAT_PAVING, MAT_TRIM, MAT_ROCK, VIEW_ANGLE

try:
    from greybox import promoted_layout as pl
except ImportError:
    from src.greybox import promoted_layout as pl


EDGES, SIDES, HEIGHTS = pl.compute_castle_stair_flight()
UPPER_FLIGHT = np.column_stack(((EDGES[:-1] + EDGES[1:]) / 2, HEIGHTS))
RUNS = np.linalg.norm(np.diff(EDGES, axis=0), axis=1)
UPPER_TREAD = float(RUNS.min())
WIDTH = pl.CASTLE_STAIR_WIDTH

# Smooth open paved apron extending forward from EDGES[-1] with a softly rounded
# front lip seated flush into the grass slope to meet E(185, 1179) / W(3979, 1996)
# while staying >40 m independent of L3.
APRON_POINTS = np.array(
    [
        EDGES[-1],
        (31.26, 183.75),
        (30.86, 182.10),
        (30.36, 180.55),
    ],
    dtype=float,
)


def _apron_sides():
    vecs = np.diff(APRON_POINTS, axis=0)
    unit = vecs / np.linalg.norm(vecs, axis=1)[:, None]
    u0 = (EDGES[-1] - EDGES[-2]) / np.linalg.norm(EDGES[-1] - EDGES[-2])
    tangents = np.vstack((u0, unit[:-1] + unit[1:], unit[-1]))
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    return np.column_stack((-tangents[:, 1], tangents[:, 0]))


APRON_SIDES = _apron_sides()
APRON_Z = float(HEIGHTS[-1])


def _smooth_profile():
    """Smooth continuous centreline (S, D, Z) independent of individual 0.18 m risers."""
    pts = np.vstack((EDGES, APRON_POINTS[1:]))
    sides = np.vstack((SIDES, APRON_SIDES[1:]))
    edge_z = np.empty(len(pts), dtype=float)
    edge_z[0] = HEIGHTS[0]
    edge_z[1] = HEIGHTS[0]
    edge_z[2:23] = np.linspace(HEIGHTS[1], HEIGHTS[22], 21)
    edge_z[23] = HEIGHTS[22]
    edge_z[24:45] = np.linspace(HEIGHTS[23], HEIGHTS[44], 21)
    edge_z[45:] = APRON_Z
    return pts, sides, edge_z


def grade(s, d, z):
    """Cut the actual stair and open apron into the bank.

    Keep the east-side blend tight (2.25 m feather) so terrain's Bench 2 between
    FORE_WEST and LOW_WEST at x=4100 (S=34..40) is preserved rather than carved flat.
    """
    nearest = np.full_like(s, np.inf)
    target = np.zeros_like(s)
    near_s = np.zeros_like(s)
    all_a = np.vstack((EDGES[:-1], APRON_POINTS[:-1]))
    all_c = np.vstack((EDGES[1:], APRON_POINTS[1:]))
    all_h = np.r_[HEIGHTS, np.full(len(APRON_POINTS) - 1, APRON_Z)]
    for a, c, h in zip(all_a, all_c, all_h):
        dx, dy = c - a
        t = np.clip(((s - a[0]) * dx + (d - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
        px = a[0] + dx * t
        py = a[1] + dy * t
        distance = np.hypot(s - px, d - py)
        use = distance < nearest
        nearest[use] = distance[use]
        target[use] = h
        near_s[use] = px[use]
    # Tighter blend on east (uphill terrace) side so T3 Bench 2 survives at x=4100;
    # gentle grassy blend on open west flank.
    feather = np.where(s > near_s + 0.5, 2.25, 6.40)
    bank = np.clip((nearest - 2.25) / feather, 0, 1)
    blend = bank**2 * (3 - 2 * bank)
    # Feather grass smoothly up to the rounded front lip of the open apron so it
    # settles flush into turf instead of overhanging like a step.
    lip_prox = np.clip((183.0 - d) / 2.6, 0, 1) * np.clip((3.6 - nearest) / 1.8, 0, 1)
    offset = -0.17 + 0.13 * lip_prox
    return blend * z + (1 - blend) * (target + offset + bank * 0.48)


def _lamp_standard(b, idx, p, z):
    """Slender Gothic cast-iron lamp standard with stepped plinth, framed cage and hood."""
    wx, wy = xy(*p)
    b.profile_tower(
        f"Retaining_PathPost{idx}_Base",
        wx,
        wy,
        [
            (z - 1.50, 0.16, 0.16),
            (z + 0.06, 0.15, 0.15),
            (z + 0.30, 0.125, 0.125),
            (z + 0.42, 0.095, 0.095),
            (z + 0.50, 0.064, 0.064),
        ],
        8,
        VIEW_ANGLE,
        mat=MAT_DARK,
        group="Terrain",
    )
    b.profile_tower(
        f"Retaining_PathPost{idx}",
        wx,
        wy,
        [
            (z + 0.46, 0.056, 0.056),
            (z + 1.32, 0.048, 0.048),
            (z + 1.36, 0.064, 0.064),
            (z + 1.42, 0.046, 0.046),
            (z + 2.34, 0.036, 0.036),
            (z + 2.41, 0.068, 0.068),
            (z + 2.48, 0.114, 0.114),
            (z + 2.52, 0.096, 0.096),
        ],
        8,
        VIEW_ANGLE,
        mat=MAT_DARK,
        group="Terrain",
    )
    b.profile_tower(
        f"Retaining_Lamp{idx}",
        wx,
        wy,
        [
            (z + 2.51, 0.072, 0.072),
            (z + 2.75, 0.094, 0.094),
        ],
        8,
        VIEW_ANGLE,
        mat=MAT_TRIM,
        group="Terrain",
    )
    for k in range(4):
        ang = np.radians(VIEW_ANGLE + 45 + 90 * k)
        ca, sa = np.cos(ang), np.sin(ang)
        t_x, t_y = -sa, ca
        r_bot, r_top = 0.088, 0.114
        hw = 0.011

        def bar_ring(rad, h_z):
            cx, cy = wx + rad * ca, wy + rad * sa
            return [
                (cx - hw * ca - hw * t_x, cy - hw * sa - hw * t_y, h_z),
                (cx + hw * ca - hw * t_x, cy + hw * sa - hw * t_y, h_z),
                (cx + hw * ca + hw * t_x, cy + hw * sa + hw * t_y, h_z),
                (cx - hw * ca + hw * t_x, cy - hw * sa + hw * t_y, h_z),
            ]

        b.loft(
            f"Retaining_PathPost{idx}_Bar{k}",
            bar_ring(r_bot, z + 2.48),
            bar_ring(r_top, z + 2.77),
            MAT_DARK,
            "Terrain",
        )
    b.profile_tower(
        f"Retaining_PathPost{idx}_Hood",
        wx,
        wy,
        [
            (z + 2.74, 0.146, 0.146),
            (z + 2.79, 0.146, 0.146),
            (z + 2.83, 0.118, 0.118),
            (z + 2.98, 0.036, 0.036),
            (z + 3.04, 0.042, 0.042),
            (z + 3.14, 0.012, 0.012),
        ],
        8,
        VIEW_ANGLE,
        mat=MAT_DARK,
        group="Terrain",
    )


def build(b):
    for i, h in enumerate(HEIGHTS):
        a, c = EDGES[i : i + 2]
        left, right = SIDES[i : i + 2]

        def slab(label, t1, t2, width, lo, hi, mat):
            ps = [
                p + sign * width * ((1 - t) * left + t * right)
                for t, sign in ((t1, -1), (t1, 1), (t2, 1), (t2, -1))
                for p in [a + t * (c - a)]
            ]
            rings = [[(*xy(*p), z) for p in ps] for z in (lo, hi)]
            b.loft(f"TerraceSteps_{label}{i}", *rings, mat, "Terrain")

        slab("Bed", 0, 1, 1.74, 49, h - 0.135, MAT_PAVING)
        slab("Flag", 0, 1, 1.74, h - 0.14, h, MAT_PAVING)
        if i not in (0, 22, 44):
            slab("Nose", 0.85, 1.022, 1.74, h - 0.058, h + 0.002, MAT_TRIM)

    # Open paved apron extending smoothly from Flag44 into a softly rounded front lip
    # seated flush into the graded turf (no sharp pentagonal diving-board corners).
    apron_zs = [APRON_Z, APRON_Z, APRON_Z - 0.015, APRON_Z - 0.04]
    apron_ws = [1.74, 1.76, 1.80, 1.76]
    for i in range(len(APRON_POINTS) - 1):
        a, c = APRON_POINTS[i : i + 2]
        left, right = APRON_SIDES[i : i + 2]
        wa, wc = apron_ws[i], apron_ws[i + 1]
        za, zc = apron_zs[i], apron_zs[i + 1]
        ps_z = [
            (a - wa * left, za),
            (a + wa * left, za),
            (c + wc * right, zc),
            (c - wc * right, zc),
        ]
        b.loft(
            f"TerraceSteps_ApronBed{i}",
            [(*xy(*p), 48.0) for p, _ in ps_z],
            [(*xy(*p), z - 0.135) for p, z in ps_z],
            MAT_PAVING,
            "Terrain",
        )
        b.loft(
            f"TerraceSteps_ApronFlag{i}",
            [(*xy(*p), z - 0.14) for p, z in ps_z],
            [(*xy(*p), z) for p, z in ps_z],
            MAT_PAVING,
            "Terrain",
        )

    # Gently rounded elliptical front stone threshold feathering flush into the lawn
    p_tip = APRON_POINTS[-1]
    side_tip = APRON_SIDES[-1]
    fwd_tip = np.array([side_tip[1], -side_tip[0]])  # downhill forward tangent
    w_tip = apron_ws[-1]
    z_tip = apron_zs[-1]
    fan_arc = [
        p_tip + np.cos(th) * w_tip * side_tip + np.sin(th) * 0.62 * fwd_tip
        for th in np.linspace(np.pi, 0.0, 9)
    ]
    fan_zs = [
        z_tip - 0.015 * np.sin(th) for th in np.linspace(np.pi, 0.0, 9)
    ]
    # Closed convex semi-elliptical fan (counter-clockwise in XY for positive signed volume)
    b.loft(
        "TerraceSteps_ApronFanBed",
        [(*xy(*p), 48.0) for p in fan_arc],
        [(*xy(*p), z - 0.14) for p, z in zip(fan_arc, fan_zs)],
        MAT_PAVING,
        "Terrain",
    )
    b.loft(
        "TerraceSteps_ApronFan",
        [(*xy(*p), z - 0.14) for p, z in zip(fan_arc, fan_zs)],
        [(*xy(*p), z) for p, z in zip(fan_arc, fan_zs)],
        MAT_PAVING,
        "Terrain",
    )

    # Continuous smooth dressed kerb & independent tapered gravel shoulders along
    # the smooth slope, feathering down into flush grade along the open apron.
    pts, sides, edge_z = _smooth_profile()
    n_stair = len(EDGES)
    for side_tag, side in (("L", -1), ("R", 1)):
        curb_rings = []
        verge_rings = []
        for idx_p, (p, n, hz) in enumerate(zip(pts, sides, edge_z)):
            # Smoothly feather kerb height and width down into turf on the apron
            apron_t = max(0.0, (idx_p - (n_stair - 1)) / max(1, len(pts) - n_stair))
            w_in = 1.72 if idx_p < n_stair else apron_ws[idx_p - (n_stair - 1)] - 0.02
            w_mid = w_in + 0.16 * (1.0 - 0.35 * apron_t)
            w_out = w_mid + 0.95 * (1.0 - 0.25 * apron_t)
            hz_eff = hz - 0.04 * apron_t
            curb_in_dz = -0.015 - 0.055 * apron_t
            curb_out_dz = -0.09 - 0.10 * apron_t
            verge_out_dz = -0.42 + 0.12 * apron_t
            p_in = p + side * w_in * n
            p_mid = p + side * w_mid * n
            p_out = p + side * w_out * n
            if side == 1:
                curb_rings.append(
                    [
                        (*xy(*p_in), hz_eff - 1.15),
                        (*xy(*p_mid), hz_eff - 1.15),
                        (*xy(*p_mid), hz_eff + curb_out_dz),
                        (*xy(*p_in), hz_eff + curb_in_dz),
                    ]
                )
                verge_rings.append(
                    [
                        (*xy(*p_mid), hz_eff - 1.20),
                        (*xy(*p_out), hz_eff - 1.20),
                        (*xy(*p_out), hz_eff + verge_out_dz),
                        (*xy(*p_mid), hz_eff + curb_out_dz),
                    ]
                )
            else:
                curb_rings.append(
                    [
                        (*xy(*p_mid), hz_eff - 1.15),
                        (*xy(*p_in), hz_eff - 1.15),
                        (*xy(*p_in), hz_eff + curb_in_dz),
                        (*xy(*p_mid), hz_eff + curb_out_dz),
                    ]
                )
                verge_rings.append(
                    [
                        (*xy(*p_out), hz_eff - 1.20),
                        (*xy(*p_mid), hz_eff - 1.20),
                        (*xy(*p_mid), hz_eff + curb_out_dz),
                        (*xy(*p_out), hz_eff + verge_out_dz),
                    ]
                )
        b.loft_chain(f"TerraceSteps_Curb{side_tag}", curb_rings, MAT_TRIM, "Terrain")
        b.loft_chain(f"TerraceSteps_Verge{side_tag}", verge_rings, MAT_ROCK, "Terrain")

    # Sparse refined lamp standards along the outer banks, well clear of the 3.48 m walk.
    for i, sign in ((2, -1), (13, -1), (28, -1), (40, -1), (18, 1), (36, 1)):
        p = UPPER_FLIGHT[i, :2] + sign * SIDES[i] * 2.68
        _lamp_standard(b, i, p, HEIGHTS[i])
