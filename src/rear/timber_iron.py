"""Section 9: Blind oak gate closure, wrought-iron hardware, bronze collars & lantern glass.

Detail-only module preserving rear_geometry (96f45c1e05e961f1) and all S1-S6 contracts:
- Adds closed outward manifold solids in STUDY_Timber_GateDetail and STUDY_Iron_LampHardware.
- Routes only ShortReturn_Shadow, Retaining_PathPost*/Lamp* and ApproachRoad_Iron*/Lamp*
  to rear-scoped materials (Rear_GateOak, Rear_WroughtIron, Rear_LampBronze, Rear_LanternGlass,
  Rear_LampCore), leaving campus STUDY_Hall_Oak, STUDY_LanternGlass, MAT_Greybox_Metal_Bronze,
  Rear_Bell and HighLantern_BalconyLamp* untouched.
- Keeps ShortReturn_Gate_SlitTop/L/R open (VOID) and S2 ShortReturn_Shadow probe rays
  (u=5.00+-0.12, v=0.220, z=53.35) completely unobstructed.
"""

from math import cos, pi, radians, sin

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from study import surfaces
from .geometry import enclosure as enc
from .mass import FRAME, xy

GROUP_NAME = "Study • Rear timber and ironwork"
GATE_OBJ = "STUDY_Timber_GateDetail"
LAMP_OBJ = "STUDY_Iron_LampHardware"

OAK_MAT = "Rear_GateOak"
IRON_MAT = "Rear_WroughtIron"
BRONZE_MAT = "Rear_LampBronze"
GLASS_MAT = "Rear_LanternGlass"
CORE_MAT = "Rear_LampCore"

OAK_COORD_ATTR = "Rear_OakCoord"
OAK_END_ATTR = "Rear_OakEndGrain"

STAIR_LAMP_IDS = (2, 13, 18, 28, 36, 40)
ROAD_LAMP_IDS = tuple(range(9))

# Gate local (u, v, z) constants matching src/rear/geometry/enclosure.py:_bastion
_G_C, _G_S = cos(radians(enc.YAW)), sin(radians(enc.YAW))
_G_TR = FRAME.T @ np.array([[_G_C, _G_S], [-_G_S, _G_C]]) @ FRAME
_G_ANCHOR_XY = xy(*enc.GATE)
_G_ORIGIN_XY = xy(0.0, 0.0)
_STRAP_ZS = (52.34, 53.52, 54.34)  # All >= 170 mm away from S2 probe Z=53.35


def bpt(u, v, z):
    """Exact world-space point in ShortReturn bastion local (u, v, z) metres."""
    p2 = (xy(u, v) - _G_ORIGIN_XY) @ _G_TR + _G_ANCHOR_XY
    return Vector((float(p2[0]), float(p2[1]), float(z)))


