"""Rear depth study. Seat the two distant peaks on the garden range."""

from . import lantern
from ..upper import towers
from ..upper.common import (
    GALLERY_ANGLE,
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    VIEW_ANGLE,
    hit,
    point,
    rect_ring,
    un,
    xy,
)

GROUP = "Towers"
# Distances along A's horizontal viewing direction. Further than this the
# drum starts cutting the lawn silhouette, or the peak hides the garden.
CONE_D = 240.8
PEAK_D = 255.3


def _cone(b):
    s, d, tip = hit(3541, 370, CONE_D)
    cx, cy = xy(s, d)

    def drum(label, levels, mat=MAT_WALL):
        b.profile_tower(
            "HighCone_" + label,
            cx,
            cy,
            [(z, r, r) for z, r in levels],
            sides=20,
            yaw_deg=GALLERY_ANGLE,
            mat=mat,
            group=GROUP,
        )

    # Winter drum edges x3470–3610. The eave flares to x3455–3624 at v615.
    drum(
        "Body",
        [
            (56, 3.83),
            (64.3, 3.83),
            (67, 3.42),
            (86, 3.35),
            (87, 3.53),
            (108.9, 3.53),
            (109.95, 3.85),
            (110.4, 3.95),
        ],
    )
    for i, z in enumerate((67, 76.5, 86.9, 95.2, 102.7, 109.9)):
        r = 3.57 if z < 86 else 3.73 if z < 109 else 4.03
        drum(
            f"Course{i}", [(z - 0.24, r - 0.1), (z - 0.08, r), (z + 0.12, r)], MAT_TRIM
        )
    for i in range(10):
        angle = GALLERY_ANGLE + 9 + i * 36
        for j, z in enumerate((78.1, 89.4, 97.35, 104.15)):
            radius = 3.30 if j == 0 else 3.48
            for suffix, r, width, a, h, role in (
                ("Light", radius, 0.77, z, 2.1, MAT_DARK),
                ("Sill", radius + 0.06, 1.02, z - 0.17, 0.2, MAT_TRIM),
                ("Head", radius + 0.03, 0.95, z + 2.1, 0.13, MAT_TRIM),
            ):
                b.box(
                    f"HighCone_{suffix}_{i}_{j}",
                    *towers._local_xy(cx, cy, r, 0, angle),
                    0.23,
                    width,
                    a,
                    a + h,
                    angle,
                    role,
                    GROUP,
                )
    # Slightly swept skirt below the steep spire, then a slender apex.
    drum("Skirt", [(110.32, 4.06), (111.55, 3.37), (114.35, 2.45)], MAT_SLATE)
    b.pyramid(
        "HighConeCap",
        cx,
        cy,
        2.45,
        2.45,
        114.35,
        tip,
        sides=20,
        yaw_deg=GALLERY_ANGLE,
        mat=MAT_SLATE,
        group=GROUP,
    )


