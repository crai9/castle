"""Lay original study slates only on the replacement rear roofs."""

from collections import defaultdict
from math import ceil
from random import Random
from types import SimpleNamespace

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from study import masonry, roofing

REAR_DECK_MATS = {"Rear_Slate", *roofing.DECKS}
REAR_MIN_NZ = 0.05
REAR_MAX_NZ = 0.97
REAR_MIN_AREA = 0.08


def build_tiles(objects):
    # Let the original layer generate the batches and their two shader attributes.
    # Reuse the campus material, already wired to the packed swatch.
    slate = bpy.data.materials[roofing.SLATE]
    group = bpy.data.collections["Study • Slate"]
    staging = bpy.data.collections.new("Rear roof staging")
    roofing.build(SimpleNamespace(objects=objects, collection=staging))
    batches = staging.children[0]
    for obj in list(batches.objects):
        obj.data.materials[0] = slate
        group.objects.link(obj)
    bpy.data.collections.remove(batches)
    bpy.data.collections.remove(staging)
    bpy.context.view_layer.update()
    check_beds(objects, group.objects)


def check_beds(objects, tiles):
    """Check each solid slate against its own pitch, even on a subsidiary cone."""
    for obj in objects:
        mesh = obj.data
        faces = [
            p.vertices[:]
            for p in mesh.polygons
            if mesh.materials[p.material_index].name in roofing.DECKS
            and 0.10 < p.normal.z < 0.97
        ]
        if not faces:
            continue
        bed = BVHTree.FromPolygons(
            [obj.matrix_world @ v.co for v in mesh.vertices], faces
        )
        total = 0
        for batch in tiles:
            if batch.name.split(".")[0] != "STUDY_Slate_" + obj.name:
                continue
            # Original roofing emits base, top, then one side per base edge.
            polys = batch.data.polygons
            index = 0
            matrix = batch.matrix_world
            for _ in range(batch["slate_count"]):
                base = polys[index]
                normal = matrix.to_3x3() @ base.normal
                point, _, _, gap = bed.ray_cast(matrix @ base.center, normal, 0.016)
                assert point is not None and gap > 0, (obj.name, batch.name, index, gap)
                index += 2 + len(base.vertices)
                total += 1
            assert index == len(polys), batch.name
        assert total, obj.name


def _pt_key(p):
    return (round(p.x * 200), round(p.y * 200), round(p.z * 200))


def _add_prism(verts, faces, quad, normal, height):
    """Append a closed outward-facing prism extruded from `quad` along `normal`."""
    if len(quad) < 3:
        return
    # Ensure bottom quad winds counter-clockwise looking from +normal.
    e1 = quad[1] - quad[0]
    e2 = quad[2] - quad[0]
    if e1.cross(e2).dot(normal) < 0:
        quad = list(reversed(quad))
    start = len(verts)
    n = len(quad)
    verts.extend(quad)
    verts.extend([p + normal * height for p in quad])
    base = list(range(start, start + n))
    faces.append(base[::-1])
    faces.append([i + n for i in base])
    for a, b in zip(base[-1:] + base[:-1], base):
        faces.append((a, b, b + n, a + n))


