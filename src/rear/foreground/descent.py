"""Lower approach, independent bridge, east lower switchback shelf and interrupted path."""

import numpy as np

from ..geometry import traverse
from ..mass import xy
from .common import (
    MAT_CRAG,
    MAT_PAVING,
    MAT_RETAINING,
    MAT_ROCK,
    MAT_TRIM,
    MAT_WALL,
    VIEW_ANGLE,
    sd_box,
    sd_pointed_arch_spandrel,
)

GROUP = "LowerDescent"

LOWER_FLIGHT = traverse.LOWER_FLIGHT
BRIDGE = traverse.BRIDGE
HILLSIDE = traverse.HILLSIDE
WALK = traverse.WALK

# T3 east lower switchback wall across winter x=4800..5150, with inward returns.
EAST_LOWER_RETURN = [
    (59.20, 179.20, 61.70),
    (59.53, 177.00, 61.70),
    (64.00, 176.00, 60.05),
    (70.09, 177.50, 58.98),
    (75.27, 179.50, 59.50),
    (76.60, 181.80, 59.40),
]


def _build_retaining_arcade(b):
    """Build 3-bay shallow stone-backed retaining segment (used by standalone descent.build tests)."""
    s0, s1 = 37.80, 45.80
    d0, d1 = 192.60, 195.00
    z_bot = 46.00
    z_sill = 56.20
    z_top = 61.30

    sd_box(b, "RetainingArcade_Core", s0, s1, d0 + 0.65, d1, z_bot, z_top, MAT_RETAINING, GROUP)
    sd_box(b, "RetainingArcade_Plinth", s0 - 0.25, s1 + 0.25, d0 - 0.25, d1 + 0.15, z_bot, z_sill, MAT_RETAINING, GROUP)
    sd_box(b, "RetainingArcade_Sill", s0 - 0.28, s1 + 0.28, d0 - 0.30, d1 + 0.15, z_sill - 0.25, z_sill + 0.12, MAT_TRIM, GROUP)

    bays = np.linspace(s0, s1, 4)
    for bi, (ba, bc) in enumerate(zip(bays, bays[1:])):
        sd_box(b, f"RetainingArcade_PierL_{bi}", ba, ba + 0.56, d0, d0 + 0.70, z_sill, z_top, MAT_WALL, GROUP)
        sd_box(b, f"RetainingArcade_PierR_{bi}", bc - 0.56, bc, d0, d0 + 0.70, z_sill, z_top, MAT_WALL, GROUP)
        sd_box(b, f"RetainingArcade_Butt_{bi}", ba - 0.18, ba + 0.32, d0 - 0.36, d0 + 0.08, z_bot, z_top - 0.30, MAT_RETAINING, GROUP)
        sd_box(b, f"RetainingArcade_Back_{bi}", ba + 0.52, bc - 0.52, d0 + 0.45, d0 + 0.70, z_sill + 0.08, z_top - 0.65, MAT_RETAINING, GROUP)
        sd_pointed_arch_spandrel(
            b,
            f"RetainingArcade_Arch_{bi}",
            ba + 0.56,
            bc - 0.56,
            d0,
            d0 + 0.70,
            z_spring=z_top - 1.95,
            z_head=z_top - 0.72,
            z_top=z_top,
            open_width=(bc - ba) - 1.18,
            segs=4,
            along_d=False,
            mat=MAT_WALL,
            group=GROUP,
        )
    sd_box(b, "RetainingArcade_Butt_3", s1 - 0.32, s1 + 0.18, d0 - 0.36, d0 + 0.08, z_bot, z_top - 0.30, MAT_RETAINING, GROUP)
    sd_box(b, "RetainingArcade_Coping", s0 - 0.32, s1 + 0.32, d0 - 0.34, d1 + 0.24, z_top - 0.05, z_top + 0.30, MAT_TRIM, GROUP)


