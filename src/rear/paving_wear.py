"""Route-aligned traffic wear, staggered joints, replacement flags and bridge drainage."""

from collections import Counter
from math import atan2

import bpy
from mathutils import Vector
import numpy as np

from src.rear.approach import road as p4_road
from src.rear.geometry import curtain, steps, traverse
from src.rear.mass import xy
from src.rear.upper.common import MAT_PAVING
from study import surfaces

TRAFFIC = "Rear_Traffic"
FLAGS_META_NAME = "BASE_Flags_Meta"


def _world_poly(pts_sd):
    w = np.array([xy(s, d) for s, d in pts_sd], dtype=float)
    seg = np.diff(w, axis=0)
    lens = np.linalg.norm(seg, axis=1)
    arc = np.concatenate(([0.0], np.cumsum(lens)))
    return w, seg, lens, arc


def _proj_poly(p2, w, seg, lens, arc):
    v = p2 - w[:-1]
    t = np.clip(np.einsum("ij,ij->i", v, seg) / np.maximum(lens * lens, 1e-12), 0.0, 1.0)
    proj = w[:-1] + t[:, None] * seg
    diff = p2 - proj
    d2 = np.einsum("ij,ij->i", diff, diff)
    idx = int(np.argmin(d2))
    tang = seg[idx] / max(lens[idx], 1e-9)
    nrm = np.array([-tang[1], tang[0]])
    s_arc = float(arc[idx] + t[idx] * lens[idx])
    lat = float(np.dot(p2 - proj[idx], nrm))
    return s_arc, lat, idx, float(t[idx])


def _sd_from_world(p_xy):
    """Inverse of mass.xy via the exact linear basis xy(0,0), xy(1,0), xy(0,1)."""
    o = np.asarray(xy(0.0, 0.0), dtype=float)
    es = np.asarray(xy(1.0, 0.0), dtype=float) - o
    ed = np.asarray(xy(0.0, 1.0), dtype=float) - o
    mat = np.column_stack((es, ed))
    return np.linalg.solve(mat, np.asarray(p_xy, dtype=float) - o)


def _walk_polyline(name, part_name):
    """Classify a rear paving/nosing part into its route projector."""
    if name == "P3_TerraceSteps":
        if part_name.startswith(
            ("TerraceSteps_Flag", "TerraceSteps_Nose", "TerraceSteps_ApronFlag", "TerraceSteps_ApronFan")
        ) and not part_name.endswith("Bed"):
            return "terrace_steps"
        return None
    if name == "P3_RetainingWalls":
        if part_name.startswith(("Retaining_RockToeStep", "Retaining_EastHeadDeck", "Retaining_EastFootDeck")):
            return "east_run"
        if part_name.startswith(("Retaining_BendYard", "Retaining_BendUpper", "Retaining_BendStep", "Retaining_BendNose")):
            if not part_name.startswith("Retaining_BendStepPost"):
                return "bend_yard"
        return None
    if name == "P4_ApproachRoad" and part_name == "ApproachRoad_Deck":
        return "approach_road"
    if name in ("P5_LowerSteps", "P5_LowerShelf"):
        if part_name.startswith(("LowerSteps_Flag", "LowerShelf_Flag")):
            return "lower_bridge"
        if part_name.startswith("LowerSteps_HillFlag"):
            return "hill_steps"
        return None
    if name in ("P5_Drum", "P5_DrumLeftBastion", "P5_RightLowDrum"):
        if "WalkBench" in part_name:
            return "drum_bench"
        if part_name.endswith("_Deck"):
            return "drum_deck"
        return None
    if name == "P5_MidSlopeRetaining":
        if part_name.startswith("MidSlopeRetaining_PathAFlag"):
            return "meadow_path_a"
        if part_name.startswith("MidSlopeRetaining_PathBFlag"):
            return "meadow_path_b"
        return None
    return None


