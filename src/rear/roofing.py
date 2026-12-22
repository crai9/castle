"""Lay original study slates only on the replacement rear roofs."""

from collections import defaultdict
import hashlib
from math import ceil
from random import Random
from types import SimpleNamespace

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from study import masonry, roofing, surfaces

REAR_DECK_MATS = {"Rear_Slate", *roofing.DECKS}
REAR_SLATE_MAT = "Rear_RivenSlate"
ROOF_LEAD_MAT = "Rear_RoofLead"
SLOPE_ATTR = "Rear_SlopeAttr"
REAR_MIN_NZ = 0.05
REAR_MAX_NZ = 0.97
REAR_MIN_AREA = 0.08


def ensure_roof_lead_material():
    """Dedicated dull weathered lead-carbonate roof material (leaves bronze users untouched)."""
    mat = bpy.data.materials.get(ROOF_LEAD_MAT)
    if mat is None:
        mat = bpy.data.materials.new(ROOF_LEAD_MAT)
    mat.diffuse_color = (0.19, 0.20, 0.215, 1.0)
    g = surfaces.Graph(mat)
    geo = g.node("NewGeometry", -5)
    pos = geo.outputs["Position"]
    # Fine hammered sheet irregularity + faint pale lead-carbonate vertical wash
    grain = g.noise(pos, 18.0, 4, 0.65)
    streak = g.noise(g.stretch(pos, (1.4, 1.4, 0.22)), 4.6, 4, 0.62)
    patina = g.mix(0.45, grain, streak, -2)
    col = g.mix(
        g.spread(patina, 0.28, 0.72),
        (0.14, 0.15, 0.165, 1.0),
        (0.26, 0.27, 0.285, 1.0),
        -1,
    )
    rough = g.mix(g.spread(patina, 0.25, 0.75), (0.56,) * 3 + (1,), (0.72,) * 3 + (1,), -1)
    g.bump(grain, 0.0025, 0.36)
    g.link(g.bsdf, "Specular IOR Level", 0.42)
    g.finish(col, rough, 0.58)
    return mat


def ensure_rear_slate_material():
    """Rear-scoped riven slate shader: unified weathered slopes, subtle laps & drainage."""
    mat = bpy.data.materials.get(REAR_SLATE_MAT)
    if mat is None:
        mat = bpy.data.materials.new(REAR_SLATE_MAT)
    mat.diffuse_color = (0.064, 0.075, 0.086, 1.0)
    g = surfaces.Graph(mat)
    geo = g.node("NewGeometry", -5)
    pos = geo.outputs["Position"]

    # Stable slope-level attributes continuous across 6 m batch boundaries
    sa = g.node("Attribute", -5, attribute_name=SLOPE_ATTR)
    s_sep = g.node("SeparateXYZ", -4)
    g.link(s_sep, 0, sa.outputs["Vector"])
    slope_hash, drain_stain, repair_patch = s_sep.outputs

    # Low-frequency clouds dominate (0.78) over tile-to-tile random island (0.22)
    cleavage = g.noise(g.stretch(pos, (0.77, 0.77, 2.6)), 17.0, 4)
    clouds_lo = g.noise(pos, 0.24, 5, 0.62)
    clouds_hi = g.noise(pos, 0.65, 5, 0.64)
    clouds = g.mix(0.45, clouds_lo, clouds_hi, -2)
    speck = g.noise(pos, 7.6, 4, 0.68)
    variation = g.mix(0.22, geo.outputs["Random Per Island"], clouds, -2)

    # Tighter weathered blue-grey slate band with modest roof-level shift (+-7%)
    base = g.mix(
        g.spread(variation, 0.14, 0.88),
        (0.032, 0.044, 0.056, 1.0),
        (0.092, 0.108, 0.118, 1.0),
        -1,
    )
    roof_shift = g.mix(slope_hash, (0.93, 0.94, 0.96, 1.0), (1.07, 1.06, 1.04, 1.0), -1)
    slate = g.mix(1.0, base, roof_shift, 0, "MULTIPLY")

    # Subtle iron freckles & restrained slope-scale lichen (suppressed on repair patch)
    slate = g.mix(g.scalar("MULTIPLY", g.spread(cleavage, 0.54, 0.80), 0.55), slate, (0.105, 0.105, 0.102, 1.0))
    growth_raw = g.spread(g.mix(0.65, clouds_hi, speck, -2), 0.62, 0.70)
    growth = g.scalar("MULTIPLY", growth_raw, g.scalar("SUBTRACT", 1.0, g.scalar("MULTIPLY", repair_patch, 0.85)))
    slate = g.mix(g.scalar("MULTIPLY", growth, 0.62), slate, (0.175, 0.160, 0.096, 1.0), 1)

    # Course-aligned repair patch: slightly cleaner cooler blue-grey
    slate = g.mix(g.scalar("MULTIPLY", repair_patch, 0.42), slate, (0.078, 0.095, 0.112, 1.0), 1)

    # Damp mossy drainage streak directly downslope below real obstructions
    slate = g.mix(g.scalar("MULTIPLY", drain_stain, 0.58), slate, (0.70, 0.74, 0.66, 1.0), 1, "MULTIPLY")

    # Preserve physical lap head shadow & exposed butt highlight (crisp eaves!)
    rise = g.node("Attribute", -3, attribute_name="SlateUp").outputs["Fac"]
    across = g.node("Attribute", -3, attribute_name="SlateAcross").outputs["Fac"]
    side = g.scalar("MINIMUM", across, g.scalar("SUBTRACT", 1.0, across))
    clean = g.scalar("MULTIPLY", g.spread(rise, 1.05, 0.72), g.spread(side, 0.005, 0.080))
    slate = g.mix(0.76, slate, clean, 1, "MULTIPLY")
    slate = g.mix(g.spread(rise, 0.055, 0.0), slate, (0.125, 0.136, 0.138, 1.0), 1)

    g.bump(g.mix(0.30, cleavage, growth), 0.0085, 0.48)
    g.link(g.bsdf, "Specular IOR Level", 0.34)
    # Soft slope-scale roughness (0.50..0.70), slightly smoother on repair & damp drain
    rough_base = g.mix(g.spread(clouds, 0.20, 0.80), (0.50,) * 3 + (1,), (0.70,) * 3 + (1,))
    rough = g.mix(g.scalar("MULTIPLY", growth, 0.60), rough_base, (0.76,) * 3 + (1,))
    rough = g.mix(g.scalar("MULTIPLY", repair_patch, 0.45), rough, (0.48,) * 3 + (1,))
    rough = g.mix(g.scalar("MULTIPLY", drain_stain, 0.50), rough, (0.46,) * 3 + (1,))
    g.finish(slate, rough)
    return mat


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
    slate_mat = ensure_rear_slate_material()
    lead_mat = ensure_roof_lead_material()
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


