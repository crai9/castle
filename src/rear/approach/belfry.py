"""Rear-only dressings on the shared clock tower and the approach lantern."""

from math import cos, pi, radians, sin, tau

from study import surfaces
from study.masonry import Block, Face, DARK, LEAD, TRIM, WALL, radial
from .common import P4_DATUMS, VIEW_ANGLE, hit, xy


def _clock(b):
    # The north face has a bare stone boss. Keep the south dial untouched.
    f = Face(b, 65, 20.9, pi)
    b.add_disk_xz(65, 21.13, 21.22, 103, radius=1.53, segments=48, mat=DARK)
    for i in range(48):
        a = i * tau / 48

        def sector(r0, r1, half, depth, mat):
            f.panel(
                [
                    (r * sin(a + t), 103 + r * cos(a + t))
                    for r, t in ((r0, -half), (r1, -half), (r1, half), (r0, half))
                ],
                0.23,
                depth,
                mat,
            )

        sector(1.46, 1.74, pi / 48, 0.48, TRIM)
        if i % 4 == 0:
            sector(1.06, 1.39, 0.055, 0.38, TRIM)
    for x, h in ((-0.78, 0.45), (0.61, 0.97)):
        f.panel(
            [(-0.09, 102.94), (0.09, 102.94), (x + 0.06, 103 + h), (x - 0.06, 103 + h)],
            0.31,
            0.44,
        )
    f.hood(0, 4.0, 103, 2.21, 0.24, -0.08, 0.54)
    f.box(0, 5.15, 100.66, 100.97, -0.05, 0.52)
    for side in (-1, 1):
        f.box(side * 2.12, 0.24, 100.92, 103.02, -0.08, 0.49)
        f.box(side * 2.12, 0.54, 102.77, 103.1, -0.08, 0.58)


def _chamber(b):
    # Winter lip 1448..1708 at y715. Retain the ledge and arch spring.
    for f in radial(b, 65, 16, 4.9, 4):
        for z in (99.5, 106.6, 117.0):
            f.box(0, 10.12, z + 0.35, z + 0.46, -0.12, 0.50)
        for side in (-1, 1):
            x = side * 3.04
            f.box(x, 0.28, 107.2, 113.52, -0.12, 0.39)
            f.box(x, 0.48, 113.22, 113.53, -0.12, 0.45)
            # Knee braces behind the arch, clear of the bell mouth.
            f.box(side * 3.17, 0.46, 113.35, 113.87, -2.78, -1.94, DARK)
            f.panel(
                [
                    (side * u, z)
                    for u, z in (
                        (2.89, 113.52),
                        (3.34, 113.52),
                        (3.34, 114.00),
                        (0.48, 116.24),
                        (0.05, 115.99),
                    )
                ],
                -2.70,
                -2.35,
                DARK,
            )
        f.hood(0, 5.91, 113.5, 3.62, 0.14, -0.08, 0.44)
        f.box(0, 6.54, 115.86, 116.32, -2.76, -2.35, DARK)
    # Three pinnacles read against the sky at about (1470,380),
    # (1530,360), (1655,380). The fourth is behind the roof.
    for x in (61.96, 68.04):
        for y in (12.47, 19.53):
            for width, lo, hi, mat in (
                (1.85, 117.6, 121.02, WALL),
                (2.19, 120.9, 121.31, TRIM),
                (1.01, 121.28, 122.04, TRIM),
            ):
                b.add_box(
                    x - width / 2,
                    x + width / 2,
                    y - width / 2,
                    y + width / 2,
                    lo,
                    hi,
                    mat=mat,
                )
            for lo, hi, r, t in (
                (122, 122.58, 0.45, 0.72),
                (122.58, 123.03, 0.72, 0.42),
                (123.03, 125.08, 0.48, 0.025),
            ):
                b.add_cylinder(x, y, lo, hi, r, t, 8, mat=LEAD)


def _lantern(b):
    d = P4_DATUMS["left_lantern_d"]
    s, _, tip = hit(1346, 595, d)
    x, y = xy(s, d)
    for f in radial(b, x, y, 2.76, 8, radians(VIEW_ANGLE) * 8 / tau):
        f.hood(0, 1.44, 96.07, 1.98, 0.21, -0.62, 0.29, LEAD)
        for side in (-1, 1):
            f.box(side * 0.82, 0.21, 93.61, 96.09, -0.61, 0.28, LEAD)
            f.hood(side * 0.34, 0.58, 95.85, 0.92, 0.10, -0.48, 0.13)
        f.box(0, 0.12, 93.61, 95.88, -0.49, 0.14)
        for side in (-1, 1):
            f.panel(
                [
                    (side * u, z)
                    for u, z in ((0, 101.36), (1, 98.28), (0.85, 98.18), (0, 100.88))
                ],
                -0.52,
                0.34,
                LEAD,
            )
        f.box(0, 2.36, 98.04, 98.32, -0.72, 0.1, DARK)
        for z in (78.3, 84.4):
            f.hood(0, 0.92, z + 2.74, 1.16, 0.14, -0.65, 0.08)
    # Folded hips stop short of the locked tip.
    for f in radial(b, x, y, 0, 8, radians(VIEW_ANGLE) * 8 / tau + 0.5):
        b.loft_chain(
            [
                [
                    f.point(u, r + v, z)
                    for u, v in (
                        (-0.055, -0.12),
                        (0.055, -0.12),
                        (0.055, 0.06),
                        (-0.055, 0.06),
                    )
                ]
                for r, z in ((2.96, 99.1), (0.296, 99.1 + 0.9 * (tip - 99.1)))
            ],
            LEAD,
        )


def build(collection):
    b = Block("Rear_BelfryDressings")
    _clock(b)
    _chamber(b)
    _lantern(b)
    surfaces.project(b.place(collection))