def _reset_mat(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    return mat


def ensure_materials():
    """Build or refresh all five rear-scoped Section 9 materials."""
    # 1. Rear_GateOak — matches Hall _oak palette & (32, 32, 1.6) scale, per-board grain & end grain
    oak = _reset_mat(OAK_MAT)
    oak.diffuse_color = (0.105, 0.051, 0.022, 1.0)
    g = surfaces.Graph(oak)
    geo = g.node("NewGeometry", -6)
    pos = geo.outputs["Position"]

    coord_attr = g.node("Attribute", -6, attribute_name=OAK_COORD_ATTR)
    end_attr = g.node("Attribute", -6, attribute_name=OAK_END_ATTR)
    c_sep = g.node("SeparateXYZ", -5)
    g.link(c_sep, 0, coord_attr.outputs["Vector"])
    across_m, along_m, board_seed = c_sep.outputs
    is_end = end_attr.outputs["Fac"]

    # Shift noise origin independently per board so adjacent planks never share grain
    seed_off = g.node("VectorMath", -5, operation="SCALE")
    g.link(seed_off, 0, (13.7, 23.1, 7.9))
    g.link(seed_off, "Scale", board_seed)

    # Local long-grain coordinates (across board wide-freq, along board stretched 1/20)
    long_comb = g.node("CombineXYZ", -5)
    g.link(long_comb, "X", across_m)
    g.link(long_comb, "Y", along_m)
    g.link(long_comb, "Z", board_seed)
    long_str = g.node("VectorMath", -4, operation="MULTIPLY")
    g.link(long_str, 0, long_comb.outputs[0])
    g.link(long_str, 1, (32.0, 1.6, 4.0))
    long_p = g.node("VectorMath", -4, operation="ADD")
    g.link(long_p, 0, long_str.outputs[0])
    g.link(long_p, 1, seed_off.outputs[0])
    grain_long = g.noise(long_p.outputs[0], 1.0, 5, 0.62)

    # Tight cross-cut end-grain rings on cut top/bottom/end bevels
    end_str = g.node("VectorMath", -4, operation="MULTIPLY")
    g.link(end_str, 0, pos)
    g.link(end_str, 1, (48.0, 48.0, 48.0))
    end_p = g.node("VectorMath", -4, operation="ADD")
    g.link(end_p, 0, end_str.outputs[0])
    g.link(end_p, 1, seed_off.outputs[0])
    grain_end = g.noise(end_p.outputs[0], 1.0, 4, 0.68)

    grain = g.mix(is_end, grain_long, grain_end)
    # Hall oak base colour range with subtle per-board tone variation (+-12%)
    wood_raw = g.mix(
        g.spread(grain, 0.28, 0.68),
        (0.023, 0.009, 0.004, 1.0),
        (0.175, 0.079, 0.033, 1.0),
    )
    board_tint = g.mix(
        board_seed,
        (0.88, 0.86, 0.84, 1.0),
        (1.12, 1.11, 1.08, 1.0),
    )
    wood_col = g.mix(1.0, wood_raw, board_tint, mode="MULTIPLY")
    # Darken slightly on cut end grain
    wood_col = g.mix(g.scalar("MULTIPLY", is_end, 0.35), wood_col, (0.018, 0.009, 0.005, 1.0))

    # Restrained threshold splash darkening in lowest 0.45 m (Z < 52.35)
    p_sep = g.node("SeparateXYZ", -5)
    g.link(p_sep, 0, pos)
    splash = g.spread(p_sep.outputs["Z"], 52.35, 51.84)
    wood_col = g.mix(g.scalar("MULTIPLY", splash, 0.42), wood_col, (0.012, 0.008, 0.006, 1.0))

    # Slightly smoother damp base, rougher dry plank & matte cut end grain
    r_plank = g.mix(g.spread(grain, 0.25, 0.75), (0.62,) * 3 + (1,), (0.78,) * 3 + (1,))
    r_wood = g.mix(is_end, r_plank, (0.82,) * 3 + (1,))
    r_final = g.mix(g.scalar("MULTIPLY", splash, 0.45), r_wood, (0.50,) * 3 + (1,))

    g.bump(grain, 0.006, 0.50)
    g.finish(wood_col, r_final)

    # 2. Rear_WroughtIron — dark matte forged/cast iron with AO-gated touched bevel edges
    iron = _reset_mat(IRON_MAT)
    iron.diffuse_color = (0.028, 0.030, 0.033, 1.0)
    g = surfaces.Graph(iron)
    geo = g.node("NewGeometry", -6)
    pos = geo.outputs["Position"]
    hammer = g.noise(pos, 26.0, 4, 0.68)
    pit = g.noise(pos, 95.0, 3, 0.72)
    cast = g.mix(0.45, hammer, pit)
    base_iron = g.mix(
        g.spread(cast, 0.28, 0.72),
        (0.022, 0.024, 0.028, 1.0),
        (0.050, 0.053, 0.059, 1.0),
    )
    r_iron = g.mix(g.spread(cast, 0.25, 0.75), (0.54,) * 3 + (1,), (0.70,) * 3 + (1,))

    bevel = g.node("Bevel", -4, samples=4)
    bevel.inputs["Radius"].default_value = 0.008
    dev = g.node("VectorMath", -3, operation="DISTANCE")
    g.link(dev, 0, bevel.outputs["Normal"])
    g.link(dev, 1, geo.outputs["Normal"])
    ao = g.node("AmbientOcclusion", -4, samples=8)
    ao.inputs["Distance"].default_value = 0.25
    open_air = g.spread(ao.outputs["AO"], 0.35, 0.85)
    touched = g.scalar("MULTIPLY", open_air, g.spread(dev.outputs["Value"], 0.04, 0.36))
    col_iron = g.mix(touched, base_iron, (0.115, 0.122, 0.132, 1.0))
    rough_iron = g.mix(touched, r_iron, (0.34,) * 3 + (1,))

    g.bump(cast, 0.0025, 0.42)
    g.link(g.bsdf, "Specular IOR Level", 0.50)
    g.finish(col_iron, rough_iron, 0.88)

    # 3. Rear_LampBronze — dark patinated bronze collars, finials & internal burner hardware
    bronze = _reset_mat(BRONZE_MAT)
    bronze.diffuse_color = (0.10, 0.072, 0.036, 1.0)
    g = surfaces.Graph(bronze)
    pos = g.node("NewGeometry", -5).outputs["Position"]
    pat = g.noise(pos, 22.0, 4, 0.62)
    col_brz = g.mix(
        g.spread(pat, 0.30, 0.70),
        (0.055, 0.036, 0.018, 1.0),
        (0.145, 0.110, 0.058, 1.0),
    )
    r_brz = g.mix(g.spread(pat, 0.25, 0.75), (0.34,) * 3 + (1,), (0.46,) * 3 + (1,))
    g.bump(pat, 0.002, 0.35)
    g.finish(col_brz, r_brz, 0.88)

    # 4. Rear_LanternGlass — thin-walled hand-blown smoky glass (clear through 2 panes, zero solid lens)
    glass = _reset_mat(GLASS_MAT)
    glass.diffuse_color = (0.40, 0.36, 0.30, 1.0)
    g = surfaces.Graph(glass)
    out = next(n for n in g.tree.nodes if n.type == "OUTPUT_MATERIAL")
    g.tree.nodes.remove(g.bsdf)
    geo = g.node("NewGeometry", -6)
    pos = geo.outputs["Position"]
    wick = g.node("Attribute", -6, attribute_name="Study_Wick").outputs["Fac"]
    lp = g.node("LightPath", -3)

    # Perturbed normal for subtle mouth-blown glass ripple
    wave = g.noise(pos, 18.0, 3, 0.55)
    bump = g.node("Bump", -4)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.0022
    g.link(bump, "Height", wave)
    g.link(bump, "Normal", geo.outputs["Normal"])

    # Warm-smoky transparency darkening subtly under soot collar (Study_Wick > 0.72)
    soot = g.spread(wick, 0.72, 0.98)
    tint = g.mix(soot, (0.86, 0.81, 0.74, 1.0), (0.42, 0.38, 0.33, 1.0))
    transp = g.node("BsdfTransparent", -2)
    g.link(transp, "Color", tint)

    glossy = g.node("BsdfGlossy", -2)
    glossy.inputs["Color"].default_value = (0.96, 0.92, 0.86, 1.0)
    glossy.inputs["Roughness"].default_value = 0.13
    g.link(glossy, "Normal", bump.outputs["Normal"])

    # Thin-walled Fresnel: avoid solid-prism total internal reflection on backfaces
    fres = g.node("Fresnel", -3)
    fres.inputs["IOR"].default_value = 1.51
    g.link(fres, "Normal", bump.outputs["Normal"])
    front_only = g.scalar("SUBTRACT", 1.0, geo.outputs["Backfacing"])
    f_fac = g.scalar("MULTIPLY", front_only, g.scalar("MULTIPLY", fres.outputs["Fac"], 0.42))
    glass_mix = g.node("MixShader", -1)
    g.link(glass_mix, "Fac", f_fac)
    g.link(glass_mix, 1, transp.outputs["BSDF"])
    g.link(glass_mix, 2, glossy.outputs["BSDF"])

    # Very faint warm glass scatter near flame height ONLY (zero leak at top/bottom rims)
    mid_lo = g.spread(wick, 0.16, 0.44)
    mid_hi = g.spread(wick, 0.78, 0.46)
    band = g.scalar("MULTIPLY", mid_lo, mid_hi)
    vis_ray = g.scalar("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
    em_str = g.scalar("MULTIPLY", vis_ray, g.scalar("MULTIPLY", band, 0.14))
    em = g.node("Emission", -1)
    em.inputs["Color"].default_value = (1.0, 0.54, 0.18, 1.0)
    g.link(em, "Strength", em_str)
    add_sh = g.node("AddShader", 1)
    g.link(add_sh, 0, glass_mix.outputs["Shader"])
    g.link(add_sh, 1, em.outputs["Emission"])

    # Soft smoky shadow ray transparency so hood/core cast realistic silhouettes
    shadow_t = g.node("BsdfTransparent", 1)
    shadow_t.inputs["Color"].default_value = (0.90, 0.84, 0.76, 1.0)
    out_mix = g.node("MixShader", 2)
    g.link(out_mix, "Fac", lp.outputs["Is Shadow Ray"])
    g.link(out_mix, 1, add_sh.outputs["Shader"])
    g.link(out_mix, 2, shadow_t.outputs["BSDF"])
    g.link(out, "Surface", out_mix.outputs["Shader"])

    # 5. Rear_LampCore — small bright internal luminous flame/mantle highlight
    core = _reset_mat(CORE_MAT)
    core.diffuse_color = (1.0, 0.58, 0.18, 1.0)
    g = surfaces.Graph(core)
    out = next(n for n in g.tree.nodes if n.type == "OUTPUT_MATERIAL")
    g.tree.nodes.remove(g.bsdf)
    em = g.node("Emission", 0)
    em.inputs["Color"].default_value = (1.0, 0.50, 0.12, 1.0)
    em.inputs["Strength"].default_value = 14.0
    g.link(out, "Surface", em.outputs["Emission"])

    return {
        "oak": oak,
        "iron": iron,
        "bronze": bronze,
        "glass": glass,
        "core": core,
    }


def _get_group(scene):
    col = bpy.data.collections.get(GROUP_NAME)
    if col is None:
        col = bpy.data.collections.new(GROUP_NAME)
        scene.collection.children.link(col)
    return col


def _replace_obj(scene, col, name, bm, materials):
    old = bpy.data.objects.get(name)
    if old is not None:
        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    ob["timber_iron_detail"] = True
    col.objects.link(ob)
    return ob


def _add_chamfered_plank(bm, coord_lay, end_lay, slot, u0, u1, v_front, v_back, z0, z1, ch, seed):
    """Add one closed chamfered vertical oak board in bastion local (u, v, z) space."""
    # Front chamfered face is at v_front, recessed back face at v_back.
    # Inset edge ring sits back at v_front + ch along board side edges and top/bottom.
    outer = [
        bpt(u0, v_back, z0), bpt(u1, v_back, z0),
        bpt(u1, v_back, z1), bpt(u0, v_back, z1),
    ]
    mid_ring = [
        bpt(u0, v_front + ch, z0 + ch), bpt(u1, v_front + ch, z0 + ch),
        bpt(u1, v_front + ch, z1 - ch), bpt(u0, v_front + ch, z1 - ch),
    ]
    front_ring = [
        bpt(u0 + ch, v_front, z0 + ch), bpt(u1 - ch, v_front, z0 + ch),
        bpt(u1 - ch, v_front, z1 - ch), bpt(u0 + ch, v_front, z1 - ch),
    ]
    r_back = [bm.verts.new(p) for p in outer]
    r_mid = [bm.verts.new(p) for p in mid_ring]
    r_front = [bm.verts.new(p) for p in front_ring]

    faces = []
    f_b = bm.faces.new(r_back[::-1])
    f_b.material_index = slot
    faces.append((f_b, 0.0))
    f_f = bm.faces.new(r_front)
    f_f.material_index = slot
    faces.append((f_f, 0.0))
    for i in range(4):
        j = (i + 1) % 4
        # Side & top/bottom faces: indices 0 (bottom) and 2 (top) are cut end grain
        end_flag = 1.0 if i in (0, 2) else 0.0
        fq1 = bm.faces.new((r_back[i], r_back[j], r_mid[j], r_mid[i]))
        fq1.material_index = slot
        faces.append((fq1, end_flag))
        fq2 = bm.faces.new((r_mid[i], r_mid[j], r_front[j], r_front[i]))
        fq2.material_index = slot
        faces.append((fq2, end_flag))

    u_mid = 0.5 * (u0 + u1)
    for f, end_flag in faces:
        f.smooth = False
        for loop in f.loops:
            # Recover local (u, z) distance relative to plank origin
            rel = loop.vert.co - bpt(u_mid, v_front, z0)
            u_hat = (bpt(u_mid + 1.0, v_front, z0) - bpt(u_mid, v_front, z0))
            across = rel.dot(u_hat)
            along = loop.vert.co.z - z0
            loop[coord_lay] = (float(across), float(along), float(seed))
            loop[end_lay] = float(end_flag)


def _add_local_prism(bm, slot, ring_lo_uvz, ring_hi_uvz):
    """Closed manifold loft between two matched CCW local (u, v, z) rings."""
    r0 = [bm.verts.new(bpt(*p)) for p in ring_lo_uvz]
    r1 = [bm.verts.new(bpt(*p)) for p in ring_hi_uvz]
    f0 = bm.faces.new(r0[::-1])
    f0.material_index = slot
    f1 = bm.faces.new(r1)
    f1.material_index = slot
    n = len(r0)
    for i in range(n):
        j = (i + 1) % n
        fq = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        fq.material_index = slot


def _add_local_box(bm, slot, u0, u1, v0, v1, z0, z1):
    _add_local_prism(
        bm, slot,
        [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)],
        [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)],
    )


