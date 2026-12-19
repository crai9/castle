"""Great Hall detail for the frozen Phase 1 shell.

Stations in metres follow _build_z01 in greybox/campus_massing.py. The front
lights, gallery and aisle mouldings land on the *actual* reveal edges. The paired
rosettes, cusps and crocket profiles interpret forms from above.png where the
painting cannot resolve their precise sections. The arched passage and open
oak leaves below the crop are inferred from the existing west portal socket.
The study pairs the right-hand fabric about the portal axis, including the
obscured north aisle. Only the private study mesh receives these changes.
"""

from math import atan2, cos, sin, pi, tau, sqrt, radians

import bmesh
import bpy


TRIM, STONE, DARK, BRONZE, GLASS, OAK, LANTERN = range(7)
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


def _island(vertex):
    """Get one complete solid and its bounds in the frozen world frame."""
    group, stack = {vertex}, [vertex]
    while stack:
        current = stack.pop()
        for edge in current.link_edges:
            other = edge.other_vert(current)
            if other not in group:
                group.add(other)
                stack.append(other)
    bounds = tuple(round(fn(axis), 4) for axis in zip(*(q.co for q in group)) for fn in (min, max))
    return group, bounds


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
        group, bounds = _island(v)
        seen.update(group)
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
        # The rose facing is fitted later. Its bedding joints are internal,
        # even though they are exposed to the shell-only ray test here.
        if v.co.x == w.co.x == -57 and v.co.z == w.co.z and v.co.z in (ROSE_SILL, 75):
            return False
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


def _refit_westwork(bm):
    """Remove only the nine temporary front sections, leaving their returns.

    The two rows of transoms read as fine bars on the painted west bay.
    Thin them symmetrically and stop the mullions at their pierced eyes.
    """
    seen, panels, transoms, mullions = set(), [], 0, 0
    for v in bm.verts:
        x, y, z = v.co
        if v in seen or not (-59.2 < x < -55.8 and 14.3 < y < 26.5):
            continue
        if not (73.5 < z < 73.7 or 76.1 < z < 76.3 or 78.94 < z < 78.99 or 83.5 < z < 83.55):
            continue
        group, bounds = _island(v)
        seen.update(group)
        x0, x1, y0, y1, z0, z1 = bounds
        if (x0, x1, z0, z1) == (-56.4, -55.85, 83.52, 86.35) and len(group) == 46:
            panels.extend(group)
        if (z0, z1) in ((73.53, 73.67), (76.13, 76.27)) and (
            (x0, x1) == (-59.16, -58.98) or (y0, y1) == (16.99, 17.15)
        ):
            for q in group:
                q.co.z += 0.024 if q.co.z < (z0 + z1) / 2 else -0.024
            transoms += 1
        if z0 == 70.98 and (
            (x0, x1, z1) == (-59.16, -58.98, 78.98) or (y0, y1, z1) == (16.99, 17.15, 78.96)
        ):
            for q in group:
                if q.co.z > 78:
                    q.co.z -= 0.397
            mullions += 1
    if len(panels) != 9 * 46 or transoms != 8 or mullions != 4:
        raise ValueError("Recheck the westwork sections against the saved Hall")
    bmesh.ops.delete(bm, geom=panels, context="VERTS")


# The aerial study fitted each exposed edge independently. In a frontal view
# the belfries should instead sit over the end bays of the eleven-light arcade.
BELFRY_Y = 15.40
BAY_PITCH = (PORTAL_Y - 17.15) / 2.5


def _mirror_shell(bm):
    """Pair whole closed solids, keeping the portal and roof free of centre seams.

    Use the saved south fabric as the master. The north wall stays blind
    behind the reflected cloister surround, preserving the three sockets.
    """
    seen, remove, south = set(), [], set()
    for v in bm.verts:
        if v in seen:
            continue
        group, bounds = _island(v)
        seen.update(group)
        x0, x1, y0, y1, z0, z1 = bounds
        if (z0 >= 83.8 and -46 < x0 and x1 < -41) or z1 == NAVE_RIDGE:
            continue  # lantern and roof deck are centred separately
        if (x0, x1, y0, y1) == (-55.4, -25, 27.4, 29):
            for q in group:
                q.co.z = min(q.co.z, 76.47)
            continue
        if (y0, y1) == (11, 12.6) and z1 == 76.47:
            continue  # existing south door and its lintel
        # Re-space the five blind heads and intervening strips, with the
        # middle head centred exactly above the open entrance.
        if z0 == BAY_BAND and x0 <= -58.96 and 17.15 <= y0 and y1 <= 22.4:
            for q in group:
                q.co.y = 17.15 + (q.co.y - 17.15) * BAY_PITCH / 1.05
            continue
        if y0 >= PORTAL_Y:
            remove.extend(group)
            continue
        if y1 > PORTAL_Y:
            if y0 >= 19.33:  # centre lancet, transoms and mullion
                for q in group:
                    q.co.y += PORTAL_Y - 19.99
            else:
                # Continuous courses and hip roof. Each hip station has
                # its own reflected end, the two slopes share one deck.
                for q in group:
                    if q.co.y > PORTAL_Y:
                        start = 18.40 if z1 == 82.55 and q.co.z > 82 else y0
                        if y0 == 16.34:
                            start = BELFRY_Y
                        q.co.y = 2 * PORTAL_Y - start
                    elif y0 == 16.34:
                        q.co.y = BELFRY_Y
            continue
        if y1 == 19.33 and z0 == 70.98:
            for q in group:
                if q.co.y > 19:
                    q.co.y = 19.34
        if x0 >= -55.80 and x1 <= -53.20 and y0 >= 15.04 and z0 >= 79.4:
            for q in group:
                q.co.y += BELFRY_Y - 16.34
        south.update(group)
    bmesh.ops.delete(bm, geom=remove, context="VERTS")
    # Duplicate complete islands only. Welding coincident vertices between
    # adjacent voussoirs would destroy their individual closed boundaries.
    faces = [f for f in bm.faces if f.verts[0] in south]
    copies = bmesh.ops.duplicate(bm, geom=faces)["geom"]
    for q in copies:
        if isinstance(q, bmesh.types.BMVert):
            q.co.y = 2 * PORTAL_Y - q.co.y
    bmesh.ops.reverse_faces(bm, faces=[f for f in copies if isinstance(f, bmesh.types.BMFace)])


