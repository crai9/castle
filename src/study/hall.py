"""Great Hall detail for the frozen Phase 1 shell.

Stations in metres follow _build_z01 in greybox/campus_massing.py. The front
lights, gallery and aisle mouldings land on the *actual* reveal edges. The two
rosettes, cusps and crocket profiles interpret forms from above.png where the
painting cannot resolve their precise sections. The arched passage and open
oak leaves below the crop are inferred from the existing west portal socket.
Only the study's private mesh receives the opening, lining join and bevel.
"""

from math import cos, sin, pi, tau, sqrt, radians

import bmesh
import bpy


TRIM, STONE, DARK, BRONZE, GLASS, OAK = range(6)
MATERIALS = ("Stone_Trim", "Stone_Warm", "Stone_Dark", "Metal_Bronze", "Glass_Window")
PIERS = (-56.0, -51.8, -47.0, -42.2, -37.4, -31.6, -27.3, -23.0)
BAY_BAND = 67.52
PORTAL_Y, PORTAL_RADIUS, SPRING, RISE = 20.0, 1.61, 66.31, 0.86


def _join_bay_lining(bm):
    """Join the blind arcade lining to the solid behind it in the study copy.

    Their coincident internal faces return opposite normals at the same
    distance in the west jamb ray test. The BVH can choose either face when
    other geometry is added. Restrict the join to this exact shared rectangle.
    """
    corners = {(-58.90, y, z) for y in (17.15, 22.40) for z in (64.42, 69.70)}
    pair = []
    for f in bm.faces:
        if len(f.verts) != 4 or abs(f.normal.x) < 0.99999:
            continue
        vertices = {tuple(round(c, 5) for c in v.co): v for v in f.verts}
        if vertices.keys() == corners:
            pair.append((f, vertices))
    if len(pair) != 2:
        return
    (front, a), (back, b) = pair
    if front.normal.dot(back.normal) > -0.99999:
        return
    if any(a[k] == b[k] or tuple(a[k].co) != tuple(b[k].co) for k in corners):
        return
    faces, verts = len(bm.faces), len(bm.verts)
    bmesh.ops.delete(bm, geom=[front, back], context="FACES_ONLY")
    bmesh.ops.weld_verts(bm, targetmap={a[k]: b[k] for k in corners})
    if (
        len(bm.faces) != faces - 2
        or len(bm.verts) != verts - 4
        or any(not edge.is_contiguous or not edge.is_manifold for edge in bm.edges)
    ):
        raise ValueError("The west bay lining did not form a closed shell")


def _open_bay(bm):
    """Retain the five painted blind heads and free the ground-level passage.

    Match only closed islands by their full bounds. The lowest changed course
    on the existing opening heads is below the last row of the aerial plate.
    Keep the original wall, 3.6 m socket and 64 m floor entirely untouched.
    """
    plinth = (-59.38, -58.68, 16.85, 22.55, 64.0, 64.42)
    lining = (-58.96, -58.68, 17.15, 22.4, 64.42, 69.7)
    expected = {plinth, lining}
    for i in range(5):
        y = round(17.15 + 1.05 * i, 4)
        expected.add((-59.30, -58.96, y, round(y + 1.05, 4), 64.42, 69.7))
        if i:
            expected.add((-59.4, -59.26, round(y - 0.08, 4), round(y + 0.08, 4), 64.0, 69.72))

    seen = set()
    for v in bm.verts:
        x, y, z = v.co
        if v in seen or not (-59.41 <= x <= -58.67 and 16.84 <= y <= 22.56 and z < 64.43):
            continue
        group, stack = {v}, [v]
        while stack:
            current = stack.pop()
            for edge in current.link_edges:
                other = edge.other_vert(current)
                if other not in group:
                    group.add(other)
                    stack.append(other)
        seen.update(group)
        bounds = tuple(round(fn(axis), 4) for axis in zip(*(q.co for q in group)) for fn in (min, max))
        if bounds not in expected:
            continue
        expected.remove(bounds)
        for q in group:
            if bounds == plinth:
                # Reuse the continuous plinth as the support below the arches.
                q.co.z = BAY_BAND - (0.16 if q.co.z < 64.2 else 0)
            elif q.co.z < 64.43:
                q.co.z = BAY_BAND
    if expected:
        raise ValueError(
            f"The measured west arcade changed. Recheck its opening before fitting {expected}"
        )


def _chamfer_exposed_edges(bm, slots):
    """Soften large exposed ashlar corners while leaving tiled seams closed."""
    from mathutils.bvhtree import BVHTree

    bm.normal_update()
    bm.faces.index_update()
    bvh = BVHTree.FromBMesh(bm)
    stone = {i for i, m in enumerate(slots) if m.name.startswith("MAT_Greybox_Stone_")}

    def exposed(edge):
        if not edge.is_convex or edge.calc_length() < 0.35:
            return False
        a, b = edge.link_faces
        if abs(a.normal.dot(b.normal)) > 0.001:
            return False
        if any(f.material_index not in stone or len(f.verts) != 4 for f in (a, b)):
            return False
        v, w = edge.verts
        if min(v.co.z, w.co.z) < 70.5:
            return False
        if any(e.calc_length() < 0.16 for vertex in (v, w) for e in vertex.link_edges):
            return False
        # Just inside each face the same face must be the first hit.
        # Just outside it there must be air, not the next coplanar slab.
        for t in (0.15, 0.5, 0.85):
            p = v.co.lerp(w.co, t)
            for face, other in ((a, b), (b, a)):
                eye = p + face.normal * 0.065
                if bvh.ray_cast(eye - other.normal * 0.042, -face.normal, 0.079)[2] != face.index:
                    return False
                if bvh.ray_cast(eye + other.normal * 0.042, -face.normal, 0.079)[2] is not None:
                    return False
        return True

    edges = [e for e in bm.edges if exposed(e)]
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=0.032, segments=1, clamp_overlap=True, affect="EDGES")


