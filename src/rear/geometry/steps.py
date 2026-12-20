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

# Open level paved apron extending forward from EDGES[-1] to meet the crop-edge cue
# E(185, 1179) / W(3979, 1996) without any connection to the independent L3 crossing.
APRON_POINTS = np.array(
    [
        EDGES[-1],
        (31.35, 183.65),
        (30.92, 181.90),
        (30.15, 180.22),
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
    # Edge elevations along the continuous nosing slope (no 0.18 m sawtooth)
    edge_z = np.empty(len(pts), dtype=float)
    edge_z[0] = HEIGHTS[0]
    edge_z[1] = HEIGHTS[0]
    edge_z[2:23] = np.linspace(HEIGHTS[1], HEIGHTS[22], 21)
    edge_z[23] = HEIGHTS[22]
    edge_z[24:45] = np.linspace(HEIGHTS[23], HEIGHTS[44], 21)
    edge_z[45:] = APRON_Z
    return pts, sides, edge_z


def grade(s, d, z):
    """Cut the actual stair and open apron into a wide bank. Leave both sides open."""
    nearest = np.full_like(s, np.inf)
    target = np.zeros_like(s)
    all_a = np.vstack((EDGES[:-1], APRON_POINTS[:-1]))
    all_c = np.vstack((EDGES[1:], APRON_POINTS[1:]))
    all_h = np.r_[HEIGHTS, np.full(len(APRON_POINTS) - 1, APRON_Z)]
    for a, c, h in zip(all_a, all_c, all_h):
        dx, dy = c - a
        t = np.clip(((s - a[0]) * dx + (d - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
        distance = np.hypot(s - a[0] - dx * t, d - a[1] - dy * t)
        use = distance < nearest
        nearest[use] = distance[use]
        target[use] = h
    # Smooth cross-slope meeting the tapered gravel shoulder without carving
    # a trench beside the treads or burying the apron edge.
    bank = np.clip((nearest - 2.35) / 7.8, 0, 1)
    blend = bank**2 * (3 - 2 * bank)
    return blend * z + (1 - blend) * (target - 0.18 + bank * 0.56)


def _lamp_standard(b, idx, p, z):
    """Slender Gothic cast-iron lamp standard with stepped plinth, framed cage and hood."""
    wx, wy = xy(*p)
    # 1. Grounded octagonal base plinth seated deeply into the bank.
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
    # 2. Slender tapered shaft with mid-collar and octagonal lantern cradle.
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
    # 3. Recessed tapered glazing (smaller than the metal cage & hood).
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
    # 4. Four external wrought-iron corner bars framing the lantern glass.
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
    # 5. Overhanging stepped lantern hood and small terminal finial.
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

        # Full-width bed matches paving outer width so no side riser floats.
        slab("Bed", 0, 1, 1.74, 49, h - 0.135, MAT_PAVING)
        slab("Flag", 0, 1, 1.74, h - 0.14, h, MAT_PAVING)
        if i not in (0, 22, 44):
            # Flush with outer paving width (1.74 m), slight 22 mm front lip only.
            slab("Nose", 0.85, 1.022, 1.74, h - 0.058, h + 0.002, MAT_TRIM)

    # Open level paved apron extending forward from the foot landing to the crop cue.
    for i in range(len(APRON_POINTS) - 1):
        a, c = APRON_POINTS[i : i + 2]
        left, right = APRON_SIDES[i : i + 2]
        ps = [
            p + sign * 1.74 * ((1 - t) * left + t * right)
            for t, sign in ((0, -1), (0, 1), (1, 1), (1, -1))
            for p in [a + t * (c - a)]
        ]
        b.loft(
            f"TerraceSteps_ApronBed{i}",
            [(*xy(*p), 48.0) for p in ps],
            [(*xy(*p), APRON_Z - 0.135) for p in ps],
            MAT_PAVING,
            "Terrain",
        )
        b.loft(
            f"TerraceSteps_ApronFlag{i}",
            [(*xy(*p), APRON_Z - 0.14) for p in ps],
            [(*xy(*p), APRON_Z) for p in ps],
            MAT_PAVING,
            "Terrain",
        )

    # Continuous smooth dressed kerb & independent tapered gravel shoulders along
    # the smooth slope (replaces per-step dark shoulder strips completely).
    pts, sides, edge_z = _smooth_profile()
    for side_tag, side in (("L", -1), ("R", 1)):
        curb_rings = []
        verge_rings = []
        for p, n, hz in zip(pts, sides, edge_z):
            p_in = p + side * 1.72 * n
            p_mid = p + side * 1.88 * n
            p_out = p + side * 2.85 * n
            # Counter-clockwise cross-section around forward tangent so loft_chain is outward
            if side == 1:
                curb_rings.append(
                    [
                        (*xy(*p_in), hz - 1.15),
                        (*xy(*p_mid), hz - 1.15),
                        (*xy(*p_mid), hz - 0.09),
                        (*xy(*p_in), hz - 0.015),
                    ]
                )
                verge_rings.append(
                    [
                        (*xy(*p_mid), hz - 1.20),
                        (*xy(*p_out), hz - 1.20),
                        (*xy(*p_out), hz - 0.44),
                        (*xy(*p_mid), hz - 0.09),
                    ]
                )
            else:
                curb_rings.append(
                    [
                        (*xy(*p_mid), hz - 1.15),
                        (*xy(*p_in), hz - 1.15),
                        (*xy(*p_in), hz - 0.015),
                        (*xy(*p_mid), hz - 0.09),
                    ]
                )
                verge_rings.append(
                    [
                        (*xy(*p_out), hz - 1.20),
                        (*xy(*p_mid), hz - 1.20),
                        (*xy(*p_mid), hz - 0.09),
                        (*xy(*p_out), hz - 0.44),
                    ]
                )
        b.loft_chain(f"TerraceSteps_Curb{side_tag}", curb_rings, MAT_TRIM, "Terrain")
        b.loft_chain(f"TerraceSteps_Verge{side_tag}", verge_rings, MAT_ROCK, "Terrain")

    # Sparse refined lamp standards along the outer banks, well clear of the 3.48 m walk.
    for i, sign in ((2, -1), (13, -1), (28, -1), (40, -1), (18, 1), (36, 1)):
        p = UPPER_FLIGHT[i, :2] + sign * SIDES[i] * 2.68
        _lamp_standard(b, i, p, HEIGHTS[i])