def _peak(b):
    s, d, tip = hit(3831, 189, PEAK_D)
    u, n = un(*xy(s, d))
    # The central pier at U=4.45 and the new rear range share this load.
    # Spring from behind the existing wall, spread onto its roof above
    # the visible merlons, then corbel the upper storeys out over the pier.
    apex_n = n
    n = 0.86
    levels = [
        (56, 7.9, 6.27, 10.44),
        (88.7, 7.9, 6.27, 10.44),
        (92.1, 8.1, 0.24, 10.44),
        (98, 8.1, 0.24, 7.4),
        (102.6, 8.4, -1.1, 5.3),
        (103, 8.8, -1.25, 5.3),
        (109.3, 8.8, -1.25, 5.3),
        (109.6, 8.8, n - 3.1, n + 3.1),
        (116.7, 8.8, n - 3.1, n + 3.1),
        (117.4, 9.3, n - 3.4, n + 3.4),
    ]
    b.loft_chain(
        "HighFarPeak_Shaft",
        [
            [
                (*p, z)
                for p in rect_ring(*point(u, (a + c) / 2), width, c - a, GALLERY_ANGLE)
            ]
            for z, width, a, c in levels
        ],
        MAT_WALL,
        GROUP,
    )
    for i, z in enumerate((103, 109.6, 114.5, 117.4)):
        b.gbox(
            f"HighFarPeak_Band{i}",
            u - 4.68,
            u + 4.68,
            -1.4 if i == 0 else n - 3.44,
            5.42 if i == 0 else n + 3.44,
            z,
            z + 0.31,
            MAT_TRIM,
            GROUP,
        )
    for j in range(4):
        a = u - 3.15 + j * 2.1
        for i, z in enumerate((105, 111, 115.3)):
            b.gbox(
                f"HighFarPeak_Light{j}_{i}",
                a - 0.42,
                a + 0.42,
                5.24 if i == 0 else n + 3.04,
                5.37 if i == 0 else n + 3.15,
                z,
                z + (1.48 if i == 2 else 2.35),
                MAT_DARK,
                GROUP,
            )
    # The cap is a true four-hip pyramid. Its front eave crosses v465.
    ring = [(*p, 117.70) for p in rect_ring(*point(u, n), 9.55, 7.06, GALLERY_ANGLE)]
    b.solid(
        "HighFarPeakCap",
        ring + [(*point(u, apex_n), tip)],
        [(3, 2, 1, 0)] + [(i, (i + 1) % 4, 4) for i in range(4)],
        MAT_SLATE,
        GROUP,
    )
    for i, sign in enumerate((-1, 1)):
        c = point(u + 4.36 * sign, n + 3.1)
        b.box(
            f"HighFarPeak_Bartizan{i}",
            *c,
            1.18,
            1.18,
            116.62,
            118.28,
            GALLERY_ANGLE,
            MAT_WALL,
            GROUP,
        )
        b.pyramid(
            f"HighFarPeak_Pinnacle{i}",
            *c,
            0.87,
            0.87,
            118.27,
            120.14,
            sides=4,
            yaw_deg=GALLERY_ANGLE + 45,
            mat=MAT_SLATE,
            group=GROUP,
        )


def _forehouse(b):
    """Low pitched return tucked into the lantern at winter x3790–4020."""
    yaw = VIEW_ANGLE - 24

    def pos(s, d):
        return towers._local_xy(*xy(29.25, 219.45), s - 29.3, d - 218, yaw)

    def box(name, s, d, w, depth, z, top, mat=MAT_WALL):
        b.box("HighLantern_" + name, *pos(s, d), w, depth, z, top, yaw, mat, GROUP)

    box("Forehouse", 29.3, 218, 7.95, 6.35, 56, 91.2)
    box("ForeEave", 29.3, 218, 8.25, 6.58, 90.86, 91.25, MAT_TRIM)
    b.gable(
        "HighLantern_ForeRoof",
        *pos(29.3, 218),
        8.55,
        6.98,
        91.2,
        95.28,
        yaw,
        MAT_SLATE,
        GROUP,
    )
    box("ForeStack", 26.63, 219, 1.57, 1.38, 92, 98.8)
    box("StackLip", 26.63, 219, 1.78, 1.56, 98.66, 99.03, MAT_TRIM)
    box("StackNeck", 26.63, 219, 1.68, 1.48, 97.62, 97.81, MAT_TRIM)
    box("StackPot", 26.63, 219, 1.1, 0.89, 99, 99.53)
    for i in range(3):
        x = 27.1 + i * 2.2
        for j, t in enumerate((-0.51, 0.51)):
            box(f"ForeJamb{i}_{j}", x + t, 214.78, 0.18, 0.32, 88.5, 89.99, MAT_TRIM)
        taper = [
            [
                (*pos(x + dx, d), z)
                for dx, z in (
                    (-0.42, 89.91),
                    (0.42, 89.91),
                    (0.32, 90.23),
                    (0, 90.43),
                    (-0.32, 90.23),
                )
            ]
            for d in (214.69, 214.93)
        ]
        b.loft_chain(f"HighLantern_ForeHead{i}", taper, MAT_DARK, GROUP)
        box(f"ForeLight{i}", 27.1 + i * 2.2, 214.83, 0.82, 0.23, 88.5, 89.94, MAT_DARK)
        box(f"ForeSill{i}", 27.1 + i * 2.2, 214.74, 1.26, 0.31, 88.35, 88.53, MAT_TRIM)


def build(b):
    lantern.build(b)
    _forehouse(b)
    _cone(b)
    _peak(b)