def _add_world_lathe(bm, slot, cx, cy, profile_zr, segs=16, phase=0.0):
    """Closed manifold surface of revolution from [(z, r), ...] with positive radii > 0."""
    rings = []
    for z, r in profile_zr:
        rings.append([
            bm.verts.new((cx + r * cos(phase + 2 * pi * k / segs),
                          cy + r * sin(phase + 2 * pi * k / segs), z))
            for k in range(segs)
        ])
    bm.faces.new(rings[0][::-1]).material_index = slot
    bm.faces.new(rings[-1]).material_index = slot
    for ra, rb in zip(rings, rings[1:]):
        for k in range(segs):
            nk = (k + 1) % segs
            f = bm.faces.new((ra[k], ra[nk], rb[nk], rb[k]))
            f.material_index = slot
            f.smooth = True


def _add_local_cyl_z(bm, slot, uc, vc, z0, z1, r, segs=12):
    p = bpt(uc, vc, z0)
    _add_world_lathe(bm, slot, p.x, p.y, [(z0, r), (z1, r)], segs=segs)


def _add_local_bolt_head(bm, slot, uc, zc, v_front, r=0.011, depth=0.010, segs=6):
    """Hexagonal forged dome-head iron stud seated flush into strap/board."""
    r0 = [bm.verts.new(bpt(uc + r * cos(2 * pi * k / segs), v_front + 0.004, zc + r * sin(2 * pi * k / segs))) for k in range(segs)]
    r1 = [bm.verts.new(bpt(uc + r * 0.65 * cos(2 * pi * k / segs), v_front - depth, zc + r * 0.65 * sin(2 * pi * k / segs))) for k in range(segs)]
    bm.faces.new(r0[::-1]).material_index = slot
    bm.faces.new(r1).material_index = slot
    for k in range(segs):
        nk = (k + 1) % segs
        bm.faces.new((r0[k], r0[nk], r1[nk], r1[k])).material_index = slot


