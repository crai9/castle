"""Court elevations traced against the frozen aerial view, in metres.

All additions are removable, closed solids. The two blockout window arrays on
the keep and ivy range sit *outside* the shell. Fit a second, fenestrated face
around them with the new glazing just proud of those older panels. No holes
are cut in the campus mesh. The study copy also assigns flagstone to the
exposed terrain faces across the court without moving the walking surface.
"""

from math import atan2, cos, hypot, pi, radians, sin, tau
import json
from pathlib import Path

import bpy
from study.hall import lantern_glass


WALL = "Stone_Warm"
TRIM = "Stone_Trim"
DARK = "Stone_Dark"
GLASS = "Glass_Window"
BRONZE = "Metal_Bronze"
SLATE = "Roof_Slate"


class Stonework:
    """Batch closed lofts, with local vertices near each building's origin."""

    def __init__(self):
        self.verts, self.faces, self.indices, self.materials = [], [], [], {}

    def loft(self, front, back, mat):
        """Front loop is CCW as seen from outside the solid."""
        n = len(front)
        i = len(self.verts)
        self.verts.extend(front)
        self.verts.extend(back)
        self.faces.append(tuple(range(i, i + n)))
        self.faces.append(tuple(reversed(range(i + n, i + 2 * n))))
        for j in range(n):
            a, b = i + j, i + (j + 1) % n
            self.faces.append((b, a, a + n, b + n))
        self.indices.extend([self.materials.setdefault(mat, len(self.materials))] * (n + 2))

    def drum(self, x, y, lo, hi, radius, top=None, n=16, phase=0.0, mat=TRIM):
        def loop(z, r):
            return [
                (x + r * cos(phase + i * tau / n), y + r * sin(phase + i * tau / n), z)
                for i in range(n)
            ]

        self.loft(loop(hi, radius if top is None else top), loop(lo, radius), mat)

    def arc(self, x, y, r0, r1, z, h, a, b, n=4, mat=TRIM):
        """An annular segment with open centre, used for parapets and pavers."""
        angles = [a + (b - a) * i / n for i in range(n + 1)]
        ring = [
            (x + r * cos(t), y + r * sin(t))
            for r, arc in ((r1, angles), (r0, angles[::-1]))
            for t in arc
        ]
        self.loft([(u, v, z + h) for u, v in ring], [(u, v, z) for u, v in ring], mat)

    def finish(self, label, collection):
        name = "STUDY_Court_" + label
        mesh = bpy.data.meshes.new(name)
        origin = tuple((min(axis) + max(axis)) / 2 for axis in zip(*self.verts))
        x, y, z = origin
        mesh.from_pydata([(u - x, v - y, w - z) for u, v, w in self.verts], [], self.faces)
        for mat in self.materials:
            mesh.materials.append(
                lantern_glass() if mat == "LanternGlass" else bpy.data.materials["MAT_Greybox_" + mat]
            )
        mesh.polygons.foreach_set("material_index", self.indices)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = origin
        collection.objects.link(obj)
        return obj


def arch(c, spring, r, rise, n=7):
    """Two centred arcs when pointed, one circular arc for segmental forms."""
    radius = (r * r + rise * rise) / (2 * r if rise >= r else 2 * rise)
    cx = max(0.0, radius - r) if rise >= r else 0.0
    cz = 0.0 if rise >= r else rise - radius
    a, b = atan2(-cz, r + cx), atan2(rise - cz, cx)
    angles = [a + (b - a) * i / n for i in range(n)]
    left = [(c + cx - radius * cos(t), spring + cz + radius * sin(t)) for t in angles]
    return left + [(c, spring + rise)] + [(2 * c - u, z) for u, z in reversed(left)]