def apply_traffic(scene, groups, centres=None):
    """Write corner attribute Rear_Traffic = (u_signed, s_along_m, route_mode) on rear routes only."""
    from src.rear import finish

    if centres is None:
        centres = finish._compute_centres(groups)

    # Precompute world-space centrelines matching the exact geometry generators.
    ts_pts_sd = np.vstack((steps.EDGES, steps.APRON_POINTS[1:]))
    ts_poly = _world_poly(ts_pts_sd)

    east_p0 = np.asarray(xy(*curtain.TOP[:2]), dtype=float)
    east_p1 = np.asarray(xy(*curtain.TOE), dtype=float)
    east_dir = east_p1 - east_p0
    east_dir /= np.linalg.norm(east_dir)
    east_perp = np.array([-east_dir[1], east_dir[0]])

    road_pts_sd = p4_road.ROAD_CENTRELINE[:, :2]
    road_poly = _world_poly(road_pts_sd)
    road_hw = p4_road.ROAD_WIDTHS * 0.5

    bridge_poly = _world_poly(traverse.WALK[:, :2])

    hill_p0 = np.asarray(xy(*traverse.HILL_HEAD), dtype=float)
    hill_p1 = np.asarray(xy(*(traverse.HILL_HEAD + traverse.DOWN)), dtype=float)
    hill_dir = hill_p1 - hill_p0
    hill_dir /= np.linalg.norm(hill_dir)
    hill_perp = np.array([-hill_dir[1], hill_dir[0]])

    ma0, ma1 = np.asarray(xy(61.80, 170.80), float), np.asarray(xy(65.80, 172.00), float)
    ma_d = (ma1 - ma0) / np.linalg.norm(ma1 - ma0)
    ma_p = np.array([-ma_d[1], ma_d[0]])
    mb0, mb1 = np.asarray(xy(68.20, 172.80), float), np.asarray(xy(72.40, 174.40), float)
    mb_d = (mb1 - mb0) / np.linalg.norm(mb1 - mb0)
    mb_p = np.array([-mb_d[1], mb_d[0]])

    counts = Counter()
    route_names = set()
    for gkey, parts in sorted(groups.items()):
        ob = scene.objects.get(gkey)
        if ob is None or ob.type != "MESH":
            continue
        mesh = ob.data
        vals = np.zeros((len(mesh.loops), 3), dtype="f")
        touched = False
        offset = 0
        for part_name, v, f, _orig, role in parts:
            n_f = len(f)
            route = _walk_polyline(gkey, part_name)
            if route is not None:
                # Compute radial bounds once per drum walk bench part
                r_key = finish._radial_key(part_name)
                ctr = centres.get(r_key) if r_key else None
                if ctr is not None and route in ("drum_bench", "drum_deck"):
                    rs_part = np.hypot(v[:, 0] - ctr[0], v[:, 1] - ctr[1])
                    r_lo, r_hi = float(rs_part.min()), float(rs_part.max())
                    r_span = max(r_hi - r_lo, 0.2)
                    r_mid = 0.5 * (r_lo + r_hi)
                else:
                    r_lo = r_span = r_mid = 0.0

                is_nosing = part_name.startswith(("TerraceSteps_Nose", "Retaining_BendNose"))
                for poly in mesh.polygons[offset : offset + n_f]:
                    mat_name = mesh.materials[poly.material_index].name if poly.material_index < len(mesh.materials) else ""
                    if not is_nosing and mat_name != MAT_PAVING:
                        continue
                    if not is_nosing and poly.normal.z < 0.7:
                        continue
                    if is_nosing and poly.normal.z < -0.5:
                        continue
                    touched = True
                    route_names.add(route)
                    for li, vi in zip(poly.loop_indices, poly.vertices):
                        co = mesh.vertices[vi].co
                        p2 = np.array([float(co.x), float(co.y)], dtype=float)
                        if route == "terrace_steps":
                            s_arc, lat, _, _ = _proj_poly(p2, *ts_poly)
                            u = max(-1.0, min(1.0, lat / 1.74))
                            vals[li] = (u, s_arc, 1.0)
                        elif route == "east_run":
                            rel = p2 - east_p0
                            s_arc = float(np.dot(rel, east_dir))
                            lat = float(np.dot(rel, east_perp))
                            u = max(-1.0, min(1.0, lat / 1.65))
                            vals[li] = (u, s_arc, 1.0)
                        elif route == "bend_yard":
                            sd = _sd_from_world(p2)
                            s_arc = float(sd[1] - 193.56)
                            u = max(-1.0, min(1.0, float((sd[0] - 48.55) / 1.60)))
                            vals[li] = (u, s_arc, 1.0)
                        elif route == "approach_road":
                            s_arc, lat, idx, t_seg = _proj_poly(p2, *road_poly)
                            hw = float((1.0 - t_seg) * road_hw[idx] + t_seg * road_hw[min(idx + 1, len(road_hw) - 1)])
                            u = max(-1.0, min(1.0, lat / max(hw, 1.0)))
                            vals[li] = (u, s_arc, 2.0)
                        elif route == "lower_bridge":
                            s_arc, lat, _, _ = _proj_poly(p2, *bridge_poly)
                            u = max(-1.0, min(1.0, lat / 1.74))
                            vals[li] = (u, s_arc, 3.0)
                        elif route == "hill_steps":
                            rel = p2 - hill_p0
                            s_arc = float(np.dot(rel, hill_dir))
                            lat = float(np.dot(rel, hill_perp))
                            u = max(-1.0, min(1.0, lat / 1.65))
                            vals[li] = (u, s_arc, 1.0)
                        elif route == "drum_bench" and ctr is not None:
                            r_v = float(np.hypot(p2[0] - ctr[0], p2[1] - ctr[1]))
                            th = atan2(p2[1] - ctr[1], p2[0] - ctr[0])
                            u = max(-1.0, min(1.0, (r_v - r_lo) / r_span * 2.0 - 1.0))
                            vals[li] = (u, r_mid * th, 3.0)
                        elif route == "drum_deck" and ctr is not None:
                            r_v = float(np.hypot(p2[0] - ctr[0], p2[1] - ctr[1]))
                            th = atan2(p2[1] - ctr[1], p2[0] - ctr[0])
                            u = max(-1.0, min(1.0, (r_v / max(r_hi, 0.5)) * 2.0 - 1.0))
                            vals[li] = (u, r_mid * th, 3.0)
                        elif route == "meadow_path_a":
                            rel = p2 - ma0
                            vals[li] = (max(-1.0, min(1.0, float(np.dot(rel, ma_p) / 0.85))), float(np.dot(rel, ma_d)), 1.0)
                        elif route == "meadow_path_b":
                            rel = p2 - mb0
                            vals[li] = (max(-1.0, min(1.0, float(np.dot(rel, mb_p) / 0.85))), float(np.dot(rel, mb_d)), 1.0)
                        counts[route] += 1
            offset += n_f
        assert offset == len(mesh.polygons), (gkey, offset, len(mesh.polygons))
        if touched:
            attr = mesh.attributes.get(TRAFFIC) or mesh.attributes.new(
                TRAFFIC, "FLOAT_VECTOR", "CORNER"
            )
            attr.data.foreach_set("vector", vals.ravel())
            counts["objects"] += 1
        elif TRAFFIC in mesh.attributes:
            mesh.attributes.remove(mesh.attributes[TRAFFIC])
    counts["routes"] = len(route_names)
    return dict(counts)