def _add_local_drop_ring(bm, slot, uc, vc, zc, R=0.056, r_tube=0.0085, n_maj=14, n_min=6):
    """Closed forged iron pull ring lying parallel to gate face (u, z plane)."""
    rings = []
    for i in range(n_maj):
        th = 2 * pi * i / n_maj
        cu, cz = uc + R * cos(th), zc + R * sin(th)
        ring = []
        for j in range(n_min):
            ph = 2 * pi * j / n_min
            ru = cos(th) * cos(ph) * r_tube
            rz = sin(th) * cos(ph) * r_tube
            rv = sin(ph) * r_tube
            ring.append(bm.verts.new(bpt(cu + ru, vc + rv, cz + rz)))
        rings.append(ring)
    for i in range(n_maj):
        ni = (i + 1) % n_maj
        for j in range(n_min):
            nj = (j + 1) % n_min
            f = bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
            f.material_index = slot
            f.smooth = True


def _add_strap(bm, slot, u_hinge, sign, z_c, v_board_front=0.224):
    """Forged wrought-iron hinge strap with Gothic spear tip, 4 bolt studs & jamb gudgeon."""
    hh = 0.033  # 66 mm strap height
    v0, v1 = v_board_front - 0.010, v_board_front + 0.004  # 10 mm proud, 4 mm embedded
    length = 0.78
    # Main strap bar tapering into cusp spear tip
    u_neck = u_hinge + sign * (length - 0.14)
    u_tip = u_hinge + sign * length
    # Build 2D silhouette in (u, z), extrude v0..v1
    if sign > 0:
        prof = [
            (u_hinge, z_c - hh), (u_neck, z_c - hh),
            (u_neck + 0.04, z_c - hh * 1.45), (u_tip, z_c),
            (u_neck + 0.04, z_c + hh * 1.45), (u_neck, z_c + hh),
            (u_hinge, z_c + hh),
        ]
    else:
        prof = [
            (u_hinge, z_c + hh), (u_neck, z_c + hh),
            (u_neck - 0.04, z_c + hh * 1.45), (u_tip, z_c),
            (u_neck - 0.04, z_c - hh * 1.45), (u_neck, z_c - hh),
            (u_hinge, z_c - hh),
        ]
    r_front = [bm.verts.new(bpt(u, v0, z)) for u, z in prof]
    r_back = [bm.verts.new(bpt(u, v1, z)) for u, z in prof]
    bm.faces.new(r_front).material_index = slot
    bm.faces.new(r_back[::-1]).material_index = slot
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r_front[i], r_back[i], r_back[j], r_front[j])).material_index = slot

    # 4 raised forged bolt studs seated through strap into oak boards
    for t in (0.14, 0.34, 0.56, 0.77):
        _add_local_bolt_head(bm, slot, u_hinge + sign * (length * t), z_c, v0, r=0.011, depth=0.009)

    # Forged pintle knuckle right at rebate edge + short 32 mm gudgeon seated 45 mm into jamb
    u_pin = u_hinge + sign * 0.006
    _add_local_cyl_z(bm, slot, u_pin, v_board_front - 0.016, z_c - 0.046, z_c + 0.046, 0.017, segs=10)
    # Gudgeon bar goes from jamb embedded 45 mm (-sign*0.045) to pin
    u_g0, u_g1 = sorted((u_hinge - sign * 0.045, u_pin + sign * 0.012))
    _add_local_box(bm, slot, u_g0, u_g1, v_board_front - 0.022, v_board_front + 0.002, z_c - 0.016, z_c + 0.016)


