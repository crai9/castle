"""Section 8 opt-in atmospheric depth & daylight study module.

Leaves src/study/build.py default above/below rigs completely untouched.
All rig variants are applied only in separate study scenes under build/atmos/:
- C0 (control): exact default `below` overcast rig & uniform STUDY_ValleyAir.
- T1 (t1_dir_sky): single variable — directional overcast-break cross-light + cool soft fill.
- T2 (t2_valley_air): second variable — expanded height-stratified STUDY_ValleyAir +
  reconciled Outer valley/woodland aerial emission ramp (550..1950 m, 0.78x).
"""

import math

import bpy
import numpy as np

from study import build
from greybox.build_greybox import _sun_rotation_from_az_el


def _set_air_box(scene, x0, x1, y0, y1, z0, z1):
    air = scene.objects["STUDY_ValleyAir"]
    mesh = air.data
    verts = [
        (x, y, z)
        for z in (z0, z1)
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    ]
    assert len(mesh.vertices) == 8
    for v, co in zip(mesh.vertices, verts):
        v.co = co
    mesh.update()
    return air


def _set_uniform_air(air, density, aniso, color):
    mat = air.active_material
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    vol = tree.nodes.new("ShaderNodeVolumeScatter")
    vol.name = "Moisture"
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = aniso
    vol.inputs["Color"].default_value = (*color, 1.0)
    tree.links.new(vol.outputs[0], out.inputs["Volume"])
    mat.cycles.volume_sampling = "DISTANCE"


def _set_stratified_air(air, z_lo=20.0, z_hi=165.0, z_cut=240.0, d_lo=0.00046, d_hi=0.00005, aniso=0.34, color=(0.77, 0.86, 0.97)):
    """World-Z stratified valley mist increasing optical path length in the valley basin."""
    mat = air.active_material
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    vol = tree.nodes.new("ShaderNodeVolumeScatter")
    vol.name = "Moisture"
    vol.inputs["Anisotropy"].default_value = aniso
    vol.inputs["Color"].default_value = (*color, 1.0)

    geo = tree.nodes.new("ShaderNodeNewGeometry")
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(geo.outputs["Position"], sep.inputs["Vector"])

    # Main valley-to-plateau ramp (clamped smoothstep-like linear ramp)
    mr = tree.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.clamp = True
    mr.inputs["From Min"].default_value = z_lo
    mr.inputs["From Max"].default_value = z_hi
    mr.inputs["To Min"].default_value = d_lo
    mr.inputs["To Max"].default_value = d_hi
    tree.links.new(sep.outputs["Z"], mr.inputs["Value"])

    # Taper remaining haze smoothly to 0.0 above z_cut so upper sky & far peaks stay crisp
    cut = tree.nodes.new("ShaderNodeMapRange")
    cut.interpolation_type = "SMOOTHSTEP"
    cut.clamp = True
    cut.inputs["From Min"].default_value = z_hi
    cut.inputs["From Max"].default_value = z_cut
    cut.inputs["To Min"].default_value = 1.0
    cut.inputs["To Max"].default_value = 0.0
    tree.links.new(sep.outputs["Z"], cut.inputs["Value"])

    mul = tree.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    tree.links.new(mr.outputs["Result"], mul.inputs[0])
    tree.links.new(cut.outputs["Result"], mul.inputs[1])

    tree.links.new(mul.outputs["Value"], vol.inputs["Density"])
    tree.links.new(vol.outputs[0], out.inputs["Volume"])
    mat.cycles.volume_sampling = "DISTANCE"


def _tune_outer_emission(from_min=550.0, from_max=1950.0, strength_scale=0.78):
    """Reconcile distant Outer valley / woodland camera-ray emission ramp with expanded air box."""
    changed = {}
    for mname in ("Study • Outer valley", "Study • Outer woodland"):
        mat = bpy.data.materials.get(mname)
        if mat is None:
            continue
        tree = mat.node_tree
        # Find the CameraData -> MapRange feeding Emission Color/Strength
        cam_node = next((n for n in tree.nodes if n.type == "CAMERA"), None)
        if cam_node is None:
            continue
        for lk in cam_node.outputs["View Distance"].links:
            if lk.to_node.type == "MAP_RANGE":
                mr = lk.to_node
                mr.inputs["From Min"].default_value = from_min
                mr.inputs["From Max"].default_value = from_max
                mr.inputs["To Min"].default_value = 0.0
                mr.inputs["To Max"].default_value = strength_scale
                changed[mname] = {"from_min": from_min, "from_max": from_max, "scale": strength_scale}
    return changed


def apply_control(scene):
    """C0: exact unchanged default `below` rig."""
    build.view(scene, "below", 1)
    _set_air_box(scene, -420, 360, -350, 390, -42, 205)
    _set_uniform_air(scene.objects["STUDY_ValleyAir"], 0.00032, 0.26, (0.84, 0.91, 1.0))
    _tune_outer_emission(350.0, 1780.0, 1.0)
    return record_rig(scene, "C0_control")