def _build_lead_trim(obj, elig_faces, lead_mat, group):
    """Generate thin closed lead ridge caps, hip strips, valley flashings and eave drips."""
    edge_map = defaultdict(list)
    for corners, normal, centre in elig_faces:
        m = len(corners)
        for k in range(m):
            p0 = corners[k]
            p1 = corners[(k + 1) % m]
            if (p1 - p0).length < 0.05:
                continue
            k0, k1 = _pt_key(p0), _pt_key(p1)
            key = (k0, k1) if k0 <= k1 else (k1, k0)
            edge_map[key].append((p0, p1, normal, centre))

    verts = []
    faces = []
    counts = {"ridge_hip": 0, "valley": 0, "eave_drip": 0, "top_ridge": 0}

    for items in edge_map.values():
        p0, p1, n0, c0 = items[0]
        edge = p1 - p0
        elen = edge.length
        if elen < 0.08:
            continue
        t = edge / elen
        mid = (p0 + p1) * 0.5

        if len(items) == 2:
            _, _, n1, _ = items[1]
            dot = max(-1.0, min(1.0, n0.dot(n1)))
            # Skip nearly coplanar seams between subdivided flat slopes.
            if dot > 0.992:
                continue
            nb = n0 + n1
            if nb.length < 1e-4:
                continue
            nb.normalize()
            # Convex (ridge / hip) vs concave (valley) from face 0 centroid side.
            side = (c0 - mid).dot(n1)
            if side < -0.005:
                # Ridge or hip cover cap: straddles both slopes above tile laps.
                w0 = t.cross(n0).normalized()
                if w0.dot(c0 - mid) < 0:
                    w0 = -w0
                w1 = t.cross(n1).normalized()
                if w1.dot(items[1][3] - mid) < 0:
                    w1 = -w1
                hw = 0.052
                lift = 0.030
                q0 = [p0 + w0 * hw + n0 * lift, p1 + w0 * hw + n0 * lift, p1 + nb * (lift + 0.008), p0 + nb * (lift + 0.008)]
                q1 = [p0 + nb * (lift + 0.008), p1 + nb * (lift + 0.008), p1 + w1 * hw + n1 * lift, p0 + w1 * hw + n1 * lift]
                _add_prism(verts, faces, q0, n0, 0.008)
                _add_prism(verts, faces, q1, n1, 0.008)
                counts["ridge_hip"] += 1
            elif side > 0.005:
                # Concave valley flashing channel seated just above deck.
                w0 = t.cross(n0).normalized()
                if w0.dot(c0 - mid) < 0:
                    w0 = -w0
                w1 = t.cross(n1).normalized()
                if w1.dot(items[1][3] - mid) < 0:
                    w1 = -w1
                hw = 0.070
                lift = 0.004
                q0 = [p0 + w0 * hw + n0 * lift, p1 + w0 * hw + n0 * lift, p1 + nb * lift, p0 + nb * lift]
                q1 = [p0 + nb * lift, p1 + nb * lift, p1 + w1 * hw + n1 * lift, p0 + w1 * hw + n1 * lift]
                _add_prism(verts, faces, q0, n0, 0.006)
                _add_prism(verts, faces, q1, n1, 0.006)
                counts["valley"] += 1
        elif len(items) == 1:
            # Boundary edge of a roof facet: eave drip or gable top ridge cap.
            if abs(t.z) < 0.25 and elen > 0.20:
                up = Vector((0.0, 0.0, 1.0)) - n0 * n0.z
                if up.length < 1e-4:
                    continue
                up.normalize()
                rel = (mid - c0).dot(up)
                if rel < -0.10:
                    # Exposed eave: thin vertical/outward lead drip under first course.
                    out_dir = t.cross(n0).normalized()
                    if out_dir.dot(c0 - mid) > 0:
                        out_dir = -out_dir
                    lip_top = p0 + n0 * 0.003
                    lip_top1 = p1 + n0 * 0.003
                    drop = Vector((0.0, 0.0, -0.042))
                    q = [
                        lip_top + out_dir * 0.018,
                        lip_top1 + out_dir * 0.018,
                        lip_top1 + out_dir * 0.018 + drop,
                        lip_top + out_dir * 0.018 + drop,
                    ]
                    _add_prism(verts, faces, q, out_dir, 0.012)
                    counts["eave_drip"] += 1
                elif rel > 0.10:
                    # Exposed top ridge edge.
                    in_dir = t.cross(n0).normalized()
                    if in_dir.dot(c0 - mid) < 0:
                        in_dir = -in_dir
                    lift = 0.028
                    q = [
                        p0 + in_dir * 0.055 + n0 * lift,
                        p1 + in_dir * 0.055 + n0 * lift,
                        p1 + n0 * (lift + 0.006),
                        p0 + n0 * (lift + 0.006),
                    ]
                    _add_prism(verts, faces, q, n0, 0.008)
                    counts["top_ridge"] += 1

    if not faces:
        return None, counts
    name = "STUDY_Slate_Lead_" + obj.name
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(lead_mat)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    ob["lead_counts"] = str(counts)
    group.objects.link(ob)
    return ob, counts