def build_gate_detail(scene, mats):
    """Build 10 chamfered vertical oak boards + forged wrought-iron gate hardware."""
    col = _get_group(scene)
    bm = bmesh.new()
    coord_lay = bm.loops.layers.float_vector.new(OAK_COORD_ATTR)
    end_lay = bm.loops.layers.float.new(OAK_END_ATTR)
    oak_slot, iron_slot = 0, 1

    # Clear opening inside ShortReturn_Gate_SlitTop/L/R: u in [3.994, 6.006], z in [51.882, 54.756]
    # 2 paired leaves of 5 boards each, 4 mm V-chamfer seams, 8 mm central meeting seam at u=5.00
    rng = np.random.default_rng(9041)
    u_lo, u_hi = 3.994, 6.006
    u_mid = 5.000
    seam_c = 0.004  # 8 mm centre meeting seam
    seam_b = 0.002  # 4 mm inter-board seam
    z0, z1 = 51.882, 54.756
    v_front, v_back = 0.224, 0.254  # 4 mm behind S2 probe origin v=0.220, 14 mm embedded in backing

    for leaf_idx, (la, lb) in enumerate(((u_lo, u_mid - seam_c), (u_mid + seam_c, u_hi))):
        bw = (lb - la - 4 * (2 * seam_b)) / 5.0
        for i in range(5):
            bu0 = la + i * (bw + 2 * seam_b)
            bu1 = bu0 + bw
            seed = float(rng.uniform(0.08, 0.96))
            # Subtle +-2 mm artisanal depth jitter so raking light catches individual planks
            dv = float(rng.uniform(-0.002, 0.002))
            _add_chamfered_plank(
                bm, coord_lay, end_lay, oak_slot,
                bu0, bu1, v_front + dv, v_back, z0, z1, ch=0.006, seed=seed,
            )

    # 6 horizontal wrought-iron hinge straps (3 per leaf) at Z = 52.34, 53.52, 54.34
    for z_c in _STRAP_ZS:
        _add_strap(bm, iron_slot, 3.994, +1.0, z_c, v_board_front=v_front)
        _add_strap(bm, iron_slot, 6.006, -1.0, z_c, v_board_front=v_front)

    # Forged escutcheon backplate + drop-ring pull on right leaf (u=5.14, z=53.02)
    eu, ez = 5.14, 53.02
    _add_local_box(bm, iron_slot, eu - 0.055, eu + 0.055, v_front - 0.012, v_front + 0.004, ez - 0.115, ez + 0.115)
    for du, dz in ((-0.036, -0.090), (0.036, -0.090), (-0.036, 0.090), (0.036, 0.090)):
        _add_local_bolt_head(bm, iron_slot, eu + du, ez + dz, v_front - 0.012, r=0.008, depth=0.007)
    _add_local_box(bm, iron_slot, eu - 0.018, eu + 0.018, v_front - 0.032, v_front - 0.008, ez + 0.012, ez + 0.044)
    _add_local_drop_ring(bm, iron_slot, eu, v_front - 0.026, ez - 0.024, R=0.052, r_tube=0.0085)

    ob = _replace_obj(scene, col, GATE_OBJ, bm, [mats["oak"], mats["iron"]])
    return ob


