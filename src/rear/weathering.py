"""Rear stone exposure in metres and occupied leaded lights."""

from collections import Counter

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from study import surfaces
from src.rear.upper.common import MAT_CRAG, MAT_ROCK

EXPOSURE = "Rear_Exposure"


def _receivers(objects, materials, downward):
    """Collect just the rock surface or the soffits of projecting dressings."""
    vertices, faces = [], []
    for obj in objects:
        mesh = obj.data
        slots = {i for i, mat in enumerate(mesh.materials) if mat.name in materials}
        if not slots:
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in mesh.vertices)
        for face in mesh.polygons:
            if face.material_index not in slots:
                continue
            nz = (obj.matrix_world.to_3x3() @ face.normal).z
            if (downward and nz < -0.6) or (not downward and nz > 0.05):
                faces.append(tuple(offset + i for i in face.vertices))
    if not faces:
        raise ValueError(f"No exposure surfaces for {materials}")
    return BVHTree.FromPolygons(vertices, faces)


def _measure(obj, stone, rock, lips, counts):
    mesh = obj.data
    slots = {i for i, mat in enumerate(mesh.materials) if mat.name in stone}
    if not slots:
        return
    # X and Y are signed distances above local soil and below a drip.
    # Z opts in only the rear fabric, including the tops of projecting caps.
    values = np.zeros((len(mesh.loops), 3), dtype="f")
    for face in mesh.polygons:
        if face.material_index not in slots:
            continue
        counts["stone_faces"] += 1
        start = face.loop_start
        values[start : start + face.loop_total] = (10, 10, 1)
        normal = (obj.matrix_world.to_3x3() @ face.normal).normalized()
        if abs(normal.z) > 0.45:
            continue
        pts = [obj.matrix_world @ mesh.vertices[i].co for i in face.vertices]
        top = max(p.z for p in pts)
        base = min(p.z for p in pts)
        centre = obj.matrix_world @ face.center
        soil = drip = False
        for i, p in zip(face.loop_indices, pts):
            # Sample just inside the end of the run and outside the wall.
            q = p.lerp(centre, 0.015) + 0.055 * normal
            q.z = top + 0.05
            ground = rock.ray_cast(q, (0, 0, -1), top - base + 2.5)[0]
            if ground is not None:
                values[i, 0] = p.z - ground.z
                soil = True
            q.z = top - 0.035
            lip = lips.ray_cast(q, (0, 0, 1), 1.5)[0]
            if lip is not None:
                values[i, 1] = lip.z - p.z
                drip = True
        counts["rock_faces"] += int(soil)
        counts["drip_faces"] += int(drip)
    attr = mesh.attributes.get(EXPOSURE) or mesh.attributes.new(
        EXPOSURE, "FLOAT_VECTOR", "CORNER"
    )
    attr.data.foreach_set("vector", values.ravel())


def _source(node, socket):
    return node.inputs[socket].links[0].from_socket


# Upper limits of the pedestrian-facing wall bases in world metres.
# Fade into the approved upper ashlar over several beds at each location.
POINTING = {
    "P3_RetainingWalls": 69.0,
    "P4_LeftGable": 78.5,
    "P4_InnerCone": 77.5,
    "P5_Drum": 65.0,
    "P5_FrontWall": 64.0,
}


