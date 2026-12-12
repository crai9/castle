"""Court elevations traced against the frozen aerial view, in metres.

All additions are removable, closed solids. The two blockout window arrays on
the keep and ivy range sit *outside* the shell. Fit a second, fenestrated face
around them with the new glazing just proud of those older panels. No holes
are cut in the campus mesh. The study copy also assigns flagstone to the
exposed terrain faces across the court without moving the walking surface.
"""

from math import atan2, cos, hypot, pi, sin, tau
import json
from pathlib import Path

import bpy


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
            mesh.materials.append(bpy.data.materials["MAT_Greybox_" + mat])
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
    for f, length in ((Face(m, -24.4, 10.6), 3.6), (Face(m, -24.4, 7.0, 0.0, -1.0), 3.1)):
        f.string(0, length, 83.91, size=0.7)
        f.string(0, length, 82.70, size=0.6)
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
    hip = features["gable_hip"]
    ya, yb = hip["y_range"]
    x = hip["x_range"][0]
    f = Face(m, x, yb)
    f.string(-0.16, yb - ya + 0.16, 74.46, size=0.81)
    f.string(-0.16, yb - ya + 0.16, 80.24)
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


def paving():
    """Expose the stone path wherever the terrain overtops the flat T4/T5 slabs."""
    terrain = bpy.data.objects["TER_MainCliffCampus"]
    mesh = terrain.data
    # Move only the buried substrate. The west plaza and the Hall floor
    # already meet at exactly 64 m, as does the underlying grass plateau.
    # Coplanar grass and paving flicker as the player crosses the threshold.
    for vertex in mesh.vertices:
        x, y, z = terrain.matrix_world @ vertex.co
        if -64 <= x < -23 and 6.5 <= y <= 35 and 63.97 < z < 64.03:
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

    # Short bronze lamp next to the little tree on the top landing.
    x, y = -26.18, 4.23
    m.drum(x, y, 63.98, 64.18, 0.136, 0.104, 8, mat=DARK)
    m.drum(x, y, 64.17, 64.88, 0.069, 0.048, 8, mat=BRONZE)
    m.drum(x, y, 64.87, 64.99, 0.078, 0.156, 8, mat=BRONZE)
    m.drum(x, y, 64.98, 65.17, 0.107, 0.116, 8, mat=GLASS)
    m.drum(x, y, 65.16, 65.29, 0.182, 0.032, 8, mat=BRONZE)
    m.drum(x, y, 65.28, 65.37, 0.041, 0.018, 8, mat=BRONZE)


def build(collection):
    """Build the independent courtyard study layer on the saved Phase 1 campus."""
    spec = json.loads((Path(__file__).resolve().parents[2] / "specs/masterplan.json").read_text())
    structures = {s["id"]: s for z in spec["zones"] for s in z["structures"]}
    for name, rgba in (
        ("Heraldry_Shield", (0.31, 0.029, 0.013, 1.0)),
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
        ("CourtyardStairs", landing),
    ):
        batch = Stonework()
        builder(batch, structures["STR_" + name])
        result.append(batch.finish(name, collection))
    return result
