"""Facade-local profiles for the long arcade, skyline and ascent study."""

from math import cos, pi, sin

import bmesh
from mathutils import Vector

from greybox.campus_massing import SolidMeshBuilder
from greybox.terrain_and_ascent import _arch_profile_pts

WALL = "MAT_Greybox_Stone_Warm"
TRIM = "MAT_Greybox_Stone_Trim"
DARK = "MAT_Greybox_Stone_Dark"
PANE = "MAT_Greybox_Glass_Window"
LEAD = "MAT_Greybox_Metal_Bronze"
SLATE = "MAT_Greybox_Roof_Slate"


class Block(SolidMeshBuilder):
    """Collect closed sections in metres. Recalculate their normals in one pass."""

    def _assign_mat_and_normals(self, faces, mat_name):
        index = self.mat_index(mat_name)
        for face in faces:
            face.material_index = index

    def loft_chain(self, rings, mat):
        """Sweep a closed section along a profile, including on pre-garden builds."""
        loops = [[self.bm.verts.new(point) for point in section] for section in rings]
        slot = self.mat_index(mat)
        self.bm.faces.new(loops[0][::-1]).material_index = slot
        self.bm.faces.new(loops[-1]).material_index = slot
        for a, b in zip(loops, loops[1:]):
            for i in range(len(a)):
                quad = a[i - 1], a[i], b[i], b[i - 1]
                self.bm.faces.new(quad).material_index = slot

    def place(self, col, x=0.0, y=0.0, angle=0.0):
        bm = self.bm
        centre = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        bmesh.ops.translate(bm, verts=bm.verts[:], vec=-centre)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        mesh = self.finish(col)
        mesh.rotation_euler.z = angle
        mesh.location = (
            x + centre.x * cos(angle) - centre.y * sin(angle),
            y + centre.x * sin(angle) + centre.y * cos(angle),
            centre.z,
        )
        return mesh


class Face:
    """X along the sill, positive depth towards the viewer, Z up."""

    def __init__(self, b, x=0.0, y=0.0, angle=0.0):
        self.b, self.x, self.y = b, x, y
        self.c, self.s = cos(angle), sin(angle)

    def point(self, x, depth, z):
        return self.x + x * self.c + depth * self.s, self.y + x * self.s - depth * self.c, z

    def panel(self, points, d0, d1, mat=TRIM):
        self.b.loft(*[[self.point(x, d, z) for x, z in points] for d in (d0, d1)], mat)

    def box(self, x, width, z0, z1, d0, d1, mat=TRIM):
        a, b = x - width / 2, x + width / 2
        self.panel([(a, z0), (b, z0), (b, z1), (a, z1)], d0, d1, mat)

    def hood(self, x, width, spring, rise, band, inner, outer, mat=TRIM, segs=7):
        def profile(w, h):
            return _arch_profile_pts(x - w / 2, x + w / 2, spring, spring + h, segs)

        rings = []
        for a, b in zip(profile(width, rise), profile(width + 2 * band, rise + band)):
            rings.append(
                [
                    self.point(px, d, pz)
                    for (px, pz), d in ((a, inner), (a, outer), (b, outer), (b, inner))
                ]
            )
        self.b.loft_chain(rings, mat)

    def light(self, x, width, sill, top, rise=None, lights=1, blind=False, depth=0.0, trim=0.14):
        rise = rise or width * 0.79
        spr = top - rise
        left, right = x - width / 2, x + width / 2
        head = _arch_profile_pts(left, right, spr, top, 6)
        t = trim
        if not blind:
            self.panel([(left, sill), *head, (right, sill)], depth - 0.14, depth + 0.042, PANE)
        self.hood(x, width, spr, rise, t, depth - 0.12, depth + t * 1.25)
        self.box(x, width + 3.5 * t, sill - t, sill + 0.026, depth - 0.1, depth + 1.65 * t)
        for side in (-1, 1):
            center = x + side * (width + t) / 2
            self.box(center, t, sill, spr, depth - 0.12, depth + t * 1.24)
            self.box(center, t * 1.52, spr - 0.55 * t, spr + 0.2 * t, depth - 0.1, depth + t * 1.62)
        if width > 1.2:
            self.hood(
                x, width + 1.45 * t, spr, rise + 0.72 * t, t * 0.64, depth + 0.04, depth + t * 1.79
            )
        if lights > 1 and not blind:
            for i in range(1, lights):
                xx = left + i * width / lights
                z = min(head, key=lambda p: abs(p[0] - xx))[1]
                self.box(xx, 0.62 * t, sill, z, depth + 0.01, depth + t)
            for z in (spr, (spr + sill) / 2):
                self.box(x, width, z - 0.25 * t, z + 0.25 * t, depth + 0.015, depth + 0.85 * t)


def radial(block, x, y, r, count, offset=0.0):
    for k in range(count):
        a = (k + offset) * 2 * pi / count
        yield Face(block, x + r * sin(a), y - r * cos(a), a)


def corbels(block, x, y, r, z, count, scale=1.0):
    """Carried crown with tapered supports, fascia and drip edge."""
    for face in radial(block, x, y, r, count):
        rings = [
            [
                face.point(dx * scale, d * scale, z + dz * scale)
                for dx, d in ((-w, -0.2), (w, -0.2), (w, p), (-w, p))
            ]
            for dz, w, p in [
                (-1.75, 0.155, 0.12),
                (-0.68, 0.205, 0.56),
                (-0.3, 0.22, 0.7),
                (0, 0.25, 0.7),
            ]
        ]
        block.loft_chain(rings, TRIM)
    for dz, height, p in ((-0.25, 0.25, 0.74), (0.04, 0.16, 0.82)):
        block.add_cylinder(
            x, y, z + dz * scale, z + (dz + height) * scale, r + p * scale, segments=48, mat=TRIM
        )