def _lime(g, pos, colour, rough):
    """Pick out recesses in the packed stone relief, retaining the exact S1 beds."""
    limit = g.node(
        "Attribute", -5, attribute_name="Rear_LimeTop", attribute_type="OBJECT"
    )
    split = g.node("SeparateXYZ", -5)
    g.link(split, 0, pos)
    depth = g.scalar("SUBTRACT", limit.outputs["Fac"], split.outputs["Z"])
    enabled = g.scalar(
        "MULTIPLY",
        g.spread(depth, 0, 2.7),
        g.scalar("GREATER_THAN", limit.outputs["Fac"], 0),
    )
    tile = next(
        n for n in g.tree.nodes
        if n.type == "TEX_IMAGE" and n.image and not n.image.name.endswith("_Meta")
    )
    recess = g.spread(tile.outputs["Alpha"], 0.375, 0.19)
    lime = g.noise(pos, 0.69, 5)
    sand = g.noise(pos, 65, 3, 0.66)
    chips = g.noise(pos, 13.7, 4, 0.7)
    # Leave pockets of old pointing among areas of granular lime mortar.
    repair = g.mix(g.spread(lime, 0.35, 0.64), (0.12,) * 3 + (1,), (0.73,) * 3 + (1,))
    joints = g.scalar("MULTIPLY", repair, recess)
    binder = g.mix(
        g.spread(sand, 0.30, 0.68), (0.056, 0.049, 0.037, 1), (0.237, 0.209, 0.161, 1)
    )
    tooth = g.mix(0.54, sand, chips)
    pore = g.spread(tooth, 0.29, 0.63)
    tint = g.mix(pore, (0.59, 0.58, 0.55, 1), (1.30, 1.28, 1.22, 1))
    stone = g.mix(1, colour, tint, mode="MULTIPLY")
    normal = _source(g.bsdf, "Normal")
    bump = g.bump(g.mix(recess, tooth, sand), 0.0045, 0.56)
    g.link(bump, "Normal", normal)
    g.link(bump, "Strength", g.scalar("MULTIPLY", enabled, 0.57))
    brushed = g.mix(joints, stone, binder)
    grit = g.mix(joints, rough, (0.92,) * 3 + (1,))
    return g.mix(enabled, colour, brushed), g.mix(enabled, rough, grit)


def _fine_relief(g, pos, colour, rough, meta_img, active, kind):
    """Sub-texel pores, per-stone chisel tooling, quarry variation and height-driven bump.

    Strictly gated by Rear_Exposure.Z (active) so inherited campus meshes remain unchanged.
    Uses exact companion *_Meta texture (R=stone mask, G=stone ID, B=height, A=quarry group).
    """
    uv = g.node("UVMap", -6, uv_map="Study_Metres")
    meta = g.node("TexImage", -5, image=meta_img, interpolation="Linear")
    g.link(meta, "Vector", uv.outputs["UV"])
    sep = g.node("SeparateColor", -4)
    g.link(sep, "Color", meta.outputs["Color"])
    stone_mask = sep.outputs[0]
    stone_id = sep.outputs[1]
    height_m = sep.outputs[2]
    quarry_grp = meta.outputs["Alpha"]
    mortar_mask = g.scalar("SUBTRACT", 1.0, stone_mask)

    # Offset world coordinates independently per stone so pores & chisel marks
    # never copy identically across mortar joints.
    id_shift = g.node("VectorMath", -5, operation="SCALE")
    g.link(id_shift, 0, (17.3, 29.1, 11.7))
    g.link(id_shift, "Scale", stone_id)
    p_stone = g.node("VectorMath", -4, operation="ADD")
    g.link(p_stone, 0, pos)
    g.link(p_stone, 1, id_shift.outputs[0])

    # Fine sub-texel limestone pores (~1-3 mm scale overcoming 4.7 mm/texel swatch)
    pore_hi = g.noise(p_stone.outputs[0], 85.0, 3, 0.68)
    pore_micro = g.noise(p_stone.outputs[0], 210.0, 2, 0.72)
    pores = g.mix(0.45, pore_hi, pore_micro)

    # Orthogonal chisel tooling direction blended per stone
    tool_a = g.noise(g.stretch(p_stone.outputs[0], (1.0, 1.0, 6.2)), 48.0, 2, 0.58)
    tool_b = g.noise(g.stretch(p_stone.outputs[0], (5.8, 5.8, 1.0)), 48.0, 2, 0.58)
    tool_sel = g.spread(stone_id, 0.30, 0.70)
    tooling = g.mix(tool_sel, tool_a, tool_b)

    # Broad quarry & repair tone separation (+-6%) modulated by low-freq world noise
    q_world = g.noise(pos, 0.35, 3, 0.55)
    q_val = g.mix(0.35, quarry_grp, q_world)
    q_tint = g.mix(g.spread(q_val, 0.15, 0.85), (0.94, 0.94, 0.95, 1), (1.06, 1.05, 1.02, 1))
    stone_col = g.mix(stone_mask, colour, g.mix(1.0, colour, q_tint, mode="MULTIPLY"))

    # Occasional pale lime repointing patches in mortar only (never double-darkening seams!)
    repoint_patch = g.spread(g.noise(pos, 0.52, 4, 0.60), 0.60, 0.78)
    mortar_sand = g.noise(pos, 115.0, 3, 0.70)
    mortar_col = g.mix(
        mortar_sand, (0.24, 0.22, 0.18, 1), (0.34, 0.31, 0.26, 1)
    )
    repoint_w = g.scalar("MULTIPLY", mortar_mask, g.scalar("MULTIPLY", repoint_patch, 0.55))
    out_col = g.mix(repoint_w, stone_col, mortar_col)

    # Per-stone roughness variation (+-0.08) and granular matte mortar (0.90-0.94)
    r_shift = g.scalar("MULTIPLY", g.scalar("SUBTRACT", stone_id, 0.5), 0.16)
    r_stone = g.node("Clamp", 0)
    g.link(r_stone, "Value", g.scalar("ADD", rough, r_shift))
    g.link(r_stone, "Min", 0.25)
    g.link(r_stone, "Max", 0.96)
    r_mortar = g.mix(mortar_sand, (0.90,) * 3 + (1,), (0.94,) * 3 + (1,))
    out_rough = g.mix(mortar_mask, r_stone.outputs["Result"], r_mortar)

    # Physical height-driven bump: recessed joints + per-stone pores/tooling on face only
    fine_h = g.scalar("MULTIPLY", stone_mask, g.mix(0.42, pores, tooling))
    h_depth = 0.009 if kind == "Freestone" else 0.013
    normal_in = _source(g.bsdf, "Normal")
    b_joint = g.bump(height_m, h_depth, 0.56)
    g.link(b_joint, "Normal", normal_in)
    g.link(b_joint, "Strength", g.scalar("MULTIPLY", active, 0.56))
    b_fine = g.bump(fine_h, 0.0024, 0.38)
    g.link(b_fine, "Normal", b_joint.outputs["Normal"])
    g.link(b_fine, "Strength", g.scalar("MULTIPLY", active, 0.38))
    g.link(g.bsdf, "Normal", b_fine.outputs["Normal"])

    return g.mix(active, colour, out_col), g.mix(active, rough, out_rough)