ROSES = ((15.85, 77.85, 0.78, 10), (15.82, 75.20, 0.68, 7))
ROSE_SILL = 74.0
ROSE_GLASS_DEPTH = 0.24


def _open_roses(bm):
    """Exchange the projected discs for recessed glass and a pierced facing.

    The lower circle straddles the 75 m bed joint. Stop both masonry courses
    at the new facing, preserving the backing and the portal jambs below.
    Work on the south originals before the shell is paired.
    """
    seen, discs, glass, courses = set(), [], 0, 0
    for v in bm.verts:
        if v in seen or not (-57.14 < v.co.x < -56.99 and 74 < v.co.z < 81):
            continue
        group, bounds = _island(v)
        seen.update(group)
        x0, x1, y0, y1, z0, z1 = bounds
        if bounds == (-57, -55.4, 11, 18.2, 64, 75):
            for q in group:
                if q.co.z > ROSE_SILL:
                    q.co.z = ROSE_SILL
            courses += 1
        elif bounds == (-57, -56.72, 14.35, 25.82, 75, 80.25):
            for q in group:
                if q.co.y < PORTAL_Y:
                    q.co.y = 18.2
            courses += 1
        elif len(group) == 48 and any(
            abs(y0 + y1 - 2 * u) < 0.001 and abs(z0 + z1 - 2 * z) < 0.001
            for u, z, _, _ in ROSES
        ):
            if (x0, x1) == (-57.1, -56.98):
                discs.extend(group)
            elif (x0, x1) == (-57.13, -57.1):
                for q in group:
                    q.co.x += 0.13 + ROSE_GLASS_DEPTH
                glass += 1
    if len(discs) != 96 or glass != 2 or courses != 2:
        raise ValueError("Recheck the west rose windows against the saved Hall")
    bmesh.ops.delete(bm, geom=discs, context="VERTS")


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
        _refit_westwork(bm)
        _open_roses(bm)
        _mirror_shell(bm)
        _centre_nave(bm)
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

    def mirror(self):
        """Pair the south-side detail before adding any shared centre pieces."""
        n = len(self.vertices)
        if any(y >= PORTAL_Y for x, y, z in self.vertices):
            raise ValueError("A paired Hall detail crosses the portal axis")
        self.vertices += [(x, 2 * PORTAL_Y - y, z) for x, y, z in self.vertices]
        self.faces += [tuple(n + i for i in reversed(face)) for face in self.faces]
        self.slots *= 2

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
        if LANTERN in self.slots:
            mesh.materials.append(lantern_glass())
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
        self, u, radius, bottom, spring, crown, section, material=TRIM, segments=16, eccentricity=1.6
    ):
        """Ribbon following the two-centred host opening, with an optional jamb.

        Section pairs give radial offset and projection off the facade. The
        default eccentricity matches the greybox soffit. The arcade has an
        eased inner arch under its original pointed relieving arch.
        """
        rings = []
        for i in range(-segments, segments + 1):
            t = sin(i * pi / (2 * segments))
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
                segments=14,
                eccentricity=0.36,
            )
            # Carved inward-facing cusps in each subsidiary head. The
            # fillets meet the jamb and die into the rising bar above.
            if radius > 0.46:
                for sign in (-1, 1):
                    self.work.sweep(
                        [
                            [
                                self.xyz(mid + sign * r * (dx + adj), spring + h * rise, depth + d)
                                for adj, d in ((-th, -0.079), (-th, 0.001), (th, 0.001), (th, -0.079))
                            ]
                            for dx, h, th in (
                                (0.995, -0.115, 0.078),
                                (0.88, 0.034, 0.082),
                                (0.68, 0.128, 0.068),
                                (0.525, 0.142, 0.035),
                                (0.672, 0.253, 0.068),
                                (0.719, 0.359, 0.074),
                            )
                        ]
                    )
        # A small shared eye fills the spandrel between the two arched lights.
        eye = min(0.247 * radius, 0.174 * rise)
        eye_z = spring + 0.732 * rise
        foot, head = eye_z - eye, eye_z + eye
        self.block(u - bar, u + bar, top - 0.12, foot + 0.009, depth - 0.127, depth + 0.012)
        self.block(
            u - bar * 0.72, u + bar * 0.72, head - 0.008, crown - 0.009, depth - 0.093, depth + 0.01
        )
        self.ring(
            u,
            eye_z,
            [
                (eye * 0.63, depth - 0.07),
                (eye * 0.63, depth + 0.023),
                (eye, depth + 0.045),
                (eye * 1.14, depth + 0.015),
                (eye * 1.14, depth - 0.07),
            ],
            28,
        )


def _rose_panel(wall, u, z, r, bottom, top):
    """Sweep a closed ashlar panel from the circular opening to its four edges."""
    left, right = 14.35, 18.2
    # Include the four corners exactly so neighbouring courses meet all the
    # way to the jamb. The stone rebate overlaps the trim inside the wall.
    angles = [tau * i / 96 for i in range(96)]
    angles.extend(atan2(h - z, y - u) % tau for y in (left, right) for h in (bottom, top))
    rings = []
    for angle in sorted(angles):
        dy, dz = cos(angle), sin(angle)
        outer = 1 / max(dy / (right - u), dy / (left - u), dz / (top - z), dz / (bottom - z))
        rings.append([
            wall.xyz(u + d * dy, z + d * dz, depth)
            for d, depth in ((1.13 * r, 0), (outer, 0), (outer, -0.28), (1.13 * r, -0.28))
        ])
    wall.work.sweep(rings, STONE, loop=True)


