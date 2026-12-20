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
    """T3 small interrupted stepped path near winter (5000, 2100), independent of L3.

    Two short partly-embedded flagstone/step flights separated by a rocky gap,
    >14 m west and >5 m above the L3 lower crossing, ending deliberately in natural slope.
    """

    def flight_seg(tag, p0, p1, z0, n_steps, lead_in, lead_out, half_w=1.08):
        p0 = np.asarray(p0, float)
        p1 = np.asarray(p1, float)
        vec = p1 - p0
        length = float(np.linalg.norm(vec))
        axis = vec / length
        perp = np.array([-axis[1], axis[0]])
        rise = 0.18
        tread = (length - lead_in - lead_out) / max(n_steps, 1)

        def band(name, t_a, t_b, z_hi, mat=MAT_PAVING, hw=half_w, z_lo=42.0):
            pts = [
                p0 + t * axis + side * hw * perp
                for t, side in ((t_a, -1), (t_b, -1), (t_b, 1), (t_a, 1))
            ]
            b.loft(
                name,
                [(*xy(*p), z_lo) for p in pts],
                [(*xy(*p), z_hi) for p in pts],
                mat,
                GROUP,
            )

        # Lower worn landing + discrete steps + upper landing
        band(f"MidSlopeRetaining_Path{tag}In", 0.0, lead_in, z0)
        pos = lead_in
        z = z0
        for k in range(n_steps):
            z += rise
            band(f"MidSlopeRetaining_Path{tag}Step{k}", pos, pos + tread + 0.02, z)
            band(
                f"MidSlopeRetaining_Path{tag}Nose{k}",
                pos - 0.02,
                pos + 0.09,
                z + 0.002,
                MAT_TRIM,
                hw=half_w,
                z_lo=z - 0.06,
            )
            pos += tread
        band(f"MidSlopeRetaining_Path{tag}Out", pos, length, z)
        # Subtle low stone edge kerb along downhill outer edge (-half_w)
        z_end = z
        curb_pts = [
            p0 + t * axis + side * perp
            for t, side in (
                (0.20, -half_w - 0.16),
                (length - 0.20, -half_w - 0.16),
                (length - 0.20, -half_w + 0.04),
                (0.20, -half_w + 0.04),
            )
        ]
        curb_zs = [z0 + 0.10, z_end + 0.10, z_end + 0.10, z0 + 0.10]
        b.loft(
            f"MidSlopeRetaining_Path{tag}Curb",
            [(*xy(*p), z0 - 1.2) for p in curb_pts],
            [(*xy(*p), zh) for p, zh in zip(curb_pts, curb_zs)],
            MAT_TRIM,
            GROUP,
        )

    # Fragment A: W=(4910, 2125) -> (5030, 2090) passing directly through (5000, 2100)
    flight_seg("A", (61.20, 170.45), (65.90, 171.85), 53.95, 6, 1.15, 0.95)
    # Natural rocky interruption across S=65.9..68.4, D=171.85..172.65
    # Fragment B: W=(5090, 2070) -> (5220, 2025) ascending gently toward lower retaining toe
    flight_seg("B", (68.40, 172.65), (73.50, 174.45), 55.45, 6, 1.00, 1.25)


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