def ensure_flags_meta():
    """Return packed 1536x1536 BASE_Flags_Meta matching Study_Flags pixel-for-pixel."""
    from src.rear import finish

    existing = bpy.data.images.get(FLAGS_META_NAME)
    if existing is not None:
        return existing
    img = finish.meta_swatch(MAT_PAVING)
    img.name = FLAGS_META_NAME
    return img


def stagger_stair_uvs(scene, groups):
    """Apply deterministic per-step constant U shift on rear stair treads (0% stretch change)."""
    shifted = 0
    for gkey, parts in sorted(groups.items()):
        ob = scene.objects.get(gkey)
        if ob is None or ob.type != "MESH" or "Study_Metres" not in ob.data.uv_layers:
            continue
        mesh = ob.data
        uvl = mesh.uv_layers["Study_Metres"].data
        offset = 0
        for part_name, _v, f, _orig, _role in parts:
            n_f = len(f)
            step_idx = None
            for pref in ("TerraceSteps_Flag", "TerraceSteps_Nose", "Retaining_RockToeStep", "Retaining_BendStep", "Retaining_BendNose", "LowerSteps_HillFlag"):
                if part_name.startswith(pref):
                    tail = part_name[len(pref):]
                    if tail.isdigit():
                        step_idx = int(tail)
                    break
            if step_idx is not None:
                # Constant offset per step preserves all edge deltas (0% UV stretch change!)
                du = ((step_idx * 0.371) % 1.0)
                for poly in mesh.polygons[offset : offset + n_f]:
                    for li in poly.loop_indices:
                        uv = uvl[li].uv
                        uvl[li].uv = (uv[0] + du, uv[1])
                shifted += 1
            offset += n_f
    return {"steps_staggered": shifted}