def _inclined_outcrop(b, name, sc, dc, rx, ry, z_bed, z_top, dip_s, dip_d, yaw_off, mat):
    """Broad inclined stratified rock outcrop (replaces vertical blob/fluted crags)."""
    cx, cy = xy(sc, dc)
    angles = np.deg2rad([0, 42, 92, 144, 198, 254, 308])
    rmult = [1.08, 0.88, 1.14, 0.90, 1.06, 0.84, 0.96]
    rot = np.deg2rad(VIEW_ANGLE + yaw_off)
    c, s = np.cos(rot), np.sin(rot)
    rmat = np.array([[c, s], [-s, c]])

    def ring(scale, shift_d, z_base, slope_scale=1.0):
        pts = []
        for ang, m in zip(angles, rmult):
            ls = np.cos(ang) * rx * m * scale
            ld = np.sin(ang) * ry * m * scale + shift_d
            wx, wy = np.array([cx, cy]) + np.array([ls, ld]) @ rmat
            zv = z_base + slope_scale * (dip_s * ls + dip_d * ld)
            pts.append((float(wx), float(wy), float(zv)))
        return pts

    b.loft_chain(
        name,
        [
            ring(1.32, -0.85, z_bed, 0.0),
            ring(1.16, -0.55, z_top - 2.6, 0.65),
            ring(1.04, -0.22, z_top - 0.95, 0.90),
            ring(0.84, -0.05, z_top - 0.30, 1.0),
            ring(0.56, 0.12, z_top, 1.0),
        ],
        mat=mat,
        group=GROUP,
    )


def _interrupted_path(b):
    """T3 contour-hugging, partly buried weathered flagstone tread bands near W(5000, 2100).

    Two short organic stone step fragments separated by a rocky gap (>9 m west and
    >5 m above the L3 lower crossing), feathered into the natural contour at both ends
    with no tall boxy skirts or rigid curbs.
    """

    def tread_band(tag, p0, p1, z0, z1, n_stones, seed):
        rng = np.random.default_rng(seed)
        p0 = np.asarray(p0, float)
        p1 = np.asarray(p1, float)
        vec = p1 - p0
        length = float(np.linalg.norm(vec))
        axis = vec / length
        perp = np.array([-axis[1], axis[0]])
        step_len = length / n_stones
        for k in range(n_stones):
            frac = (k + 0.5) / n_stones
            # Taper width and proud exposure smoothly at both ends so stones
            # emerge organically from the slope and feather back into turf/rock.
            end_taper = min(1.0, min(frac, 1.0 - frac) / 0.28)
            half_w = 0.54 + 0.38 * end_taper + rng.uniform(-0.06, 0.06)
            lat_shift = rng.uniform(-0.09, 0.09)
            t_a = k * step_len + 0.025
            t_b = (k + 1) * step_len - 0.015
            # Stepped top surface climbing gently along contour; end stones settle
            # flush with terrain bench while middle treads stand 6-12 cm proud.
            z_top = z0 + (z1 - z0) * frac + (0.045 * end_taper - 0.025)
            embed = 0.65 + 0.25 * end_taper
            # Slight irregular trapezoidal flag plan (organic weathered masonry)
            w_l0 = half_w * rng.uniform(0.92, 1.05)
            w_r0 = half_w * rng.uniform(0.92, 1.05)
            w_l1 = half_w * rng.uniform(0.92, 1.05)
            w_r1 = half_w * rng.uniform(0.92, 1.05)
            top_pts = [
                p0 + t_a * axis + (lat_shift - w_l0) * perp,
                p0 + t_b * axis + (lat_shift - w_l1) * perp,
                p0 + t_b * axis + (lat_shift + w_r1) * perp,
                p0 + t_a * axis + (lat_shift + w_r0) * perp,
            ]
            # Slight downward batter on outer edges so stone seats smoothly into soil
            bot_pts = [
                p0 + (t_a - 0.06) * axis + (lat_shift - w_l0 - 0.14) * perp,
                p0 + (t_b + 0.06) * axis + (lat_shift - w_l1 - 0.14) * perp,
                p0 + (t_b + 0.06) * axis + (lat_shift + w_r1 + 0.14) * perp,
                p0 + (t_a - 0.06) * axis + (lat_shift + w_r0 + 0.14) * perp,
            ]
            # Subtle downhill pitch on outer edge (3 cm) so snow/rain sheds naturally
            top_zs = [z_top - 0.03, z_top - 0.03, z_top + 0.01, z_top + 0.01]
            b.loft(
                f"MidSlopeRetaining_Path{tag}Flag{k}",
                [(*xy(*p), z_top - embed) for p in bot_pts],
                [(*xy(*p), zt) for p, zt in zip(top_pts, top_zs)],
                MAT_PAVING if k % 3 != 1 else MAT_TRIM,
                GROUP,
            )

    # Fragment A: W=(4920, 2126) -> (5022, 2094) passing directly through (5000, 2100)
    tread_band("A", (61.80, 170.80), (65.80, 172.00), 53.85, 54.75, 7, seed=5001)
    # Natural rocky/turf interruption across S=65.8..68.2, D=172.0..172.8
    # Fragment B: W=(5082, 2072) -> (5183, 2037) ascending gently toward lower retaining toe
    tread_band("B", (68.20, 172.80), (72.40, 174.40), 55.35, 56.25, 7, seed=5002)


