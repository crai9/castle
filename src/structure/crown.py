"""Measured coping, corbel table and pitched roof of the curved IV–NT walk.

Call crown(b) on the same Curved Store as the gallery. Stations in metres
increase from Ivy toward North. Both halves share a weathered masonry return.
The fixed through walk and the bearing planes are supplied by the caller.
"""

from math import ceil, pi
from typing import NamedTuple

import numpy as np

from .mason3 import skinfaces
from .portals4 import HALF as D

INSIDE = D - 0.75
STEP = 10.045


class Section(NamedTuple):
    base: float  # lower bearing on the existing uppermost ribbon
    drip: float  # upper edge of the moulding under the carved panel
    toe: float  # lowest projecting corbel
    arch: float  # clear apex of the small arcade
    lip: float  # crest of the first projecting course above the openings
    sill: float  # floor under the parapet
    gap: float  # top of the continuous crenel coping
    cap: float  # top of each merlon
    ridge: float  # top of the lead
    overhang: float  # outer face of the corbels relative to the wall plane


IVY = Section(94.819, 94.911, 95.694, 96.392, 97.228, 98.560, 98.982, 99.585, 100.526, 0.442)
GALLERY = Section(90.431, 91.128, 91.920, 92.888, 94.181, 94.475, 94.841, 95.802, 97.735, 0.337)


def ivy_depth(z, old, sec=IVY):
    """Exterior mounting radius on the high frieze, including its corbels.

    Pass positive radii in metres, e.g. ivy_depth(z, nr + .503).
    This leaves the oriel and the lower light surrounds alone.
    """
    z = np.asarray(z)
    a, c, d = sec.drip, sec.toe, sec.arch
    f, g, h = sec.lip, sec.sill, sec.gap
    k = sec.overhang
    add = np.interp(
        z,
        [
            a - 0.425,
            a - 0.273,
            a + 0.013,
            a + 0.165,
            c - 0.29,
            c - 0.156,
            c + 0.066,
            d - 0.388,
            d - 0.196,
            f - 0.166,
            f - 0.12,
            f + 0.052,
            f + 0.155,
            g - 0.179,
            g + 0.015,
            h + 0.086,
        ],
        [
            0.088,
            0.193,
            0.198,
            0.062,
            0.055,
            0.151,
            0.119,
            k * 0.79,
            k + 0.061,
            k + 0.074,
            k + 0.156,
            k + 0.148,
            k + 0.065,
            k + 0.046,
            k + 0.089,
            k + 0.089,
        ],
    )
    return np.where(z < a - 0.425, old, np.maximum(old, D + add))


def _profile(b, name, mat, a, c, side, rz, decor=False, pitch=0.454):
    """Sweep a convex section around the same curvilinear datum as the piers."""
    if b.grey and decor:
        return
    s = np.linspace(a, c, 1 + max(1, ceil((c - a) / pitch)))
    k = np.asarray(rz)
    v = np.empty((len(s), len(k), 3))
    v[:, :, 0] = s[:, None]
    v[:, :, 1] = side * k[:, 0]
    v[:, :, 2] = k[:, 1]
    b.layers(name, mat, v, decor=decor)


def _course(b, name, mat, a, c, side, r, outer, lo, hi, decor=True, cut=0.0, joint=0.0):
    # Each course returns slightly inside its end bearing. This also keeps
    # the end faces of embedded mouldings clear of the wall's end face.
    _profile(b, name, mat, a + joint, c - joint, side, [(r, lo), (outer - cut, lo), (outer, hi), (r, hi)], decor)


def _arc_centres(a, c, ivy):
    if ivy:
        u = np.arange(14.0)
        # Aperture centres in the native large plate. The small contraction
        # over the bend is measured on the same surface as the springing.
        return a + (0.432 + 0.727 * u - 0.00234 * u * u) * ((c - a) / STEP)
    n = round((c - a) / 0.716)
    return np.linspace(a, c, n, endpoint=False) + 0.5 * (c - a) / n


