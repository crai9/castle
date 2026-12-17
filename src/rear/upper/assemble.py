"""Shared mesh assembly, plateau cuts and foundation probe helpers."""

import bpy
import json
import numpy as np
from .common import MAT_WALL

BUCKET_RULES = [
    ("HighRidge", "P3_HighRidge"),
    ("HighLeftRidge", "P3_HighLeftRidge"),
    ("GardenArcadeRear", "P3_GardenArcadeRear"),
    ("HighRange", "P3_HighRange"),
    ("HighLanternCap", "P3_HighLanternCap"),
    ("HighLantern", "P3_HighLantern"),
    ("HighConeCap", "P3_HighConeCap"),
    ("HighCone", "P3_HighCone"),
    ("HighFarPeakCap", "P3_HighFarPeakCap"),
    ("HighFarPeak", "P3_HighFarPeak"),
    ("HighNeedleCap", "P3_HighNeedleCap"),
    ("HighNeedle", "P3_HighNeedle"),
    ("HighBlock_Outshot", "P3_HighBlockOutshot"),
    ("HighBlock_CragTurret", "P3_HighBlockOutshot"),
    ("HighBlock", "P3_HighBlock"),
    ("RockSlabShoulder", "P3_RockSlabShoulder"),
    ("RockHill", "P3_RockHill"),
    ("RockCrag", "P3_RockCrags"),
    ("RockUpperBend", "P3_RockUpperBend"),
    ("RockStepFoot", "P3_RockStepFoot"),
    ("TerraceSteps", "P3_TerraceSteps"),
    ("UpperLanding", "P3_UpperLanding"),
    ("Intermediate", "P3_IntermediateCourtyard"),
    ("NWLanding", "P3_NWLanding"),
    ("NWApron", "P3_NWLanding"),
    ("Retaining", "P3_RetainingWalls"),
    ("Ctx_Rock", "P3_Ctx_Rock"),
    ("Ctx_ApproachRoad", "P3_Ctx_ApproachRoad"),
    ("Ctx_LowerSteps", "P3_Ctx_LowerSteps"),
    ("Ctx_LowerShelf", "P3_Ctx_LowerShelf"),
    ("Ctx_LowerRetaining", "P3_Ctx_LowerRetaining"),
]


def _bucket_name(part_name):
    for prefix, bucket in BUCKET_RULES:
        if part_name.startswith(prefix):
            return bucket
    return "P3_" + part_name


def write_json(path, record):
    path.write_text(
        json.dumps(record, indent=2, default=lambda a: np.asarray(a).round(5).tolist())
        + "\n"
    )


def _apply_altB_cuts(scene):
    """Apply Alternative B's plateau slab cut (-14 m) and arcade footing cut (+65 m)."""
    slab = scene.objects["STR_CampusPlateauSlabs"]
    wall = [
        p
        for p in slab.data.polygons
        if all(
            abs((slab.matrix_world @ slab.data.vertices[i].co).y - 66.0) < 0.001
            for i in p.vertices
        )
        and (slab.matrix_world @ p.center).x > 0
    ]
    ids = {i for p in wall for i in p.vertices}
    assert len(ids) == 4, f"Expected 4 northern slab vertices, found {len(ids)}"
    for i in ids:
        slab.data.vertices[i].co.y -= 14.0
    slab.data.update()

    arcade = scene.objects["STUDY_Range_GardenArcade"]
    foot = [v for v in arcade.data.vertices if (arcade.matrix_world @ v.co).z < 0.0]
    assert len(foot) == 68, (
        f"Expected 68 deep arcade footing vertices, found {len(foot)}"
    )
    for v in foot:
        v.co.z += 65.0
    arcade.data.update()


def _create_merged_object(name, items, collection):
    """Build one multi-material Blender mesh object from a list of (v, faces, mat_name)."""
    verts = []
    faces = []
    face_mats = []
    mat_slots = []
    mat_index = {}

    offset = 0
    for v, f, mat_name in items:
        if mat_name not in mat_index:
            mat_index[mat_name] = len(mat_slots)
            mat_slots.append(mat_name)
        m_idx = mat_index[mat_name]
        verts.extend(v.tolist())
        for poly in f:
            faces.append(tuple(i + offset for i in poly))
            face_mats.append(m_idx)
        offset += len(v)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for mat_name in mat_slots:
        mat = bpy.data.materials.get(mat_name) or bpy.data.materials.get(MAT_WALL)
        mesh.materials.append(mat)
    for poly, m_idx in zip(mesh.polygons, face_mats):
        poly.material_index = m_idx
    mesh.update()
    assert not mesh.validate(), f"Mesh validation failed on {name}"
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def _poly_dist(p, q):
    def d1(a_, b_):
        edge = np.roll(b_, 1, axis=0) - b_
        t = np.sum((a_[:, None] - b_) * edge, axis=-1) / np.sum(edge * edge, axis=-1)
        return float(
            np.linalg.norm(
                a_[:, None] - b_ - edge * t.clip(0, 1)[:, :, None], axis=-1
            ).min()
        )

    return min(d1(p, q), d1(q, p))