def _stone(mat, kind, tint, meta_img=None):
    # Use the same packed S1 or campus swatch, UVs, mortar and relief.
    image = next(
        n.image for n in mat.node_tree.nodes
        if n.type == "TEX_IMAGE" and n.image and not n.image.name.endswith("_Meta")
    )
    g = surfaces.Graph(mat)
    geo = g.node("NewGeometry", -5)
    surfaces.masonry(g, geo, image, tint, kind)
    colour = _source(g.bsdf, "Base Color")
    rough = _source(g.bsdf, "Roughness")
    pos = geo.outputs["Position"]
    if kind == "Ashlar":
        colour, rough = _lime(g, pos, colour, rough)
    attr = g.node("Attribute", -5, attribute_name=EXPOSURE)
    split = g.node("SeparateXYZ", -4)
    g.link(split, 0, attr.outputs["Vector"])
    height, fall, active = split.outputs
    base_bevel = _source(_source(g.bsdf, "Normal").node, "Normal") if kind == "Freestone" else None
    if meta_img is not None:
        colour, rough = _fine_relief(g, pos, colour, rough, meta_img, active, kind)

    # Broken, broad capillary fronts at the rock. Narrower vertical washes
    # originate at measured returns, with an independent world-space phase.
    patch = g.noise(g.stretch(pos, (1, 1, 0.48)), 0.83, 5)
    run = g.noise(g.stretch(pos, (1, 1, 0.093)), 2.4, 4)
    soil = g.spread(
        g.scalar("SUBTRACT", height, g.scalar("MULTIPLY", patch, 2.4)), 0.56, -0.82
    )
    drip = g.scalar("MULTIPLY", g.spread(fall, 1.5, 0), g.spread(run, 0.36, 0.64))
    wet = g.scalar("MAXIMUM", soil, drip)
    stain = g.mix(soil, (0.56, 0.52, 0.46, 1), (0.42, 0.47, 0.33, 1))
    damp = g.mix(wet, colour, stain, 1, "MULTIPLY")
    sheen = g.mix(wet, rough, (0.48, 0.48, 0.48, 1), 1)
    if kind == "Freestone":
        # Read the existing 12 mm bevel before bump. An occluded inside
        # corner should not polish like the exposed edge of a coping.
        bevel = base_bevel
        deviation = g.node("VectorMath", -1, operation="DISTANCE")
        g.link(deviation, 0, bevel)
        g.link(deviation, 1, geo.outputs["Normal"])
        ao = next(n for n in g.tree.nodes if n.type == "AMBIENT_OCCLUSION")
        open_air = g.spread(ao.outputs["AO"], 0.34, 0.91)
        edge = g.scalar(
            "MULTIPLY", open_air, g.spread(deviation.outputs["Value"], 0.04, 0.42)
        )
        polish = g.scalar("MULTIPLY", edge, g.spread(patch, 0.27, 0.63))
        damp = g.mix(polish, damp, (1.65, 1.61, 1.53, 1), 1, "MULTIPLY")
        sheen = g.mix(polish, sheen, (0.36, 0.36, 0.36, 1), 1)
    # Section 7: Sub-span Rear_RunoffMap (R=ground_wet, G=gravity_runoff, B=shelter_lime, A=active_atlas)
    runoff_img = bpy.data.images.get("Rear_RunoffMap")
    if runoff_img is not None:
        r_uv = g.node("UVMap", -6, uv_map="Rear_RunoffUV")
        r_tex = g.node("TexImage", -5, image=runoff_img, interpolation="Linear")
        r_tex.extension = "CLIP"
        g.link(r_tex, "Vector", r_uv.outputs["UV"])
        r_sep = g.node("SeparateColor", -4)
        g.link(r_sep, "Color", r_tex.outputs["Color"])
        r_wet, r_run, r_lime = r_sep.outputs[0], r_sep.outputs[1], r_sep.outputs[2]
        r_act = g.scalar("MULTIPLY", active, r_tex.outputs["Alpha"])

        streak_n = g.noise(g.stretch(pos, (1.0, 1.0, 0.08)), 3.2, 4, 0.62)
        run_mask = g.scalar("MULTIPLY", r_act, g.scalar("MULTIPLY", r_run, g.spread(streak_n, 0.24, 0.76)))
        damp = g.mix(g.scalar("MULTIPLY", run_mask, 0.78), damp, (0.54, 0.56, 0.48, 1), 1, "MULTIPLY")
        sheen = g.mix(g.scalar("MULTIPLY", run_mask, 0.68), sheen, (0.46,) * 3 + (1,), 1)

        wet_mask = g.scalar("MULTIPLY", r_act, g.scalar("MULTIPLY", r_wet, g.spread(patch, 0.28, 0.78)))
        damp = g.mix(g.scalar("MULTIPLY", wet_mask, 0.48), damp, (0.68, 0.72, 0.60, 1), 1, "MULTIPLY")
        sheen = g.mix(g.scalar("MULTIPLY", wet_mask, 0.42), sheen, (0.56,) * 3 + (1,), 1)

        lime_mask = g.scalar("MULTIPLY", r_act, g.scalar("MULTIPLY", r_lime, g.spread(patch, 0.30, 0.76)))
        damp = g.mix(g.scalar("MULTIPLY", lime_mask, 0.24), damp, (0.42, 0.40, 0.35, 1), 1)
        sheen = g.mix(g.scalar("MULTIPLY", lime_mask, 0.35), sheen, (0.88,) * 3 + (1,), 1)

    # Section 10: Local maintenance & identity (whole-stone repair + active-stack soot)
    id_img = bpy.data.images.get("Rear_IdentityMap")
    if id_img is not None or "Rear_Identity" in {a.name for o in bpy.data.objects if o.type == "MESH" for a in o.data.attributes}:
        id_attr = g.node("Attribute", -5, attribute_name="Rear_Identity")
        id_sep = g.node("SeparateXYZ", -4)
        g.link(id_sep, 0, id_attr.outputs["Vector"])
        rep_w = id_sep.outputs["X"]
        soot_w = id_sep.outputs["Y"]
        if id_img is not None:
            i_uv = g.node("UVMap", -6, uv_map="Rear_RunoffUV")
            i_tex = g.node("TexImage", -5, image=id_img, interpolation="Linear")
            i_tex.extension = "CLIP"
            g.link(i_tex, "Vector", i_uv.outputs["UV"])
            i_sep = g.node("SeparateColor", -4)
            g.link(i_sep, "Color", i_tex.outputs["Color"])
            rep_w = g.scalar("MAXIMUM", rep_w, g.scalar("MULTIPLY", i_sep.outputs[0], i_tex.outputs["Alpha"]))
        # Snap repair patch cleanly to whole individual stones via companion *_Meta stone_id!
        if meta_img is not None:
            m_uv = g.node("UVMap", -6, uv_map="Study_Metres")
            m_tex = g.node("TexImage", -5, image=meta_img, interpolation="Linear")
            g.link(m_tex, "Vector", m_uv.outputs["UV"])
            m_sep = g.node("SeparateColor", -4)
            g.link(m_sep, "Color", m_tex.outputs["Color"])
            stone_mask = m_sep.outputs[0]
            stone_id = m_sep.outputs[1]
            mortar_mask = g.scalar("SUBTRACT", 1.0, stone_mask)
            id_bias = g.scalar("MULTIPLY", g.scalar("SUBTRACT", stone_id, 0.5), 0.38)
            rep_snap = g.spread(g.scalar("ADD", rep_w, id_bias), 0.48, 0.52)
            rep_gate = g.scalar("MULTIPLY", rep_snap, g.scalar("GREATER_THAN", rep_w, 0.05))
            rep_stone = g.scalar("MULTIPLY", rep_gate, stone_mask)
            rep_mortar = g.scalar("MULTIPLY", rep_gate, mortar_mask)
            damp = g.mix(rep_stone, damp, g.mix(1.0, damp, (1.12, 1.10, 1.04, 1), mode="MULTIPLY"))
            damp = g.mix(g.scalar("MULTIPLY", rep_mortar, 0.58), damp, (0.34, 0.32, 0.27, 1))
            sheen = g.mix(g.scalar("MULTIPLY", rep_stone, 0.40), sheen, (0.58,) * 3 + (1,))
        # Restrained active-stack soot concentrated near outlets
        soot_plume = g.noise(g.stretch(pos, (1.0, 1.0, 0.42)), 3.5, 4, 0.65)
        soot_m = g.scalar("MULTIPLY", g.scalar("MULTIPLY", soot_w, g.spread(soot_plume, 0.22, 0.78)), 0.62)
        damp = g.mix(soot_m, damp, (0.28, 0.27, 0.26, 1), 1, "MULTIPLY")
        sheen = g.mix(soot_m, sheen, (0.90,) * 3 + (1,), 1)

    g.link(g.bsdf, "Base Color", g.mix(active, colour, damp, 1))
    g.link(g.bsdf, "Roughness", g.mix(active, rough, sheen, 1))