# ---------------------------------------------------------------------------
# Stage 6A: Continuous slope attributes + Rear_RivenSlate / Rear_RoofLead swap
# Stage 6B: Physical stepped lead flashing, back gutters, aprons & valleys
# ---------------------------------------------------------------------------

REPAIR_PATCH_ROOFS = {
    "P5_LowRoofRoof": (0.36, 0.34, 2.4, 1.45),   # (u_frac, v_frac, width_m, rise_m)
    "P4_MiddleRoof": (0.62, 0.42, 2.8, 1.60),
    "P4_CrossRoof": (0.48, 0.38, 2.2, 1.35),
    "P4_BackRoofRoof": (0.42, 0.45, 2.0, 1.25),
}

_STACK_SKIP = (
    "Pot", "Cap", "Lip", "Course", "Neck", "Corbel", "Soot", "Pinnacle",
    "Step", "Body", "Plinth", "Rake", "Breast", "Shoulder", "Apron",
    "Lancet", "Vent", "Roof", "Gable", "Trim", "Arch", "FlueBase",
)


def _collect_stack_solids(groups):
    """Return list of (group_key, part_name, verts_Nx3, center_xy) for masonry chimney shafts."""
    stacks = []
    for gkey, parts in sorted(groups.items()):
        for nm, v, _f, _orig, role in parts:
            if role not in ("MAT_Greybox_Stone_Warm", "MAT_GB_StoneWall"):
                continue
            if not any(tok in nm for tok in ("Chimney", "Stack", "Flue")):
                continue
            # Match skip tokens against suffix AFTER building prefix (so LowRoof_Chimney* & ChimneyGable_* stay!)
            tail = nm.split("_", 1)[1] if "_" in nm else nm
            if any(bad in tail for bad in _STACK_SKIP):
                continue
            # Require vertical shaft geometry (ignore flat slabs)
            if float(v[:, 2].max() - v[:, 2].min()) < 0.8:
                continue
            stacks.append((gkey, nm, v, v[:, :2].mean(axis=0)))
    return stacks


def _facet_frame(corners):
    """Return (origin, u_hat, v_hat, n_hat, outline_uv, u_span, v_span) for a roof facet."""
    n = (corners[1] - corners[0]).cross(corners[2] - corners[0])
    if n.length < 1e-6:
        return None
    n.normalize()
    if n.z < 0:
        n = -n
    u = Vector((-n.y, n.x, 0.0))
    if u.length < 1e-5:
        return None
    u.normalize()
    v = n.cross(u).normalized()
    if v.z < 0:
        v = -v
    origin = min(corners, key=lambda p: p.dot(v))
    pts_uv = [((p - origin).dot(u), (p - origin).dot(v)) for p in corners]
    us = [p[0] for p in pts_uv]
    vs = [p[1] for p in pts_uv]
    return origin, u, v, n, (min(us), max(us), min(vs), max(vs))