def _rosette(wall, u, z, r, count):
    # Step down from the ashlar into the glass. The outer bevel starts
    # just inside the wall and the inner roll beds against the tracery.
    wall.ring(
        u,
        z,
        [
            (r * a, d)
            for a, d in (
                (0.695, -0.26),
                (0.70, -0.20),
                (0.77, -0.156),
                (0.85, -0.156),
                (0.87, -0.113),
                (0.93, -0.113),
                (0.96, -0.066),
                (1.045, -0.066),
                (1.13, -0.012),
                (1.15, -0.012),
                (1.15, -0.28),
                (0.78, -0.28),
                (0.78, -0.26),
            )
        ],
        96,
    )
    # Retain the carved profiles relative to the original glass surface.
    face = _Elevation.west(wall.work, wall.point[0] + ROSE_GLASS_DEPTH + 0.13)
    face.ring(
        u,
        z,
        [
            (r * 0.19, 0.115),
            (r * 0.19, 0.17),
            (r * 0.24, 0.19),
            (r * 0.30, 0.16),
            (r * 0.30, 0.115),
        ],
        48,
    )
    # Elliptical petals are tangent to the inner and outer bands. Adjacent
    # spokes touch near their tangency to form small pierced spandrels.
    for j in range(count):
        angle = tau * j / count
        ca, sa = cos(angle), sin(angle)
        rings = []
        for k in range(32):
            t = tau * k / 32
            ring = []
            for width, d in ((0.70, 0.111), (0.70, 0.16), (0.85, 0.18), (1, 0.16), (1, 0.111)):
                a = r * (0.49 + 0.235 * cos(t) * width)
                b = r * 0.505 * sin(pi / count) * sin(t) * width
                ring.append(face.xyz(u + a * ca - b * sa, z + a * sa + b * ca, d))
            rings.append(ring)
        face.work.sweep(rings, loop=True)
        # Pierced secondary eyes fill the spaces between the outer lobes.
        t = angle + pi / count
        eye = min(0.078, 0.115 * r)
        face.ring(
            u + 0.617 * r * cos(t),
            z + 0.617 * r * sin(t),
            [
                (eye * 0.55, 0.126),
                (eye * 0.55, 0.174),
                (eye, 0.194),
                (eye * 1.24, 0.172),
                (eye * 1.24, 0.126),
            ],
            24,
        )
        # A tapered rib between neighbouring lobes carries the eye.
        face.work.sweep(
            [
                [
                    face.xyz(u + d * cos(t) - offset * sin(t), z + d * sin(t) + offset * cos(t), relief)
                    for offset, relief in ((-b, 0.124), (-b, 0.157), (0, 0.181), (b, 0.157), (b, 0.124))
                ]
                for d, b in ((0.262 * r, 0.027), (0.436 * r, 0.015), (0.617 * r - eye * 0.85, 0.024))
            ]
        )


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
    for x, y in ((-59.22, 17.02), (-57.20, 17.25)):
        _finial(w, x, y, 82.05, 83.35, 0.25)
    wall = _Elevation.west(w, -57)
    # Restore the solid portions of the course below the old 75 m joint.
    w.box(-57, -55.4, 11, 14.35, ROSE_SILL, 75, STONE)
    w.box(-56.72, -55.4, 14.35, 18.2, ROSE_SILL, 75, STONE)
    for (u, z, r, petals), (bottom, top) in zip(ROSES, ((76.5, 80.25), (ROSE_SILL, 76.5))):
        _rose_panel(wall, u, z, r, bottom, top)
        _rosette(wall, u, z, r, petals)
    u, z = 13.91, 75.50
    wall.hood(u, 0.28, z, z + 1.45, z + 2.02, 0.116)
    wall.ring(u, z + 1.53, [(0.10, -0.1), (0.10, -0.018), (0.15, -0.018), (0.15, -0.1)], 14)
    wall.moulding(u - 0.45, u + 0.45, z - 0.065, 0.145, 0.64)
    for height in (0.42, 0.90):
        wall.block(u - 0.28, u + 0.28, z + height - 0.019, z + height + 0.019, -0.22, -0.139)
    w.mirror()
    north = _Elevation(w, (0, 23.15), (1, 0), (0, 1))
    front, side = _Elevation.west(w, -59.3), _Elevation.south(w, 16.85)
    # Three full lights across the front, one on each return.
    for face, u, r, spring, recess in (
        (front, 18.16, 0.59, 78, 0.32),
        (front, PORTAL_Y, 0.61, 78, 0.32),
        (front, 21.84, 0.59, 78, 0.32),
        (north, -58.25, 0.67, 77.98, 0.30),
        (side, -58.25, 0.67, 77.98, 0.30),
    ):
        face.hood(u, r, 70.98, spring, spring + 1.02, 0.171)
        face.arch(
            u,
            r,
            70.98,
            spring,
            spring + 1.02,
            [
                (-0.026, -0.27),
                (-0.026, -0.142),
                (-0.008, -0.108),
                (0.016, -0.09),
                (0.042, -0.113),
                (0.042, -0.27),
            ],
        )
        face.paired_lights(u, r, 70.98, spring, spring + 1.02, -0.14, mullion=False)
        face.moulding(u - r - 0.12, u + r + 0.12, 70.97, 0.19, 0.72)
        for z in (73.60, 76.20):
            face.block(u - r, u + r, z - 0.031, z + 0.031, -0.15, -0.109)
        # Fine iron saddle bars stand off the glass, behind the stone mullions.
        for level in range(1, 17):
            z = 70.98 + level * 0.434
            if level not in (6, 12):
                face.block(u - r, u + r, z - 0.009, z + 0.009, -recess - 0.004, -recess + 0.022, BRONZE)
    for face, a, b in ((front, 16.73, 23.27), (side, -59.44, -57.00), (north, -59.44, -57.00)):
        face.moulding(a, b, 80.48, 0.19, 0.83)
        face.moulding(a, b, 79.70, 0.11, 0.53)
        face.moulding(a, b, 70.67, 0.18, 0.76)
        face.moulding(a, b, 69.80, 0.18, 0.76)
    for u in (17.04, 19.06, 20.94, 22.96):
        front.block(u - 0.048, u + 0.048, 70.93, 78.02, -0.02, 0.085)
        front.moulding(u - 0.11, u + 0.11, 78.0, 0.147, 0.59)
        front.moulding(u - 0.10, u + 0.10, 71.11, 0.113, 0.41)
    # Punched slots on the coping beneath the recessed slate roof.
    for i in range(8):
        u = PORTAL_Y + (i - 3.5) * 0.625
        front.block(u - 0.035, u + 0.035, 81.10, 81.23, 0.014, 0.029, DARK)
    return w.finish(collection, "WestBay")