def _window_reveal_vignette(g, u, v, phase):
    """Smooth reveal vignette (dark jambs, soft sill, deeper arch head) and subtle phase shift."""
    # Jamb fade: 0 at edge -> 1 inside 0.14..0.86
    jamb_l = g.spread(u, 0.02, 0.15)
    jamb_r = g.spread(u, 0.98, 0.85)
    jamb = g.scalar("MINIMUM", jamb_l, jamb_r)
    # Sill & arched head ceiling shadow
    sill = g.spread(v, 0.01, 0.11)
    head = g.spread(v, 0.96, 0.64)
    return g.scalar("MULTIPLY", jamb, g.scalar("MULTIPLY", sill, head))


def occupied_glass(mat):
    """Keep 215x308 mm diamond cames non-emissive; render cohesive parallax rooms."""
    g = surfaces.Graph(mat)
    surfaces.glazing(g, False)
    geo = next(n for n in g.tree.nodes if n.type == "NEW_GEOMETRY")
    pane = next(n for n in g.tree.nodes if n.type == "TEX_WHITE_NOISE")
    # Campus glazing's metallic fraction is zero on glass and 0.78 on lead.
    clear = g.spread(_source(g.bsdf, "Metallic"), 0.78, 0)

    # Opening-local UVs and deterministic per-room lighting attributes
    uv_attr = g.node("Attribute", -5, attribute_name="Rear_WindowUV")
    rm_attr = g.node("Attribute", -5, attribute_name="Rear_WindowRoom")
    uv_sep = g.node("SeparateXYZ", -4)
    rm_sep = g.node("SeparateXYZ", -4)
    g.link(uv_sep, 0, uv_attr.outputs["Vector"])
    g.link(rm_sep, 0, rm_attr.outputs["Vector"])
    u, v, active = uv_sep.outputs
    room_int, room_warm, room_phase = rm_sep.outputs

    # Compute window horizontal tangent for oblique parallax behind the glass plane.
    tang_raw = g.node("VectorMath", -5, operation="CROSS_PRODUCT")
    g.link(tang_raw, 0, (0, 0, 1))
    g.link(tang_raw, 1, geo.outputs["True Normal"])
    along = g.node("VectorMath", -5, operation="NORMALIZE")
    g.link(along, 0, tang_raw.outputs[0])
    inc_u = g.node("VectorMath", -4, operation="DOT_PRODUCT")
    g.link(inc_u, 0, geo.outputs["Incoming"])
    g.link(inc_u, 1, along.outputs[0])
    inc_sep = g.node("SeparateXYZ", -4)
    g.link(inc_sep, 0, geo.outputs["Incoming"])

    # Shift recessed interior coordinates opposite view vector (~0.35 opening-width depth).
    u_int = g.scalar("SUBTRACT", u, g.scalar("MULTIPLY", inc_u.outputs[1], 0.22))
    v_int = g.scalar("SUBTRACT", v, g.scalar("MULTIPLY", inc_sep.outputs["Z"], 0.16))

    # Room focal centre subtly shifted per room (consistent across multi-light chambers).
    cx = g.scalar("ADD", 0.50, g.scalar("MULTIPLY", g.scalar("SUBTRACT", room_phase, 0.5), 0.18))
    cy = g.scalar("ADD", 0.38, g.scalar("MULTIPLY", g.scalar("SUBTRACT", room_phase, 0.5), 0.16))
    dx = g.scalar("MULTIPLY", g.scalar("SUBTRACT", u_int, cx), 1.45)
    dy = g.scalar("MULTIPLY", g.scalar("SUBTRACT", v_int, cy), 1.15)
    dist2 = g.scalar("ADD", g.scalar("MULTIPLY", dx, dx), g.scalar("MULTIPLY", dy, dy))
    # Broad smooth interior glow fading into shadowed back walls/ceilings.
    core_glow = g.spread(dist2, 0.92, 0.0)
    interior = g.scalar("ADD", 0.26, g.scalar("MULTIPLY", core_glow, 0.74))
    vignette = _window_reveal_vignette(g, u, v, room_phase)
    room_grad = g.scalar("MULTIPLY", vignette, interior)

    # Small per-diamond quarry variation (~+-11%) so rooms read before diamonds.
    pane_mod = g.scalar("ADD", 0.89, g.scalar("MULTIPLY", pane.outputs["Value"], 0.22))
    # Fallback keeps un-tagged warm glass safe while tagged glass uses room attributes.
    fb_str = g.scalar("ADD", 0.18, g.scalar("MULTIPLY", pane.outputs["Value"], 0.18))
    room_str = g.scalar("MULTIPLY", g.scalar("MULTIPLY", room_int, room_grad), g.scalar("MULTIPLY", pane_mod, 1.18))
    strength = g.mix(active, fb_str, room_str)
    em_col = g.mix(
        g.mix(active, (0.5, 0.5, 0.5, 1), room_warm),
        (1.0, 0.36, 0.09, 1),
        (1.0, 0.56, 0.21, 1),
    )
    # Darken glass diffuse slightly inside lit reveals so room light & lead contrast crisply.
    base_in = _source(g.bsdf, "Base Color")
    warm_tint = g.mix(g.scalar("MULTIPLY", clear, room_grad), base_in, (0.045, 0.022, 0.010, 1))
    g.link(g.bsdf, "Base Color", g.mix(active, base_in, warm_tint))
    g.link(g.bsdf, "Emission Color", em_col)
    g.link(g.bsdf, "Emission Strength", g.scalar("MULTIPLY", clear, strength))