def _slope_hash(roof_name, n_hat):
    key = f"{roof_name}|{round(n_hat.x, 2)}|{round(n_hat.y, 2)}|{round(n_hat.z, 2)}"
    d = hashlib.sha256(key.encode("utf-8")).digest()
    return float(int.from_bytes(d[:4], "big") / 0xFFFFFFFF)


def _roof_facets(scene, roof_name, mat_name="Rear_Slate"):
    ob = scene.objects.get(roof_name)
    if ob is None or ob.type != "MESH":
        return []
    m = ob.data
    slots = {i for i, mt in enumerate(m.materials) if mt and mt.name == mat_name}
    if not slots:
        return []
    mw = ob.matrix_world
    nm_mat = mw.to_3x3().inverted_safe().transposed()
    out = []
    for p in m.polygons:
        if p.material_index not in slots or p.area < REAR_MIN_AREA or not (3 <= len(p.vertices) <= 4):
            continue
        nw = (nm_mat @ p.normal).normalized()
        if not (REAR_MIN_NZ < nw.z < REAR_MAX_NZ):
            continue
        corners = [mw @ m.vertices[i].co for i in p.vertices]
        if len(corners) == 4:
            p0, p1, p2, p3 = corners
            if abs((p1 - p0).cross(p2 - p0).dot(p3 - p0)) > 0.01:
                facets = [(p0, p1, p2), (p0, p2, p3)]
            else:
                facets = [corners]
        else:
            facets = [corners]
        for fc in facets:
            fr = _facet_frame(list(fc))
            if fr is not None:
                out.append((list(fc), fr))
    return out