def _blind_arcade(face, a, b, count, r, foot, spring, crown, width):
    pitch = (b - a) / count
    for i in range(count):
        u = a + pitch * (i + 0.5)
        # The lower west openings are blind stone bays in the plate.
        # Return the ashlar lining to a shallow reveal, leaving all three
        # apertures on the gallery's south elevation at their full depth.
        if face.outward == (-1, 0):
            face.block(u - r - 0.014, u + r + 0.014, foot, crown + 0.033, -0.356, -0.143, STONE)
        face.hood(u, r, foot, spring, crown, width)
        for sign in (-1, 1):
            x = u + sign * (r + width * 0.57)
            face.block(x - width * 0.5, x + width * 0.5, foot, foot + 0.155, -0.02, width * 0.86)


def _gallery(west):
    """Aerial targets at x=1224/1278/1334/1391/1449/1508/1568/1627/1689/1750/1813.

    At X=-56.4 m the picks give a 1.03 m pitch and 85.6 m average crown.
    Fit eleven heads on a centred 1 m pitch between the mirrored returns.
    """
    radius, spring, crown = 0.411, 85.09, 85.61
    pitch = 1.0
    first = PORTAL_Y - 5 * pitch
    west.block(14.35, 25.65, 83.52, 86.35, -0.55, -0.165, STONE)
    for i in range(11):
        u = first + i * pitch
        left = 14.35 if i == 0 else u - pitch / 2
        right = 25.65 if i == 10 else u + pitch / 2
        west.block(left, u - radius, 83.52, 86.35, -0.165, 0, STONE)
        west.block(u + radius, right, 83.52, 86.35, -0.165, 0, STONE)
        rings = []
        for j in range(-9, 10):
            t = sin(j * pi / 18)
            h = sqrt(max(0, 1 - abs(t) * (0.4 + abs(t)) / 1.4))
            z = spring + h * (crown - spring)
            rings.append(
                [
                    west.xyz(u + t * radius, height, d)
                    for height, d in ((z, -0.165), (z, 0), (86.35, 0), (86.35, -0.165))
                ]
            )
        west.work.sweep(rings, STONE)
        west.arch(
            u,
            radius,
            spring,
            spring,
            crown,
            [
                (-0.008, -0.065),
                (-0.008, 0.023),
                (0.042, 0.055),
                (0.087, 0.055),
                (0.12, 0.022),
                (0.12, -0.065),
            ],
            eccentricity=0.2,
            segments=9,
        )
    for j in range(12):
        u = first + (j - 0.5) * pitch
        west.block(u - 0.084, u + 0.084, 83.52, spring, -0.047, 0.049)
        west.moulding(u - 0.137, u + 0.137, spring, 0.117, 0.56)
        west.block(u - 0.11, u + 0.11, 83.52, 83.66, -0.031, 0.102)


def _shoulders(w):
    """Raking stone copes tie the gallery to the two open corner turrets."""
    wall = _Elevation.west(w, -57.0)
    a, b, low, high, foot = 11.68, 14.45, 78.81, 80.52, 78.54
    w.sweep(
        [
            [wall.xyz(u, z, d) for z, d in ((foot, -1.61), (foot, 0), (h, 0), (h, -1.61))]
            for u, h in ((a, low), (b, high))
        ],
        STONE,
    )
    for i in range(5):
        w.sweep(
            [
                [
                    wall.xyz(a + (b - a) * t, low + (high - low) * t + z, d)
                    for z, d in (
                        (-0.045, -1.65),
                        (-0.045, 0.08),
                        (0.042, 0.105),
                        (0.112, 0.053),
                        (0.112, -1.59),
                        (0.04, -1.65),
                    )
                ]
                for t in ((i + 0.008) / 5, (i + 0.992) / 5)
            ]
        )