class Face:
    """Outward-facing frame. U runs left to right and D is projection from the wall."""

    def __init__(self, mesh, x, y, nx=-1.0, ny=0.0):
        self.mesh = mesh
        self.x, self.y, self.nx, self.ny = x, y, nx, ny

    @classmethod
    def along(cls, mesh, a, b):
        """Set out an oriented wall including its measured length."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dy)
        return cls(mesh, *a, dy / length, -dx / length), length

    def point(self, u, z, d):
        return (self.x - self.ny * u + self.nx * d, self.y + self.nx * u + self.ny * d, z)

    def panel(self, outline, back, front, mat=TRIM):
        area = sum(x * v - y * u for (x, y), (u, v) in zip(outline, outline[1:] + outline[:1]))
        if area < 0:
            outline = outline[::-1]
        self.mesh.loft(
            [self.point(u, z, front) for u, z in outline],
            [self.point(u, z, back) for u, z in outline],
            mat,
        )

    def block(self, left, r, bottom, top, back, front, mat=TRIM):
        self.panel([(left, bottom), (r, bottom), (r, top), (left, top)], back, front, mat)

    def string(self, left, r, z, d=0.0, size=1.0):
        """Slender undercut shadow course with a projecting drip edge."""
        self.block(left, r, z - 0.20 * size, z - 0.06 * size, d - 0.08, d + 0.075 * size, DARK)
        self.block(left, r, z - 0.07 * size, z + 0.065 * size, d - 0.09, d + 0.17 * size)
        self.block(left, r, z + 0.06 * size, z + 0.12 * size, d - 0.08, d + 0.11 * size)

    def coping(self, a, b, z, half, rise=0, pitch=0.86, d=0):
        """Segmented saddle stones with a sloping crown and two drip edges."""
        profile = (
            (-half, -0.06),
            (half, -0.06),
            (half, 0.008),
            (half - 0.031, 0.052),
            (half * 0.40, 0.091),
            (-half * 0.40, 0.091),
            (0.031 - half, 0.052),
            (-half, 0.008),
        )
        count = max(1, round((b - a) / pitch))
        for i in range(count):
            ends = ((i + 0.009) / count, (i + 0.991) / count)
            self.mesh.loft(
                *[
                    [self.point(a + (b - a) * t, z + rise * t + h, d + u) for u, h in profile]
                    for t in ends
                ],
                TRIM,
            )

    def voussoirs(self, u, spring, radius, rise, width, depth, segments=15):
        """Individual tapered blocks around the existing elliptical arches."""
        for i in range(segments):
            a, b = pi * (i + 0.016) / segments, pi * (i + 0.984) / segments
            extra = 0.081 if i == segments // 2 else 0.0
            profile = [
                (u + (radius + t) * cos(angle), spring + (rise + t) * sin(angle))
                for angle, t in ((a, 0), (b, 0), (b, width + extra), (a, width + extra))
            ]
            self.panel(profile, depth - 0.051, depth + 0.064 + extra)

    def band(self, c, spring, r, rise, width, back, front, mat=TRIM, n=7):
        inner = arch(c, spring, r, rise, n)
        outer = arch(c, spring, r + width, rise + width, n)
        self.panel(inner + outer[::-1], back, front, mat)

    def opening(self, c, sill, peak, width, lights=2, glass=0.045, wall=0.14, rise=None, framed=True):
        """Glazing, nested archivolts, stone mullions, tracery and iron saddle bars."""
        r = width / 2
        rise = rise if rise is not None else r * 1.38
        spring = peak - rise
        t = min(0.14, max(0.056, width * 0.088))
        if framed:
            profile = [(c - r, sill), *arch(c, spring, r, rise), (c + r, sill)]
            self.panel(profile, glass - 0.06, glass, GLASS)
            for s in (-1, 1):
                x = c + s * (r + t / 2)
                self.block(x - t * 0.5, x + t * 0.5, sill, spring, -0.025, wall + 0.38 * t, WALL)
                bead = x - s * t * 0.41
                self.block(bead - t * 0.155, bead + t * 0.155, sill, spring, -0.012, wall + 0.62 * t)
                self.block(
                    x - t * 0.77,
                    x + t * 0.77,
                    spring - t * 0.42,
                    spring + t * 0.16,
                    -0.01,
                    wall + 0.92 * t,
                )
            self.band(c, spring, r, rise, t, -0.02, wall + 0.38 * t, WALL)
            self.band(c, spring, r - 0.05 * t, rise - 0.05 * t, t * 0.38, -0.01, wall + 0.67 * t)
            self.band(c, spring, r + t, rise + t, t * 0.43, -0.01, wall + 0.91 * t)
            self.block(c - r - 1.6 * t, c + r + 1.6 * t, sill - t, sill + 0.01, -0.03, wall + 1.1 * t)
            self.block(
                c - r - t, c + r + t, sill - 1.48 * t, sill - 0.9 * t, -0.02, wall + 0.42 * t, DARK
            )
        pitch = width / lights
        bar = min(0.085, width * 0.051)
        for i in range(1, lights):
            u = c - r + pitch * i
            self.block(u - bar / 2, u + bar / 2, sill, spring + 0.05, glass - 0.025, glass + bar * 1.25)
            self.block(u - bar * 0.2, u + bar * 0.2, sill, spring + 0.05, glass, glass + bar * 1.5)
        if lights > 1:
            for i in range(lights):
                u = c - r + (i + 0.5) * pitch
                self.band(
                    u,
                    spring,
                    pitch * 0.5 - bar * 0.26,
                    pitch * 0.60,
                    bar * 0.65,
                    glass - 0.03,
                    glass + bar * 1.2,
                    n=5,
                )
            # Rings spring between the cusped lights and meet the outer hood.
            for i in range(1, lights):
                u = c - r + pitch * i
                rad = min(pitch * 0.215, rise * 0.17)
                mid = spring + 0.605 * pitch
                inner = arch(u, mid, rad, rad, 5)
                outer = arch(u, mid, rad + bar * 0.53, rad + bar * 0.53, 5)
                for s in (-1, 1):
                    self.panel(
                        [(x, mid + s * (z - mid)) for x, z in inner + outer[::-1]],
                        glass - 0.02,
                        glass + bar,
                    )
            if lights == 3:
                z0, z1 = spring + 0.73 * pitch, peak
                for s in (-1, 1):
                    self.panel(
                        [
                            (c + s * 0.52 * pitch, z0),
                            (c + s * 0.30 * pitch, (z0 + z1) / 2),
                            (c, z1),
                            (c - s * bar * 0.5, z1),
                            (c + s * 0.19 * pitch, (z0 + z1) / 2),
                            (c + s * 0.426 * pitch, z0),
                        ],
                        glass - 0.015,
                        glass + bar * 1.24,
                    )
        height = spring - sill
        rows = max(2, round(height / 0.42))
        for j in range(1, rows):
            z = sill + j * height / rows
            self.block(c - r, c + r, z - 0.013, z + 0.013, glass - 0.009, glass + 0.024, BRONZE)
        if height > 2.65:
            z = sill + height * 0.55
            self.block(c - r, c + r, z - 0.045, z + 0.045, glass - 0.02, glass + 0.105)
        for i in range(lights):
            u = c - r + (i + 0.5) * pitch
            self.block(u - 0.012, u + 0.012, sill, spring, glass - 0.015, glass + 0.017, BRONZE)

    def row(self, left, r, bottom, top, windows, sill, peak, width, lights, d=0.35, glass=0.19):
        """Construct solid spandrels around the actual arched reveals in a facing."""
        spring = peak - 0.69 * width
        self.block(left, r, bottom, sill, -0.03, d, WALL)
        prev = left
        for c in windows:
            a, b = c - width / 2, c + width / 2
            self.block(prev, a, sill, top, -0.03, d, WALL)
            self.panel(arch(c, spring, width / 2, peak - spring) + [(b, top), (a, top)], -0.03, d, WALL)
            self.opening(c, sill, peak, width, lights, glass=glass, wall=d)
            prev = b
        self.block(prev, r, sill, top, -0.03, d, WALL)

    def arcade(self, left, r, bottom, spring, count, d, width, depth):
        """A continuous arcade of blind arches and engaged shafts."""
        pitch = (r - left) / count
        radius = (pitch - width) / 2
        for i in range(count + 1):
            c = left + i * pitch
            self.block(c - width / 2, c + width / 2, bottom, spring, d - 0.05, d + depth)
            self.block(
                c - width * 0.68,
                c + width * 0.68,
                spring - width * 0.47,
                spring + 0.03,
                d - 0.045,
                d + depth + 0.05,
            )
            if i < count:
                self.band(c + pitch / 2, spring, radius, radius * 1.05, width, d - 0.04, d + depth, n=5)


def caps(face, length, z, pitch, thickness=0.65, stagger=0.0):
    z += stagger
    count = max(2, round(length / pitch))
    half = min(0.55 * pitch, 0.65 * length / count) / 2
    for i in range(count):
        c = length * (i + 0.5) / count
        face.block(
            c - half - 0.07, c + half + 0.07, z - 0.09, z + 0.045, -thickness - 0.06, 0.075, DARK
        )
        face.block(c - half - 0.04, c + half + 0.04, z + 0.04, z + 0.09, -thickness - 0.03, 0.04)


def ivy_range(m, spec):
    # Aerial west lights at (3260,1322–1535) and (3330,950–1070).
    # Offset the upper row toward the octagon, as in the painting.
    west = Face(m, -25.0, 14.0)
    west.row(0, 11, 64.0, 75.0, [3.06, 7.04], 68.80, 72.68, 1.50, 3)
    west.row(0, 11, 75.0, 81.0, [3.85, 7.90], 77.68, 79.80, 1.08, 3)
    west.string(-0.06, 11.06, 75.0, 0.35, 0.62)
    west.string(-0.06, 11.06, 80.84, 0.35)
    west.string(-0.06, 11.06, 66.94, 0.35, 0.72)
    west.block(-0.05, 11.05, 81.0, 81.32, -0.56, 0.19, WALL)
    west.block(-0.05, 11.05, 81.29, 81.38, -0.57, 0.22)
    caps(west, 11, 82.2, 2.0, 0.55)
    for i in (0, 2, 5):
        u = (i + 0.5) * 11 / 6
        west.block(u - 0.59, u + 0.59, 81.35, 82.13, -0.54, 0.043, WALL)
    for i in range(23):
        c = (i + 0.5) * 11 / 23
        west.block(c - 0.08, c + 0.08, 80.45, 80.76, 0.33, 0.47)
        west.block(c - 0.06, c + 0.06, 80.34, 80.48, 0.33, 0.425, WALL)
    for c in (0.16, 5.5, 10.84):
        west.block(c - 0.12, c + 0.12, 64.0, 80.52, 0.31, 0.48, WALL)
        west.block(c - 0.22, c + 0.22, 64.0, 65.06, 0.30, 0.58)
    south = Face(m, -25.0, 3.0, 0.0, -1.0)
    south.string(-0.35, 8.0, 80.84)
    south.string(-0.35, 8.0, 75.0, size=0.62)
    south.block(-0.35, 8.0, 81.0, 81.4, -0.52, 0.045, WALL)
    caps(south, 8.0, 82.2, 2.0, 0.55, stagger=0.006)
    for c in (1.02, 6.98):
        south.opening(c, 68.3, 73.05, 1.18)
        south.opening(c, 76.5, 79.45, 0.97)
    # Little crenellated roof lantern, including coping and an upper hip.
    # The west half of its original plinth stopped 1.2 m above the eave,
    # exposing daylight between the wall and the underside of the lantern.
    west.block(3.4, 7.0, 80.88, 82.23, -3.67, -0.61, WALL)
    for f, length in ((Face(m, -24.4, 10.6), 3.6), (Face(m, -24.4, 7.0, 0.0, -1.0), 3.1)):
        f.string(0, length, 83.91, size=0.7)
        f.string(0, length, 82.70, size=0.6)
        f.string(0, length, 82.23, size=0.55)
        for u in (length * 0.28, length * 0.72):
            f.opening(u, 82.92, 83.69, 0.34, 1, wall=0.074)
        for i in range(4):
            c = (i + 0.5) * length / 4
            f.block(c - 0.26, c + 0.26, 84.36, 84.91, -0.4, 0.06, WALL)
            f.block(c - 0.30, c + 0.30, 84.86, 84.96, -0.44, 0.11)
    m.drum(-22.8, 8.8, 85.46, 85.62, 0.58, 0.49, 8, pi / 8, BRONZE)


def keep(m, spec):
    # The aerial grid puts the four slit centres at X pixels 2650/2760/2905/3015.
    west = Face(m, -19.5, 25.0)
    south = Face(m, -19.5, 13.0, 0.0, -1.0)
    # Two old blind pilasters project 0.30 m below these narrow lights.
    west.row(
        0.0, 12.36, 84.33, 90.67, [2.30, 4.59, 7.68, 10.04], 87.98, 90.18, 0.38, 1, 0.36, glass=0.318
    )
    west.arcade(0.2, 12.06, 84.63, 86.32, 11, 0.36, 0.115, 0.175)
    west.string(0.0, 12.37, 84.58, 0.36, 0.95)
    west.string(0.0, 12.37, 87.16, 0.36, 0.72)
    west.string(0.0, 12.37, 83.72, 0.04, 0.9)
    # Large lower windows on the south face are legible from the lawn.
    south.row(-0.35, 16.0, 70.20, 85.35, [4.0, 8.0, 12.0], 73.27, 84.55, 2.20, 2, 0.38)
    south.row(
        -0.35,
        16.0,
        85.35,
        90.67,
        [1.16, 3.45, 5.9, 8.42, 11.4, 13.71],
        87.94,
        90.18,
        0.4,
        1,
        0.38,
        glass=0.325,
    )
    south.arcade(0.08, 15.93, 85.45, 86.55, 16, 0.38, 0.105, 0.16)
    south.string(-0.4, 16.1, 85.35, 0.38, 0.92)
    south.string(-0.4, 16.1, 87.29, 0.38, 0.71)
    south.string(-0.4, 16.1, 73.02, 0.38, 0.9)
    for u in (0.15, 2.0, 6.0, 10.0, 14.0, 15.85):
        south.block(u - 0.19, u + 0.19, 70.11, 85.38, 0.33, 0.61, WALL)
        south.string(u - 0.22, u + 0.22, 80.4, 0.6, 0.76)
    # Ground clearances and socket probes end well below these courses.
    for f, length, count in ((west, 12.0, 16), (south, 16.0, 21)):
        # Bring the shadow plane flush with the old square corbel tips.
        # Slim stepped brackets then carry the upper edge in one rhythm.
        f.block(-0.86, length + 0.86, 90.55, 93.08, -0.03, 0.923, WALL)
        f.block(-1.19, length + 1.19, 92.96, 93.33, 0.88, 1.21, WALL)
        f.string(-1.23, length + 1.23, 93.31, 1.21)
        f.string(-0.9, length + 0.9, 95.11, 0.9, 0.9)
        span = (length + 1.62) / count
        for i in range(count + 1):
            u = -0.81 + i * span
            if i < count:
                p = u + span / 2
                radius = span * 0.36
                f.panel(
                    arch(p, 92.66, radius, 0.39, 5) + [(p + radius, 93.24), (p - radius, 93.24)],
                    0.90,
                    1.225,
                    WALL,
                )
                f.band(p, 92.66, radius, 0.39, 0.088, 0.895, 1.27, n=5)
                f.panel(
                    arch(p, 92.66, radius, 0.39, 5) + [(p + radius, 91.66), (p - radius, 91.66)],
                    0.91,
                    0.93,
                    DARK,
                )
            for k, ext in enumerate((1.03, 1.14, 1.23)):
                f.block(u - 0.108, u + 0.108, 91.55 + k * 0.36, 91.93 + k * 0.36, 0.90, ext, WALL)
            f.block(u - 0.14, u + 0.14, 92.56, 92.705, 0.90, 1.28)
        # The upper parapet is out of the aerial frame but visible from below.
        f.block(-0.91, length + 0.91, 95.24, 95.72, 0.12, 0.925, WALL)
    for x in (-19.9, -3.1):
        for y in (12.6, 25.4):
            for z, r in ((96.65, 0.83), (97.98, 0.78), (99.0, 0.61), (99.94, 0.45), (100.82, 0.3)):
                m.drum(x, y, z - 0.1, z + 0.12, r, r * 0.94, 4, pi / 4)
            m.drum(x, y, 101.4, 101.86, 0.15, 0.105, 8)


def cylindrical_face(m, x, y, radius, angle):
    nx, ny = cos(angle), sin(angle)
    return Face(m, x + radius * nx, y + radius * ny, nx, ny)


def turrets(m, spec):
    x, y = spec["center_xy"]
    r = spec["radius"]
    octagon = spec["shape"] == "octagon"
    north = spec["id"] == "STR_NorthRoundTurret"
    n = 8 if octagon else 24
    phase = pi / 8 if octagon else 0.0
    z = spec["eave_z"]
    outer = 1.95 if north else r + (0.24 if octagon else 0.32)
    deck = z if north else z + 0.3
    count = 8 if octagon or north else 12
    # The north turret's parapet is already built to its true full height.
    if not north:
        m.drum(x, y, deck - 0.13, deck + 0.33, outer - 0.04, n=32, mat=WALL)
        m.drum(x, y, deck + 0.30, deck + 0.39, outer + 0.026, n=32, mat=DARK)
    a0 = pi / 30 if north else 0.0
    for i in range(count):
        a = i * tau / count + a0
        m.arc(
            x,
            y,
            outer - 0.40 if north else outer - 0.71,
            outer + 0.064,
            spec["peak_z"] - 0.065,
            0.102,
            a - 0.024,
            a + 0.56 * tau / count + 0.024,
            mat=DARK,
        )

    if octagon:
        levels = (66.4, 73.75, 80.54, 84.93)
    elif north:
        levels = (79.1, 85.72)
    else:
        levels = (68.8, 74.62, 80.95, 82.81)
    for level in levels:
        m.drum(x, y, level - 0.17, level - 0.04, r - 0.025, r + 0.105, n, phase, DARK)
        m.drum(x, y, level - 0.04, level + 0.068, r + 0.166, r + 0.166, n, phase)
        m.drum(x, y, level + 0.066, level + 0.16, r + 0.11, r, n, phase, WALL)
    m.drum(
        x,
        y,
        deck - (1.19 if north else 0.20),
        deck - (1.06 if north else 0.06),
        outer + 0.06,
        n=32,
        mat=DARK,
    )

    if octagon:
        # The two narrow stacked lights sit on the diagonal SW facet, rather
        # than on the broad sunlit front (aerial X=3660 / X=3700).
        for i in range(8):
            f = cylindrical_face(m, x, y, r * cos(pi / 8), i * pi / 4)
            if i in (1, 3, 5, 7):
                for bottom, top in ((69.90, 72.18), (76.87, 79.20)):
                    f.opening(-0.106, bottom, top, 0.416, 2, wall=0.095)
            if i in (0, 2, 4, 6):
                f.opening(0.13, 81.41, 83.6, 0.35, 1, wall=0.105)
            f.block(0.776, 0.921, 80.72, 84.83, -0.04, 0.083, WALL)
            f.band(0.849, 84.67, 0.093, 0.16, 0.047, -0.02, 0.134)
    else:
        for i in range(0, n, 4):
            f = cylindrical_face(m, x, y, r * cos(pi / n), (i + 0.5) * tau / n)
            if north:
                f.opening(0.0, 82.42, 85.13, 0.33, 1, wall=0.091)
            else:
                f.opening(0.0, 76.53, 78.80, 0.42, 1)
                f.opening(0.0, 70.25, 72.80, 0.36, 1)
        if not north:
            for i in range(36):
                f = cylindrical_face(m, x, y, r - 0.025, i * tau / 36)
                f.block(-0.088, 0.088, 82.9, 83.74, -0.04, 0.206, WALL)
                f.block(-0.12, 0.12, 83.42, 83.61, 0.015, 0.28)


def hollow(m, spec):
    x, y = spec["center_xy"]
    deck = spec["eave_z"]
    r = spec["radius"]
    # Preserve the 1.85 m radius opening through all stonework. Lay concentric
    # courses around the lip with a different joint stagger on each course.
    for j, (inner, outer, num) in enumerate(((1.85, 2.27, 21), (2.27, 2.83, 27), (2.83, 3.41, 32))):
        for i in range(num):
            a = (i + j * 0.4) * tau / num
            m.arc(
                x,
                y,
                inner + 0.007,
                outer - 0.007,
                deck - 0.24,
                0.28,
                a + 0.003,
                a + tau / num - 0.003,
                3,
                TRIM if j == 0 else "Paving",
            )
    for i in range(14):
        a = i * tau / 14
        m.arc(x, y, 3.35, 4.11, deck + 0.91, 0.135, a - 0.019, a + 0.56 * tau / 14 + 0.019, mat=DARK)
        m.arc(x, y, 3.35, 4.11, deck - 0.1, 0.142, a, a + tau / 14)
    for i in range(56):
        f = cylindrical_face(m, x, y, r - 0.024, i * tau / 56)
        f.block(-0.066, 0.066, deck - 1.13, deck - 0.79, -0.023, 0.21, WALL)
        f.band(0.215, deck - 0.79, 0.148, 0.185, 0.078, -0.06, 0.249, n=4)
        f.block(-0.094, 0.094, deck - 0.864, deck - 0.78, -0.025, 0.246)
    for i in range(8):
        f = cylindrical_face(m, x, y, r, i * pi / 4)
        f.block(-0.26, 0.26, 68.14, 68.27, -0.055, 0.183)
        f.block(-0.26, 0.26, 66.48, 66.62, -0.055, 0.183)


def gateway(m, spec):
    arch_spec = spec["architectural_features"]["visible_west_arch"]
    f = Face(m, arch_spec["front_x"], arch_spec["center_y"])
    z = arch_spec["spring_z"]
    rise = arch_spec["apex_z"] - z
    r = arch_spec["width"] / 2
    f.band(0.0, z, r, rise, 0.32, -0.045, 0.114, WALL)
    f.band(0.0, z, r + 0.029, rise + 0.029, 0.078, -0.04, 0.19)
    f.band(0.0, z, r + 0.29, rise + 0.29, 0.103, 0.035, 0.222)
    for s in (-1, 1):
        u = s * (r + 0.15)
        f.block(u - 0.151, u + 0.151, 60.6, z, -0.039, 0.137, WALL)
        f.block(u - 0.201, u + 0.201, z - 0.18, z + 0.038, -0.03, 0.234)
        f.block(u - 0.18, u + 0.18, 60.6, 61.47, -0.04, 0.23, DARK)
    for level in (69.81, 72.90, 73.72):
        f.string(-4.62, 3.9, level, size=0.79)
    f.block(-4.6, 3.9, 73.79, 74.09, -1.6, 0.03, WALL)
    for i in range(5):
        u = -4.6 + (i + 0.5) * 1.7
        f.block(u - 0.53, u + 0.53, 74.53, 74.64, -0.69, 0.051, DARK)
    for i in range(16):
        u = -4.46 + i * 0.52
        f.block(u - 0.087, u + 0.087, 72.56, 72.87, -0.015, 0.116, WALL)

    # Low pitched roof in the gap between the two visible parapets.
    roof = Face(m, 0.0, 0.0, 0.0, -1.0)
    roof.panel(
        [(-11.3, 73.20), (-2.85, 73.20), (-2.85, 73.36), (-7.05, 74.10), (-11.3, 73.36)],
        -4.48,
        3.51,
        SLATE,
    )
    roof.block(-7.14, -6.96, 74.03, 74.16, -4.48, 3.51, DARK)
    # The south edge is carried by the small east-side pier and a west return.
    roof.block(-11.36, -2.85, 69.16, 73.31, 2.89, 3.55, WALL)
    roof.block(-11.36, -2.85, 69.19, 73.31, -4.51, -3.97, WALL)
    roof.block(-3.39, -2.85, 69.18, 73.29, -4.44, 3.43, WALL)
    roof.string(-11.41, -2.81, 73.21, 3.54, 0.84)
    for i in range(8):
        u = -11.19 + i * 1.12
        roof.block(u - 0.32, u + 0.32, 73.30, 73.89, 2.94, 3.55, WALL)
        roof.block(u - 0.36, u + 0.36, 73.81, 73.93, 2.88, 3.61)
    x, y = -11.94, -3.59
    m.drum(x, y, 60.6, 74.48, 0.635, n=8, phase=pi / 8, mat=WALL)
    for level in (61.26, 66.53, 70.92, 74.04, 74.43):
        m.drum(x, y, level - 0.13, level + 0.02, 0.646, 0.771, 8, pi / 8, DARK)
        m.drum(x, y, level + 0.015, level + 0.122, 0.796, n=8, phase=pi / 8)
    for k in range(6):
        m.arc(x, y, 0.42, 0.75, 74.49, 0.46, k * tau / 6, k * tau / 6 + 0.62)
    x, y = spec["architectural_features"]["flanking_east_square_pier_xy"]
    for level in (61.35, 66.38, 71.31, 74.19):
        m.drum(x, y, level - 0.13, level + 0.02, 0.94, 1.14, 4, pi / 4, DARK)
        m.drum(x, y, level + 0.014, level + 0.135, 1.17, n=4, phase=pi / 4)
    m.drum(x, y, 74.29, 74.97, 1.025, n=4, phase=pi / 4, mat=WALL)
    for k in range(4):
        m.drum(
            x + (0.395 if k % 2 else -0.395),
            y + (0.425 if k // 2 else -0.425),
            75.39,
            75.54,
            0.59,
            n=4,
            phase=pi / 4,
        )
    # Narrow windows flanking the lower gate in the approach view.
    entry = Face(m, -6.5, 2.95, 0.0, -1.0)
    entry.band(0.0, 64.35, 2.05, 1.3, 0.25, -0.035, 0.14)
    entry.string(-3.7, 3.7, 68.77, size=0.7)
    for u in (-2.84, 2.84):
        entry.opening(u, 66.52, 68.32, 0.33, 1)


def bastion(m, spec):
    x, y = spec["center_xy"]
    dx, dy = (q / 2 for q in spec["size_xy"])
    z = spec["eave_z"]
    fronts = (
        Face(m, x - dx, y + dy),
        Face(m, x - dx, y - dy, 0.0, -1.0),
        Face(m, x + dx, y - dy, 1.0, 0.0),
        Face(m, x + dx, y + dy, 0.0, 1.0),
    )
    for i, f in enumerate(fronts):
        delta = (i % 2) * 0.007
        f.string(-0.095, 6.495, z - 1.12 + delta, size=0.72)
        f.block(-0.006, 6.406, z - 0.016, z + 0.25 + delta, -0.673, 0.01, WALL)
        f.block(-0.038, 6.438, z + 0.20, z + 0.28 + delta, -0.72, 0.05, DARK)
        caps(f, 6.4, z + 1.0, 1.75, stagger=delta)
    f = fronts[0]
    # The guardroom socket remains open. Carry a shallow segmental hood
    # over its square head on paired roll-moulded stone jambs.
    spring = spec["base_z"] + 2.96
    f.voussoirs(dy, spring, 0.946, 0.238, 0.225, 0.031, 11)
    f.band(dy, spring, 1.146, 0.44, 0.086, 0.038, 0.145, TRIM, 14)
    for side in (-1, 1):
        u = dy + side * 1.051
        f.block(u - 0.126, u + 0.126, spec["base_z"], spring, -0.065, 0.099)
        f.string(u - 0.173, u + 0.173, spring, 0.084, 0.645)
        f.string(u - 0.178, u + 0.178, spec["base_z"] + 0.371, 0.085, 0.632)
        ax, ay, _ = f.point(u, spring, 0.107)
        m.drum(ax, ay, spec["base_z"] + 0.39, spring - 0.06, 0.065, n=12)
    # Iron-barred arrow slit above the guardroom door.
    f.block(0.98, 1.42, 64.91, 65.99, -0.02, 0.033, GLASS)
    for u in (0.92, 1.48):
        f.block(u - 0.06, u + 0.06, 64.91, 66.0, -0.05, 0.115)
    for u in (1.08, 1.20, 1.32):
        f.block(u - 0.018, u + 0.018, 64.9, 66.0, 0.01, 0.094, BRONZE)
    for v in (64.9, 66.0):
        f.block(0.78, 1.62, v - 0.086, v + 0.086, -0.03, 0.149)

    # Relief lion rampant and tail, on the existing blue shield axis.
    shield = [
        (0, -0.89),
        (-0.40, -0.58),
        (-0.59, -0.28),
        (-0.59, 0.63),
        (0.59, 0.63),
        (0.59, -0.28),
        (0.40, -0.58),
    ]

    def relief(outline, back, front, material):
        f.panel([(dy + u, z + v) for u, v in outline], back, front, material)

    relief(shield, 0.09, 0.193, TRIM)
    f.block(dy - 0.60, dy + 0.60, z - 0.056, z + 0.64, -0.638, 0.104, WALL)
    f.coping(dy - 0.68, dy + 0.68, z + 0.63, 0.481, pitch=2, d=-0.212)
    relief([(u * 0.9, v * 0.91) for u, v in shield], 0.19, 0.212, "Court_Enamel")
    lion = [
        (-0.27, 0.38),
        (-0.14, 0.40),
        (-0.12, 0.48),
        (-0.03, 0.43),
        (0.06, 0.47),
        (0.14, 0.35),
        (0.12, 0.24),
        (0.16, 0.18),
        (0.07, 0.13),
        (0.12, 0.02),
        (0.22, -0.09),
        (0.20, -0.21),
        (0.25, -0.35),
        (0.08, -0.35),
        (0.11, -0.29),
        (0.16, -0.27),
        (0.07, -0.15),
        (-0.01, -0.16),
        (-0.06, -0.31),
        (-0.17, -0.36),
        (-0.27, -0.32),
        (-0.25, -0.25),
        (-0.16, -0.24),
        (-0.11, -0.07),
        (-0.04, 0.01),
        (-0.11, 0.07),
        (-0.26, -0.04),
        (-0.38, 0.02),
        (-0.35, 0.10),
        (-0.28, 0.09),
        (-0.14, 0.21),
        (-0.31, 0.21),
        (-0.36, 0.32),
        (-0.29, 0.32),
        (-0.26, 0.27),
        (-0.09, 0.26),
        (-0.13, 0.31),
        (-0.25, 0.30),
    ]
    tail = [
        (0.1, -0.095),
        (0.21, 0.0),
        (0.33, 0.12),
        (0.28, 0.19),
        (0.20, 0.18),
        (0.17, 0.26),
        (0.25, 0.34),
        (0.22, 0.41),
        (0.33, 0.36),
        (0.32, 0.25),
        (0.41, 0.19),
        (0.4, 0.09),
        (0.3, 0.0),
        (0.175, -0.11),
    ]
    relief(lion, 0.21, 0.265, "Heraldry_Shield")
    relief(tail, 0.21, 0.25, "Heraldry_Shield")


def corridor(m, spec):
    x, y = spec["center_xy"]
    z, ridge = spec["eave_z"], spec["ridge_z"]
    f = Face(m, x - 3.0, y + 12.0)
    f.string(-0.07, 24.07, z - 0.29)
    f.block(0, 24, z - 0.04, z + 0.33, -0.53, 0.033, WALL)
    caps(f, 24.0, z + 1.10, 2.2, 0.55)
    for i in range(9):
        f.opening(1.34 + 2.66 * i, 76.2, 81.63, 1.31)
    # The exposed west wall facing the garden was blank for the first
    # twelve metres. Spring the undercroft lights from a dark plinth and
    # bring the clerestory loads down into stepped piers at alternate bays.
    f.row(
        0, 24, 64, 74.76, [2.67, 7.99, 13.31, 18.63, 22.61], 66.01, 72.94, 1.88, 3, d=0.251, glass=0.044
    )
    for level, size in ((64.67, 1.07), (65.66, 0.63), (74.74, 1.20), (75.76, 0.67)):
        f.string(-0.099, 24.083, level, 0.271 if level <= 74.74 else 0.01, size)
    for u in (0.11, 5.33, 10.65, 15.97, 21.29, 23.912):
        f.block(u - 0.243, u + 0.243, 63.79, 74.58, 0.199, 0.57, WALL)
        f.block(u - 0.332, u + 0.332, 63.77, 65.64, 0.186, 0.649, DARK)
        for level in (64.72, 65.64, 70.39, 74.55):
            f.string(u - 0.334, u + 0.334, level, 0.586, 0.807)
        f.block(u - 0.152, u + 0.152, 74.59, 82.59, -0.04, 0.246, WALL)
        f.string(u - 0.211, u + 0.211, 79.26, 0.24, 0.64)
    end = Face(m, x + 3, y + 12, 0, 1)
    end.row(0, 6, 64, 74.75, [1.47, 4.53], 66.16, 72.47, 1.51, 2, d=0.244, glass=0.043)
    for level in (64.67, 65.66, 74.74):
        end.string(-0.083, 6.42, level, 0.253, 0.86)
    end.opening(3, 76.2, 81.62, 2.44, 3)
    # The long axis is Y in the transformed scene. Subdivide both slopes,
    # leaving the original 3 m stone trusses clearly wider than the cames.
    section = Face(m, x, y, 0.0, -1.0)
    for i in range(39):
        u = -11.12 + i * 0.585
        section.panel(
            [
                (-2.25, z),
                (0.0, ridge + 0.079),
                (2.25, z),
                (2.16, z - 0.044),
                (0.0, ridge - 0.11),
                (-2.16, z - 0.044),
            ],
            u - 0.03,
            u + 0.03,
            BRONZE,
        )
    section.block(-0.106, 0.106, ridge - 0.07, ridge + 0.153, -11.27, 11.27, BRONZE)
    for i in range(1, 5):
        offset = 2.2 * i / 5
        mid = z + (ridge - z) * i / 5
        for sign in (-1, 1):
            u = sign * (2.2 - offset)
            section.block(u - 0.032, u + 0.032, mid - 0.057, mid + 0.055, -11.22, 11.22, BRONZE)


def garden_wing(m, spec):
    features = spec["architectural_features"]
    garden = features["garden_range"]
    x, y, _ = garden["front_parapet_start_xyz"]
    a, b, _ = garden["front_parapet_end_xyz"]
    length = hypot(a - x, b - y)
    f = Face(m, x, y, (b - y) / length, (x - a) / length)
    sill, top = garden["window_z_range"]
    # Keep the current recessed garden window rhythm, picked on the enhanced
    # plate. Set ironwork into the reveals, flush with the existing glass.
    if "window_bays" not in garden:
        # The earlier checkpoint has six unrecessed glazing boxes. Its
        # regular spacing and 1.15 m widths come from that version of _build_z01.
        count = garden["window_count"]
        for i in range(count):
            f.opening((i + 0.5) * length / count, sill, top, 1.15, 2, glass=0.16, wall=0.24)
    for window in garden.get("window_bays", ()):
        c, w = window["t"] * length, window["w"]
        f.opening(
            c,
            sill,
            top,
            w,
            2 if w > 0.77 else 1,
            glass=-0.26,
            rise=top - garden["window_spring_z"],
            framed=False,
        )
        f.band(
            c, garden["window_spring_z"], w / 2, top - garden["window_spring_z"], 0.081, -0.04, 0.096
        )
        for s in (-1, 1):
            u = c + s * (w / 2 + 0.041)
            f.block(u - 0.041, u + 0.041, sill, garden["window_spring_z"], -0.045, 0.075)
    f.string(-0.08, length + 0.08, 73.01, size=0.59)
    f.string(-0.08, length + 0.08, 70.55, size=0.67)
    # The slate over the window strip originally overhung open air
    # at its high edge. Support the entire mono-pitch and return the
    # reveals on the exposed end seen from the garden stair.
    end = Face(m, a, b, -f.ny, f.nx)
    depth = garden["depth_m"]
    end.panel(
        [(0.55, 73.76), (depth - 0.20, 73.76), (depth - 0.20, 75.29), (0.55, 73.84)],
        -length,
        -0.02,
        WALL,
    )
    end.row(0, depth, 64, 70.44, [1.68, 4.85], 66.43, 69.12, 1.24, 2, d=0.181, glass=0.023)
    end.row(0, depth, 70.44, 73.98, [1.12, 3.27, 5.42], sill, top, 0.88, 2, d=0.185, glass=0.024)
    for level, size in ((65.07, 0.98), (70.55, 0.66), (73.01, 0.57), (73.84, 0.69)):
        end.string(-0.06, depth + 0.045, level, 0.19, size)
    for u in (0.06, depth - 0.19):
        end.block(u - 0.165, u + 0.165, 64, 73.91, -0.29, 0.285, WALL)
        end.block(u - 0.206, u + 0.206, 64, 65.27, -0.32, 0.379, DARK)
        for level in (65.31, 70.54, 73.91):
            end.string(u - 0.22, u + 0.22, level, 0.3, 0.68)
    end.panel([(0.12, 73.94), (depth, 75.52), (depth, 75.74), (0.12, 74.16)], -0.24, 0.24)
    f.block(0, length, 75.13, 75.57, -depth - 0.01, -depth + 0.25, DARK)
    f.string(0.0, length, 65.08, size=0.77)
    for u in (5.15, 8.26, 11.37, 13.51):
        f.opening(u, 66.35, 69.08, 1.19, 2, wall=0.123)
    for i in range(round(length / 1.75)):
        u = (i + 0.5) * length / round(length / 1.75)
        f.block(u - 0.54, u + 0.54, 74.77, 74.90, -0.63, 0.06, DARK)
    wing = features["west_roof"]
    x = wing["x_range"][0]
    ya, yb = wing["y_range"]
    gable = Face(m, x, yb)
    half = (yb - ya) / 2
    gable.panel([(0.0, 76.41), (half, 79.54), (2 * half, 76.41)], -0.05, 0.094, WALL)
    gable.panel(
        [
            (-0.1, 76.41),
            (half, 79.67),
            (2 * half + 0.1, 76.41),
            (2 * half - 0.16, 76.41),
            (half, 79.36),
            (0.16, 76.41),
        ],
        -0.16,
        0.21,
    )
    gable.string(-0.07, 2 * half + 0.07, 74.38)
    gable.string(-0.07, 2 * half + 0.07, 76.53, size=0.65)
    gable.opening(yb - 78.55, 75.08, 77.28, 1.17, 3, glass=0.113, wall=0.24)
    flank = Face(m, x, ya, 0.0, -1.0)
    flank.string(0.0, wing["x_range"][1] - x, 74.38)
    flank.string(0.0, wing["x_range"][1] - x, 76.43)
    flank.coping(0.0, wing["x_range"][1] - x, 79.49, 0.185, d=-half)
    for u in (0.16, wing["x_range"][1] - x - 0.16):
        flank.block(u - 0.122, u + 0.122, 64.0, 76.48, -0.084, 0.163, WALL)
        flank.string(u - 0.196, u + 0.196, 74.37, 0.156, 0.62)
    for u in (0.15, 2 * half - 0.16):
        gable.block(u - 0.147, u + 0.147, 64, 76.47, -0.04, 0.138, WALL)
        gable.string(u - 0.21, u + 0.21, 74.41, 0.14, 0.65)
    gable.opening(yb - 78.55, 70.05, 72.95, 1.18, 2)
    hip = features["gable_hip"]
    ya, yb = hip["y_range"]
    x = hip["x_range"][0]
    f = Face(m, x, yb)
    f.string(-0.16, yb - ya + 0.16, 74.46, size=0.81)
    f.string(-0.16, yb - ya + 0.16, 80.24)
    # Folded lead at the four hips and a small stone stack visible
    # directly behind the oriel, around (1110,406) on the native grid.
    px, py, pz = hip["peak_xyz"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx = hip["x_range"][sx > 0]
            hy = hip["y_range"][sy > 0]
            m.loft(
                *[
                    [
                        (ax + dx, ay + dy, az + dz)
                        for dx, dy, dz in (
                            (-0.064, -0.064, 0.028),
                            (0.064, -0.064, 0.028),
                            (0.064, 0.064, 0.028),
                            (-0.064, 0.064, 0.028),
                        )
                    ]
                    for ax, ay, az in ((px + sx * 0.35, py + sy * 0.35, pz), (hx, hy, hip["eave_z"]))
                ],
                DARK,
            )
    px, py = px + 0.20, py - 1.26
    m.drum(px, py, pz - 2.32, pz - 0.22, 0.48, n=4, phase=pi / 4, mat=WALL)
    m.drum(px, py, pz - 0.31, pz - 0.14, 0.62, n=4, phase=pi / 4)
    for i in range(4):
        f2 = Face(m, px, py, cos(pi * i / 2), sin(pi * i / 2))
        f2.block(-0.34, 0.34, pz - 0.16, pz, 0.254, 0.34, DARK)
    for u in (1.24, 3.61, 6.25, 8.83):
        f.opening(u, 75.10, 77.52, 1.23, 3)
        f.block(u - 0.28, u + 0.28, 80.27, 80.61, -0.18, 0.102, WALL)
        f.block(u - 0.33, u + 0.33, 80.58, 80.67, -0.23, 0.147)
    # Shallow buttressed projections beside the hipped block's openings.
    for u in (0.04, 2.46, 4.97, 7.41, 10.02):
        f.block(u - 0.11, u + 0.11, 71.0, 80.27, -0.04, 0.21, WALL)
        f.block(u - 0.19, u + 0.19, 77.6, 77.74, -0.02, 0.30)
        f.block(u - 0.23, u + 0.23, 79.84, 80.06, -0.03, 0.33, DARK)

    # The enhanced crop shows a narrow oriel with a slate cap above the
    # garden window strip. Mask the abrupt change in roof pitch at the hip.
    px, py = x - 0.31, 69.75
    m.drum(px, py, 73.35, 74.70, 0.14, 0.68, 8, pi / 8, DARK)
    m.drum(px, py, 74.69, 79.02, 0.67, n=8, phase=pi / 8, mat=WALL)
    for level in (74.76, 77.54, 78.92):
        m.drum(px, py, level - 0.13, level + 0.02, 0.65, 0.764, 8, pi / 8, WALL)
        m.drum(px, py, level + 0.015, level + 0.12, 0.811, n=8, phase=pi / 8)
    for angle in (3 * pi / 4, pi, 5 * pi / 4):
        light = cylindrical_face(m, px, py, 0.62, angle)
        light.opening(0.0, 75.39, 77.1, 0.272, 1, wall=0.063)
        light.opening(0.0, 77.94, 78.59, 0.221, 1, wall=0.068)
    m.drum(px, py, 79.0, 80.38, 1.32, 0.10, 8, pi / 8, SLATE)
    m.drum(px, py, 78.94, 79.045, 1.345, n=8, phase=pi / 8, mat=DARK)
    m.drum(px, py, 80.28, 80.66, 0.09, 0.039, 8, pi / 8, BRONZE)


def garden_recess(f, u, z, r, shoulder, peak, depth):
    """A deep gated niche following the spring of the existing elliptical head."""
    spring = z + shoulder
    f.voussoirs(u, spring, r, peak - shoulder, 0.188, depth)
    for sign in (-1, 1):
        post = u + sign * (r + 0.094)
        f.block(post - 0.094, post + 0.094, z, spring, depth - 0.05, depth + 0.061)
        f.string(post - 0.146, post + 0.146, spring, depth + 0.029, 0.52)
    for i in range(-4, 5):
        a = 0.211 * i
        h = spring + (peak - shoulder) * (1 - a * a) ** 0.5
        bar = u + r * a
        f.block(bar - 0.018, bar + 0.018, z, h + 0.012, -0.18, -0.122, BRONZE)
    for h in (z + 0.23, spring):
        f.block(u - r, u + r, h - 0.024, h + 0.024, -0.126, -0.087, BRONZE)


def garden_furniture(m, markers):
    for seat in markers["benches"]:
        theta = radians(seat["rot_deg"])
        x, y, z = seat["xyz"]
        half = seat["w"] / 2
        f = Face(m, x, y, sin(theta), -cos(theta))
        f.coping(-half - 0.048, half + 0.048, z + 0.417, 0.341, pitch=2.0)
        f.block(-half, half, z + 0.048, z + 0.328, 0.27, 0.294, DARK)
        for u in (-half + 0.136, half - 0.136):
            f.block(u - 0.123, u + 0.123, z, z + 0.41, 0.264, 0.322)
            f.string(u - 0.135, u + 0.135, z + 0.308, 0.288, 0.43)
            f.band(u, z + 0.14, 0.054, 0.068, 0.038, 0.316, 0.336)
        if seat["has_back"]:
            f.coping(-half, half, z + 0.84, 0.113, d=-0.22)
            for sign in (-1, 1):
                u = sign * (half - 0.017)
                f.block(u - 0.08, u + 0.08, z + 0.46, z + 0.667, -0.261, 0.246)
                f.block(u - 0.096, u + 0.096, z, z + 0.943, -0.319, -0.10)
                ax, ay, _ = f.point(u, z, -0.21)
                m.drum(ax, ay, z + 0.94, z + 1.067, 0.131, 0.033, 8)
            f.arcade(0.109 - half, half - 0.109, z + 0.46, z + 0.672, 6, -0.16, 0.045, 0.038)
    for marker in markers["plinths"]:
        x, y, z = marker["xyz"]
        r, top = marker["size"], z + marker["h"]
        for i in range(4):
            f = Face(m, x, y, cos(i * pi / 2), sin(i * pi / 2))
            f.string(-r - 0.036, r + 0.036, z + 0.173, r, 0.454)
            f.block(-r * 0.35, r * 0.35, z + 0.245, top - 0.29, r - 0.01, r + 0.012, DARK)
            f.arcade(-r * 0.47, r * 0.47, z + 0.214, top - 0.277, 1, r, 0.067, 0.056)
            f.string(-r - 0.05, r + 0.05, top, r, 0.574)
        m.drum(x, y, top + 0.332, top + 0.411, r * 0.899, n=4, phase=pi / 4)
        m.drum(x, y, top + 0.409, top + 0.585, r * 0.74, 0.06, 8)
        m.drum(x, y, top + 0.567, top + 0.662, 0.08, 0.025, 8)
    for border in markers["flower_borders"]:
        f, length = Face.along(m, border["a_xy"], border["b_xy"])
        f.coping(0, length, border["z"] + border["kerb_h"] - 0.031, 0.104, d=border["w"] / 2 - 0.08)


def formal_garden(m, spec):
    """Coped terrace edges, vaulted recesses and small stone fittings."""
    g = spec["architectural_features"]
    levels = g["terrace_levels_z"]
    upper, lower = levels["upper_terrace_z"], levels["lower_walk_z"]
    for key, r in (("retaining_wall", 0.577), ("l_planter", 0.51), ("garden_side_wall", 0.565)):
        points = g[key + "_world_xy"]
        heights = g.get(key + "_top_zs", [g[key + "_top_z"]] * len(points))
        for i, (a, b) in enumerate(zip(points, points[1:])):
            f, length = Face.along(m, a, b)
            f.coping(-0.033, length + 0.033, heights[i] - 0.018, r, heights[i + 1] - heights[i])
            if key == "retaining_wall" and i == 1:
                x, y = g["retaining_wall_arch_xy"]
                u = (y - a[1]) * f.nx - (x - a[0]) * f.ny
                garden_recess(
                    f,
                    u,
                    lower,
                    g["retaining_wall_arch_width_m"] / 2,
                    g["retaining_wall_arch_spring_h"],
                    g["retaining_wall_arch_apex_h"],
                    0.46,
                )
    curtain = g["curtain_walk"]
    for edge in ("near_parapet_xy", "far_parapet_xy"):
        f, length = Face.along(m, *curtain[edge])
        f.coping(-0.04, length + 0.04, curtain["parapet_top_z"] - 0.02, 0.39)
    # The smaller rear opening sits behind the shrub group near (395,1117).
    # The bastion opening at (130,1118) is on a differently angled wall.
    gate = g["rear_gate_block"]
    for is_gate in (False, True):
        a, b = gate["front_xy"] if is_gate else g["rear_enclosure_world_xy"]
        f, length = Face.along(m, a, b)
        if is_gate:
            top, depth = gate["top_z"], 0.575
            garden_recess(
                f,
                length * gate["arch_t"],
                upper,
                gate["arch_width_m"] / 2,
                gate["arch_spring_h"],
                gate["arch_apex_h"],
                depth,
            )
        else:
            top, depth = g["rear_wall_top_z"], 0.525
            x, y = g["rear_wall_arch_xy"]
            u = (y - a[1]) * f.nx - (x - a[0]) * f.ny
            garden_recess(
                f,
                u,
                upper,
                g["rear_wall_arch_width_m"] / 2,
                g["rear_wall_arch_spring_h"],
                g["rear_wall_arch_apex_h"],
                depth,
            )
        f.string(-0.019, length + 0.021, top - 0.097, depth, 0.593)
        count = round(length / 1.75)
        for i in range(count):
            u = (i + 0.5) * length / count
            f.coping(u - 0.516, u + 0.516, top + 0.58, 0.614)
    # The octagonal bowl rises from the existing base by the lower run.
    x, y = g["retaining_foot_bed"]["basin_xy"]
    for i in range(8):
        m.arc(
            x, y, 0.371, 0.485, lower + 0.257, 0.112, i * pi / 4 + 0.008, (i + 1) * pi / 4 - 0.008, n=1
        )
    m.drum(x, y, lower + 0.255, lower + 0.283, 0.382, n=8, mat=DARK)
    for bed in g["upper_bed_islands"]:
        points = bed["poly_xy"]
        for a, b in zip(points, points[1:] + points[:1]):
            f, length = Face.along(m, a, b)
            f.block(0, length, upper - 0.023, upper + 0.085, -0.051, 0.051, DARK)
    garden_furniture(m, g["scale_markers"])
    # Flush caps where the two lower walks meet the promenade.
    r = g["retaining_stair"]
    x, y = r["x_top"], r["y_center"]
    width = r["width_m"] / 2
    run = r["risers"] * r["tread_m"]
    f = Face(m, x, y, 0, -1)
    f.coping(-run - 0.2, 0.2, r["z_top"] + 0.342, 0.31, d=width + 0.275)
    f.coping(-run - 0.10, -run * 0.65, r["z_bot"] + 0.814, 0.278, d=-width - 0.24)
    f.coping(-run * 0.65, 0.15, r["z_top"] + 0.27, 0.278, d=-width - 0.24)
    s = g["hall_transition_stair"]
    y = s["y_top"] - s["risers"] * s["tread_m"]
    x = s["x_center"]
    for side in (-1, 1):
        f = Face(m, x + side * (s["width_m"] / 2 + 0.26), y, 1, 0)
        f.coping(-0.31, s["y_top"] - y + 0.14, s["z_top"] + 0.357, 0.344)
    x -= s["width_m"] / 2 + 0.30
    m.drum(x, y - 0.35, s["z_bot"] + 1.14, s["z_bot"] + 1.27, 0.362, n=4, phase=pi / 4)
    m.drum(x, y - 0.35, s["z_bot"] + 1.25, s["z_bot"] + 1.54, 0.212, 0.053, 8)
    # Low additional descent at the exposed end of the promenade.
    # Keep it between the two existing platforms and outside WP19–25.
    mid, floor = levels["mid_walk_z"], levels["sunken_court_z"]
    f = Face(m, -33.50, 52.35, 0, -1)
    # The sixth riser lands directly on the existing sunken floor slab.
    risers = 6
    for i in range(risers - 1):
        h = mid - (i + 1) * (mid - floor) / risers
        f.block(i * 0.34, (i + 1) * 0.34, floor - 0.19, h, -1.53, 1.53, "Paving")
        f.block((i + 1) * 0.34 - 0.086, (i + 1) * 0.34 + 0.031, h - 0.063, h + 0.004, -1.54, 1.54)
    for side in (-1, 1):
        d = side * 1.749
        f.panel(
            [(0, floor - 0.20), (2.1, floor - 0.20), (2.1, floor + 0.52), (0, mid + 0.52)],
            d - 0.22,
            d + 0.22,
            WALL,
        )
        f.coping(-0.016, 2.134, mid + 0.524, 0.271, floor - mid, d=d)


def paving():
    """Expose the stone path wherever the terrain overtops the flat T4/T5 slabs."""
    terrain = bpy.data.objects["TER_MainCliffCampus"]
    mesh = terrain.data
    # Move only the buried substrate. The west plaza and the Hall floor
    # already meet at exactly 64 m, as does the underlying grass plateau.
    # Coplanar grass and paving flicker as the player crosses the threshold.
    for vertex in mesh.vertices:
        x, y, z = terrain.matrix_world @ vertex.co
        # The old hill poked through the lower treads on both sides. Cut
        # only under the T4/T5 paving, leaving both walking levels intact.
        if -37.3 <= x <= -22.2 and -0.2 <= y <= 7.6 and z > 60.42:
            vertex.co.z -= z - 60.42
        elif -64 <= x < -23 and 6.5 <= y <= 35 and 63.97 < z < 64.03:
            vertex.co.z -= 0.065
    slot = len(mesh.materials)
    mesh.materials.append(bpy.data.materials["MAT_Greybox_Paving"])
    for poly in mesh.polygons:
        x, y, z = terrain.matrix_world @ poly.center
        court = -38 < x < -6.7 and -12.6 < y < 4.8
        archway = -10.8 < x < 2.4 and -6.0 < y < 7.6
        terrace = -61 < x < -21.0 and 5.3 < y < 11.0
        plaza = -64 < x < -23.0 and 6.5 < y < 35.0
        if (court or archway or terrace or plaza) and z > 56.0 and poly.normal.z > 0.68:
            poly.material_index = slot
    mesh.update()


def parapet(m):
    # Oblique lower court balustrade. Back-projecting its coping at Z=62.2
    # gives (-19.04,-5.58) and (-10.49,-8.72) at reference X=4000 and 4270.
    x, y = -20.3, -5.13
    dx, dy = 10.7, -3.94
    length = hypot(dx, dy)
    f = Face(m, x, y, dy / length, -dx / length)
    f.block(0, length, 59.6, 61.18, -0.19, 0.19, WALL)
    f.block(0, length, 61.14, 61.31, -0.23, 0.23)
    f.block(0, length, 62.02, 62.18, -0.225, 0.225)
    f.block(0, length, 62.15, 62.23, -0.26, 0.26)
    for i in range(4):
        u = i * length / 3
        f.block(u - 0.23, u + 0.23, 59.6, 62.32, -0.24, 0.24, WALL)
        f.block(u - 0.29, u + 0.29, 62.32, 62.45, -0.3, 0.3)
        px, py, _ = f.point(u, 0.0, 0.0)
        m.drum(px, py, 62.44, 62.71, 0.19, 0.117, 8)
        m.drum(px, py, 62.70, 62.88, 0.17, 0.11, 8)
        m.drum(px, py, 62.87, 63.11, 0.112, 0.023, 8)
        if i < 3:
            f.arcade(u + 0.25, u + length / 3 - 0.25, 61.28, 61.88, 9, -0.095, 0.085, 0.19)
            f.block(u + 0.21, u + length / 3 - 0.21, 61.62, 61.71, -0.128, 0.128)


def landing(m, spec):
    """Raking coping along the two existing stepped cheeks, clear of the treads."""
    cx, cy = spec["center_xy"]
    run, span = spec["size_xy"]
    bottom = spec["base_z"]
    rise = spec["eave_z"] - bottom
    x0 = cx - run / 2
    for side, start in ((1, 0.0), (-1, 1.28)):
        f = Face(m, x0, cy + side * (span / 2 + 0.275), 0.0, -1.0)
        end = run - 0.41
        low, high = (bottom + rise * u / run + 1.44 for u in (start, end))
        f.coping(start, end, low + 0.092, 0.339, high - low, pitch=0.59)
        for offset, height, half_width, mat in (
            (-0.59, 0.60, 0.269, WALL),
            (-0.05, 0.074, 0.295, DARK),
            (0.018, 0.094, 0.321, TRIM),
        ):
            lo, hi = low + offset, high + offset
            f.panel(
                [(start, lo), (end, hi), (end, hi + height), (start, lo + height)],
                -half_width,
                half_width,
                mat,
            )

    # Rock can no longer bridge the narrow joint under the upper cheek.
    f = Face(m, x0, 6.51, 0, -1)
    f.block(-0.079, run + 0.011, 60.4, 64, -0.04, 0.12, WALL)
    # Short bronze lamp next to the little tree on the top landing.
    x, y = -26.18, 4.23
    m.drum(x, y, 63.98, 64.18, 0.136, 0.104, 8, mat=DARK)
    m.drum(x, y, 64.17, 64.88, 0.069, 0.048, 8, mat=BRONZE)
    m.drum(x, y, 64.87, 64.99, 0.078, 0.156, 8, mat=BRONZE)
    m.drum(x, y, 64.98, 65.17, 0.107, 0.116, 8, mat="LanternGlass")
    m.drum(x, y, 65.16, 65.29, 0.182, 0.032, 8, mat=BRONZE)
    m.drum(x, y, 65.28, 65.37, 0.041, 0.018, 8, mat=BRONZE)


def build(collection):
    """Build the independent courtyard study layer on the saved Phase 1 campus."""
    spec = json.loads((Path(__file__).resolve().parents[2] / "specs/masterplan.json").read_text())
    structures = {s["id"]: s for z in spec["zones"] for s in z["structures"]}
    for name, rgba in (
        ("Heraldry_Shield", (0.18, 0.025, 0.018, 1.0)),
        ("Court_Enamel", (0.033, 0.078, 0.107, 1.0)),
    ):
        key = "MAT_Greybox_" + name
        if key in bpy.data.materials:
            continue
        paint = bpy.data.materials.new(key)
        paint.diffuse_color = rgba
        bsdf = next(n for n in paint.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = paint.diffuse_color
        bsdf.inputs["Roughness"].default_value = 0.63
    paving()
    rail = Stonework()
    parapet(rail)
    result = [rail.finish("LowerParapet", collection)]
    for name, builder in (
        ("IvyCourtyardWing", ivy_range),
        ("IvyOctagonalTurret", turrets),
        ("EastCourtTurret", turrets),
        ("NorthRoundTurret", turrets),
        ("MachicolatedKeep", keep),
        ("HollowRoundTurret", hollow),
        ("LionShieldBastion", bastion),
        ("WisteriaGateway", gateway),
        ("SkylitCorridor", corridor),
        ("NWConnectingWing", garden_wing),
        ("FormalGardens", formal_garden),
        ("CourtyardStairs", landing),
    ):
        batch = Stonework()
        builder(batch, structures["STR_" + name])
        result.append(batch.finish(name, collection))
    return result