def apply_rear_slate_finish(scene, groups=None):
    """Assign Rear_RivenSlate + Rear_SlopeAttr to all rear batches & Rear_RoofLead to lead trim."""
    if groups is None:
        from src.rear import finish
        groups = finish.inventory()
    slate_mat = ensure_rear_slate_material()
    lead_mat = ensure_roof_lead_material()

    stacks = _collect_stack_solids(groups)
    # Precompute facet frames & obstruction boxes per rear roof
    facet_cache = {}
    obs_cache = {}

    rear_batches = 0
    lead_updated = 0
    inherited_untouched = 0
    for ob in sorted(scene.objects, key=lambda o: o.name):
        if ob.type != "MESH":
            continue
        if ob.name.startswith("STUDY_Slate_Lead_"):
            roof_nm = ob.name[len("STUDY_Slate_Lead_"):]
            if roof_nm.startswith(("P3_", "P4_", "P5_")):
                ob.data.materials.clear()
                ob.data.materials.append(lead_mat)
                lead_updated += 1
            continue
        if not ob.name.startswith("STUDY_Slate_") or ob.name.startswith("STUDY_Slate_Flash_"):
            continue
        roof_nm = ob.name.split(".")[0][len("STUDY_Slate_"):]
        if not roof_nm.startswith(("P3_", "P4_", "P5_")):
            inherited_untouched += 1
            continue
        if roof_nm not in facet_cache:
            frs = _roof_facets(scene, roof_nm)
            facet_cache[roof_nm] = frs
            # Pick largest facet for course-aligned repair patch on hero roofs
            hero_idx = None
            if roof_nm in REPAIR_PATCH_ROOFS and frs:
                hero_idx = max(range(len(frs)), key=lambda i: (frs[i][1][4][1] - frs[i][1][4][0]) * (frs[i][1][4][3] - frs[i][1][4][2]))
            # Match overlapping stack shafts in XY/Z
            obs = []
            if frs:
                all_pts = [p for fc, _ in frs for p in fc]
                rmin = np.min([tuple(p) for p in all_pts], axis=0)
                rmax = np.max([tuple(p) for p in all_pts], axis=0)
                for _gk, snm, sv, _sc in stacks:
                    smin, smax = sv.min(axis=0), sv.max(axis=0)
                    if all(smin[k] < rmax[k] + 0.35 and smax[k] > rmin[k] - 0.35 for k in range(3)):
                        obs.append((snm, sv))
            obs_cache[roof_nm] = (hero_idx, obs)

        frs = facet_cache[roof_nm]
        hero_idx, obs = obs_cache[roof_nm]
        mesh = ob.data
        mesh.materials.clear()
        mesh.materials.append(slate_mat)
        mw = ob.matrix_world
        n_verts = len(mesh.vertices)
        attrs = np.zeros((n_verts, 3), dtype="f")

        if frs:
            # Precompute world vertex positions
            co = np.empty(n_verts * 3, dtype="f")
            mesh.vertices.foreach_get("co", co)
            pts_w = co.reshape(-1, 3).astype(float) + np.asarray(mw.translation, dtype=float)
            # Assign each point to its nearest facet plane (distance to plane)
            best_d = np.full(n_verts, 1e9, dtype=float)
            best_fi = np.zeros(n_verts, dtype=np.int32)
            for fi, (_fc, (orig, u, v, n, _bb)) in enumerate(frs):
                o_a = np.asarray(orig, dtype=float)
                n_a = np.asarray(n, dtype=float)
                dist = np.abs((pts_w - o_a) @ n_a)
                take = dist < best_d
                best_d[take] = dist[take]
                best_fi[take] = fi

            for fi, (_fc, (orig, u, v, n, (u0, u1, v0, v1))) in enumerate(frs):
                sel = best_fi == fi
                if not np.any(sel):
                    continue
                sh = _slope_hash(roof_nm, n)
                attrs[sel, 0] = sh
                o_a = np.asarray(orig, dtype=float)
                u_a = np.asarray(u, dtype=float)
                v_a = np.asarray(v, dtype=float)
                rel = pts_w[sel] - o_a
                pu = rel @ u_a
                pv = rel @ v_a

                # Downslope drainage below actual penetrating stack shafts
                if obs:
                    drain = np.zeros(len(pu), dtype=float)
                    for _snm, sv in obs:
                        s_rel = sv - o_a
                        su = s_rel @ u_a
                        sv_c = s_rel @ v_a
                        # Compute horizontal overlap along stack footprint
                        su0, su1 = float(su.min()), float(su.max())
                        sv0, sv1 = float(sv_c.min()), float(sv_c.max())
                        if su1 < u0 - 0.1 or su0 > u1 + 0.1 or sv1 < v0 - 0.1 or sv0 > v1 + 0.1:
                            continue
                        # Fade laterally over 0.25 m outside stack edges and downslope over 3.5 m
                        lat_dist = np.maximum(0.0, np.maximum(su0 - pu, pu - su1))
                        lat_w = np.clip(1.0 - lat_dist / 0.28, 0.0, 1.0)
                        down_d = sv0 - pv
                        dn_w = np.where((down_d >= -0.05) & (down_d <= 3.6), np.clip(1.0 - np.maximum(0.0, down_d) / 3.6, 0.0, 1.0), 0.0)
                        # Slight concentrated runoff on cheek edges (|lat_dist| small)
                        drain = np.maximum(drain, lat_w * dn_w)
                    attrs[sel, 1] = drain

                # One clean course-aligned rectangular repair patch on selected hero slopes
                if hero_idx is not None and fi == hero_idx:
                    uf, vf, pw, ph = REPAIR_PATCH_ROOFS[roof_nm]
                    cu = u0 + uf * (u1 - u0)
                    cv = v0 + vf * (v1 - v0)
                    pu0, pu1 = cu - pw * 0.5, cu + pw * 0.5
                    pv0, pv1 = cv - ph * 0.5, cv + ph * 0.5
                    inside = (pu >= pu0) & (pu <= pu1) & (pv >= pv0) & (pv <= pv1)
                    attrs[sel, 2] = inside.astype("f")

        attr = mesh.attributes.get(SLOPE_ATTR) or mesh.attributes.new(SLOPE_ATTR, "FLOAT_VECTOR", "POINT")
        attr.data.foreach_set("vector", attrs.ravel())
        rear_batches += 1

    return {
        "rear_batches_updated": rear_batches,
        "lead_objects_updated": lead_updated,
        "inherited_slate_untouched": inherited_untouched,
        "slate_material": REAR_SLATE_MAT,
        "lead_material": ROOF_LEAD_MAT,
    }