def _westwork(collection):
    w = _Work()
    # The gallery sill has two returned shadow lines. The lower drip sits
    # clear of the four blind lights either side of the hip roof.
    west, south = _Elevation.west(w, -56.40), _Elevation.south(w, 14.23)
    _shoulders(w)
    _blind_arcade(south, -56.34, -54.66, 3, 0.195, 83.52, 85.39, 85.79, 0.074)
    face, a, b = south, -56.68, -54.08
    face.moulding(a, b, 83.27, 0.292, 1.16)
    face.moulding(a, b, 82.84, 0.202, 0.78)
    face.moulding(a, b, 86.34, 0.121, 0.67)
    face.block(a, b, 83.60, 83.66, -0.01, 0.085)
    y = 15.22
    west.course(
        y - 0.11,
        y + 0.11,
        [(85.99, -0.01), (86.02, 0.32), (86.18, 0.56), (86.32, 0.56), (86.32, -0.01)],
        STONE,
    )
    lower = _Elevation.west(w, -56.50)
    a, b = 14.70, 17.08
    _blind_arcade(lower, a, b, 2, 0.36, 80.55, 81.90, 82.52, 0.144)
    south.moulding(-56.73, -53.46, 80.38, 0.14, 0.78)
    side = _Elevation.west(w, -59.05)
    _blind_arcade(side, 11.10, 16.45, 3, 0.54, 64.42, 68.22, 69.12, 0.165)
    side.moulding(10.99, 16.56, 69.325, 0.18, 0.71)
    side.moulding(10.99, 16.56, 64.42, 0.123, 0.65)
    _finial(w, -59.32, 16.89, 70.78, 72.46, 0.26)
    _finial(w, -59.07, 11.45, 70.85, 72.62, 0.26)
    w.mirror()

    _gallery(west)
    west.moulding(14.06, 25.94, 83.27, 0.292, 1.16)
    west.moulding(14.06, 25.94, 82.84, 0.202, 0.78)
    west.moulding(14.06, 25.94, 86.34, 0.121, 0.67)
    west.block(14.06, 25.94, 83.60, 83.66, -0.01, 0.085)
    lower.moulding(14.06, 25.94, 80.38, 0.259, 0.78)
    face = _Elevation.west(w, -59.30)
    _blind_arcade(face, 17.15, 22.85, 5, 0.38 * BAY_PITCH / 1.05, BAY_BAND, 68.58, 69.42, 0.102)
    face.moulding(17.04, 22.96, 69.685, 0.18, 0.71)
    face.moulding(17.04, 22.96, BAY_BAND, 0.123, 0.65)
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


def lantern_glass():
    """Unlit smoky amber panes, shared by small bracket and garden lamps."""
    key = "STUDY_LanternGlass"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    mat = bpy.data.materials.new(key)
    mat.diffuse_color = (0.163, 0.075, 0.022, 1)
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = 0.169
    shader.inputs["IOR"].default_value = 1.51
    shader.inputs["Transmission Weight"].default_value = 0.42
    return mat


def _porch_lamp(w, y):
    """Glazed bronze wall lantern on a scroll bracket, inferred below the crop."""
    x, z = -59.69, 66.05
    wall = _Elevation.west(w, -59.30)
    wall.block(y - 0.085, y + 0.085, z - 0.59, z - 0.13, -0.02, 0.056, BRONZE)
    wall.course(
        y - 0.031,
        y + 0.031,
        [
            (z - 0.56, 0.032),
            (z - 0.48, 0.121),
            (z - 0.27, 0.341),
            (z - 0.27, 0.418),
            (z - 0.208, 0.418),
            (z - 0.208, 0.032),
            (z - 0.27, 0.032),
            (z - 0.27, 0.271),
            (z - 0.46, 0.032),
        ],
        BRONZE,
    )
    w.turn(
        x,
        y,
        [
            (z - 0.32, 0.046),
            (z - 0.28, 0.072),
            (z - 0.215, 0.072),
            (z - 0.159, 0.172),
            (z - 0.133, 0.172),
        ],
        6,
        material=BRONZE,
    )
    w.turn(x, y, [(z - 0.143, 0.147), (z + 0.195, 0.182)], 6, material=LANTERN)
    for height, radius in ((-0.08, 0.161), (0.144, 0.186)):
        w.turn(x, y, [(z + height, radius), (z + height + 0.014, radius)], 6, material=BRONZE)
    w.turn(
        x,
        y,
        [
            (z + 0.192, 0.215),
            (z + 0.219, 0.215),
            (z + 0.341, 0.063),
            (z + 0.368, 0.05),
            (z + 0.392, 0.062),
            (z + 0.464, 0.015),
        ],
        6,
        material=BRONZE,
    )
    for j in range(6):
        a = tau * j / 6
        w.sweep(
            [
                [
                    (x + r * cos(a) + dx, y + r * sin(a) + dy, h)
                    for dx, dy in ((-0.014, 0), (0, 0.014), (0.014, 0), (0, -0.014))
                ]
                for r, h in ((0.147, z - 0.147), (0.182, z + 0.20))
            ],
            BRONZE,
        )


def _portal_stones(face):
    """Radial bed joints follow the arch instead of running through the voussoirs."""
    for i in range(-9, 9):
        rings = []
        for k in (i + 0.018, i + 0.982):
            t = sin(k * pi / 18)
            h = sqrt(max(0, 1 - abs(t) * (0.60 + abs(t)) / 1.60))
            rings.append(
                [
                    face.xyz(PORTAL_Y + t * (PORTAL_RADIUS + offset), SPRING + h * (RISE + offset), d)
                    for offset, d in (
                        (0.211, -0.04),
                        (0.211, 0.069),
                        (0.26, 0.091),
                        (0.389, 0.091),
                        (0.416, 0.043),
                        (0.416, -0.04),
                    )
                ]
            )
        face.work.sweep(rings)
    # A shallow pendant over the crown and an enriched outer roll.
    face.arch(
        PORTAL_Y,
        PORTAL_RADIUS,
        SPRING,
        SPRING,
        SPRING + RISE,
        [
            (0.214, 0.036),
            (0.228, 0.146),
            (0.249, 0.169),
            (0.278, 0.172),
            (0.305, 0.149),
            (0.305, 0.047),
        ],
        eccentricity=0.30,
        segments=16,
    )
    face.work.sweep(
        [
            [
                face.xyz(PORTAL_Y + offset, z, d)
                for offset, d in ((-a, 0.047), (-a, p - 0.03), (0, p), (a, p - 0.03), (a, 0.047))
            ]
            for z, a, p in (
                (67.128, 0.055, 0.162),
                (67.224, 0.091, 0.231),
                (67.401, 0.123, 0.248),
                (67.553, 0.169, 0.217),
            )
        ]
    )
    face.moulding(PORTAL_Y - 0.179, PORTAL_Y + 0.179, 67.544, 0.274, 0.41)
    for side in (-1, 1):
        y = PORTAL_Y + side * 1.814
        for s in (-1, 1):
            face.work.turn(
                -59.514,
                y + s * 0.079,
                [
                    (64.46, 0.061),
                    (64.54, 0.061),
                    (64.59, 0.048),
                    (66.051, 0.048),
                    (66.086, 0.061),
                    (66.115, 0.061),
                    (66.172, 0.081),
                    (66.224, 0.081),
                ],
                10,
            )
        _porch_lamp(face.work, PORTAL_Y + side * 2.184)