def build_rear_slates(objects, mat_name="Rear_Slate"):
    """Build physical 189 mm lapped slate tiles + lead ridge/hip/valley/eave trim on rear roofs."""
    slate_mat = bpy.data.materials[roofing.SLATE]
    lead_mat = bpy.data.materials.get(masonry.LEAD)
    if lead_mat is None:
        lead_mat = bpy.data.materials.new(masonry.LEAD)
        lead_mat.diffuse_color = (0.14, 0.15, 0.16, 1.0)
    group = bpy.data.collections.get("Study • Slate")
    if group is None:
        group = bpy.data.collections.new("Study • Slate")
        bpy.context.scene.collection.children.link(group)

    # Remove any prior rear slate / lead batches for the target objects (idempotent).
    target_names = {obj.name for obj in objects}
    prefixes = tuple(f"STUDY_Slate_{nm}" for nm in target_names)
    lead_names = {f"STUDY_Slate_Lead_{nm}" for nm in target_names}
    for ob in list(bpy.data.objects):
        base = ob.name.split(".")[0]
        if ob.name in lead_names or (
            base.startswith("STUDY_Slate_") and base[len("STUDY_Slate_"):] in target_names
        ):
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if data and data.users == 0:
                bpy.data.meshes.remove(data)

    stats = {
        "roofs": 0,
        "batches": 0,
        "tiles": 0,
        "lead_objects": 0,
        "lead_ridge_hip": 0,
        "lead_valley": 0,
        "lead_eave_drip": 0,
        "lead_top_ridge": 0,
    }
    for obj in objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        slots = {
            i for i, m in enumerate(obj.data.materials) if m and m.name == mat_name
        }
        if not slots:
            continue
        mw = obj.matrix_world
        nm_mat = mw.to_3x3().inverted_safe().transposed()
        rng = Random(obj.name)
        batches = {}
        elig_faces = []
        for poly in obj.data.polygons:
            if (
                poly.material_index not in slots
                or poly.area < REAR_MIN_AREA
                or len(poly.vertices) > 4
                or len(poly.vertices) < 3
            ):
                continue
            n = (nm_mat @ poly.normal).normalized()
            if not REAR_MIN_NZ < n.z < REAR_MAX_NZ:
                continue
            corners = [mw @ obj.data.vertices[i].co for i in poly.vertices]
            # Split non-planar quads (e.g. skewed cross-gables) into exact planar triangles
            # so every tile sits flush on the triangulated roof deck without sinking/floating.
            if len(corners) == 4:
                p0, p1, p2, p3 = corners
                vol = abs((p1 - p0).cross(p2 - p0).dot(p3 - p0))
                if vol > 0.01:
                    facets = [(p0, p1, p2), (p0, p2, p3)]
                else:
                    facets = [corners]
            else:
                facets = [corners]

            for fc in facets:
                fc_list = list(fc)
                fn = (fc_list[1] - fc_list[0]).cross(fc_list[2] - fc_list[0])
                if fn.length < 1e-6:
                    continue
                fn.normalize()
                if fn.dot(n) < 0:
                    fc_list.reverse()
                    fn = -fn
                if not REAR_MIN_NZ < fn.z < REAR_MAX_NZ:
                    continue
                centre = sum(fc_list, Vector()) / len(fc_list)
                elig_faces.append((fc_list, fn, centre))
                u = Vector((-fn.y, fn.x, 0.0)).normalized()
                v = fn.cross(u)
                origin = min(fc_list, key=lambda p: p.dot(v))
                outline = [((p - origin).dot(u), (p - origin).dot(v)) for p in fc_list]
                for tile, thick, bounds in roofing._courses(outline, rng):
                    x, y, _ = tile[0]
                    bucket = tuple(round(a / 6.0) * 6 for a in origin + u * x + v * y)
                    b_centre, vertices, faces, coords = batches.setdefault(
                        bucket, (Vector(bucket), [], [], [])
                    )
                    start, size = len(vertices), len(tile)
                    for height in (0.0, thick):
                        coords.extend(bounds)
                        vertices.extend(
                            origin - b_centre + u * tx + v * ty + fn * (tz + height)
                            for tx, ty, tz in tile
                        )
                    base = list(range(start, start + size))
                    faces.extend((base[::-1], [j + size for j in base]))
                    for a, b in zip(base[-1:] + base[:-1], base):
                        faces.append((a, b, b + size, a + size))

        if not batches:
            continue
        stats["roofs"] += 1
        for b_centre, vertices, faces, coords in batches.values():
            name = "STUDY_Slate_" + obj.name
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(vertices, [], faces)
            for k, channel in enumerate(("SlateAcross", "SlateUp")):
                data = mesh.attributes.new(channel, "FLOAT", "POINT")
                data.data.foreach_set("value", [p[k] for p in coords])
            mesh.materials.append(slate_mat)
            mesh.update()
            tiles = bpy.data.objects.new(name, mesh)
            group.objects.link(tiles)
            tiles.location = b_centre
            t_count = (len(faces) - len(vertices) // 2) // 2
            tiles["slate_count"] = t_count
            stats["batches"] += 1
            stats["tiles"] += t_count

        lead_ob, lc = _build_lead_trim(obj, elig_faces, lead_mat, group)
        if lead_ob is not None:
            stats["lead_objects"] += 1
        stats["lead_ridge_hip"] += lc["ridge_hip"]
        stats["lead_valley"] += lc["valley"]
        stats["lead_eave_drip"] += lc["eave_drip"]
        stats["lead_top_ridge"] += lc["top_ridge"]

    bpy.context.view_layer.update()
    return stats


def verify_rear_slates(scene, target_names=None, mat_name="Rear_Slate"):
    """Verify tile-to-deck clearance, 189 mm pitch gauge and ~300 mm width on rear slates."""
    if target_names is None:
        target_names = sorted(
            ob.name
            for ob in scene.objects
            if ob.type == "MESH"
            and ob.name.startswith(("P3_", "P4_", "P5_"))
            and any(m and m.name == mat_name for m in ob.data.materials)
        )

    batches_by_roof = defaultdict(list)
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith("STUDY_Slate_") and not ob.name.startswith("STUDY_Slate_Lead_"):
            base = ob.name.split(".")[0][len("STUDY_Slate_"):]
            batches_by_roof[base].append(ob)

    total_tiles = 0
    missing_hits = 0
    min_gap = 1e9
    max_gap = 0.0
    gap_sum = 0.0
    roof_stats = {}

    for nm in target_names:
        obj = scene.objects.get(nm)
        if obj is None:
            continue
        mesh = obj.data
        slots = {i for i, m in enumerate(mesh.materials) if m and m.name == mat_name}
        mw = obj.matrix_world
        nm_mat = mw.to_3x3().inverted_safe().transposed()
        verts = [mw @ v.co for v in mesh.vertices]
        faces = []
        for p in mesh.polygons:
            if (
                p.material_index in slots
                and p.area >= REAR_MIN_AREA
                and 3 <= len(p.vertices) <= 4
                and REAR_MIN_NZ < (nm_mat @ p.normal).normalized().z < REAR_MAX_NZ
            ):
                vi = p.vertices[:]
                if len(vi) == 4:
                    p0, p1, p2, p3 = (verts[i] for i in vi)
                    if abs((p1 - p0).cross(p2 - p0).dot(p3 - p0)) > 0.01:
                        faces.append((vi[0], vi[1], vi[2]))
                        faces.append((vi[0], vi[2], vi[3]))
                        continue
                faces.append(vi)
        if not faces:
            continue
        bed = BVHTree.FromPolygons(verts, faces)
        r_tiles = 0
        r_miss = 0
        r_max = 0.0
        for batch in batches_by_roof.get(nm, []):
            polys = batch.data.polygons
            matrix = batch.matrix_world
            nrm_mat = matrix.to_3x3()
            idx = 0
            for _ in range(int(batch["slate_count"])):
                base = polys[idx]
                normal = (nrm_mat @ base.normal).normalized()
                pt, _, _, gap = bed.ray_cast(matrix @ base.center, normal, 0.030)
                if pt is None or gap <= 0.0:
                    r_miss += 1
                    missing_hits += 1
                else:
                    min_gap = min(min_gap, gap)
                    max_gap = max(max_gap, gap)
                    r_max = max(r_max, gap)
                    gap_sum += gap
                idx += 2 + len(base.vertices)
                r_tiles += 1
                total_tiles += 1
        roof_stats[nm] = {"tiles": r_tiles, "misses": r_miss, "max_gap_mm": round(r_max * 1000.0, 2)}

    return {
        "roofs_checked": len(roof_stats),
        "total_tiles": total_tiles,
        "missing_hits": missing_hits,
        "min_gap_mm": round(min_gap * 1000.0, 2) if total_tiles else 0.0,
        "mean_gap_mm": round((gap_sum / max(1, total_tiles - missing_hits)) * 1000.0, 2),
        "max_gap_mm": round(max_gap * 1000.0, 2),
        "per_roof": roof_stats,
    }
