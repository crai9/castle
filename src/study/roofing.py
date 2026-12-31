"""Lay diminishing courses of split slate over the existing pitched roof decks."""

from math import ceil
from random import Random

import bpy
from mathutils import Vector

DECKS = {"MAT_Greybox_Roof_Slate", "MAT_GB_SlateRoof"}
SLATE = "STUDY_RivenSlate"


def _clip(points, axis, bound, sign):
    """Clip the convex roof facet to a row or a single slate, in slope metres."""
    clipped = []
    for a, b in zip(points[-1:] + points[:-1], points):
        da, db = (a[axis] - bound) * sign, (b[axis] - bound) * sign
        if (da < 0) != (db < 0):
            t = da / (da - db)
            clipped.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        if db >= 0:
            clipped.append(b)
    return clipped


def _courses(points, rng):
    """Alternate broken bonds, tapering the exposed gauge towards the ridge."""
    top = max(v for u, v in points)
    count = max(1, round(top / 0.189))
    gauge = top / count

    # Maintain the same bed heights where adjacent facets meet on a hip.
    def bed(i):
        return i * gauge * (1.09 - 0.09 * i / count)

    left = min(u for u, v in points)
    for i in range(count):
        a, b = bed(i), bed(i + 1)
        # Head goes under the following slate. The deck remains under the joints.
        strip = _clip(_clip(points, 1, a, 1), 1, b + 0.035, -1)
        if len(strip) < 3:
            continue
        pitch = 0.30 if i < count * 0.65 else 0.27
        start = left - (i % 2) * pitch * 0.5
        x1 = start
        for j in range(ceil((max(x for x, y in strip) - start) / pitch)):
            x0 = x1
            x1 = start + (j + 1) * pitch + rng.uniform(-0.024, 0.024)
            piece = _clip(_clip(strip, 0, x0 + 0.002, 1), 0, x1 - 0.002, -1)
            if (
                len(piece) < 3
                or max(x for x, y in piece) - min(x for x, y in piece) < 0.026
            ):
                continue
            # Avoid tiny cut fragments at a hip. Leave the flashing beneath visible.
            if any(
                (x - u) ** 2 + (y - v) ** 2 < 0.000009
                for (x, y), (u, v) in zip(piece[-1:] + piece[:-1], piece)
            ):
                continue
            thickness = rng.uniform(0.009, 0.014)
            lift = rng.uniform(0.014, 0.019)
            yield (
                [
                    (x, y, 0.001 + lift * (b + 0.035 - y) / (b + 0.035 - a))
                    for x, y in piece
                ],
                thickness,
                [((x - x0) / (x1 - x0), (y - a) / (b - a)) for x, y in piece],
            )


def build(scene):
    """Solid tiles give each roof its own broken silhouette and cast real lap shadows."""
    material = bpy.data.materials.new(SLATE)
    material.diffuse_color = (0.074, 0.082, 0.092, 1)
    group = bpy.data.collections.new("Study • Slate")
    scene.collection.children.link(group)
    for obj in list(scene.objects):
        if obj.type != "MESH" or obj.hide_render or obj.get("structure_role"):
            continue
        slots = {i for i, m in enumerate(obj.data.materials) if m and m.name in DECKS}
        if not slots:
            continue
        rng = Random(obj.name)
        batches = {}
        for poly in obj.data.polygons:
            if (
                poly.material_index not in slots
                or poly.area < 1.1
                or len(poly.vertices) > 4
            ):
                continue
            n = (obj.matrix_world.to_3x3() @ poly.normal).normalized()
            if not 0.10 < n.z < 0.97:
                continue
            u = Vector((-n.y, n.x, 0)).normalized()
            v = n.cross(u)
            corners = [
                obj.matrix_world @ obj.data.vertices[i].co for i in poly.vertices
            ]
            origin = min(corners, key=lambda p: p.dot(v))
            outline = [((p - origin).dot(u), (p - origin).dot(v)) for p in corners]
            for tile, thick, bounds in _courses(outline, rng):
                # Keep the local coordinates small for signed volume tests on thin tiles.
                x, y, _ = tile[0]
                bucket = tuple(round(a / 6) * 6 for a in origin + u * x + v * y)
                centre, vertices, faces, coords = batches.setdefault(
                    bucket, (Vector(bucket), [], [], [])
                )
                start, size = len(vertices), len(tile)
                for height in (0, thick):
                    coords.extend(bounds)
                    vertices.extend(
                        origin - centre + u * x + v * y + n * (z + height)
                        for x, y, z in tile
                    )
                base = list(range(start, start + size))
                faces.extend((base[::-1], [j + size for j in base]))
                for a, b in zip(base[-1:] + base[:-1], base):
                    faces.append((a, b, b + size, a + size))
        for centre, vertices, faces, coords in batches.values():
            name = "STUDY_Slate_" + obj.name
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(vertices, [], faces)
            # Track the visible gauge and the head tucked under the next bed.
            for k, channel in enumerate(("SlateAcross", "SlateUp")):
                data = mesh.attributes.new(channel, "FLOAT", "POINT")
                data.data.foreach_set("value", [p[k] for p in coords])
            mesh.materials.append(material)
            mesh.update()
            tiles = bpy.data.objects.new(name, mesh)
            group.objects.link(tiles)
            tiles.location = centre
            tiles["slate_count"] = (len(faces) - len(vertices) // 2) // 2