def _wire_paving_shader(mat, flags_meta):
    """Enhance MAT_Greybox_Paving strictly where Rear_Traffic.Z > 0 (campus paving untouched)."""
    g = surfaces.Graph(mat)
    geo = g.node("NewGeometry", -5)
    image = bpy.data.images["Study_Flags"]
    surfaces.masonry(g, geo, image, 1.0, "Flags")

    base_col = g.bsdf.inputs["Base Color"].links[0].from_socket
    base_rough = g.bsdf.inputs["Roughness"].links[0].from_socket
    base_bump = g.bsdf.inputs["Normal"].links[0].from_socket
    bevel_in = base_bump.node.inputs["Normal"].links[0].from_socket
    pos = geo.outputs["Position"]

    t_attr = g.node("Attribute", -6, attribute_name=TRAFFIC)
    t_sep = g.node("SeparateXYZ", -5)
    g.link(t_sep, 0, t_attr.outputs["Vector"])
    u_sig, s_along, mode = t_sep.outputs
    active = g.scalar("GREATER_THAN", mode, 0.5)
    is_road = g.scalar("MULTIPLY", g.scalar("GREATER_THAN", mode, 1.5), g.scalar("LESS_THAN", mode, 2.5))
    is_bridge = g.scalar("GREATER_THAN", mode, 2.5)

    # Gradual organic drift along route length so wear tracks bends naturally.
    s1_node = g.node("Math", -4, operation="SINE")
    g.link(s1_node, 0, g.scalar("ADD", g.scalar("MULTIPLY", s_along, 0.27), 0.6))
    d1 = g.scalar("MULTIPLY", s1_node.outputs[0], 0.14)
    s2_node = g.node("Math", -4, operation="SINE")
    g.link(s2_node, 0, g.scalar("MULTIPLY", s_along, 0.61))
    d2 = g.scalar("MULTIPLY", s2_node.outputs[0], 0.06)
    u_rel = g.scalar("SUBTRACT", u_sig, g.scalar("ADD", d1, d2))
    abs_u = g.scalar("ABSOLUTE", u_rel, 0.0)
    abs_raw = g.scalar("ABSOLUTE", u_sig, 0.0)

    # Soft noise break-up so traffic bands never read as sterile airbrushed strips.
    wear_n = g.noise(pos, 1.65, 4, 0.62)
    wear_mod = g.spread(wear_n, 0.22, 0.78)
    micro_g = g.noise(pos, 32.0, 3, 0.68)

    # Pedestrian central wear band (modes 1 & 3)
    ped_band = g.scalar("MULTIPLY", g.spread(abs_u, 0.72, 0.14), g.scalar("ADD", 0.70, g.scalar("MULTIPLY", wear_mod, 0.30)))
    # Carriageway twin-track + soft centre wear (mode 2)
    track_d = g.scalar("ABSOLUTE", g.scalar("SUBTRACT", abs_u, 0.38), 0.0)
    twin_track = g.spread(track_d, 0.28, 0.06)
    road_band = g.scalar("MAXIMUM", g.scalar("MULTIPLY", ped_band, 0.78), g.scalar("MULTIPLY", twin_track, 0.85))
    band = g.mix(is_road, ped_band, road_band)

    # Meta swatch for exact flagstone joints, per-flag replacement history & grit
    uv_node = g.node("UVMap", -6, uv_map="Study_Metres")
    meta = g.node("TexImage", -5, image=flags_meta, interpolation="Linear")
    g.link(meta, "Vector", uv_node.outputs["UV"])
    m_sep = g.node("SeparateColor", -4)
    g.link(m_sep, "Color", meta.outputs["Color"])
    flag_mask = m_sep.outputs[0]
    flag_id = m_sep.outputs[1]
    joint_mask = g.scalar("SUBTRACT", 1.0, flag_mask)

    # Replacement flags (~6% complete flags selected via stone_id + coarse world cell)
    cell_n = g.noise(pos, 0.22, 1, 0.5)
    rep_key = g.scalar("FRACT", g.scalar("ADD", flag_id, g.scalar("MULTIPLY", cell_n, 3.17)), 0.0)
    is_rep = g.scalar("MULTIPLY", flag_mask, g.spread(rep_key, 0.91, 0.95))

    # Recompute stair nosing modulated by the central traffic band (keeping Study_Riser separate!)
    nosing_a = g.node("Attribute", -4, attribute_name="Study_Nosing").outputs["Fac"]
    edge_raw = g.spread(nosing_a, 0.05, 0.97)
    nosing_w = g.scalar("MULTIPLY", edge_raw, g.scalar("ADD", 0.08, g.scalar("MULTIPLY", band, 0.92)))
    lip_polish = g.scalar("MULTIPLY", nosing_w, g.spread(wear_n, 0.25, 0.65))

    # Start from a clean rear paving base (without the old uniform full-width polish bar)
    col = base_col
    rough = base_rough
    # Subdue the inherited uniform full-width nosing polish on outer margins of rear stairs
    margin_subdue = g.scalar("MULTIPLY", edge_raw, g.scalar("SUBTRACT", 1.0, band))
    col = g.mix(g.scalar("MULTIPLY", margin_subdue, 0.55), col, (0.76, 0.74, 0.71, 1), mode="MULTIPLY")
    rough = g.mix(g.scalar("MULTIPLY", margin_subdue, 0.75), rough, (0.82,) * 3 + (1,))

    # Central foot-traffic polish (subtle lift + smoother specular sheen in overcast light)
    col = g.mix(g.scalar("MULTIPLY", band, 0.34), col, (1.14, 1.12, 1.08, 1), mode="MULTIPLY")
    rough = g.mix(g.scalar("MULTIPLY", band, 0.68), rough, (0.43,) * 3 + (1,))
    col = g.mix(g.scalar("MULTIPLY", lip_polish, 0.35), col, (1.18, 1.17, 1.13, 1), mode="MULTIPLY")
    rough = g.mix(g.scalar("MULTIPLY", lip_polish, 0.62), rough, (0.37,) * 3 + (1,))

    # Replacement flags: slightly cleaner buff stone, less traffic gloss
    col = g.mix(g.scalar("MULTIPLY", is_rep, 0.58), col, (1.12, 1.09, 1.02, 1), mode="MULTIPLY")
    rough = g.mix(g.scalar("MULTIPLY", is_rep, 0.50), rough, (0.78,) * 3 + (1,))

    # Margin grit inside recessed joints & protected kerb shoulders
    margin = g.spread(abs_raw, 0.58, 0.96)
    grit_w = g.scalar("MULTIPLY", margin, g.scalar("MAXIMUM", g.scalar("MULTIPLY", joint_mask, 0.92), g.scalar("MULTIPLY", micro_g, 0.42)))
    col = g.mix(g.scalar("MULTIPLY", grit_w, 0.68), col, (0.28, 0.27, 0.22, 1), mode="MULTIPLY")
    rough = g.mix(g.scalar("MULTIPLY", grit_w, 0.85), rough, (0.93,) * 3 + (1,))

    # Bridge & drum edge drainage runnels towards parapet outlets
    drain_n = g.noise(g.stretch(pos, (0.9, 0.9, 2.0)), 2.8, 3, 0.62)
    drain_edge = g.scalar("MULTIPLY", is_bridge, g.spread(abs_raw, 0.72, 0.98))
    drain_w = g.scalar("MULTIPLY", drain_edge, g.spread(drain_n, 0.28, 0.72))
    col = g.mix(g.scalar("MULTIPLY", drain_w, 0.48), col, (0.48, 0.50, 0.44, 1), mode="MULTIPLY")
    rough = g.mix(g.scalar("MULTIPLY", drain_w, 0.62), rough, (0.46,) * 3 + (1,))

    # Rounded lip relief in walked centre vs crisper grain on untouched margins & replacements
    lip_h = g.mix(lip_polish, m_sep.outputs[2], (0.52,) * 3 + (1,))
    b_pave = g.bump(g.mix(0.28, lip_h, micro_g), 0.011, 0.52)
    g.link(b_pave, "Normal", bevel_in)
    b_strength = g.scalar("MULTIPLY", active, g.scalar("ADD", 0.34, g.scalar("MULTIPLY", g.scalar("SUBTRACT", 1.0, g.scalar("MULTIPLY", band, 0.52)), 0.30)))
    g.link(b_pave, "Strength", b_strength)

    g.link(g.bsdf, "Base Color", g.mix(active, base_col, col))
    g.link(g.bsdf, "Roughness", g.mix(active, base_rough, rough))
    g.link(g.bsdf, "Normal", g.mix(active, base_bump, b_pave.outputs["Normal"]))