def _corbel(b, side, x, width, sec):
    toe, head, k = sec.toe, sec.arch, sec.overhang
    spring = head - 0.224
    levels = [
        (toe, 0.62, 0.047),
        (toe + 0.085, 0.79, 0.097),
        (toe + 0.192, 0.88, 0.157),
        (spring - 0.09, 0.955, k * 0.794),
        (spring + 0.012, 1.0, k + 0.003),
    ]
    rings = []
    for z, f, projection in levels:
        w = width * f * 0.5
        rings.append(
            [
                (x + dx, side * r, z)
                for dx, r in ((-w, D - 0.034), (w, D - 0.034), (w, D + projection), (-w, D + projection))
            ]
        )
    b.layers("Console", "trim", rings)
    if b.grey:
        return
    # Slight oversailing abacus and a smaller stone at the heel.
    for z, p, w, h, over in [
        (spring - 0.098, k - 0.052, width + 0.032, 0.088, 0.017),
        (toe + 0.055, 0.122, width * 0.794, 0.061, 0.008),
    ]:
        b.block(
            "CorbelBands",
            "coping",
            (x, side * (D + (p - 0.016) * 0.5)),
            z,
            z + h,
            w,
            p + 0.016,
            decor=True,
            top=(1.0 + over / w, 1.061),
        )


def _arcade(b, a, c, side, sec, ivy):
    x = _arc_centres(a, c, ivy)
    outer = D + sec.overhang
    spring = sec.arch - 0.224
    # The intrados is an actual curved underside. There is no occluding
    # rectangular sill over the openings between successive corbel stones.
    cuts = np.r_[a, 0.5 * (x[1:] + x[:-1]), c]
    widths = np.minimum(0.459, (cuts[1:] - cuts[:-1]) - 0.205)
    for j, (mid, width) in enumerate(zip(x, widths)):
        assert mid - width * 0.5 > cuts[j] and mid + width * 0.5 < cuts[j + 1]
        theta = np.linspace(pi, 0.0, 13)
        arc = np.c_[mid + 0.5 * width * np.cos(theta), spring + 0.224 * np.sin(theta)]
        ab = np.vstack([[cuts[j] + 0.00053, spring], arc, [cuts[j + 1] - 0.00053, spring]])
        rings = [
            [
                (s, side * r, h)
                for r, h in (
                    (D - 0.039, z),
                    (outer - 0.007, z),
                    (outer + 0.005, sec.arch + 0.136),
                    (D - 0.039, sec.arch + 0.136),
                )
            ]
            for s, z in ab
        ]
        b.layers("Arcading", "wall", rings)
        if b.grey:
            continue
        # A narrow relieved arris on the outer edge follows each arch.
        w = width * 0.5
        carved = []
        for t in theta:
            v, h = np.cos(t), np.sin(t)
            carved.append(
                [
                    (mid + v * (w + off), side * r, spring - 0.005 + h * (0.229 + off))
                    for off, r in [
                        (-0.004, outer - 0.024),
                        (-0.004, outer + 0.023),
                        (0.056, outer + 0.039),
                        (0.056, outer - 0.024),
                    ]
                ]
            )
        b.layers("Archivolts", "trim", carved, decor=True)
    # One stone between neighbours, including the shorter end bearings.
    left = np.r_[a + 0.026, x + widths * 0.5]
    right = np.r_[x - widths * 0.5, c - 0.026]
    for l, r in zip(left, right):
        _corbel(b, side, (l + r) * 0.5, r - l - 0.004, sec)