def _inner_returns(w):
    """Finish both visible through-openings without entering the Hall reserve."""
    # Interior wall surface X=-25; the protected room begins 200 mm inboard.
    east = _Elevation.west(w, -25)
    east.moulding(12.63, 27.37, 68.42, 0.147, 0.92)
    east.arch(
        20,
        1.50,
        68.41,
        68.41,
        69.73,
        [
            (0.00, -0.014),
            (0.00, 0.057),
            (0.065, 0.103),
            (0.166, 0.103),
            (0.193, 0.075),
            (0.27, 0.078),
            (0.27, -0.014),
        ],
    )
    east.ring(
        20, 69.11, [(0.198, -0.013), (0.198, 0.069), (0.274, 0.092), (0.322, 0.04), (0.322, -0.013)]
    )
    for side in (-1, 1):
        y = 20 + side * 1.67
        east.block(y - 0.155, y + 0.155, 64, 68.38, -0.022, 0.101)
        east.moulding(y - 0.206, y + 0.206, 64.57, 0.14, 0.82)
        east.moulding(y - 0.20, y + 0.20, 68.26, 0.158, 0.76)
        for j in range(5):
            x = -53.0 + j * 5.48
            inner = _Elevation(w, (0, 20 + side * 7.4), (1, 0), (0, -side))
            if -36 < x < -31:
                continue
            inner.block(x - 0.168, x + 0.168, 64.0, 74.17, -0.035, 0.115, STONE)
            for z in (64.56, 68.44, 73.11):
                inner.moulding(x - 0.237, x + 0.237, z, 0.167, 0.84)
        # The left and right margins are kept away from the south entrance.
        inner.moulding(-55.37, -25.05, 68.539, 0.119, 0.71)
        inner.moulding(-55.37, -25.05, 73.11, 0.123, 0.78)


def _portal(collection):
    """Insert the open entry beneath the retained arcade. No interior proxy."""
    w = _Work()
    face = _Elevation.west(w, -59.30)
    u, r = PORTAL_Y, PORTAL_RADIUS
    for side in (-1, 1):
        a, b = (17.15, u - r) if side == -1 else (u + r, 22.85)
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
                for z, d in (
                    (top, -0.62),
                    (top, 0.0),
                    (BAY_BAND - 0.16, 0.0),
                    (BAY_BAND - 0.16, -0.62),
                )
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
    _portal_stones(face)
    _inner_returns(w)
    return w.finish(collection, "WestPortal")


def _belfries(collection):
    w = _Work()
    x, y, shoulder, neck = -54.50, BELFRY_Y, 88.35, 88.95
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
    # Fine crosses at (1267,27) and (1820,66), within the spire tips.
    w.box(x - 0.025, x + 0.025, y - 0.167, y + 0.167, 96.557, 96.593)
    for sign in (-1, 1):
        w.turn(x, y + sign * 0.151, [(96.519, 0.026), (96.575, 0.053), (96.63, 0.026)], 6)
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
                [
                    (93.14, 0.085),
                    (93.21, 0.145),
                    (93.27, 0.145),
                    (93.31, 0.054),
                    (93.53, 0.033),
                ],
                6,
            )
    # Four open sides are already present in the two corner turrets. Mould
    # visible arch heads and cap each stage without filling the openings.
    x, y, start, mid, top, tip = -57.15, 11.20, 79.80, 80.85, 81.85, 83.48
    for width, r, a, b in ((0.54, 0.36, start, mid), (0.50, 0.34, mid, top)):
        head = b - 0.20
        for face, u in (
            (_Elevation.west(w, x - width), y),
            (_Elevation.south(w, y - width), x),
        ):
            face.hood(u, r, a + 0.10, head - 0.24, head, 0.091)
            face.moulding(u - width - 0.08, u + width + 0.08, b - 0.057, 0.113, 0.51)
    _finial(w, x, y, top + 0.28, tip, 0.32)
    for z in (75.12, start):
        face = _Elevation.south(w, y - 0.56)
        face.moulding(x - 0.65, x + 0.65, z, 0.14, 0.60)
        face = _Elevation.west(w, x - 0.56)
        face.moulding(y - 0.65, y + 0.65, z, 0.14, 0.60)
    w.mirror()
    return w.finish(collection, "Belfries")


NAVE_AXIS = PORTAL_Y
NAVE_RIDGE = 86.95
NAVE_RUN = NAVE_AXIS - 13.15
# On the centred ridge, the painted cap at x ≈ 2230 in above.png
# projects at X = -39.4 m. The original off-axis foot was 4 m west.
FLECHE_X = -39.4
FLECHE_PHASE = pi / 8