def _reassign_bucket_parts(scene, groups, bucket, part_mat_map):
    """Reassign exact part polygon ranges in a merged rear bucket mesh."""
    ob = scene.objects.get(bucket)
    if ob is None or ob.type != "MESH":
        return 0
    mesh = ob.data
    parts = groups[bucket]
    # Verify vertex count parity (allows prior attributes/material changes without modifying coords)
    expected_v = sum(len(p[1]) for p in parts)
    assert len(mesh.vertices) == expected_v, (bucket, len(mesh.vertices), expected_v)
    offset = 0
    changed = 0
    for name, _v, f, _orig, _role in parts:
        target = part_mat_map.get(name)
        n_f = len(f)
        if target is not None:
            idx = mesh.materials.find(target)
            if idx < 0:
                mesh.materials.append(bpy.data.materials[target])
                idx = mesh.materials.find(target)
            for poly in mesh.polygons[offset : offset + n_f]:
                if poly.material_index != idx:
                    poly.material_index = idx
                    changed += 1
        offset += n_f
    assert offset == len(mesh.polygons), (bucket, offset, len(mesh.polygons))
    mesh.update()
    return changed


def _add_lamp_hardware(bm, brz_slot, core_slot, cx, cy, z_bot, z_top, r_bot, r_top, is_road):
    """Add bronze gallery/bezel/finial rings, internal burner & luminous core inside one lamp."""
    h = z_top - z_bot
    if is_road:
        # Road lamps: h=0.38 m, r_bot=0.141, r_top=0.199, hood rim starts z_top - 0.02
        _add_world_lathe(bm, brz_slot, cx, cy, [
            (z_bot - 0.014, r_bot + 0.016),
            (z_bot + 0.014, r_bot + 0.012),
            (z_bot + 0.020, r_bot - 0.012),
            (z_bot - 0.014, r_bot - 0.012),
        ], segs=16)
        _add_world_lathe(bm, brz_slot, cx, cy, [
            (z_top - 0.026, r_top + 0.014),
            (z_top - 0.004, r_top + 0.018),
            (z_top + 0.006, r_top - 0.006),
            (z_top - 0.026, r_top - 0.006),
        ], segs=16)
        # Hood finial collar ring
        _add_world_lathe(bm, brz_slot, cx, cy, [
            (z_top + 0.165, 0.044),
            (z_top + 0.192, 0.044),
            (z_top + 0.200, 0.032),
            (z_top + 0.165, 0.032),
        ], segs=12)
        # Internal bronze burner stem + oil/mantle cup
        z_core = z_bot + 0.45 * h
        cup_top = z_core - 0.036
        _add_world_lathe(bm, brz_slot, cx, cy, [
            (z_bot - 0.010, 0.018),
            (cup_top - 0.026, 0.014),
            (cup_top - 0.018, 0.038),
            (cup_top, 0.034),
            (cup_top + 0.006, 0.020),
        ], segs=12)
        # Luminous ovoid mantle/flame core strictly clear of hood (> 0.12 m below hood bottom)
        r_c, h_c = 0.025, 0.074
    else:
        # Stair lamps: h=0.24 m, r_bot=0.072, r_top=0.094, hood rim starts z_top - 0.01
        _add_world_lathe(bm, brz_slot, cx, cy, [
            (z_bot - 0.012, r_bot + 0.014),
            (z_bot + 0.012, r_bot + 0.010),
            (z_bot + 0.016, r_bot - 0.008),
            (z_bot - 0.012, r_bot - 0.008),
        ], segs=16)
        _add_world_lathe(bm, brz_slot, cx, cy, [
            (z_top - 0.018, r_top + 0.012),
            (z_top - 0.002, r_top + 0.016),
            (z_top + 0.006, r_top - 0.004),
            (z_top - 0.018, r_top - 0.004),
        ], segs=16)
        # Hood finial collar ring
        _add_world_lathe(bm, brz_slot, cx, cy, [
            (z_top + 0.258, 0.044),
            (z_top + 0.280, 0.044),
            (z_top + 0.288, 0.032),
            (z_top + 0.258, 0.032),
        ], segs=12)
        # Internal bronze burner stem + oil/mantle cup
        z_core = z_bot + 0.45 * h
        cup_top = z_core - 0.028
        _add_world_lathe(bm, brz_slot, cx, cy, [
            (z_bot - 0.010, 0.014),
            (cup_top - 0.020, 0.011),
            (cup_top - 0.014, 0.028),
            (cup_top, 0.025),
            (cup_top + 0.005, 0.015),
        ], segs=12)
        r_c, h_c = 0.018, 0.058

    # Smooth ovoid flame/mantle core
    _add_world_lathe(bm, core_slot, cx, cy, [
        (z_core - 0.50 * h_c, 0.002),
        (z_core - 0.40 * h_c, r_c * 0.52),
        (z_core - 0.22 * h_c, r_c * 0.90),
        (z_core - 0.04 * h_c, r_c),
        (z_core + 0.14 * h_c, r_c * 0.84),
        (z_core + 0.34 * h_c, r_c * 0.46),
        (z_core + 0.50 * h_c, 0.002),
    ], segs=16)