def _prepare_shell():
    """Open the projection and chamfer the stone in the study scene only."""
    hall = bpy.data.objects.get("STR_GreatHall")
    if hall is None or hall.type != "MESH" or not hall.matrix_world.is_identity:
        raise ValueError("The Hall requires the saved world-space Phase 1 shell")
    bm = bmesh.new()
    try:
        bm.from_mesh(hall.data)
        _join_bay_lining(bm)
        _open_bay(bm)
        _chamfer_exposed_edges(bm, hall.data.materials)
        if any(not e.is_contiguous or not e.is_manifold for e in bm.edges):
            raise ValueError("Open or inconsistently wound edge in the finished Hall shell")
        shell = hall.data.copy()
        shell.name = "STUDY_Hall_Shell"
        bm.to_mesh(shell)
        shell.update()
        hall.data = shell
    finally:
        bm.free()


class _Work:
    """Batch closed sweeps into one selectable mesh per part of the Hall."""

    def __init__(self):
        self.vertices, self.faces, self.slots = [], [], []

    def sweep(self, rings, material=TRIM, loop=False):
        n, first = len(rings[0]), len(self.vertices)
        for ring in rings:
            self.vertices.extend(ring)
        previous = first + n * (len(rings) - 1)
        for i in range(0 if loop else 1, len(rings)):
            here = first + i * n
            last = previous if i == 0 else here - n
            for j in range(n):
                k = (j + 1) % n
                self.faces.append((last + j, last + k, here + k, here + j))
        if not loop:
            self.faces.append(tuple(reversed(range(first, first + n))))
            self.faces.append(tuple(range(previous, previous + n)))
        self.slots.extend([material] * (len(self.faces) - len(self.slots)))

    def box(self, x0, x1, y0, y1, z0, z1, material=TRIM):
        self.sweep([[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)], material)

    def turn(self, x, y, profile, sides=8, phase=0, material=TRIM):
        """Turn a list of (height, radius) pairs about a vertical axis."""
        directions = [
            (cos(phase + tau * i / sides), sin(phase + tau * i / sides)) for i in range(sides)
        ]
        self.sweep(
            [[(x + r * dx, y + r * dy, z) for dx, dy in directions] for z, r in profile], material
        )

    def finish(self, collection, name):
        # Keeping world placement on the object protects centimetre-scale lead
        # bars from cancellation in the per-island signed volume measurement.
        origin = tuple((min(axis) + max(axis)) * 0.5 for axis in zip(*self.vertices))
        ox, oy, oz = origin
        mesh = bpy.data.meshes.new("STUDY_Hall_" + name)
        mesh.from_pydata([(x - ox, y - oy, z - oz) for x, y, z in self.vertices], [], self.faces)
        for mat in MATERIALS:
            mesh.materials.append(bpy.data.materials["MAT_Greybox_" + mat])
        if OAK in self.slots:
            mesh.materials.append(_oak())
        mesh.polygons.foreach_set("material_index", self.slots)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        obj.location = origin
        collection.objects.link(obj)
        return obj