def _panel(b, a, c, side, sec, ivy):
    d, toe, head, lip, sill = sec.drip, sec.toe, sec.arch, sec.lip, sec.sill
    k = sec.overhang
    start = sec.base - (0.161 if ivy else 0.004)
    # Near the uppermost floor the ribbon and the inside deck have different
    # top levels. Carry continuous masonry on the outer 665 mm of the ribbon.
    _course(b, "Frieze", "wall", a, c, side, INSIDE + 0.071, D, start, head + 0.167, False)
    _course(
        b, "Frieze", "wall", a, c, side, INSIDE + 0.066, D + k, head + 0.126, sill + 0.042, False, joint=0.002
    )
    _course(b, "Cornice", "trim", a, c, side, D - 0.032, D + 0.158, d - 0.246, d - 0.015, False, 0.067, 0.004)
    _course(b, "Orders", "coping", a, c, side, D + 0.006, D + 0.179, d - 0.055, d + 0.003, joint=0.006)
    _course(b, "Orders", "trim", a, c, side, D - 0.009, D + 0.118, d - 0.192, d - 0.123, joint=0.006)
    _course(b, "Orders", "trim", a, c, side, D - 0.015, D + 0.073, toe - 0.301, toe - 0.269, joint=0.004)
    _course(b, "Orders", "coping", a, c, side, D - 0.011, D + 0.101, toe - 0.25, toe - 0.177, joint=0.004)
    _course(b, "Orders", "trim", a, c, side, D - 0.018, D + 0.115, toe - 0.161, toe - 0.093, joint=0.004)
    _arcade(b, a, c, side, sec, ivy)
    _course(b, "Orders", "trim", a, c, side, D + k - 0.039, D + k + 0.049, lip - 0.257, lip - 0.179, joint=0.006)
    _course(
        b,
        "Orders",
        "trim",
        a,
        c,
        side,
        D + k - 0.038,
        D + k + 0.111,
        lip - 0.149,
        lip - 0.019,
        True,
        0.059,
        0.006,
    )
    _course(
        b, "Orders", "coping", a, c, side, D + k - 0.036, D + k + 0.119, lip - 0.057, lip + 0.016, joint=0.008
    )
    _course(
        b, "Orders", "trim", a, c, side, D + k - 0.026, D + k + 0.051, sill - 0.124, sill - 0.041, joint=0.006
    )


def _teeth(a, c, ivy):
    if ivy:
        # Native Ivy front arrises at 2659/2785, 2911/3031, 3159/3285.
        x = a + np.array([1.394, 3.931, 6.482, 9.026]) * (c - a) / STEP
        return x, np.full(4, 1.252)
    # Narrower bays approach the north socket. Keep the last tooth clear of
    # the end masonry and the adjacent stained-glass lancets.
    x = np.array([11.678, 14.03, 16.398, 18.747, 21.054, 23.228, 25.28, 27.248])
    last = c - 1.113
    x = a + (x - STEP) * (c - a) / (49.89275 - STEP)
    more = np.linspace(x[-1], last, 1 + round((last - x[-1]) / 2.162))[1:]
    x = np.r_[x, more]
    return x, np.interp(x, [a, a + 17.0, c], [1.302, 1.092, 1.08])


def _battlements(b, a, c, side, sec, ivy):
    k, sill, gap, cap = sec.overhang, sec.sill, sec.gap, sec.cap
    outer = D + k - 0.012
    inner = outer - 0.491
    _course(b, "Parapet", "wall", a, c, side, inner, outer, sill - 0.027, gap - 0.086, False, joint=0.004)
    _course(b, "Parapet", "trim", a, c, side, inner - 0.035, outer + 0.039, gap - 0.097, gap, False, joint=0.006)
    _course(
        b, "Courses", "coping", a, c, side, inner - 0.047, outer + 0.053, gap - 0.116, gap - 0.049, joint=0.008
    )
    xs, widths = _teeth(a, c, ivy)
    for x, w in zip(xs, widths):
        # A slightly projecting, splayed cap over a narrow neck.
        y = side * (outer + inner) * 0.5
        b.block("Merlon", "wall", [x, y], gap - 0.012, cap - 0.111, w, 0.477)
        b.block("Coping", "coping", [x, y], cap - 0.13, cap - 0.006, w + 0.111, 0.574, top=(0.982, 0.934))
        b.block("Throats", "trim", [x, y], cap - 0.169, cap - 0.117, w + 0.046, 0.534, decor=True)
        b.block(
            "Weatherings",
            "coping",
            [x, y],
            cap - 0.034,
            cap + 0.012,
            w + 0.083,
            0.554,
            decor=True,
            top=(0.961, 0.873),
        )