def _enhance_trim_wear(mat):
    """Add traffic-gated stair nosing wear and coping drip darkening on rear trim materials."""
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    base_col = bsdf.inputs["Base Color"].links[0].from_socket
    base_rough = bsdf.inputs["Roughness"].links[0].from_socket
    tree = mat.node_tree

    def add(kind, x, y, **attrs):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        for k, v in attrs.items():
            setattr(n, k, v)
        return n

    def lk(src, dst):
        links.new(src, dst)

    def mth(op, a, b, x, y):
        n = add("Math", x, y, operation=op)
        if isinstance(a, bpy.types.NodeSocket):
            lk(a, n.inputs[0])
        else:
            n.inputs[0].default_value = a
        if isinstance(b, bpy.types.NodeSocket):
            lk(b, n.inputs[1])
        else:
            n.inputs[1].default_value = b
        return n.outputs[0]

    def mpr(val, lo, hi, x, y):
        n = add("MapRange", x, y)
        lk(val, n.inputs[0])
        n.inputs[1].default_value = lo
        n.inputs[2].default_value = hi
        n.inputs[3].default_value = 0.0
        n.inputs[4].default_value = 1.0
        return n.outputs[0]

    def mx(w, a, b, x, y, mode="MIX"):
        n = add("MixRGB", x, y, blend_type=mode)
        if isinstance(w, bpy.types.NodeSocket):
            lk(w, n.inputs[0])
        else:
            n.inputs[0].default_value = w
        if isinstance(a, bpy.types.NodeSocket):
            lk(a, n.inputs[1])
        else:
            n.inputs[1].default_value = a
        if isinstance(b, bpy.types.NodeSocket):
            lk(b, n.inputs[2])
        else:
            n.inputs[2].default_value = b
        return n.outputs[0]

    t_attr = add("Attribute", -800, -400, attribute_name=TRAFFIC)
    t_sep = add("SeparateXYZ", -620, -400)
    lk(t_attr.outputs["Vector"], t_sep.inputs[0])
    u_sig, s_along, mode = t_sep.outputs
    is_stair_trim = mth("GREATER_THAN", mode, 0.5, -420, -420)
    is_coping = mth("LESS_THAN", mode, 0.5, -420, -560)

    e_attr = add("Attribute", -800, -650, attribute_name="Rear_Exposure")
    e_sep = add("SeparateXYZ", -620, -650)
    lk(e_attr.outputs["Vector"], e_sep.inputs[0])
    _eh, e_fall, e_active = e_sep.outputs

    # 1. Stair nosing trim (TerraceSteps_Nose* & Retaining_BendNose*): break up uniform bright bar
    abs_u = mth("ABSOLUTE", u_sig, 0.0, -420, -280)
    ped_band = mpr(abs_u, 0.72, 0.14, -220, -280)
    nosing = add("Attribute", -620, -200, attribute_name="Study_Nosing").outputs["Fac"]
    edge_raw = mpr(nosing, 0.05, 0.97, -420, -200)
    margin_subdue = mth("MULTIPLY", is_stair_trim, mth("MULTIPLY", edge_raw, mth("SUBTRACT", 1.0, ped_band, -40, -240), -40, -200), 120, -200)
    col = mx(mth("MULTIPLY", margin_subdue, 0.62, 260, -200), base_col, (0.72, 0.70, 0.66, 1), 420, -200, "MULTIPLY")
    rough = mx(mth("MULTIPLY", margin_subdue, 0.78, 260, -320), base_rough, (0.84,) * 3 + (1,), 420, -320)

    # 2. Rear coping drip-edge darkening below overhangs (never inherits stair mask!)
    geo = add("NewGeometry", -800, -820)
    n_sep = add("SeparateXYZ", -620, -820)
    lk(geo.outputs["Normal"], n_sep.inputs[0])
    side_or_under = mpr(n_sep.outputs["Z"], 0.35, -0.35, -420, -820)
    drip_n = add("TexNoise", -620, -980)
    lk(geo.outputs["Position"], drip_n.inputs["Vector"])
    drip_n.inputs["Scale"].default_value = 2.4
    drip_n.inputs["Detail"].default_value = 4.0
    drip_m = mth(
        "MULTIPLY",
        mth("MULTIPLY", e_active, is_coping, -220, -650),
        mth("MULTIPLY", side_or_under, mth("MULTIPLY", mpr(e_fall, 0.65, 0.0, -220, -760), mpr(drip_n.outputs["Fac"], 0.30, 0.72, -220, -920), -40, -800), -40, -700),
        120, -650,
    )
    col = mx(mth("MULTIPLY", drip_m, 0.36, 260, -650), col, (0.52, 0.50, 0.44, 1), 420, -650, "MULTIPLY")
    rough = mx(mth("MULTIPLY", drip_m, 0.40, 260, -760), rough, (0.52,) * 3 + (1,), 420, -760)

    lk(col, bsdf.inputs["Base Color"])
    lk(rough, bsdf.inputs["Roughness"])