class _Elevation:
    """Local coordinates are (station along wall, height, relief out of wall)."""

    def __init__(self, work, point, tangent, outward):
        self.work, self.point, self.tangent, self.outward = work, point, tangent, outward

    @classmethod
    def west(cls, work, x):
        return cls(work, (x, 0), (0, 1), (-1, 0))

    @classmethod
    def south(cls, work, y):
        return cls(work, (0, y), (1, 0), (0, -1))

    def xyz(self, u, z, d):
        return (
            self.point[0] + u * self.tangent[0] + d * self.outward[0],
            self.point[1] + u * self.tangent[1] + d * self.outward[1],
            z,
        )

    def course(self, a, b, section, material=TRIM):
        self.work.sweep([[self.xyz(u, z, d) for z, d in section] for u in (a, b)], material)

    def block(self, a, b, bottom, top, inside, outside, material=TRIM):
        self.course(
            a, b, [(bottom, inside), (bottom, outside), (top, outside), (top, inside)], material
        )

    def arch(
        self, u, radius, bottom, spring, crown, section, material=TRIM, segments=8, eccentricity=1.6
    ):
        """Ribbon following the two-centred host opening, with an optional jamb.

        Section pairs give radial offset and projection off the facade. The
        default eccentricity matches the greybox soffit. The arcade has an
        eased inner arch under its original pointed relieving arch.
        """
        rings = []
        for i in range(-segments, segments + 1):
            t = i / segments
            if eccentricity < 1:
                t = sin(t * pi / 2)
            h = sqrt(max(0, 1 - abs(t) * (2 * eccentricity + abs(t)) / (1 + 2 * eccentricity)))
            rings.append(
                [
                    self.xyz(u + t * (radius + r), spring + h * (crown - spring + r), d)
                    for r, d in section
                ]
            )
        if bottom < spring:
            rings.insert(0, [self.xyz(u - (radius + r), bottom, d) for r, d in section])
            rings.append([self.xyz(u + (radius + r), bottom, d) for r, d in section])
        self.work.sweep(rings, material)

    def ring(self, u, z, profile, count=24, material=TRIM):
        angles = [tau * i / count for i in range(count)]
        self.work.sweep(
            [[self.xyz(u + r * cos(a), z + r * sin(a), d) for r, d in profile] for a in angles],
            material,
            loop=True,
        )

    def moulding(self, a, b, z, depth=0.16, scale=1):
        # Fillet, undercut, sloping weathering and a rolled lip.
        self.course(
            a,
            b,
            [
                (z + scale * h, depth * d)
                for h, d in (
                    (-0.21, -0.11),
                    (-0.21, 0.27),
                    (-0.17, 0.56),
                    (-0.12, 0.56),
                    (-0.06, 0.79),
                    (-0.055, 0.97),
                    (-0.02, 1),
                    (0.026, 1),
                    (0.067, 0.48),
                    (0.067, -0.11),
                )
            ],
        )

    def hood(self, u, radius, sill, spring, crown, width, *, eccentricity=1.6):
        """Cut stone reveal, outer hood and paired projecting impost stops."""
        self.arch(
            u,
            radius,
            sill,
            spring,
            crown,
            [
                (a * width, b * width)
                for a, b in (
                    (-0.08, -0.65),
                    (-0.08, 0.24),
                    (0.12, 0.45),
                    (0.47, 0.45),
                    (0.61, 0.32),
                    (0.67, 0.7),
                    (0.93, 0.7),
                    (1, 0.60),
                    (1, -0.09),
                )
            ],
            eccentricity=eccentricity,
        )
        for sign in (-1, 1):
            center = u + sign * (radius + 0.46 * width)
            self.course(
                center - 0.75 * width,
                center + 0.75 * width,
                [
                    (spring + width * h, width * d)
                    for h, d in (
                        (-0.50, -0.15),
                        (-0.50, 0.47),
                        (-0.14, 0.78),
                        (-0.10, 0.86),
                        (0.10, 0.86),
                        (0.16, 0.48),
                        (0.16, -0.15),
                    )
                ],
            )

    def paired_lights(self, u, radius, sill, spring, crown, depth, *, mullion=True):
        """Two subordinate lancets sharing a central stone shaft."""
        bar = min(0.058, 0.095 * radius)
        outer = radius - bar * 0.55
        rise = crown - spring
        # The cusp meets a stone saddle instead of running through the apex.
        top = spring + 0.58 * rise
        if mullion:
            self.block(u - bar, u + bar, sill, top, depth - 0.17, depth + 0.014)
        for side in (-1, 1):
            mid = u + side * 0.50 * (outer + bar)
            r = 0.50 * (outer - bar)
            self.arch(
                mid,
                r,
                sill,
                spring - 0.075 * rise,
                top,
                [
                    (-bar * 0.55, depth - 0.12),
                    (-bar * 0.55, depth - 0.008),
                    (-bar * 0.16, depth + 0.022),
                    (bar * 0.56, depth + 0.022),
                    (bar * 1.05, depth - 0.018),
                    (bar * 1.05, depth - 0.12),
                ],
                segments=7,
                eccentricity=0.36,
            )
        # A small shared eye fills the spandrel between the two arched lights.
        eye = min(0.21 * radius, 0.16 * rise)
        self.ring(
            u,
            spring + 0.705 * rise,
            [
                (eye * 0.63, depth - 0.07),
                (eye * 0.63, depth + 0.023),
                (eye, depth + 0.045),
                (eye * 1.14, depth + 0.015),
                (eye * 1.14, depth - 0.07),
            ],
            12,
        )


def _rosette(face, u, z, r, count):
    # The visible dark backing is already present in the checkpoint.
    face.ring(
        u,
        z,
        [
            (r * a, d)
            for a, d in (
                (0.695, 0.105),
                (0.70, 0.17),
                (0.77, 0.205),
                (0.85, 0.205),
                (0.87, 0.148),
                (0.93, 0.148),
                (0.96, 0.225),
                (1.045, 0.225),
                (1.13, 0.155),
                (1.13, -0.035),
                (0.99, -0.035),
                (0.99, 0.085),
            )
        ],
        40,
    )
    face.ring(
        u,
        z,
        [(r * 0.19, 0.115), (r * 0.19, 0.17), (r * 0.24, 0.19), (r * 0.30, 0.16), (r * 0.30, 0.115)],
        20,
    )
    # Elliptical petals are tangent to the inner and outer bands. Adjacent
    # spokes touch near their tangency to form small pierced spandrels.
    for j in range(count):
        angle = tau * j / count
        ca, sa = cos(angle), sin(angle)
        rings = []
        for k in range(16):
            t = tau * k / 16
            ring = []
            for width, d in ((0.70, 0.111), (0.70, 0.16), (0.85, 0.18), (1, 0.16), (1, 0.111)):
                a = r * (0.49 + 0.235 * cos(t) * width)
                b = r * 0.505 * sin(pi / count) * sin(t) * width
                ring.append(face.xyz(u + a * ca - b * sa, z + a * sa + b * ca, d))
            rings.append(ring)
        face.work.sweep(rings, loop=True)