def unoccupied_glass(mat):
    """Dark reflective glazing for unoccupied rear bays; campus windows untouched."""
    g = surfaces.Graph(mat)
    surfaces.glazing(g, False)
    base_in = _source(g.bsdf, "Base Color")
    rough_in = _source(g.bsdf, "Roughness")
    clear = g.spread(_source(g.bsdf, "Metallic"), 0.78, 0)

    uv_attr = g.node("Attribute", -5, attribute_name="Rear_WindowUV")
    rm_attr = g.node("Attribute", -5, attribute_name="Rear_WindowRoom")
    uv_sep = g.node("SeparateXYZ", -4)
    rm_sep = g.node("SeparateXYZ", -4)
    g.link(uv_sep, 0, uv_attr.outputs["Vector"])
    g.link(rm_sep, 0, rm_attr.outputs["Vector"])
    u, v, active = uv_sep.outputs
    room_phase = rm_sep.outputs["Z"]

    # Recessed dark interior gradient behind clear panes (darker under head & jambs).
    vignette = _window_reveal_vignette(g, u, v, room_phase)
    bay_depth = g.scalar("ADD", 0.58, g.scalar("MULTIPLY", room_phase, 0.34))
    shade_f = g.scalar("MULTIPLY", g.scalar("ADD", 0.25, g.scalar("MULTIPLY", vignette, 0.75)), bay_depth)
    dark_pane = g.mix(
        g.scalar("MULTIPLY", clear, g.scalar("SUBTRACT", 1.0, shade_f)),
        base_in,
        (0.001, 0.002, 0.004, 1),
    )
    # Slightly crisper specular reflection on rear clear panes vs dull lead cames.
    crisp_rough = g.mix(clear, rough_in, g.mix(0.18, rough_in, (0.11,) * 3 + (1,)))
    g.link(g.bsdf, "Base Color", g.mix(active, base_in, dark_pane))
    g.link(g.bsdf, "Roughness", g.mix(active, rough_in, crisp_rough))
    g.link(g.bsdf, "Emission Strength", 0.0)