def apply(scene, groups):
    """Apply staggered stair UVs, route-aligned Rear_Traffic, and paving/coping wear shaders."""
    from src.rear import finish

    stagger = stagger_stair_uvs(scene, groups)
    traffic = apply_traffic(scene, groups)
    flags_meta = ensure_flags_meta()
    if MAT_PAVING in bpy.data.materials:
        _wire_paving_shader(bpy.data.materials[MAT_PAVING], flags_meta)
    for tmat in (finish.S1_COPING, "MAT_Greybox_Stone_Trim"):
        if tmat in bpy.data.materials:
            _enhance_trim_wear(bpy.data.materials[tmat])
    return {"stagger": stagger, "traffic": traffic, "flags_meta": flags_meta.name}


def verify(scene, groups):
    """Verify Rear_Traffic strictly tags rear walkable routes/nosings & stays off kerbs/parapets."""
    allowed_objs = {
        "P3_TerraceSteps",
        "P3_RetainingWalls",
        "P4_ApproachRoad",
        "P5_LowerSteps",
        "P5_LowerShelf",
        "P5_Drum",
        "P5_DrumLeftBastion",
        "P5_RightLowDrum",
        "P5_MidSlopeRetaining",
    }
    stats = Counter()
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        at = ob.data.attributes.get(TRAFFIC)
        if ob.name not in allowed_objs:
            assert at is None, f"Unexpected Rear_Traffic on {ob.name}"
            continue
        if at is None:
            continue
        assert at.domain == "CORNER" and at.data_type == "FLOAT_VECTOR", ob.name
        vals = np.empty((len(ob.data.loops), 3), dtype="f")
        at.data.foreach_get("vector", vals.ravel())
        assert np.isfinite(vals).all(), ob.name
        active = vals[:, 2] > 0.5
        if np.any(active):
            assert float(vals[active, 0].min()) >= -1.001 and float(vals[active, 0].max()) <= 1.001, ob.name
        stats["objects"] += 1
        stats["active_loops"] += int(active.sum())
    assert stats["objects"] == len(allowed_objs), stats
    return dict(stats)