def _centre_nave(bm):
    """Refit the saved asymmetric deck and rotate the whole lantern as one unit."""
    ridge = []
    lantern = []
    for v in bm.verts:
        x, y, z = v.co
        if abs(y - 17.35) < 0.0001 and abs(z - NAVE_RIDGE) < 0.0001:
            ridge.append(v)
        if -46 < x < -41 and z > 83.79:
            lantern.append(v)
    if sorted(round(v.co.x, 3) for v in ridge) != [-54.1, -23.0] or not lantern:
        raise ValueError("Recheck the saved nave roof and lantern before centring")
    for v in ridge:
        v.co.y = NAVE_AXIS
    delta = FLECHE_PHASE - radians(34)
    for v in lantern:
        x, y = v.co.x - (-43.4), v.co.y - 17.38
        v.co.x = FLECHE_X + x * cos(delta) - y * sin(delta)
        v.co.y = NAVE_AXIS + x * sin(delta) + y * cos(delta)


def _lantern(collection):
    w = _Work()
    x, y, phase = FLECHE_X, NAVE_AXIS, FLECHE_PHASE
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
                u - 0.073,
                u + 0.073,
                [(89.84, -0.025), (89.84, 0.051), (90.10, 0.226), (90.14, -0.025)],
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
    # Close the 0.5 m gap between the hip's east cut and the westwork.
    # A turned-up apron follows both inclines back into the mortar chase.
    w.box(-57.02, -56.48, 17.19, 22.81, 80.29, 81.19, STONE)
    back = _Elevation.west(w, -56.50)
    w.sweep(
        [
            [
                back.xyz(y, z, d)
                for y, z in (
                    (17.19, 81.15),
                    (17.19, 81.18),
                    (18.40, 82.55),
                    (21.60, 82.55),
                    (22.81, 81.18),
                    (22.81, 81.15),
                )
            ]
            for d in (-0.017, 0.50)
        ],
        DARK,
    )
    w.sweep(
        [
            [
                back.xyz(y, z + h, d)
                for h, d in (
                    (-0.09, -0.03),
                    (-0.09, 0.158),
                    (0.029, 0.158),
                    (0.069, 0.051),
                    (0.189, 0.051),
                    (0.189, -0.03),
                )
            ]
            for y, z in ((17.22, 81.18), (18.4, 82.55), (21.60, 82.55), (22.78, 81.18))
        ],
        DARK,
    )
    # Fold the lead along the mitres and turn it over the ridge cap.
    for lo, hi in ((17.22, 18.40), (22.78, 21.60)):
        w.sweep(
            [
                [
                    (x + dx, y + dy, z + 0.027)
                    for dx, dy in ((-0.063, -0.063), (0.063, -0.063), (0.063, 0.063), (-0.063, 0.063))
                ]
                for x, y, z in ((-58.95, lo, 81.18), (-57.55, hi, 82.55))
            ],
            DARK,
        )
    w.box(-57.607, -57.47, 18.39, 21.61, 82.477, 82.607, DARK)
    for a, b, ridge in ((10.66, 16.79, 70.88), (23.21, 29.34, 70.88)):
        _Elevation.west(w, -57).course(
            a,
            b,
            [
                (ridge - 0.196, -0.023),
                (ridge - 0.18, 0.21),
                (ridge - 0.068, 0.21),
                (ridge + 0.049, 0.052),
                (ridge + 0.212, 0.052),
                (ridge + 0.212, -0.023),
            ],
            DARK,
        )
    # Stop the ridge saddles under the lantern apron on both pitches.
    pitch = 31.10 / 52
    for i in range(52):
        x = -54.10 + i * pitch
        if abs(x + pitch / 2 - FLECHE_X) < 1.31:
            continue
        w.sweep(
            [
                [
                    (a, NAVE_AXIS + offset, NAVE_RIDGE + height)
                    for offset, height in (
                        (-0.30, -0.31),
                        (-0.30, -0.18),
                        (-0.055, 0.046),
                        (0.055, 0.046),
                        (0.30, -0.18),
                        (0.30, -0.31),
                        (0, -0.085),
                    )
                ]
                for a in (x + 0.005, x + pitch - 0.005)
            ],
            DARK,
        )
    # Sloping weathering stones per merlon keep the characteristic alternating
    # rhythm and cast a discontinuous shadow along both nave roof edges.
    for j in range(20):
        x = -54.50 + (j + 0.5) * 31.50 / 20
        for side in (-1, 1):
            out = NAVE_AXIS + side * 7.4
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
    for side in (-1, 1):
        eave = _Elevation(w, (0, NAVE_AXIS + side * 7.4), (1, 0), (0, side))
        eave.moulding(-54.47, -23.05, 80.40, 0.135, 0.73)
    # Continuous apron flashing turns up the eight faces of the stone
    # lantern. Split at the ridge where the two roof pitches meet.
    lantern_x, lantern_y = FLECHE_X, NAVE_AXIS
    points = [
        (lantern_x + 1.485 * cos(a), lantern_y + 1.485 * sin(a))
        for a in (FLECHE_PHASE + j * pi / 4 for j in range(8))
    ]
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        ts = [0, 1]
        if (y0 - NAVE_AXIS) * (y1 - NAVE_AXIS) < 0:
            ts.insert(1, (NAVE_AXIS - y0) / (y1 - y0))
        rings = []
        for t in ts:
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            z = NAVE_RIDGE - 6 * abs(y - NAVE_AXIS) / NAVE_RUN
            rings.append(
                [
                    (x + (x - lantern_x) * d, y + (y - lantern_y) * d, z + h)
                    for d, h in (
                        (-0.025, -0.175),
                        (0.084, -0.175),
                        (0.084, -0.046),
                        (0.014, 0.108),
                        (0.014, 0.235),
                        (-0.025, 0.235),
                    )
                ]
            )
        w.sweep(rings, DARK)
    # Stone verge at the exposed east gable. Crowning pieces return
    # over both slate slopes, covering the cut ends.
    for y in (NAVE_AXIS - NAVE_RUN, NAVE_AXIS + NAVE_RUN):
        w.sweep(
            [
                [
                    (x, yy, zz + h)
                    for x, h in (
                        (-23.19, -0.17),
                        (-22.92, -0.17),
                        (-22.92, 0.032),
                        (-22.96, 0.103),
                        (-23.15, 0.103),
                        (-23.19, 0.045),
                    )
                ]
                for yy, zz in ((y, 80.95), (NAVE_AXIS, NAVE_RIDGE))
            ]
        )
    return w.finish(collection, "RoofCopings")