def _finial(work, x, y, base, tip, radius, levels=3):
    """Crockets clustered along the four arrises of each small spire."""
    for i in range(levels):
        t = 0.16 + i * 0.61 / max(1, levels - 1)
        z = base + t * (tip - base)
        edge = 0.71 * radius * (1 - t) + 0.008
        leaf = radius * (0.39 - 0.19 * t)
        for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            work.sweep(
                [
                    [
                        (x + a * (edge + dx + da), y + b * (edge + dx + db), z + h)
                        for da, db in ((-w, 0), (0, -w), (w, 0), (0, w))
                    ]
                    for h, dx, w in (
                        (-0.40 * leaf, -0.20 * leaf, 0.46 * leaf),
                        (0.50 * leaf, 0.49 * leaf, 0.85 * leaf),
                        (1.02 * leaf, 0.49 * leaf, 0.47 * leaf),
                        (1.50 * leaf, 0.31 * leaf, 0.20 * leaf),
                    )
                ],
                STONE,
            )
    work.turn(
        x,
        y,
        [
            (tip + radius * h, radius * w)
            for h, w in (
                (-0.90, 0.18),
                (-0.63, 0.18),
                (-0.44, 0.34),
                (-0.29, 0.34),
                (-0.17, 0.13),
                (0.20, 0.13),
                (0.46, 0.055),
            )
        ],
        6,
    )


def _west_bay(collection):
    w = _Work()
    front, side = _Elevation.west(w, -59.3), _Elevation.south(w, 16.85)
    # Three full lights across the front, one on the south return.
    for face, u, r, spring, recess in (
        (front, 18.16, 0.59, 78, 0.32),
        (front, 19.99, 0.61, 78, 0.32),
        (front, 21.80, 0.60, 78, 0.32),
        (side, -58.25, 0.67, 77.98, 0.30),
    ):
        face.hood(u, r, 70.98, spring, spring + 1.02, 0.205)
        face.paired_lights(u, r, 70.98, spring, spring + 1.02, -0.14, mullion=False)
        face.moulding(u - r - 0.12, u + r + 0.12, 70.97, 0.19, 0.72)
        for z in (73.60, 76.20):
            face.block(u - r, u + r, z - 0.031, z + 0.031, -0.15, -0.109)
        # Fine iron saddle bars stand off the glass, behind the stone mullions.
        for level in range(1, 11):
            z = 70.98 + level * 0.651
            if level not in (4, 8):
                face.block(u - r, u + r, z - 0.012, z + 0.012, -recess - 0.004, -recess + 0.026, BRONZE)
    for face, a, b in ((front, 16.73, 22.66), (side, -59.44, -57.00)):
        face.moulding(a, b, 80.48, 0.19, 0.83)
        face.moulding(a, b, 79.70, 0.11, 0.53)
        face.moulding(a, b, 70.67, 0.18, 0.76)
        face.moulding(a, b, 69.80, 0.18, 0.76)
    for u in (17.04, 19.06, 20.90, 22.48):
        front.block(u - 0.064, u + 0.064, 70.93, 79.70, -0.02, 0.117)
    # Punched slots on the coping beneath the recessed slate roof.
    for i in range(8):
        u = 17.54 + i * 0.625
        front.block(u - 0.035, u + 0.035, 81.10, 81.23, 0.014, 0.029, DARK)
    for x, y in ((-59.22, 22.45), (-59.22, 17.02), (-57.20, 22.55), (-57.20, 17.25)):
        _finial(w, x, y, 82.05, 83.35, 0.25)
    wall = _Elevation.west(w, -57)
    _rosette(wall, 15.85, 77.85, 0.78, 10)
    _rosette(wall, 15.82, 75.20, 0.68, 7)
    for u, z in ((13.91, 75.50), (26.15, 75.78)):
        wall.hood(u, 0.28, z, z + 1.45, z + 2.02, 0.116)
        wall.ring(u, z + 1.53, [(0.10, -0.1), (0.10, -0.018), (0.15, -0.018), (0.15, -0.1)], 14)
        wall.moulding(u - 0.45, u + 0.45, z - 0.065, 0.145, 0.64)
        for height in (0.42, 0.90):
            wall.block(u - 0.28, u + 0.28, z + height - 0.019, z + height + 0.019, -0.22, -0.139)
    return w.finish(collection, "WestBay")


def _blind_arcade(face, a, b, count, r, foot, spring, crown, width):
    pitch = (b - a) / count
    for i in range(count):
        u = a + pitch * (i + 0.5)
        face.hood(u, r, foot, spring, crown, width)
        for sign in (-1, 1):
            x = u + sign * (r + width * 0.57)
            face.block(x - width * 0.5, x + width * 0.5, foot, foot + 0.155, -0.02, width * 0.86)