def _build_lower_descent_and_shelves(b):
    # Preserve approved L1-L3 bridge, abutments, valley cut & hillside steps untouched!
    traverse.build(b)

    # T3 East lower switchback retaining wall (winter x=4800..5150, crest Z=59.0..61.7)
    pts = np.array(EAST_LOWER_RETURN, float)
    axis = np.diff(pts[:, :2], axis=0)
    runs = np.linalg.norm(axis, axis=1)
    normals = axis[:, ::-1] * [-1, 1] / runs[:, None]
    bisector = normals[1:] + normals[:-1]
    mitres = np.vstack(
        (
            normals[0],
            bisector / np.sum(normals[1:] * bisector, axis=1)[:, None],
            normals[-1],
        )
    )
    width = 0.78
    for i, length in enumerate(runs):

        def ring(start, end, back, front, dz, flat=False):
            out = []
            for t, off in ((start, front), (end, front), (end, back), (start, back)):
                s, d, h = pts[i] * (1 - t) + pts[i + 1] * t
                n = (1 - t) * mitres[i] + t * mitres[i + 1]
                out.append((*xy(s + off * n[0], d + off * n[1]), dz if flat else h + dz))
            return out

        b.loft(
            f"MidSlopeRetaining_Wall{i}",
            ring(0, 1, width, 0, 38.0, True),
            ring(0, 1, width, 0, 0.0),
            MAT_RETAINING,
            GROUP,
        )
        n_caps = max(2, round(length / 0.85))
        for j in range(n_caps):
            a, c = (j + 0.02) / n_caps, (j + 0.98) / n_caps
            h = 0.20 + 0.04 * np.sin(4 * i + 3 * j)
            b.loft(
                f"MidSlopeRetaining_Coping{i}_{j}",
                ring(a, c, width + 0.06, -0.08, -0.07),
                ring(a, c, width + 0.06, -0.08, h),
                MAT_TRIM,
                GROUP,
            )
        # Narrow terrace shelf behind the main exposed faces (skip short end returns)
        if 0 < i < len(runs) - 1:
            b.loft(
                f"MidSlopeRetaining_Shelf{i}",
                ring(0.02, 0.98, 2.35, 0.55, 38.0, True),
                ring(0.02, 0.98, 2.35, 0.55, -0.82),
                MAT_PAVING,
                GROUP,
            )

    # Two battered corner piers grounding the switchback turns
    for i, (s, d, z) in enumerate((EAST_LOWER_RETURN[2], EAST_LOWER_RETURN[3])):
        sd_box(
            b,
            f"MidSlopeRetaining_Butt{i}",
            s - 0.52,
            s + 0.52,
            d - 0.65,
            d + 0.45,
            38.0,
            z + 0.08,
            MAT_RETAINING,
            GROUP,
        )
        sd_box(
            b,
            f"MidSlopeRetaining_PierCap{i}",
            s - 0.60,
            s + 0.60,
            d - 0.72,
            d + 0.52,
            z + 0.04,
            z + 0.24,
            MAT_TRIM,
            GROUP,
        )

    # T3 small interrupted stepped path near W=(5000, 2100), independent of L3
    _interrupted_path(b)

    # T6 inclined overlapping rock outcrops softening the terrace toes (no fluted columns)
    outcrops = [
        ("DescentCrag_Ledge0", 41.5, 173.8, 4.8, 2.9, 36.0, 56.9, 0.14, 0.24, -10.0, MAT_CRAG),
        ("DescentCrag_Ledge1", 49.0, 173.5, 5.4, 3.1, 36.0, 57.5, -0.10, 0.26, 8.0, MAT_ROCK),
        ("DescentCrag_Ledge2", 56.5, 175.8, 5.2, 3.0, 36.0, 58.6, 0.16, 0.22, -14.0, MAT_CRAG),
        ("DescentCrag_Ledge3", 66.8, 173.8, 4.4, 2.5, 36.0, 56.2, -0.12, 0.25, 12.0, MAT_ROCK),
        ("DescentCrag_Ledge4", 74.5, 176.8, 5.0, 2.8, 34.0, 56.6, 0.14, 0.24, -16.0, MAT_CRAG),
        ("DescentCrag_Ledge5", 53.0, 178.4, 4.6, 2.4, 36.0, 61.3, -0.12, 0.22, 6.0, MAT_ROCK),
    ]
    for args in outcrops:
        _inclined_outcrop(b, *args)


def build(b):
    """Build all Pass 5 Lower Descent masonry and sculpted rock shelves."""
    _build_retaining_arcade(b)
    _build_lower_descent_and_shelves(b)