def apply_t1_dir_sky(scene):
    """T1: single variable — directional overcast-break cross-light + cool shadow fill."""
    apply_control(scene)
    key = bpy.data.objects["SUN_Key"]
    fill = bpy.data.objects["SUN_SoftFill"]
    key.rotation_euler = _sun_rotation_from_az_el(112.0, 34.0)
    key.data.angle = math.radians(16.0)
    key.data.energy = 3.4
    key.data.color = (1.0, 0.962, 0.895)

    fill.rotation_euler = _sun_rotation_from_az_el(294.0, 42.0)
    fill.data.angle = math.radians(65.0)
    fill.data.energy = 0.65
    fill.data.color = (0.76, 0.86, 1.0)

    bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[1].default_value = 0.88
    scene.view_settings.exposure = 0.02
    return record_rig(scene, "T1_dir_sky")


def apply_t2_valley_air(scene):
    """T2: second variable — expanded world-Z stratified valley air + reconciled far emission."""
    apply_t1_dir_sky(scene)
    air = _set_air_box(scene, -1100.0, 900.0, -1100.0, 900.0, -65.0, 360.0)
    _set_stratified_air(
        air,
        z_lo=20.0, z_hi=165.0, z_cut=240.0,
        d_lo=0.00046, d_hi=0.00005,
        aniso=0.34, color=(0.77, 0.86, 0.97),
    )
    _tune_outer_emission(550.0, 1950.0, 0.78)
    return record_rig(scene, "T2_daylight_alt")


def _euler_to_az_el(ob):
    from mathutils import Vector
    sun_to = -(ob.matrix_world.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
    el = math.degrees(math.asin(max(-1.0, min(1.0, float(sun_to.z)))))
    az = (math.degrees(math.atan2(float(sun_to.x), float(sun_to.y)))) % 360.0
    return round(az, 2), round(el, 2)


def record_rig(scene, label):
    key = bpy.data.objects["SUN_Key"]
    fill = bpy.data.objects["SUN_SoftFill"]
    air = scene.objects["STUDY_ValleyAir"]
    pts = np.array([air.matrix_world @ v.co for v in air.data.vertices])
    bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    outer = {}
    for mname in ("Study • Outer valley", "Study • Outer woodland"):
        mat = bpy.data.materials.get(mname)
        if mat:
            cam_n = next((n for n in mat.node_tree.nodes if n.type == "CAMERA"), None)
            if cam_n:
                for lk in cam_n.outputs["View Distance"].links:
                    if lk.to_node.type == "MAP_RANGE":
                        mr = lk.to_node
                        outer[mname] = {
                            "from_min": round(float(mr.inputs["From Min"].default_value), 1),
                            "from_max": round(float(mr.inputs["From Max"].default_value), 1),
                            "to_max": round(float(mr.inputs["To Max"].default_value), 3),
                        }
    vol_n = air.active_material.node_tree.nodes.get("Moisture")
    d_in = vol_n.inputs["Density"] if vol_n else None
    air_info = {
        "bounds_min": pts.min(axis=0).round(1).tolist(),
        "bounds_max": pts.max(axis=0).round(1).tolist(),
        "stratified": bool(d_in and d_in.is_linked),
        "uniform_density": round(float(d_in.default_value), 6) if (d_in and not d_in.is_linked) else None,
        "anisotropy": round(float(vol_n.inputs["Anisotropy"].default_value), 3) if vol_n else None,
        "color": [round(float(x), 3) for x in vol_n.inputs["Color"].default_value[:3]] if vol_n else None,
    }
    if d_in and d_in.is_linked:
        air_info["stratified_params"] = {
            "z_lo": 20.0, "z_hi": 165.0, "z_cut": 240.0,
            "d_lo": 0.00046, "d_hi": 0.00005,
        }
    k_az, k_el = _euler_to_az_el(key)
    f_az, f_el = _euler_to_az_el(fill)
    return {
        "label": label,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": round(float(scene.view_settings.exposure), 4),
        "world_bg_strength": round(float(bg.inputs[1].default_value), 3),
        "sun_key": {
            "az_deg": k_az, "el_deg": k_el,
            "angle_deg": round(math.degrees(key.data.angle), 2),
            "energy": round(float(key.data.energy), 3),
            "color": [round(float(x), 3) for x in key.data.color],
        },
        "sun_fill": {
            "az_deg": f_az, "el_deg": f_el,
            "angle_deg": round(math.degrees(fill.data.angle), 2),
            "energy": round(float(fill.data.energy), 3),
            "color": [round(float(x), 3) for x in fill.data.color],
        },
        "valley_air": air_info,
        "outer_emission": outer,
    }