def _deck(b, a, c, sec):
    # A single watertight pitched shell over each level. The ridge vertices
    # and the two end closures occur exactly once in the mesh.
    u = D + sec.overhang - 0.444
    z, h = sec.sill + 0.055, sec.ridge - 0.137
    thick = 0.164
    yz = np.array([(-u, z - thick), (0.0, h - thick), (u, z - thick), (u, z), (0.0, h), (-u, z)])
    x = np.linspace(a, c, ceil((c - a) / 0.369) + 1)
    v = np.empty((len(x), 6, 3))
    v[:, :, 0] = x[:, None]
    v[:, :, 1:] = yz
    caps = np.array([[0, 1, 5], [1, 4, 5], [1, 2, 4], [2, 3, 4]], dtype="i")
    f = np.vstack([skinfaces(6, len(x), cap=False), caps[:, ::-1], caps + 6 * (len(x) - 1)])
    b.add("Pitch", "slate", v, f)
    # The inner third of the frieze itself bears both eaves.
    return u, z, h


def _tile_courses(b, a, c, u, z, h, seed):
    """Individual thin slates, staggered half a pitch on alternate courses."""
    rng = np.random.default_rng(seed)
    rows = round(np.hypot(u, h - z) / 0.187)
    count = round((c - a) / 0.246)
    dx = (c - a) / count
    blocks = []
    for side in (-1, 1):
        for j in range(rows):
            t = max(0.005 / u, j / rows)
            t1 = min(1.0, (j + 1.092) / rows)
            st = np.arange(count + 1) * dx + a - (j % 2) * dx * 0.5
            lo, hi = np.maximum(st, a) + 0.0019, np.minimum(st + dx, c) - 0.0019
            ok = (hi - lo) > 0.028
            lo, hi = lo[ok], hi[ok]
            # Stagger cuts under the end caps by 1.5 mm to avoid coincident cuts.
            lo[0] += 0.0015 * (j % 2)
            hi[-1] -= 0.0015 * (j % 2)
            v = np.empty((len(lo), 2, 4, 3))
            v[:, 0, :, 0] = lo[:, None]
            v[:, 1, :, 0] = hi[:, None]
            # Each head seats in the boarded deck. Its downslope end bears
            # on the next slate with a short overlap and an exposed arris.
            v[:, :, :, 1:] = [
                (side * u * t, h + (z - h) * t - 0.006),
                (side * u * t, h + (z - h) * t + 0.018),
                (side * u * t1, h + (z - h) * t1 + 0.035),
                (side * u * t1, h + (z - h) * t1 + 0.012),
            ]
            v[:, :, :, 2] += rng.uniform(-0.001, 0.002, (len(lo), 1, 1))
            blocks.append(v.reshape(-1, 8, 3))
    v = np.concatenate(blocks)
    faces = skinfaces(4, 2)
    colours = ["slate", "slateDark", "slateSmoked", "slateTawny", "slatePale"]
    # Opposite faces have opposite orientation. Keep each batch one-sided
    # before Store chooses its positive exterior winding.
    tone = rng.choice(len(colours), len(v), p=[0.31, 0.32, 0.23, 0.095, 0.045])
    for side in (-1, 1):
        for j, mat in enumerate(colours):
            q = v[(tone == j) & (v[:, 0, 1] * side >= 0.0) & (v[:, 2, 1] * side > 0.0)]
            if not len(q):
                continue
            f = faces[None] + 8 * np.arange(len(q), dtype="i")[:, None, None]
            b.add("Slate", mat, q, f, True)


def _ridge(b, a, c, sec, u, z, h):
    _profile(
        b,
        "Ridge",
        "lead",
        a + 0.003,
        c - 0.003,
        1,
        [
            (-0.072, h + 0.031),
            (-0.051, h + 0.109),
            (0.0, h + 0.136),
            (0.051, h + 0.109),
            (0.072, h + 0.031),
            (0.0, h - 0.011),
        ],
        True,
    )
    for side in (-1, 1):
        run = 0.194
        fall = (h - z) * run / u
        _profile(
            b,
            "Lead",
            "lead",
            a + 0.006,
            c - 0.006,
            side,
            [(0.004, h - 0.009), (run, h + 0.009 - fall), (run, h + 0.072 - fall), (0.004, h + 0.091)],
            True,
        )
    count = round((c - a) / 0.830)
    for x in np.linspace(a, c, count, endpoint=False) + 0.5 * (c - a) / count:
        b.block("Seams", "lead", [x, 0.0], h + 0.007, h + 0.139, 0.022, 0.162, decor=True, top=(1.0, 0.788))