def apply_stone_materials(stone_names, specs, meta_images=None):
    """Rebuild stone weathering shaders in-place with optional companion *_Meta maps."""
    for name in sorted(stone_names):
        if name in specs:
            kind, tint = specs[name][0], specs[name][6]
        else:
            kind, tint = surfaces.FINISHES[name]
        meta_img = meta_images.get(name) if meta_images else None
        _stone(bpy.data.materials[name], kind, tint, meta_img=meta_img)


def apply(scene, groups, walls, trims, specs, meta_images=None):
    objects = [scene.objects[key] for key in sorted(groups)]
    rock = _receivers(objects, {MAT_ROCK, MAT_CRAG}, False)
    lips = _receivers(objects, set(trims), True)
    counts = Counter()
    stone = set(walls + trims)
    for obj in objects:
        if obj.name in POINTING:
            obj["Rear_LimeTop"] = POINTING[obj.name]
        _measure(obj, stone, rock, lips, counts)
    # Blender removes unused slots (notably the pre-S1 retaining material) on save.
    assigned = {mat.name for obj in objects for mat in obj.data.materials}
    apply_stone_materials(stone & assigned, specs, meta_images=meta_images)
    from src.rear import windows as rear_windows

    rear_windows.apply(scene, groups)
    return dict(counts)