def _lamp_specs(groups, stair_ids=None, include_road=True):
    s_ids = set(STAIR_LAMP_IDS if stair_ids is None else stair_ids)
    specs = []
    for nm, v, _f, _orig, _role in groups["P3_RetainingWalls"]:
        if nm.startswith("Retaining_Lamp"):
            idx = int(nm[len("Retaining_Lamp"):])
            if idx in s_ids:
                c = v.mean(axis=0)
                r = np.hypot(v[:, 0] - c[0], v[:, 1] - c[1])
                z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
                rb = float(r[v[:, 2] < z0 + 0.01].mean())
                rt = float(r[v[:, 2] > z1 - 0.01].mean())
                specs.append((nm, False, float(c[0]), float(c[1]), z0, z1, rb, rt))
    if include_road:
        for nm, v, _f, _orig, _role in groups["P4_ApproachParapets"]:
            if nm.startswith("ApproachRoad_Lamp"):
                c = v.mean(axis=0)
                r = np.hypot(v[:, 0] - c[0], v[:, 1] - c[1])
                z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
                rb = float(r[v[:, 2] < z0 + 0.01].mean())
                rt = float(r[v[:, 2] > z1 - 0.01].mean())
                specs.append((nm, True, float(c[0]), float(c[1]), z0, z1, rb, rt))
    return specs


def apply(scene, groups, stair_ids=None, include_road=True, include_gate=True):
    """Apply Section 9 oak gate, wrought-iron lampwork, bronze hardware & lantern glass."""
    mats = ensure_materials()
    stats = {}

    if include_gate:
        gate_re = _reassign_bucket_parts(scene, groups, "P5_ShortReturn", {"ShortReturn_Shadow": OAK_MAT})
        gate_ob = build_gate_detail(scene, mats)
        stats["gate"] = {
            "object": gate_ob.name,
            "verts": len(gate_ob.data.vertices),
            "polys": len(gate_ob.data.polygons),
            "reassigned_polys": gate_re,
        }

    s_ids = set(STAIR_LAMP_IDS if stair_ids is None else stair_ids)
    p3_map = {}
    for nm, _v, _f, _orig, _role in groups["P3_RetainingWalls"]:
        if nm.startswith("Retaining_Lamp"):
            idx = int(nm[len("Retaining_Lamp"):])
            if idx in s_ids:
                p3_map[nm] = GLASS_MAT
        elif nm.startswith("Retaining_PathPost"):
            rest = nm[len("Retaining_PathPost"):].split("_")[0]
            if rest.isdigit() and int(rest) in s_ids:
                p3_map[nm] = IRON_MAT
    p3_re = _reassign_bucket_parts(scene, groups, "P3_RetainingWalls", p3_map)

    p4_re = 0
    if include_road:
        p4_map = {}
        for nm, _v, _f, _orig, _role in groups["P4_ApproachParapets"]:
            if nm.startswith("ApproachRoad_Lamp"):
                p4_map[nm] = GLASS_MAT
            elif nm.startswith(("ApproachRoad_IronStem", "ApproachRoad_IronCap", "ApproachRoad_IronRib")):
                p4_map[nm] = IRON_MAT
        p4_re = _reassign_bucket_parts(scene, groups, "P4_ApproachParapets", p4_map)

    col = _get_group(scene)
    bm = bmesh.new()
    specs = _lamp_specs(groups, stair_ids=stair_ids, include_road=include_road)
    for _nm, is_road, cx, cy, z0, z1, rb, rt in specs:
        _add_lamp_hardware(bm, 0, 1, cx, cy, z0, z1, rb, rt, is_road)
    lamp_ob = _replace_obj(scene, col, LAMP_OBJ, bm, [mats["bronze"], mats["core"]])
    stats["lamps"] = {
        "object": lamp_ob.name,
        "count": len(specs),
        "stair_count": sum(1 for s in specs if not s[1]),
        "road_count": sum(1 for s in specs if s[1]),
        "verts": len(lamp_ob.data.vertices),
        "polys": len(lamp_ob.data.polygons),
        "reassigned_p3_polys": p3_re,
        "reassigned_p4_polys": p4_re,
    }
    return stats