def _gallery_head(face, u):
    """Lower stone order in the nine openings (plate rows 830–955).

    The painted silhouettes have lower, gentler heads than the rough opening.
    Root the order in its existing jambs and keep the full reveal depth.
    """
    radius, spring, crown = 0.49, 85.16, 85.72
    section = []
    for i in range(-8, 9):
        t = sin(i * pi / 16)
        h = sqrt(max(0, 1 - abs(t) * (0.4 + abs(t)) / 1.4))
        section.append([(u + radius * t, spring + h * (crown - spring)), (u + 0.547 * t, 86.227)])
    face.work.sweep(
        [
            [
                face.xyz(inner[0], inner[1], -0.477),
                face.xyz(inner[0], inner[1], 0.006),
                face.xyz(outer[0], outer[1], 0.006),
                face.xyz(outer[0], outer[1], -0.477),
            ]
            for inner, outer in section
        ],
        STONE,
    )
    face.hood(u, radius, 83.52, spring, crown, 0.152, eccentricity=0.2)
    for sign in (-1, 1):
        center = u + sign * 0.565
        face.block(center - 0.087, center + 0.087, 83.52, 83.64, -0.05, 0.112)
        face.block(center - 0.073, center + 0.073, 83.52, spring, -0.28, -0.038)


def _westwork(collection):
    w = _Work()
    # The gallery sill has two returned shadow lines. The lower drip sits
    # clear of the four blind lights either side of the hip roof.
    west, south = _Elevation.west(w, -56.40), _Elevation.south(w, 14.23)
    pitch = 12.14 / 9
    for index in range(9):
        _gallery_head(west, 14.35 + (index + 0.5) * pitch)
    _blind_arcade(south, -56.34, -54.66, 3, 0.195, 83.52, 85.39, 85.79, 0.074)
    for face, a, b in ((west, 14.06, 26.74), (south, -56.68, -54.08)):
        face.moulding(a, b, 83.27, 0.292, 1.16)
        face.moulding(a, b, 82.84, 0.202, 0.78)
        face.moulding(a, b, 86.34, 0.121, 0.67)
        face.block(a, b, 83.60, 83.66, -0.01, 0.085)
    for y in (15.22, 25.63):
        west.course(
            y - 0.11,
            y + 0.11,
            [(85.99, -0.01), (86.02, 0.32), (86.18, 0.56), (86.32, 0.56), (86.32, -0.01)],
            STONE,
        )
    lower = _Elevation.west(w, -56.50)
    for a, b in ((14.70, 17.08), (23.85, 26.25)):
        _blind_arcade(lower, a, b, 2, 0.36, 80.55, 81.90, 82.52, 0.144)
    lower.moulding(14.06, 26.74, 80.38, 0.259, 0.78)
    south.moulding(-56.73, -53.46, 80.38, 0.14, 0.78)
    # Five blind lower arches on the bay and three on either side.
    for x, a, b, n, r, spring in (
        (-59.30, 17.15, 22.40, 5, 0.38, 68.58),
        (-59.05, 11.10, 16.45, 3, 0.54, 68.22),
        (-59.05, 23.15, 28.05, 3, 0.54, 68.42),
    ):
        face = _Elevation.west(w, x)
        sill = BAY_BAND if n == 5 else 64.42
        _blind_arcade(
            face,
            a,
            b,
            n,
            r,
            sill,
            spring,
            spring + (0.84 if n == 5 else 0.90),
            0.102 if n == 5 else 0.165,
        )
        face.moulding(a - 0.11, b + 0.11, spring + 1.105, 0.18, 0.71)
        face.moulding(a - 0.11, b + 0.11, sill, 0.123, 0.65)
    for x, y, z, tip in (
        (-59.32, 22.73, 70.45, 72.78),
        (-59.32, 16.89, 70.18, 72.46),
        (-59.07, 28.45, 70.45, 72.82),
        (-59.07, 11.45, 70.25, 72.62),
    ):
        _finial(w, x, y, z + 0.60, tip, 0.26)
    return w.finish(collection, "WestArcades")


def _oak():
    """Dark vertical oak grain for the open gate leaves."""
    from study.surfaces import Graph

    oak = bpy.data.materials.new("STUDY_Hall_Oak")
    oak.diffuse_color = (0.105, 0.051, 0.022, 1)
    g = Graph(oak)
    position = g.node("NewGeometry", -5).outputs["Position"]
    stretch = g.node("VectorMath", -4, operation="MULTIPLY")
    g.link(stretch, 0, position)
    g.link(stretch, 1, (32.0, 32.0, 1.6))
    grain = g.noise(stretch.outputs[0], 1.0, 5)
    g.bump(grain, 0.007, 0.45)
    g.finish(
        g.mix(g.spread(grain, 0.30, 0.66), (0.023, 0.009, 0.004, 1), (0.17, 0.075, 0.031, 1)), 0.62
    )
    return oak