def verify(scene, groups, stone):
    """Confirm the reopened corner mask selects exactly the rear masonry."""
    counts = Counter()
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        attr = mesh.attributes.get(EXPOSURE)
        if obj.name not in groups and not obj.get("corner_detail"):
            assert attr is None, obj.name
            continue
        slots = {i for i, mat in enumerate(mesh.materials) if mat.name in stone}
        if not slots:
            assert attr is None, obj.name
            continue
        assert attr and attr.domain == "CORNER" and attr.data_type == "FLOAT_VECTOR"
        values = np.empty((len(mesh.loops), 3), dtype="f")
        attr.data.foreach_get("vector", values.ravel())
        assert np.isfinite(values).all(), obj.name
        mask = np.repeat(
            [p.material_index in slots for p in mesh.polygons],
            [p.loop_total for p in mesh.polygons],
        )
        np.testing.assert_array_equal(values[:, 2], mask, err_msg=obj.name)
        counts["stone_corners"] += int(mask.sum())
        counts["within_1.2m_of_ground"] += int(
            (mask & (values[:, 0] < 1.2) & (values[:, 0] >= 0)).sum()
        )
        counts["within_1.5m_of_drip"] += int(
            (mask & (values[:, 1] < 1.5) & (values[:, 1] >= 0)).sum()
        )
    assert counts and all(counts.values()), counts
    return dict(counts)