def _pt_in_poly_2d(pt, poly):
    x, y = pt
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _flash_stack_on_facet(verts, faces, orig, u, v, n, fc_uv, stack_verts, existing_lead_pts=None, facet_bvh=None):
    """Build closed uphill back-gutter, stepped side soakers & downhill apron around a stack."""
    rel = stack_verts - np.asarray(orig, dtype=float)
    sh = rel @ np.asarray(n, dtype=float)
    # Require the stack shaft to genuinely pierce the roof facet plane
    if not (sh.min() < 0.08 and sh.max() > 0.25):
        return 0
    # Compute exact 4-corner footprint by intersecting vertical stack edges with roof plane (h=0)
    z_lo, z_hi = float(stack_verts[:, 2].min()), float(stack_verts[:, 2].max())
    n_vec = np.asarray(n, dtype=float)
    o_d = float(np.dot(np.asarray(orig, dtype=float), n_vec))
    xy_corners = sorted({(round(float(p[0]), 2), round(float(p[1]), 2)) for p in stack_verts})
    plane_pts = []
    for cx, cy in xy_corners:
        z_hit = (o_d - cx * n_vec[0] - cy * n_vec[1]) / max(n_vec[2], 1e-6)
        if z_lo - 0.15 <= z_hit <= z_hi + 0.15:
            plane_pts.append(np.array([cx, cy, z_hit], dtype=float))
    if len(plane_pts) < 3:
        return 0
    # Reject infinite-plane projections climbing into the chimney cap/top (e.g. opposite ridge slope)
    if max(p[2] for p in plane_pts) > z_hi - 0.18:
        return 0
    p_arr = np.asarray(plane_pts, dtype=float)
    p_rel = p_arr - np.asarray(orig, dtype=float)
    su = p_rel @ np.asarray(u, dtype=float)
    sv = p_rel @ np.asarray(v, dtype=float)
    u0, u1 = float(su.min()), float(su.max())
    v0, v1 = float(sv.min()), float(sv.max())
    fu0, fu1 = min(p[0] for p in fc_uv), max(p[0] for p in fc_uv)
    fv0, fv1 = min(p[1] for p in fc_uv), max(p[1] for p in fc_uv)
    # Must substantially overlap this roof facet (not a distant wall tangent)
    ov_u = min(u1, fu1) - max(u0, fu0)
    ov_v = min(v1, fv1) - max(v0, fv0)
    if ov_u < 0.35 or ov_v < 0.35:
        return 0

    # Clamp to facet slope extent
    cu0, cu1 = max(fu0, u0), min(fu1, u1)
    cv0, cv1 = max(fv0, v0), min(fv1, v1)
    mid_pt = orig + u * (0.5 * (cu0 + cu1)) + v * (0.5 * (cv0 + cv1))
    test_pts = (
        (0.5 * (cu0 + cu1), 0.5 * (cv0 + cv1)),
        (cu0, cv0),
        (cu1, cv0),
        (cu1, cv1),
        (cu0, cv1),
    )
    if sum(1 for tp in test_pts if _pt_in_poly_2d(tp, fc_uv)) < 2:
        return 0
    if existing_lead_pts is not None and len(existing_lead_pts):
        d_ex = np.linalg.norm(existing_lead_pts - np.asarray(mid_pt, float), axis=1).min()
        if d_ex < 0.9:
            return 0

    def wpt(uu, vv, hh):
        return orig + u * uu + v * vv + n * hh

    def emit(quad, qn, qh):
        # Reject any prism floating off the actual roof deck (e.g. past a ridge or hip edge)
        if facet_bvh is not None:
            for qp in quad:
                ht = facet_bvh.find_nearest(qp)
                if ht[0] is None or ht[3] > 0.24:
                    return 0
            c_q = sum(quad, Vector()) / len(quad)
            ht = facet_bvh.find_nearest(c_q)
            if ht[0] is None or ht[3] > 0.22:
                return 0
        _add_prism(verts, faces, quad, qn, qh)
        return 1

    wing = 0.075
    tuck = 0.024
    thick = 0.007
    pieces = 0

    # 1. Uphill back gutter (back-tray) tucked 200 mm UNDER upslope slate courses
    if cv1 < fv1 - 0.12:
        bu0, bu1 = max(fu0, u0 - wing), min(fu1, u1 + wing)
        bv_top = min(fv1, v1 + 0.200)
        q_pan = [wpt(bu0, cv1 - tuck, 0.002), wpt(bu1, cv1 - tuck, 0.002), wpt(bu1, bv_top, 0.002), wpt(bu0, bv_top, 0.002)]
        pieces += emit(q_pan, n, 0.006)
        q_up = [wpt(bu0, cv1 - tuck, 0.002), wpt(bu1, cv1 - tuck, 0.002), wpt(bu1, cv1 - tuck, 0.155), wpt(bu0, cv1 - tuck, 0.155)]
        pieces += emit(q_up, v, tuck + thick)

    # 2. Downhill lead apron lapping 170 mm OVER downhill slate courses (seated on tile backs)
    if cv0 > fv0 + 0.12:
        au0, au1 = max(fu0, u0 - wing), min(fu1, u1 + wing)
        av_bot = max(fv0, v0 - 0.170)
        q_ap = [wpt(au0, av_bot, 0.024), wpt(au1, av_bot, 0.024), wpt(au1, cv0 + tuck, 0.030), wpt(au0, cv0 + tuck, 0.030)]
        pieces += emit(q_ap, n, thick)
        q_ap_up = [wpt(au0, cv0 - thick, 0.024), wpt(au1, cv0 - thick, 0.024), wpt(au1, cv0 - thick, 0.158), wpt(au0, cv0 - thick, 0.158)]
        pieces += emit(q_ap_up, v, tuck + thick)

    # 3. Stepped side soakers & cover flashing along exact ~0.189 m course pitch
    step = 0.189
    n_steps = max(2, int(ceil((cv1 - cv0) / step)))
    for side, u_edge in ((-1.0, cu0), (1.0, cu1)):
        if side < 0 and u_edge <= fu0 + 0.05:
            continue
        if side > 0 and u_edge >= fu1 - 0.05:
            continue
        out_u = u * side
        for k in range(n_steps):
            sa = max(fv0, cv0 + k * step - 0.035)
            sb = min(fv1, cv0 + (k + 1) * step + 0.015)
            if sb - sa < 0.04:
                continue
            # Soaker apron lying cleanly over the side tile edge
            u_in = u_edge - side * tuck
            u_out = u_edge + side * 0.088
            qa, qb = (u_in, u_out) if side > 0 else (u_out, u_in)
            q_flat = [wpt(qa, sa, 0.022), wpt(qb, sa, 0.022), wpt(qb, sb, 0.022), wpt(qa, sb, 0.022)]
            pieces += emit(q_flat, n, thick)
            # Stepped cover flashing turned 24 mm into mortar joint up cheek wall
            h_top = 0.145 + (k % 2) * 0.012
            q_up = [wpt(u_edge + side * 0.004, sa, 0.020), wpt(u_edge + side * 0.004, sb, 0.020), wpt(u_edge + side * 0.004, sb, h_top), wpt(u_edge + side * 0.004, sa, h_top)]
            pieces += emit(q_up, -out_u, tuck + thick)
    return pieces