def _door_leaf(w, side):
    # Leaves swing past 90 degrees into the existing returns, so both the
    # entry and the wider structural opening at x=-57 remain unobstructed.
    hinge = PORTAL_RADIUS + 0.05
    pivot = (-58.604, PORTAL_Y + side * hinge)
    swing = radians(25)
    leaf = _Elevation(w, pivot, (cos(swing), side * sin(swing)), (sin(swing), -side * cos(swing)))
    width = hinge - 0.005

    def height(u):
        t = 1 - u / width
        return SPRING - 0.047 + RISE * sqrt(max(0, 1 - t * (0.60 + t) / 1.60))

    for i in range(9):
        a, b = i * width / 9 + 0.002, (i + 1) * width / 9 - 0.002
        w.sweep(
            [
                [
                    leaf.xyz(u, z, d)
                    for z, d in (
                        (64.041, -0.046),
                        (64.041, 0.046),
                        (height(u), 0.046),
                        (height(u), -0.046),
                    )
                ]
                for u in (a, b)
            ],
            OAK,
        )
    w.turn(*pivot, [(64.08, 0.055), (SPRING, 0.055)], 12, material=BRONZE)
    for z in (64.31, 65.15, 66.01):
        leaf.block(-0.018, width - 0.06, z - 0.043, z + 0.043, 0.039, 0.070, BRONZE)
        leaf.block(0.04, width - 0.04, z - 0.079, z + 0.079, -0.085, -0.038, OAK)
        for j in range(7):
            u = 0.118 + j * 0.202
            leaf.block(u - 0.016, u + 0.016, z - 0.016, z + 0.016, 0.064, 0.085, BRONZE)
    leaf.block(1.23, 1.39, 65.29, 65.52, 0.035, 0.071, BRONZE)
    leaf.ring(1.31, 65.31, [(0.069, 0.069), (0.069, 0.104), (0.092, 0.104), (0.092, 0.069)], 16, BRONZE)


def _portal(collection):
    """Insert the open entry beneath the retained arcade. No interior proxy."""
    w = _Work()
    face = _Elevation.west(w, -59.30)
    u, r = PORTAL_Y, PORTAL_RADIUS
    for side in (-1, 1):
        a, b = (17.15, u - r) if side == -1 else (u + r, 22.40)
        face.block(a, b, 64.0, BAY_BAND - 0.16, -0.62, 0, STONE)
        face.block(a - 0.045, b + 0.045, 64.0, 64.38, -0.62, 0.105)
        center = u + side * (r + 0.204)
        # Engaged roll shafts, moulded base and impost.
        w.turn(
            -59.415,
            center,
            [
                (64.0, 0.171),
                (64.34, 0.171),
                (64.41, 0.144),
                (64.44, 0.158),
                (64.49, 0.158),
                (64.57, 0.116),
                (SPRING - 0.246, 0.116),
                (SPRING - 0.21, 0.139),
                (SPRING - 0.18, 0.124),
                (SPRING - 0.091, 0.178),
                (SPRING, 0.178),
            ],
            12,
        )
        face.moulding(center - 0.205, center + 0.205, SPRING, 0.323, 0.62)
        _door_leaf(w, side)
    # Match the arch soffit to the moulding profile and maintain the .62 m
    # bearing between the open double leaves and exterior face.
    rings = []
    for i in range(-16, 17):
        t = sin(i * pi / 32)
        top = SPRING + RISE * sqrt(max(0, 1 - abs(t) * (0.60 + abs(t)) / 1.60))
        rings.append(
            [
                face.xyz(u + r * t, z, d)
                for z, d in ((top, -0.62), (top, 0.0), (BAY_BAND - 0.16, 0.0), (BAY_BAND - 0.16, -0.62))
            ]
        )
    w.sweep(rings, STONE)
    face.hood(u, r, 64.36, SPRING, SPRING + RISE, 0.235, eccentricity=0.30)
    face.arch(
        u,
        r,
        64.37,
        SPRING,
        SPRING + RISE,
        [(-0.003, -0.32), (-0.045, -0.28), (-0.048, -0.21), (0.01, -0.168), (0.031, -0.32)],
        STONE,
        segments=16,
        eccentricity=0.30,
    )
    return w.finish(collection, "WestPortal")


def _belfries(collection):
    w = _Work()
    for x, y, shoulder, neck in ((-54.50, 16.34, 88.35, 88.95), (-54.50, 25.73, 88.57, 89.04)):
        for axis in ("west", "south"):
            make, wall, u = (_Elevation.west, x, y) if axis == "west" else (_Elevation.south, y, x)
            face = make(w, wall - 1.20)
            face.moulding(u - 1.34, u + 1.34, shoulder - 0.047, 0.19, 0.81)
            face.moulding(u - 1.29, u + 1.29, 86.39, 0.135, 0.68)
            for sign in (-1, 1):
                mid = u + sign * 1.05 * 0.71 * 0.5
                face.hood(mid, 0.245, 86.41, 87.34, 87.72, 0.126)
                face.block(mid - 0.266, mid + 0.266, 86.40, 87.79, -0.389, -0.351, GLASS)
            face = make(w, wall - 0.96)
            mid = u + (0.12 if axis == "west" else -0.07)
            face.hood(mid, 0.38, neck + 0.06, 89.71, 90.29, 0.14)
            face.block(mid - 0.397, mid + 0.397, neck + 0.052, 90.35, -0.39, -0.355, GLASS)
            face.paired_lights(mid, 0.38, neck + 0.06, 89.71, 90.29, -0.16, mullion=False)
            face.moulding(u - 1.13, u + 1.13, 91.19, 0.165, 0.97)
            face.moulding(u - 1.02, u + 1.02, neck + 0.03, 0.084, 0.48)
        # Shaft seat and finial around the existing spire, preserving the tip.
        w.turn(x, y, [(91.17, 1.13), (91.26, 1.13), (91.38, 1.06)], 4, pi / 4)
        w.turn(
            x,
            y,
            [
                (96.17, 0.081),
                (96.31, 0.092),
                (96.35, 0.16),
                (96.41, 0.16),
                (96.45, 0.105),
                (96.49, 0.042),
                (96.785, 0.029),
            ],
        )
        for ox in (-0.78, 0.78):
            for oy in (-0.78, 0.78):
                w.turn(
                    x + ox,
                    y + oy,
                    [(92.16, 0.25), (92.22, 0.313), (92.31, 0.313), (92.37, 0.215)],
                    4,
                    pi / 4,
                )
                w.turn(
                    x + ox,
                    y + oy,
                    [(93.14, 0.085), (93.21, 0.145), (93.27, 0.145), (93.31, 0.054), (93.53, 0.033)],
                    6,
                )
    # Four open sides are already present in the two corner turrets. Mould
    # visible arch heads and cap each stage without filling the openings.
    for x, y, start, mid, top, tip in (
        (-56.60, 28.70, 79.60, 80.80, 81.95, 83.60),
        (-57.15, 11.20, 79.80, 80.85, 81.85, 83.48),
    ):
        for width, r, a, b in ((0.54, 0.36, start, mid), (0.50, 0.34, mid, top)):
            head = b - (0.22 if y > 20 else 0.20)
            for face, u in ((_Elevation.west(w, x - width), y), (_Elevation.south(w, y - width), x)):
                face.hood(u, r, a + 0.10, head - 0.24, head, 0.091)
                face.moulding(u - width - 0.08, u + width + 0.08, b - 0.057, 0.113, 0.51)
        _finial(w, x, y, top + 0.28, tip, 0.32)
        for z in (75.12, start):
            face = _Elevation.south(w, y - 0.56)
            face.moulding(x - 0.65, x + 0.65, z, 0.14, 0.60)
            face = _Elevation.west(w, x - 0.56)
            face.moulding(y - 0.65, y + 0.65, z, 0.14, 0.60)
    return w.finish(collection, "Belfries")