def _end(b, s0, s1, sec, h):
    u = D + sec.overhang - 0.449
    y0 = sec.sill - 0.168
    b.frieze(
        "End",
        "wall",
        [(-u, y0), (u, y0), (u, y0 + 0.114), (0.0, h - 0.066), (-u, y0 + 0.114)],
        [0.0, 0.0],
        0.0,
        s0,
        s1,
    )


def _return(b, pos, high, low):
    # The party wall and the upper room bear on the existing return pier.
    # A stone gable closes the vertical step, with an apron laid onto the
    # lower roof. The slates of both fields finish inside that masonry.
    b.block("Return", "wall", (pos - 0.003, 0.0), high.base - 0.057, high.sill - 0.109, 0.277, 2 * (D - 0.025))
    _end(b, pos - 0.143, pos + 0.139, high, high.ridge - 0.125)
    for side in (-1, 1):
        r = D + high.overhang
        b.block(
            "Shoulder",
            "wall",
            (pos - 0.039, side * (D + 0.077)),
            high.base - 0.210,
            high.sill + 0.022,
            0.343,
            0.774,
        )
        b.block(
            "Shoulder",
            "trim",
            (pos - 0.024, side * (r - 0.246)),
            high.sill - 0.047,
            high.cap - 0.073,
            0.380,
            0.530,
        )
        b.block(
            "ShoulderCap",
            "coping",
            (pos - 0.020, side * (r - 0.246)),
            high.cap - 0.101,
            high.cap + 0.009,
            0.429,
            0.574,
            top=(0.95, 0.945),
        )
        if b.grey:
            continue
        for s, h, u in [(pos + 0.141, high, r - 0.416), (pos + 0.141, low, D + low.overhang - 0.457)]:
            z = h.ridge - 0.124
            e = h.sill + 0.063
            if h is high:
                profile = [
                    (side * 0.004, z - 0.094),
                    (side * u, e - 0.087),
                    (side * u, e + 0.036),
                    (side * 0.004, z + 0.045),
                ]
                b.frieze("Verge", "trim", profile, [0.0, 0.0], 0.0, s - 0.158, s + 0.026, True)
            else:
                profile = [
                    (side * 0.004, z + 0.006),
                    (side * u, e + 0.007),
                    (side * u, e + 0.124),
                    (side * 0.004, z + 0.143),
                ]
                b.frieze("Apron", "lead", profile, [0.0, 0.0], 0.0, s - 0.011, s + 0.219, True)


def crown(b, step=STEP, ivy=IVY, gallery=GALLERY, tiles=True):
    """Replace the gallery crown. Keep the IV floors and stop HG at z90.533."""
    b.tag = "R4_Curve"
    length = b.path.L
    assert 9.6 < step < 10.5 and length > step + 28.0
    for tall, a, c, sec in [(True, 0.0, step, ivy), (False, step, length, gallery)]:
        assert sec.arch > sec.toe + 0.466 and sec.sill > sec.lip + 0.16
        assert sec.cap > sec.gap + 0.31 and sec.ridge > sec.cap + 0.35
        for side in (-1, 1):
            _panel(b, a, c, side, sec, tall)
            _battlements(b, a, c, side, sec, tall)
        u, z, h = _deck(b, a if tall else a - 0.012, c, sec)
        if not b.grey:
            if tiles:
                _tile_courses(b, a, c, u, z, h, 17342 + int(tall))
            _ridge(b, a, c, sec, u, z, h)
        if tall:
            _end(b, 0.013, 0.148, sec, h)
        else:
            _end(b, length - 0.522, length - 0.381, sec, h)
    _return(b, step, ivy, gallery)