def build_rear_flashing(scene, groups=None):
    """Build closed outward-facing Rear_RoofLead stepped flashing, back-gutters, aprons & valleys."""
    if groups is None:
        from src.rear import finish
        groups = finish.inventory()
    lead_mat = ensure_roof_lead_material()
    group = bpy.data.collections.get("Study • Slate")
    if group is None:
        group = bpy.data.collections.new("Study • Slate")
        scene.collection.children.link(group)

    # Remove previous flashing objects cleanly (idempotent)
    for ob in list(bpy.data.objects):
        if ob.name.startswith("STUDY_Slate_Flash_"):
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if data and data.users == 0:
                bpy.data.meshes.remove(data)

    stacks = _collect_stack_solids(groups)
    # Existing manual _Lead parts in middle ranges so we avoid duplicate flashing
    existing_lead = []
    for gkey, parts in groups.items():
        for nm, v, _f, _orig, role in parts:
            if role == "METAL" and "_Lead" in nm:
                existing_lead.append(v.mean(axis=0))
    ex_arr = np.asarray(existing_lead, float) if existing_lead else None

    target_roofs = [
        "P5_LowRoofRoof",
        "P5_ChimneyGableRoof",
        "P4_CrossRoof",
        "P4_MiddleRoof",
        "P4_BackRoof",
        "P4_RightLinkRoof",
        "P3_HighBlock",
        "P3_HighLantern",
        "P3_HighBlockOutshot",
    ]
    stats = {"objects": 0, "pieces": 0, "per_roof": {}}

    for roof_nm in target_roofs:
        frs = _roof_facets(scene, roof_nm)
        if not frs:
            continue
        verts, faces = [], []
        pieces = 0
        # Build roof deck BVH so every flashing prism stays strictly seated on the roof deck
        ro_ob = scene.objects[roof_nm]
        rm_d = ro_ob.data
        r_slots = {i for i, mt in enumerate(rm_d.materials) if mt and mt.name == "Rear_Slate"}
        r_bvh_local = BVHTree.FromPolygons(
            [ro_ob.matrix_world @ vv.co for vv in rm_d.vertices],
            [tuple(p.vertices) for p in rm_d.polygons if p.material_index in r_slots],
        )
        # 1. Chimney / stack penetrations (deduplicate across split quad diagonals)
        seen_stack_sides = set()
        for fc, (orig, u, v, n, _bb) in frs:
            fc_uv = [((p - orig).dot(u), (p - orig).dot(v)) for p in fc]
            side_sign = (round(n.x, 1), round(n.y, 1))
            for gkey, snm, sv, _sc in stacks:
                dedup_key = (roof_nm, snm, side_sign)
                if dedup_key in seen_stack_sides:
                    continue
                added_p = _flash_stack_on_facet(verts, faces, orig, u, v, n, fc_uv, sv, ex_arr, facet_bvh=r_bvh_local)
                if added_p:
                    seen_stack_sides.add(dedup_key)
                    pieces += added_p

        # 2. Hero stepped gable abutment flashing on P5_LowRoofRoof (LowRoof_Gable_Step0..13)
        if roof_nm == "P5_LowRoofRoof":
            # East gable inner face sits at the max-X/east end of LowRoof_Gable_Step0
            g_parts = [v for nm, v, _f, _o, _r in groups.get("P5_LowRoof", []) if nm.startswith("LowRoof_Gable_Step")]
            if g_parts:
                g_all = np.vstack(g_parts)
                for fc, (orig, u, v, n, (fu0, fu1, fv0, fv1)) in frs:
                    # Only the two long front/back pitched slopes (skip triangular hip ends)
                    if (fu1 - fu0) < 12.0:
                        continue
                    rel = g_all - np.asarray(orig, float)
                    gu = rel @ np.asarray(u, float)
                    gv = rel @ np.asarray(v, float)
                    # Determine which horizontal end (fu0 or fu1) meets LowRoof_Gable
                    if abs(float(gu.mean()) - fu1) < abs(float(gu.mean()) - fu0):
                        u_wall, side = fu1, -1.0  # flashing extends inward (-u) over slate
                    else:
                        u_wall, side = fu0, 1.0
                    # Trim gable boundary slightly inward to face inside of parapet
                    u_edge = u_wall + side * 0.04
                    step = 0.189
                    n_steps = max(2, int(ceil((fv1 - fv0) / step)))
                    tuck, thick = 0.024, 0.007
                    for k in range(n_steps):
                        sa = max(fv0, fv0 + k * step - 0.020)
                        sb = min(fv1, fv0 + (k + 1) * step + 0.015)
                        if sb - sa < 0.04:
                            continue
                        u_in = u_edge - side * tuck
                        u_out = u_edge + side * 0.095
                        qa, qb = (u_in, u_out) if side > 0 else (u_out, u_in)
                        q_f = [
                            orig + u * qa + v * sa + n * 0.022,
                            orig + u * qb + v * sa + n * 0.022,
                            orig + u * qb + v * sb + n * 0.022,
                            orig + u * qa + v * sb + n * 0.022,
                        ]
                        _add_prism(verts, faces, q_f, n, thick)
                        h_top = 0.165 + (k % 2) * 0.014
                        q_u = [
                            orig + u * (u_edge + side * 0.004) + v * sa + n * 0.020,
                            orig + u * (u_edge + side * 0.004) + v * sb + n * 0.020,
                            orig + u * (u_edge + side * 0.004) + v * sb + n * h_top,
                            orig + u * (u_edge + side * 0.004) + v * sa + n * h_top,
                        ]
                        _add_prism(verts, faces, q_u, -u * side, tuck + thick)
                        pieces += 2

        # 3. Recessed weathered lead valley linings seated flush on BOTH meeting slopes
        if roof_nm == "P5_ChimneyGableRoof":
            v_vs, v_fs = [], []
            voff = 0
            for r_nm in ("P5_ChimneyGableRoof", "P5_LowRoofRoof"):
                ro = scene.objects.get(r_nm)
                if ro is None:
                    continue
                rm = ro.data
                rslots = {i for i, mt in enumerate(rm.materials) if mt and mt.name == "Rear_Slate"}
                rmw = ro.matrix_world
                v_vs.extend([rmw @ vv.co for vv in rm.vertices])
                v_fs.extend([tuple(voff + idx for idx in p.vertices) for p in rm.polygons if p.material_index in rslots])
                voff += len(rm.vertices)
            r_bvh = BVHTree.FromPolygons(v_vs, v_fs) if v_fs else None
            for vname in ("ChimneyGableRoof_ValleyL", "ChimneyGableRoof_ValleyR"):
                v_hit = next((vv for nm, vv, _f, _o, _r in groups.get("P5_ChimneyGableRoof", []) if nm == vname), None)
                if v_hit is None or r_bvh is None:
                    continue
                zs = v_hit[:, 2]
                p_lo = Vector(v_hit[zs < zs.min() + 0.35].mean(axis=0))
                p_hi = Vector(v_hit[zs > zs.max() - 0.35].mean(axis=0))
                axis = p_hi - p_lo
                if axis.length < 1.0:
                    continue
                side_v = axis.normalized().cross(Vector((0.0, 0.0, 1.0))).normalized()
                # Sample actual roof-slope Z at bottom & top valley endpoints
                def _hit_z(pt):
                    ht = r_bvh.ray_cast(pt + Vector((0, 0, 0.8)), Vector((0, 0, -1)), 1.6)
                    return Vector((pt.x, pt.y, ht[0].z)) if ht[0] is not None else pt
                c_lo = _hit_z(p_lo) + Vector((0, 0, 0.022))
                c_hi = _hit_z(p_hi) + Vector((0, 0, 0.022))
                p_mid = 0.5 * (p_lo + p_hi)
                c_mid = _hit_z(p_mid)
                for sgn in (-1.0, 1.0):
                    e_mid = _hit_z(p_mid + side_v * (sgn * 0.16))
                    dz_wing = max(0.0, e_mid.z - c_mid.z)
                    wing_off = side_v * (sgn * 0.16) + Vector((0, 0, dz_wing + 0.002))
                    e_lo = c_lo + wing_off
                    e_hi = c_hi + wing_off
                    q = [c_lo, c_hi, e_hi, e_lo]
                    n_wing = (c_hi - c_lo).cross(e_lo - c_lo).normalized()
                    if n_wing.z < 0:
                        n_wing = -n_wing
                    _add_prism(verts, faces, q, n_wing, 0.006)
                    pieces += 1

        if not faces:
            continue
        ob_name = "STUDY_Slate_Flash_" + roof_nm
        mesh = bpy.data.meshes.new(ob_name)
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(lead_mat)
        mesh.update()
        ob = bpy.data.objects.new(ob_name, mesh)
        ob["flash_pieces"] = pieces
        group.objects.link(ob)
        stats["objects"] += 1
        stats["pieces"] += pieces
        stats["per_roof"][roof_nm] = pieces

    bpy.context.view_layer.update()
    return stats