def _lantern(collection):
    w = _Work()
    x, y, phase = -43.4, 17.38, radians(34)
    for i in range(8):
        a = phase + tau * i / 8 + pi / 8
        n = (cos(a), sin(a))
        point = (x + 1.38 * n[0], y + 1.38 * n[1])
        face = _Elevation(w, point, (-n[1], n[0]), n)
        face.hood(0, 0.36, 87.15, 88.85, 89.58, 0.121)
        face.paired_lights(0, 0.36, 87.15, 88.85, 89.58, -0.08, mullion=False)
        face.moulding(-0.436, 0.436, 87.15, 0.127, 0.71)
        for u in (-0.35, 0, 0.35):
            face.course(
                u - 0.073, u + 0.073, [(89.84, -0.025), (89.84, 0.051), (90.10, 0.226), (90.14, -0.025)]
            )
        for z in (87.70, 88.25, 88.80):
            face.block(-0.36, 0.36, z - 0.017, z + 0.017, -0.30, -0.217, BRONZE)
    w.turn(x, y, [(89.82, 1.46), (89.87, 1.60), (89.93, 1.60), (89.98, 1.49)], 8, phase)
    w.turn(x, y, [(90.25, 1.77), (90.30, 1.93), (90.36, 1.93), (90.41, 1.79)], 8, phase)
    w.turn(x, y, [(86.16, 1.45), (86.19, 1.52), (86.30, 1.52)], 8, phase)
    # Metal weathering laps follow the eight hips of the fleche.
    for i in range(8):
        a = phase + tau * i / 8
        w.sweep(
            [
                [
                    (x + r * cos(a) + 0.025 * cos(t), y + r * sin(a) + 0.025 * sin(t), z)
                    for t in (0, pi / 2, pi, 3 * pi / 2)
                ]
                for z, r in ((90.43, 1.873), (98.82, 0.040))
            ],
            BRONZE,
        )
    return w.finish(collection, "RoofLantern")


def _roof(collection):
    w = _Work()
    # Segmented saddles on the nave ridge. Leave the lantern footing intact.
    for i in range(52):
        x = -54.10 + i * 31.10 / 52
        if -44.82 <= x <= -42.04:
            continue
        w.sweep(
            [
                [
                    (a, y, z)
                    for y, z in (
                        (17.11, 86.53),
                        (17.11, 86.70),
                        (17.31, 86.996),
                        (17.42, 86.996),
                        (17.73, 86.805),
                        (17.73, 86.66),
                        (17.35, 86.865),
                    )
                ]
                for a in (x + 0.005, x + 31.10 / 52 - 0.005)
            ],
            DARK,
        )
    # Sloping weathering stones per merlon keep the characteristic alternating
    # rhythm and cast a discontinuous shadow along both nave roof edges.
    for j in range(20):
        x = -54.50 + (j + 0.5) * 31.50 / 20
        for side in (-1, 1):
            out = 20 + side * 7.4
            w.sweep(
                [
                    [
                        (a, out - side * d, z)
                        for d, z in (
                            (-0.08, 81.32),
                            (-0.08, 81.425),
                            (0.20, 81.70),
                            (0.58, 81.70),
                            (0.60, 81.56),
                            (0.35, 81.46),
                            (0.16, 81.32),
                        )
                    ]
                    for a in (x - 0.493, x + 0.493)
                ],
                STONE,
            )
    _Elevation.south(w, 12.60).moulding(-54.47, -23.05, 80.40, 0.135, 0.73)
    return w.finish(collection, "RoofCopings")


