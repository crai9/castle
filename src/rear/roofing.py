"""Lay original study slates only on the replacement rear roofs."""

from types import SimpleNamespace

import bpy
from study import roofing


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
    from mathutils.bvhtree import BVHTree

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