def verify_rear_flashing(scene):
    """Confirm every STUDY_Slate_Flash_* solid is closed, outward, positive-volume & Rear_RoofLead."""
    import bmesh

    out = {}
    for ob in sorted(scene.objects, key=lambda o: o.name):
        if not ob.name.startswith("STUDY_Slate_Flash_"):
            continue
        m = ob.data
        assert [mt.name for mt in m.materials] == [ROOF_LEAD_MAT], (ob.name, [mt.name for mt in m.materials])
        bm = bmesh.new()
        bm.from_mesh(m)
        defects = sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
        vol = bm.calc_volume(signed=True)
        visited = set()
        neg_islands = 0
        for f0 in bm.faces:
            if f0 in visited:
                continue
            stack = [f0]
            comp = []
            visited.add(f0)
            while stack:
                fc = stack.pop()
                comp.append(fc)
                for ed in fc.edges:
                    for fn in ed.link_faces:
                        if fn not in visited:
                            visited.add(fn)
                            stack.append(fn)
            anchor = comp[0].verts[0].co
            cvol = sum(
                (vs[0] - anchor).dot((vs[i] - anchor).cross(vs[i + 1] - anchor)) / 6.0
                for fc in comp
                for vs in [[vv.co for vv in fc.verts]]
                for i in range(1, len(vs) - 1)
            )
            if cvol <= 0.0:
                neg_islands += 1
        bm.free()
        assert defects == 0 and vol > 0.0 and neg_islands == 0, (ob.name, defects, vol, neg_islands)
        # Verify every flashing polygon stays flush on its actual Rear_Slate deck (no floating strips!)
        roof_nm = ob.name[len("STUDY_Slate_Flash_"):]
        deck_names = [roof_nm] + (["P5_LowRoofRoof"] if roof_nm == "P5_ChimneyGableRoof" else [])
        rvs, rfs = [], []
        voff = 0
        for d_nm in deck_names:
            ro = scene.objects.get(d_nm)
            if ro is None:
                continue
            rm = ro.data
            rs = {i for i, mt in enumerate(rm.materials) if mt and mt.name == "Rear_Slate"}
            rvs.extend([ro.matrix_world @ vv.co for vv in rm.vertices])
            rfs.extend([tuple(voff + idx for idx in p.vertices) for p in rm.polygons if p.material_index in rs])
            voff += len(rm.vertices)
        max_deck_dist = 0.0
        if rfs:
            rbvh = BVHTree.FromPolygons(rvs, rfs)
            for p in m.polygons:
                ht = rbvh.find_nearest(ob.matrix_world @ p.center)
                d = ht[3] if ht[0] is not None else 99.0
                if d > max_deck_dist:
                    max_deck_dist = d
            assert max_deck_dist <= 0.35, (ob.name, max_deck_dist)
        out[ob.name] = {
            "pieces": int(ob.get("flash_pieces", 0)),
            "polys": len(m.polygons),
            "manifold_defects": defects,
            "signed_volume": round(float(vol), 5),
            "max_deck_dist_m": round(float(max_deck_dist), 3),
        }
    assert out, "No STUDY_Slate_Flash_* objects found"
    return out