def _aisle(collection):
    w = _Work()
    wall = _Elevation.south(w, 10.60)
    for left, right in zip(PIERS, PIERS[1:]):
        mid = (left + right) * 0.50 - 0.43
        for sill, spring, head in (
            (68.85 if left == -37.4 else 67.26, 70.54, 71.76),
            (72.91, 73.53, 74.58),
        ):
            wall.hood(mid, 0.83, sill, spring, head, 0.228)
            wall.paired_lights(mid, 0.83, sill, spring, head, -0.153)
            wall.moulding(mid - 1.17, mid + 1.17, sill - 0.031, 0.156, 0.97)
            wall.arch(
                mid,
                0.83,
                sill,
                spring,
                head,
                [
                    (-0.116, -0.27),
                    (-0.116, -0.123),
                    (-0.12, -0.087),
                    (-0.076, -0.055),
                    (0.001, -0.055),
                    (0.011, -0.27),
                ],
                STONE,
            )
            if sill < 68:
                wall.block(mid - 0.81, mid + 0.81, 68.826, 68.938, -0.335, -0.121)
            for i in range(1, 6):
                z = sill + 0.563 * i
                if z < spring and abs(z - 68.89) > 0.15:
                    wall.block(mid - 0.84, mid + 0.84, z - 0.015, z + 0.015, -0.346, -0.302, BRONZE)
        wall.moulding(left, right, 76.605, 0.259, 0.77)
        wall.moulding(left, right, 72.79, 0.112, 0.59)
        for i in range(3):
            pitch = (right - left - 0.96) / 3
            x = left + 0.48 + (i + 0.5) * pitch
            half = min(0.72, pitch * 0.72) * 0.5 + 0.036
            wall.course(
                x - half,
                x + half,
                [
                    (77.64, 0.18),
                    (77.75, 0.18),
                    (77.965, -0.083),
                    (77.965, -0.372),
                    (77.845, -0.372),
                    (77.64, 0.014),
                ],
                STONE,
            )
    return w.finish(collection, "SouthLights")


def _flyers(collection):
    w = _Work()
    for x in PIERS:
        _finial(w, x, 8.74, 80.50, 82.45, 0.28, 4)
        for width, y, z in ((0.56, 8.36, 71.03), (0.46, 8.48, 75.33), (0.36, 8.60, 79.11)):
            _Elevation.south(w, y).moulding(x - width - 0.07, x + width + 0.07, z, 0.119, 0.71)
            _Elevation.west(w, x - width).moulding(y - 0.077, 9.09, z, 0.096, 0.68)
        # Flyer cover stones follow the two painted pitches of the upper arm.
        if x == -56.0:
            path = [(8.77, 80.048), (11.25, 81.15)]
        else:
            path = [(8.72, 80.18), (11.01, 81.43), (11.45, 81.65)]
        for side in (-1, 1):
            w.sweep(
                [
                    [
                        (x + side * dx, y, z + dz)
                        for dx, dz in (
                            (0.172, -0.11),
                            (0.332, -0.11),
                            (0.332, 0.025),
                            (0.26, 0.071),
                            (0.172, 0.071),
                        )
                    ]
                    for y, z in path
                ]
            )
        # Cut back under the projecting drains instead of extending the arm.
        if x != -56.0:
            _Elevation.south(w, 11.40).course(
                x - 1.17,
                x - 0.93,
                [(80.49, -0.32), (80.49, -0.21), (80.80, 0.114), (80.84, -0.39)],
                STONE,
            )
    porch = _Elevation.west(w, -38.60)
    porch.hood(9.47, 0.95, 64.49, 66.95, 68.32, 0.17)
    porch.moulding(7.88, 8.62, 66.94, 0.15, 0.8)
    # Small finials on the sloping coping, clear of the door and walk.
    for y, h in ((8.04, 0.65), (10.38, 0.72)):
        z = 69.27 + (y - 7.88) * (1.5 / 2.72)
        _finial(w, -38.02, y, z + 0.26, z + h, 0.18, 2)
    return w.finish(collection, "Flyers")


def _gallery_walk(collection):
    w = _Work()
    # Reinforce the openings already cut into the parapet of the high walk,
    # clear of the approach to the stair and the gatehouse socket probes.
    posts = (-63.5, -59.8, -56.0, -51.8, -47.0, -42.2, -37.4, -34.55)
    rail = _Elevation.south(w, 5.90)
    rail.moulding(-63.80, -34.35, 65.196, 0.114, 0.56)
    rail.moulding(-63.80, -34.35, 64.327, 0.098, 0.59)
    w.box(-63.80, -34.35, 6.03, 6.22, 64.634, 64.705)
    for x in posts:
        _finial(w, x, 6.12, 65.72, 66.22, 0.17, 2)
    for a, b in zip(posts, posts[1:]):
        span = b - a - 0.68
        count = round(span / 0.44)
        for j in range(count):
            x = a + 0.34 + (j + 0.5) * span / count
            w.box(x - 0.104, x + 0.104, 5.974, 6.268, 64.93, 65.095)
            w.box(x - 0.094, x + 0.094, 5.972, 6.270, 64.31, 64.414)
    return w.finish(collection, "CloisterWalk")


def build(collection):
    """Dress the measured shell and collect attachments by architectural feature."""
    _prepare_shell()
    return [
        part(collection)
        for part in (
            _west_bay,
            _westwork,
            _portal,
            _belfries,
            _lantern,
            _roof,
            _aisle,
            _flyers,
            _gallery_walk,
        )
    ]