def _cloister_door(w):
    """Dress the side entrance beneath the offset high aisle window.

    The reveal here is set back behind the adjoining window faces. Its
    square lintel and full-width opening remain at the measured stations.
    """
    face = _Elevation.south(w, 11.0)
    center, radius = -33.5, 1.237
    face.hood(center, radius, 64.17, 67.80, 68.103, 0.211, eccentricity=0)
    for sign in (-1, 1):
        u = center + sign * 1.388
        face.block(u - 0.177, u + 0.177, 64.0, 67.805, -0.031, 0.089, STONE)
        face.moulding(u - 0.194, u + 0.194, 64.28, 0.248, 0.94)
        face.moulding(u - 0.194, u + 0.194, 67.764, 0.241, 0.72)
        w.turn(
            u,
            10.837,
            [
                (64.29, 0.124),
                (64.39, 0.124),
                (64.49, 0.084),
                (67.47, 0.084),
                (67.54, 0.116),
                (67.616, 0.091),
                (67.73, 0.141),
            ],
            12,
        )
    # Projecting rain hood over both jambs, below the first stone sill.
    face.moulding(center - 1.656, center + 1.656, 68.537, 0.39, 1.012)
    for u in (center - 1.381, center + 1.381):
        face.course(
            u - 0.125,
            u + 0.125,
            [(67.981, -0.03), (68.146, 0.239), (68.301, 0.338), (68.442, 0.338), (68.41, -0.03)],
            STONE,
        )


def _aisle(collection):
    w = _Work()
    _cloister_door(w)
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
        # Lower row of spouts, e.g. (2221,1730) and (2398,1602).
        # The projecting stone trough and two cheeks slope outwards.
        for dx, width, dz in ((0, 0.167, 0), (-0.135, 0.034, 0.087), (0.135, 0.034, 0.087)):
            x = mid + 0.29 + dx
            wall.course(
                x - width,
                x + width,
                [(76.038 + dz, -0.12), (75.943 + dz, 0.91), (76.072 + dz, 0.91), (76.164 + dz, -0.12)],
            )
        wall.course(mid + 0.20, mid + 0.38, [(75.73, -0.04), (76.007, 0.46), (76.12, -0.04)], STONE)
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
    w.mirror()
    # Preserve the existing object name for material recovery.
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
            # Close the gap between the pitched arm and its nave bearing.
            # Reduce each weathering in three stages towards the roof.
            w.sweep(
                [
                    [
                        (x + dx, y, z + dz)
                        for dx, dz in (
                            (-0.317, -0.70),
                            (0.317, -0.70),
                            (0.317, -0.02),
                            (0.246, 0.067),
                            (-0.246, 0.067),
                            (-0.317, -0.02),
                        )
                    ]
                    for y, z in ((11.39, 81.61), (11.63, 81.68), (12.71, 81.30))
                ]
            )
            wall = _Elevation.south(w, 11.35)
            wall.course(
                x - 0.25,
                x + 0.25,
                [
                    (78.20, -1.4),
                    (78.43, -1.21),
                    (79.02, -0.5),
                    (79.28, 0.031),
                    (79.53, 0.031),
                    (79.53, -1.4),
                ],
                STONE,
            )
            wall.moulding(x - 0.36, x + 0.36, 79.44, 0.105, 0.52)
        # Engaged rolls at the edges of each upper shaft and slender
        # octagonal collars beneath the four miniature side pinnacles.
        for sign in (-1, 1):
            w.turn(
                x + sign * 0.307,
                8.60,
                [(75.96, 0.061), (78.94, 0.061), (79.034, 0.083), (79.12, 0.083)],
                8,
            )
            for dy in (-0.28, 0.28):
                w.turn(x + sign * 0.30, 8.74 + dy, [(80.15, 0.115), (80.23, 0.146), (80.30, 0.121)], 8)
    # A single capped square pier rises behind the ivy-clad flyer at
    # (2690,1030). Its hidden back is tied into the middle wall pilaster.
    x, y = -42.2, 9.84
    w.box(x - 0.514, x + 0.514, y - 0.522, y + 0.798, 64.0, 81.33, STONE)
    for h, width in ((71.17, 0.57), (76.63, 0.60), (81.12, 0.627), (81.42, 0.71)):
        w.box(x - width, x + width, y - width, y + width, h - 0.128, h + 0.041)
    w.turn(x, y, [(81.43, 0.91), (81.82, 0.62), (81.86, 0.62)], 4, pi / 4)
    w.box(x - 0.302, x + 0.302, y - 0.302, y + 0.302, 81.83, 82.35, STONE)
    w.turn(x, y, [(82.31, 0.51), (82.41, 0.51), (82.69, 0.081)], 4, pi / 4)
    porch = _Elevation.west(w, -38.60)
    porch.hood(9.47, 0.95, 64.49, 66.95, 68.32, 0.17)
    porch.moulding(7.88, 8.62, 66.94, 0.15, 0.8)
    # Small finials on the sloping coping, clear of the door and walk.
    for y, h in ((8.04, 0.65), (10.38, 0.72)):
        z = 69.27 + (y - 7.88) * (1.5 / 2.72)
        _finial(w, -38.02, y, z + 0.26, z + h, 0.18, 2)
    w.mirror()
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
    # The terrain was cut back under the stair. Bed the rear of this wall
    # into the adjacent T5 slab at Y=6.5 with a slightly recessed curb.
    w.box(-63.80, -34.35, 6.335, 6.514, 60.45, 63.987, STONE)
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