def _check_closed_outward(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    non_man = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    # Check each connected island has positive signed volume
    visited = set()
    islands = 0
    neg_vol = 0
    min_vol = float("inf")
    for f0 in bm.faces:
        if f0 in visited:
            continue
        stack = [f0]
        comp = []
        visited.add(f0)
        while stack:
            f = stack.pop()
            comp.append(f)
            for e in f.edges:
                for fn in e.link_faces:
                    if fn not in visited:
                        visited.add(fn)
                        stack.append(fn)
        anchor = comp[0].verts[0].co
        vol = 0.0
        for f in comp:
            vs = [v.co - anchor for v in f.verts]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
        islands += 1
        min_vol = min(min_vol, vol)
        if vol <= 0.0:
            neg_vol += 1
    bm.free()
    assert non_man == 0, (ob.name, non_man)
    assert neg_vol == 0, (ob.name, neg_vol, min_vol)
    return {"pieces": islands, "non_manifold_edges": non_man, "negative_volume_pieces": neg_vol, "min_volume": round(float(min_vol), 7)}


def verify(scene, groups):
    """Verify closed solids, S2 gate clearances, lamp core containment, and material isolation."""
    gate_ob = scene.objects[GATE_OBJ]
    lamp_ob = scene.objects[LAMP_OBJ]
    g_topo = _check_closed_outward(gate_ob)
    l_topo = _check_closed_outward(lamp_ob)
    assert [m.name for m in gate_ob.data.materials] == [OAK_MAT, IRON_MAT]
    assert [m.name for m in lamp_ob.data.materials] == [BRONZE_MAT, CORE_MAT]
    assert OAK_COORD_ATTR in gate_ob.data.attributes and OAK_END_ATTR in gate_ob.data.attributes

    # Verify material isolation on campus / HighLantern / Rear_Bell
    for nm in ("P3_HighLantern",):
        mats = {m.name for m in scene.objects[nm].data.materials}
        assert "STUDY_LanternGlass" in mats and GLASS_MAT not in mats, (nm, mats)
    bell_mats = {m.name for m in scene.objects["Rear_Bell"].data.materials}
    assert "Rear_CastBell" in bell_mats and "Rear_BellLip" in bell_mats and IRON_MAT not in bell_mats

    # Verify ShortReturn_Shadow is Rear_GateOak, slits remain Rear_Recess (VOID)
    sr_ob = scene.objects["P5_ShortReturn"]
    sr_parts = groups["P5_ShortReturn"]
    off = 0
    for nm, _v, f, _orig, _role in sr_parts:
        mats_used = {sr_ob.data.materials[p.material_index].name for p in sr_ob.data.polygons[off : off + len(f)]}
        if nm == "ShortReturn_Shadow":
            assert mats_used == {OAK_MAT}, (nm, mats_used)
        elif nm in ("ShortReturn_Gate_SlitTop", "ShortReturn_Gate_SlitL", "ShortReturn_Gate_SlitR"):
            assert mats_used == {"Rear_Recess"}, (nm, mats_used)
        off += len(f)

    # Verify S2 probe clearance: all oak board faces behind v=0.220, straps clear of z=53.35
    u_hat = bpt(1, 0, 0) - bpt(0, 0, 0)
    v_hat = bpt(0, 1, 0) - bpt(0, 0, 0)
    o0 = bpt(0, 0, 0)
    oak_slot = [m.name for m in gate_ob.data.materials].index(OAK_MAT)
    oak_vs = [
        (gate_ob.data.vertices[vi].co - o0).dot(v_hat)
        for p in gate_ob.data.polygons if p.material_index == oak_slot
        for vi in p.vertices
    ]
    min_oak_v = float(min(oak_vs))
    assert min_oak_v >= 0.221, f"Oak board too far forward for S2 probe: v={min_oak_v}"

    # Verify all 15 lamps have a Rear_LampCore strictly inside the glass frustum with >= 50 mm hood clearance
    specs = _lamp_specs(groups)
    assert len(specs) == 15
    core_slot = [m.name for m in lamp_ob.data.materials].index(CORE_MAT)
    core_pts = np.array([
        lamp_ob.data.vertices[vi].co
        for p in lamp_ob.data.polygons if p.material_index == core_slot
        for vi in p.vertices
    ])
    min_hood_clear = 99.0
    for nm, is_road, cx, cy, z0, z1, rb, rt in specs:
        d = np.hypot(core_pts[:, 0] - cx, core_pts[:, 1] - cy)
        in_lamp = core_pts[(d < 0.08) & (core_pts[:, 2] >= z0) & (core_pts[:, 2] <= z1)]
        assert len(in_lamp) > 0, f"Missing core inside {nm}"
        hood_bot = z1 - (0.02 if is_road else 0.01)
        clr = hood_bot - float(in_lamp[:, 2].max())
        min_hood_clear = min(min_hood_clear, clr)
        assert clr >= 0.050, (nm, clr)

    # Confirm strap clearance from S2 probe Z=53.35
    min_strap_dz = min(abs(z - 53.35) for z in _STRAP_ZS)
    assert min_strap_dz >= 0.15

    return {
        "gate_topology": g_topo,
        "lamp_topology": l_topo,
        "gate_min_oak_v": round(min_oak_v, 4),
        "strap_min_dz_from_s2_probe_m": round(min_strap_dz, 3),
        "lamps_verified": len(specs),
        "min_core_to_hood_clearance_m": round(float(min_hood_clear), 4),
        "campus_isolation_ok": True,
    }
