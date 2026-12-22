"""Foreground branching shrubs, footprint litter and lower-bridge grass variation.

Replaces selected close-range flat-fan clumps from RearScree0..7 while consuming
the exact original RNG draws (including discarded meadow.clearing sprays) so
untouched shrubs and all 206 tree roots remain bit-for-bit identical.
"""

from math import cos, sin, tau

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from study.foliage import _Plant, WOODLAND
from study.masonry import Block
from . import bank_detail, meadow
from .mass import A, FRAME, sd, xy

SHRUB_WOOD = "STUDY_Foliage_Wood_RearShrubNear"
SHRUB_LEAVES = "STUDY_Foliage_Leaves_RearShrubNear"
LITTER_LEAVES = "STUDY_Foliage_Leaves_RearShrubLitter"
LITTER_CHIPS = "STUDY_Foliage_RearShrubChips"
BRIDGE_GRASS = "STUDY_Foliage_Leaves_RearBridgeGrass"
SOIL_ATTR = "Rear_ShrubSoil"

# Deterministic camera-independent foreground replacement envelopes in Rear A (S, D).
# Covers ray-traced close clumps in gate, gate_lat, walk, stair and lower_bridge_walk.
REPLACE_ZONES = (
    ("gate", (-28.0, -6.0, 150.0, 174.0)),
    ("stair", (25.0, 42.0, 182.0, 204.0)),
    ("lower_bridge", (74.0, 98.0, 166.0, 186.0)),
)


def _zone_for(s, d):
    for name, (s0, s1, d0, d1) in REPLACE_ZONES:
        if s0 <= s <= s1 and d0 <= d <= d1:
            return name
    return None


def _polyline_min_dist(pt_sd, lines):
    p = np.asarray(pt_sd, dtype=float)
    best = 1e9
    for line in lines:
        arr = np.asarray(line, dtype=float)[:, :2]
        if len(arr) < 2:
            continue
        seg = arr[1:] - arr[:-1]
        denom = np.einsum("ij,ij->i", seg, seg)
        valid = denom > 1e-8
        if not valid.any():
            continue
        t = np.clip(
            np.einsum("ij,ij->i", p - arr[:-1][valid], seg[valid]) / denom[valid],
            0.0,
            1.0,
        )
        proj = arr[:-1][valid] + t[:, None] * seg[valid]
        dmin = float(np.linalg.norm(p - proj, axis=1).min())
        if dmin < best:
            best = dmin
    return best


def _walk_clear(s, d, walkways, pad=2.05):
    return _polyline_min_dist((s, d), walkways) >= pad


def _add_folded_cluster(leaves_out, uvs_out, tints_out, base, axis, length, width, fold_deg, curl, slot, shade):
    """Attach a folded V-pair of upward-wound quads by their shared basal petiole.

    Both halves share the arched midrib (base -> mid -> tip) and map cleanly to
    the left and right halves of the Botanical diamond atlas tile.
    """
    d = np.asarray(axis, dtype=float)
    dn = np.linalg.norm(d)
    if dn < 1e-8:
        return
    d = d / dn
    # Keep spray predominantly upright/slanted so both V-halves have strictly positive normal.z.
    if d[2] > 0.78:
        d[2] = 0.78
        d = d / np.linalg.norm(d)
    elif d[2] < -0.15:
        d[2] = -0.15
        d = d / np.linalg.norm(d)

    ref = np.array((0.0, 0.0, 1.0)) if abs(d[2]) < 0.92 else np.array((1.0, 0.0, 0.0))
    side = np.cross(d, ref)
    side /= max(np.linalg.norm(side), 1e-8)
    up = np.cross(side, d)
    if up[2] < 0.0:
        side = -side
        up = -up

    half_w = 0.5 * length * width
    fold = np.deg2rad(fold_deg)
    cf, sf = cos(fold), sin(fold)
    # Slight downward droop/arch at tip and midrib curl
    p_base = np.asarray(base, dtype=float)
    p_mid = p_base + 0.40 * length * d + (curl * length * 0.14) * up
    p_tip = p_base + length * d - (curl * length * 0.22) * up
    p_wing_r = p_base + 0.40 * length * d + half_w * (cf * side + sf * up)
    p_wing_l = p_base + 0.40 * length * d + half_w * (-cf * side + sf * up)

    ox, oy = float(slot % 3), float(slot // 3)
    def tile_uv(u, v):
        return ((ox + u) / 3.0, (oy + v) / 2.0)

    # Right half: (base, wing_r, tip, mid)
    halves = (
        (
            [p_base, p_wing_r, p_tip, p_mid],
            [tile_uv(0.5, 0.0), tile_uv(1.0, 0.40), tile_uv(0.5, 1.0), tile_uv(0.5, 0.40)],
        ),
        (
            [p_base, p_mid, p_tip, p_wing_l],
            [tile_uv(0.5, 0.0), tile_uv(0.5, 0.40), tile_uv(0.5, 1.0), tile_uv(0.0, 0.40)],
        ),
    )
    for verts, uvs in halves:
        # Check winding so normal.z > 0.05 (prevents edge-on vertical cards and audit failures).
        e1 = verts[1] - verts[0]
        e2 = verts[2] - verts[0]
        n = np.cross(e1, e2)
        e3 = verts[3] - verts[0]
        n2 = np.cross(e2, e3)
        nt = 0.5 * (n + n2)
        nlen = np.linalg.norm(nt)
        if nlen < 1e-8:
            continue
        if nt[2] < 0.0:
            verts = [verts[0], verts[3], verts[2], verts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            nt = -nt
        if nt[2] / nlen < 0.06:
            # Lift the outer wing slightly so even steep leaves remain upward-wound.
            dz_fix = 0.018 * length
            verts = [verts[0], verts[1] + np.array((0, 0, dz_fix)), verts[2], verts[3]]
            e1 = verts[1] - verts[0]
            e2 = verts[2] - verts[0]
            e3 = verts[3] - verts[0]
            nt = 0.5 * (np.cross(e1, e2) + np.cross(e2, e3))
            nlen = np.linalg.norm(nt)
            if nlen < 1e-8 or nt[2] / nlen <= 0.01:
                continue
        # Double-check area of both constituent triangles
        a1 = 0.5 * np.linalg.norm(np.cross(verts[1] - verts[0], verts[2] - verts[0]))
        a2 = 0.5 * np.linalg.norm(np.cross(verts[2] - verts[0], verts[3] - verts[0]))
        if a1 < 1e-8 or a2 < 1e-8:
            continue
        leaves_out.append(np.asarray(verts, dtype=float))
        uvs_out.append(np.asarray(uvs, dtype="f"))
        tints_out.append(int(shade))


def _grow_branching_shrub(rec, wood_plant, leaves_out, uvs_out, tints_out, litter_leaves, litter_uvs, litter_tints, chips_block, scree_bvh, terrain, stone, walkways, soil_sites):
    """Build one multi-stem forked shrub with attached folded leaf clusters and litter."""
    j, patch_idx, seat_idx = rec["j"], rec["patch"], rec["seat"]
    rng = np.random.default_rng(np.random.SeedSequence([128870, j, patch_idx, seat_idx]))
    rx, ry, rz = rec["root"]
    reach = rec["reach"]
    shade = rec["shade"]
    root_p = np.array((rx, ry, rz), dtype=float)
    slot_map = (1, 2, 1, 1, 0, 1, 0, 1, 0)
    base_slot = slot_map[shade]

    # Slightly cap oversized clumps very near walls/paths
    max_r = min(reach * 1.15, max(0.28, rec["gap"] * 0.72))
    n_stems = int(rng.integers(3, 6)) if max_r >= 0.42 else 3
    phase = rng.uniform(0.0, tau)
    stem_r0 = max(0.0085, 0.022 * max_r)
    stems_built = 0

    def node_ok(pt):
        if stone.find_nearest(pt, 0.065)[0] is not None:
            return False
        s_n, d_n = sd(float(pt[0]), float(pt[1]))
        if not _walk_clear(s_n, d_n, walkways, pad=1.95):
            return False
        return True

    def add_seg(a, b, r0, r1, sides=5):
        # _Plant.branch skips segments < 0.5 m; shrub stems need fine short frusta!
        va, vb = Vector(a), Vector(b)
        delta = vb - va
        if delta.length < 0.025:
            return False
        d = delta.normalized()
        u = d.orthogonal().normalized()
        v = d.cross(u)
        idx = len(wood_plant.bark)
        for p, r in ((va - 0.35 * r0 * d, float(r0)), (vb + 0.35 * r1 * d, float(r1))):
            for k in range(sides):
                phi = tau * k / sides
                wood_plant.bark.append(p + u * (r * cos(phi)) + v * (r * sin(phi)))
        wood_plant.faces.append(tuple(reversed(range(idx, idx + sides))))
        wood_plant.faces.append(tuple(range(idx + sides, idx + 2 * sides)))
        for k in range(sides):
            i0, j0 = idx + k, idx + (k + 1) % sides
            wood_plant.faces.append((i0, j0, j0 + sides, i0 + sides))
        return True

    leaf_count_before = len(leaves_out)
    for si in range(n_stems):
        az = phase + si * (tau / n_stems) + rng.uniform(-0.42, 0.42)
        out_xy = np.array((cos(az), sin(az), 0.0))
        side_xy = np.array((-sin(az), cos(az), 0.0))
        off_root = rng.uniform(0.0, 0.08 * max_r)
        s_start = root_p + off_root * out_xy - np.array((0.0, 0.0, rng.uniform(0.04, 0.07)))
        # Ensure stem base actually penetrates terrain at its offset
        hit_s = terrain.ray_cast((s_start[0], s_start[1], rz + 1.5), (0, 0, -1), 3.0)
        if hit_s[0] is None:
            continue
        s_start[2] = float(hit_s[0].z) - rng.uniform(0.04, 0.07)

        stem_len = max_r * rng.uniform(0.55, 0.92)
        tilt = rng.uniform(0.32, 0.72)
        stem_dir = out_xy * sin(tilt) + np.array((0.0, 0.0, cos(tilt)))
        stem_dir += side_xy * rng.uniform(-0.18, 0.18)
        stem_dir /= np.linalg.norm(stem_dir)
        fork_t = rng.uniform(0.32, 0.62)
        p_fork = s_start + (stem_len * fork_t + 0.05) * stem_dir
        if not node_ok(p_fork):
            continue
        add_seg(s_start, p_fork, stem_r0 * rng.uniform(0.85, 1.15), stem_r0 * 0.64, sides=5)
        stems_built += 1

        # 2-3 secondary forked branches at staggered heights
        n_sec = int(rng.integers(2, 4))
        for bi in range(n_sec):
            baz = az + rng.uniform(-0.85, 0.85) + (bi - 0.5 * (n_sec - 1)) * 0.55
            b_tilt = rng.uniform(0.45, 1.18)
            b_dir = np.array((cos(baz) * sin(b_tilt), sin(baz) * sin(b_tilt), cos(b_tilt)))
            b_len = max_r * rng.uniform(0.38, 0.70)
            p_b = p_fork + b_len * b_dir
            # Keep branch above local ground
            hg = terrain.ray_cast((p_b[0], p_b[1], p_b[2] + 1.5), (0, 0, -1), 3.0)
            if hg[0] is not None:
                p_b[2] = max(p_b[2], float(hg[0].z) + 0.055)
            if not node_ok(p_b):
                continue
            add_seg(p_fork, p_b, stem_r0 * 0.56, 0.0042, sides=4)

            # 2-4 short lateral shoots along each secondary branch
            n_lat = int(rng.integers(2, 5))
            for li in range(n_lat):
                lt = 0.25 + 0.72 * (li / max(1, n_lat - 1)) + rng.uniform(-0.08, 0.08)
                lt = float(np.clip(lt, 0.18, 0.98))
                p_lat0 = p_fork + lt * (p_b - p_fork)
                laz = baz + ((-1) ** li) * rng.uniform(0.45, 1.15)
                l_elev = rng.uniform(0.18, 0.92)
                l_dir = np.array((cos(laz) * cos(l_elev), sin(laz) * cos(l_elev), sin(l_elev)))
                l_len = max_r * rng.uniform(0.18, 0.36)
                p_lat1 = p_lat0 + l_len * l_dir
                if not node_ok(p_lat1):
                    continue
                add_seg(p_lat0, p_lat1, 0.0055, 0.0028, sides=3)

                # Attach folded leaf clusters DIRECTLY at twig/shoot nodes (zero detached cards)
                n_cl = int(rng.integers(2, 4))
                for ci in range(n_cl):
                    ct = 0.45 + 0.55 * (ci / max(1, n_cl - 1))
                    anchor = p_lat0 + ct * (p_lat1 - p_lat0)
                    caz = laz + rng.uniform(-1.1, 1.1)
                    cel = rng.uniform(0.22, 0.88)
                    cdir = np.array((cos(caz) * cos(cel), sin(caz) * cos(cel), sin(cel)))
                    # Finer sprays than old 0.6-0.9 m fans
                    c_len = float(np.clip(max_r * rng.uniform(0.20, 0.40), 0.11, 0.32))
                    c_wid = rng.uniform(0.62, 0.88)
                    fold_deg = rng.uniform(18.0, 34.0)
                    curl = rng.uniform(0.22, 0.55)
                    local_shade = shade if rng.random() > 0.22 else int(rng.choice([0, 2, 3, 4]))
                    local_slot = slot_map[local_shade]
                    _add_folded_cluster(
                        leaves_out, uvs_out, tints_out,
                        anchor, cdir, c_len, c_wid, fold_deg, curl, local_slot, local_shade,
                    )

            # Terminal crown cluster right at secondary branch tip
            for ti in range(2):
                taz = baz + rng.uniform(-0.8, 0.8)
                tel = rng.uniform(0.24, 0.80)
                tdir = np.array((cos(taz) * cos(tel), sin(taz) * cos(tel), sin(tel)))
                t_len = float(np.clip(max_r * rng.uniform(0.22, 0.42), 0.13, 0.34))
                _add_folded_cluster(
                    leaves_out, uvs_out, tints_out,
                    p_b, tdir, t_len, rng.uniform(0.64, 0.90),
                    rng.uniform(19.0, 33.0), rng.uniform(0.24, 0.50),
                    base_slot, shade,
                )

    if stems_built == 0 or len(leaves_out) == leaf_count_before:
        return False

    # Sparse organic root-soil record (non-circular noise-modulated blend)
    soil_sites.append((rx, ry, max_r * rng.uniform(0.65, 1.05), rng.uniform(0.35, 0.72)))

    # Footprint litter: fallen leaves, exposed dead twigs and embedded chips
    # Query landscape terrain, exclude paving/masonry and walkways, avoid circular patches.
    n_fallen = int(rng.integers(5, 12))
    for _ in range(n_fallen):
        ang = rng.uniform(0.0, tau)
        rad = max_r * rng.uniform(0.25, 1.15)
        lx = rx + cos(ang) * rad
        ly = ry + sin(ang) * rad
        ls, ld = sd(lx, ly)
        if meadow.clearing(ls, ld) or not _walk_clear(ls, ld, walkways, pad=2.0):
            continue
        hit = terrain.ray_cast((lx, ly, rz + 1.8), (0, 0, -1), 3.6)
        if hit[0] is None or hit[1].z < 0.38:
            continue
        p_g = np.array((hit[0].x, hit[0].y, hit[0].z))
        if stone.find_nearest(p_g, 0.12)[0] is not None:
            continue
        n_g = np.array((hit[1].x, hit[1].y, hit[1].z))
        # Build a small slightly curled fallen leaf following terrain normal
        tang = np.array((cos(rng.uniform(0, tau)), sin(rng.uniform(0, tau)), 0.0))
        tang = tang - n_g * float(np.dot(tang, n_g))
        tl = np.linalg.norm(tang)
        if tl < 1e-6:
            continue
        tang /= tl
        f_len = rng.uniform(0.055, 0.115)
        f_base = p_g + n_g * rng.uniform(0.004, 0.009) - 0.35 * f_len * tang
        l_shade = int(rng.choice([2, 3, 4, 5]))
        _add_folded_cluster(
            litter_leaves, litter_uvs, litter_tints,
            f_base, tang, f_len, rng.uniform(0.72, 0.96),
            rng.uniform(10.0, 22.0), rng.uniform(0.10, 0.25),
            slot_map[l_shade], l_shade,
        )

    # 1-2 short exposed half-embedded dead twigs inside clump footprint
    n_twigs = int(rng.integers(1, 3))
    for _ in range(n_twigs):
        ang = rng.uniform(0.0, tau)
        rad = max_r * rng.uniform(0.18, 0.85)
        tx0, ty0 = rx + cos(ang) * rad, ry + sin(ang) * rad
        tdir_ang = rng.uniform(0.0, tau)
        tlen = rng.uniform(0.12, 0.28)
        tx1, ty1 = tx0 + cos(tdir_ang) * tlen, ty0 + sin(tdir_ang) * tlen
        ts0, td0 = sd(tx0, ty0)
        ts1, td1 = sd(tx1, ty1)
        if not _walk_clear(ts0, td0, walkways, pad=2.0) or not _walk_clear(ts1, td1, walkways, pad=2.0):
            continue
        h0 = terrain.ray_cast((tx0, ty0, rz + 1.5), (0, 0, -1), 3.0)
        h1 = terrain.ray_cast((tx1, ty1, rz + 1.5), (0, 0, -1), 3.0)
        if h0[0] is None or h1[0] is None:
            continue
        p0 = np.array((h0[0].x, h0[0].y, h0[0].z - 0.012))
        p1 = np.array((h1[0].x, h1[0].y, h1[0].z + 0.010))
        if stone.find_nearest(p0, 0.12)[0] is not None or stone.find_nearest(p1, 0.12)[0] is not None:
            continue
        add_seg(p0, p1, rng.uniform(0.006, 0.011), rng.uniform(0.003, 0.0055), sides=4)

    # 1-3 embedded rock chips around base, skipping spots near existing RearScree gravel
    n_chips = int(rng.integers(1, 4))
    for _ in range(n_chips):
        ang = rng.uniform(0.0, tau)
        rad = max_r * rng.uniform(0.28, 1.05)
        cx, cy = rx + cos(ang) * rad, ry + sin(ang) * rad
        cs, cd = sd(cx, cy)
        if meadow.clearing(cs, cd) or not _walk_clear(cs, cd, walkways, pad=2.05):
            continue
        hit = terrain.ray_cast((cx, cy, rz + 1.5), (0, 0, -1), 3.0)
        if hit[0] is None or hit[1].z < 0.48:
            continue
        p_c, n_c = hit[0], hit[1]
        if stone.find_nearest(p_c, 0.14)[0] is not None:
            continue
        if scree_bvh is not None and scree_bvh.find_nearest(p_c, 0.15)[0] is not None:
            continue
        c_rad = rng.uniform(0.022, 0.068)
        bank_detail._flake(chips_block, rng, p_c, n_c, c_rad)

    return True


def _write_leaves_obj(collection, name, cards, uvs, tints, mats):
    if not cards:
        return None
    arr = np.asarray(cards, dtype=float)
    pts = arr.reshape(-1, 3)
    center = pts.mean(axis=0)
    faces = np.arange(len(pts), dtype=np.int32).reshape(-1, 4).tolist()
    tints_arr = np.asarray(tints, dtype=np.int32)
    indices, inverse = np.unique(tints_arr, return_inverse=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((pts - center).tolist(), [], faces)
    for i in indices:
        mesh.materials.append(mats[int(i)])
    uv_layer = mesh.uv_layers.new(name="Botanical", do_init=False)
    uv_layer.data.foreach_set("uv", np.asarray(uvs, dtype="f").ravel())
    mesh.polygons.foreach_set("material_index", inverse.astype(np.int32))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj["foliage_cards"] = True
    collection.objects.link(obj)
    return obj


def _apply_shrub_soil_shader():
    """Subtly darken and roughen soil under replaced shrub footprints (non-circular noise mask)."""
    from .upper.common import MAT_ROCK
    mat = bpy.data.materials.get(MAT_ROCK)
    if mat is None or mat.node_tree is None:
        return False
    tree = mat.node_tree
    if any(n.type == "ATTRIBUTE" and n.attribute_name == SOIL_ATTR for n in tree.nodes):
        return False
    # Attach strictly inside the bank branch (leaving approved meadow wear graph intact).
    output = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    if not output.inputs["Surface"].links:
        return False
    top = output.inputs["Surface"].links[0].from_node
    if top.type != "MIX_SHADER" or not top.inputs[2].links:
        return False
    bsdf = top.inputs[2].links[0].from_node
    if bsdf.type != "BSDF_PRINCIPLED":
        return False
    bc_src = bsdf.inputs["Base Color"].links[0].from_socket
    rg_src = bsdf.inputs["Roughness"].links[0].from_socket
    attr = tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = SOIL_ATTR
    attr.location = (bsdf.location.x - 520, bsdf.location.y + 420)
    geo = tree.nodes.new("ShaderNodeNewGeometry")
    geo.location = (bsdf.location.x - 760, bsdf.location.y + 240)
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.location = (bsdf.location.x - 520, bsdf.location.y + 240)
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 4.0
    tree.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    mod = tree.nodes.new("ShaderNodeMath")
    mod.operation = "MULTIPLY"
    mod.location = (bsdf.location.x - 300, bsdf.location.y + 380)
    tree.links.new(attr.outputs["Fac"], mod.inputs[0])
    tree.links.new(noise.outputs["Fac"], mod.inputs[1])
    mix_c = tree.nodes.new("ShaderNodeMixRGB")
    mix_c.blend_type = "MIX"
    mix_c.location = (bsdf.location.x - 140, bsdf.location.y + 380)
    mix_c.inputs[2].default_value = (0.041, 0.029, 0.017, 1.0)
    tree.links.new(mod.outputs[0], mix_c.inputs[0])
    tree.links.new(bc_src, mix_c.inputs[1])
    tree.links.new(mix_c.outputs[0], bsdf.inputs["Base Color"])
    mix_r = tree.nodes.new("ShaderNodeMixRGB")
    mix_r.blend_type = "MIX"
    mix_r.location = (bsdf.location.x - 140, bsdf.location.y + 180)
    mix_r.inputs[2].default_value = (0.94, 0.94, 0.94, 1.0)
    tree.links.new(mod.outputs[0], mix_r.inputs[0])
    tree.links.new(rg_src, mix_r.inputs[1])
    tree.links.new(mix_r.outputs[0], bsdf.inputs["Roughness"])
    return True


def _write_shrub_soil_attr(scene, soil_sites):
    """Write irregular non-circular root-soil darkening factor onto P3_RockHill."""
    obj = scene.objects.get("P3_RockHill")
    if obj is None or not soil_sites:
        return 0
    mesh = obj.data
    coords = np.empty((len(mesh.vertices), 3), dtype="f")
    mesh.vertices.foreach_get("co", coords.ravel())
    # Low-frequency world wobble so patches never read as circular discs.
    wob = (
        0.28 * np.sin(2.3 * coords[:, 0] + 1.7 * coords[:, 1])
        + 0.19 * np.cos(3.7 * coords[:, 1] - 2.9 * coords[:, 0] + 0.8)
    )
    field = np.zeros(len(coords), dtype="f")
    for sx, sy, sr, strength in soil_sites:
        dist = np.hypot(coords[:, 0] - sx, coords[:, 1] - sy) + wob * sr * 0.45
        val = np.clip((sr - dist) / max(sr * 0.65, 0.15), 0.0, 1.0)
        val = val * val * (3.0 - 2.0 * val) * float(strength)
        field = np.maximum(field, val.astype("f"))
    attr = mesh.attributes.get(SOIL_ATTR) or mesh.attributes.new(SOIL_ATTR, "FLOAT", "POINT")
    attr.data.foreach_set("value", field)
    return int(np.count_nonzero(field > 0.02))


def _build_bridge_bank_grass(group, terrain, stone, walkways):
    """§1 item 4: Irregular grass height, dead stems and soil gaps on lower bridge bank."""
    mats = [bpy.data.materials[f"STUDY_Foliage_Sward{i}"] for i in range(5)]
    plant = _Plant(group, "RearBridgeGrass", 25641, mats, (), grass=True)
    rng = plant.rng
    seats = []
    # Lower bridge bank envelope (S 70..98, D 164..184), clear of bridge & steps.
    for s, d in rng.uniform((70.0, 164.0), (98.0, 184.0), (2600, 2)):
        if not _walk_clear(s, d, walkways, pad=2.35):
            continue
        x, y = xy(s, d)
        hit = terrain.ray_cast((x, y, 180.0), (0, 0, -1))
        if hit[0] is None or hit[1].z < 0.36 or hit[0].z < 38.0 or hit[0].z > 58.0:
            continue
        p = hit[0]
        gap = stone.find_nearest(p, 1.8)[3]
        if gap is not None and gap < 0.18:
            continue
        # Patchy bare soil gaps vs tall dry tufts & dead stems
        patch = (
            0.48
            + 0.28 * sin(0.75 * s + 0.55 * d)
            + 0.24 * cos(1.45 * d - 0.85 * s + 0.6)
            + 0.16 * sin(2.9 * s + 2.1 * d)
        )
        if patch < 0.34 or rng.random() > patch:
            continue
        max_h = 0.38 if patch > 0.68 else 0.21
        h = min((1.8 if gap is None else gap - 0.04) / 1.5, rng.uniform(0.06, max_h))
        if h < 0.055:
            continue
        # Elevated proportion of dry olive/straw tones (3, 4) for dead stems
        tone = int(rng.choice([0, 1, 2, 3, 3, 4, 4, 4]))
        seats.append((p.x, p.y, p.z - 0.012, h, tone))

    if seats:
        x, y, z, height, tint = np.repeat(np.asarray(seats), 9, axis=0).T
        roots = np.column_stack((x, y, z))
        angle = rng.uniform(0, tau, len(roots))
        out = np.column_stack((np.cos(angle), np.sin(angle), np.zeros(len(angle))))
        across = np.column_stack((-out[:, 1], out[:, 0], out[:, 2]))
        width = np.clip(height * 0.025, 0.0020, 0.0052) * rng.uniform(0.68, 1.20, len(x))
        across *= width[:, None]
        reach = height * rng.uniform(0.45, 1.0, len(x))
        bent = (out * rng.uniform(0.18, 0.88, (len(x), 1)) + (0.09, -0.06, 0)) * reach[:, None]
        knee = roots + 0.32 * bent
        knee[:, 2] += 0.56 * reach
        tips = roots + bent
        tips[:, 2] += reach * rng.uniform(0.68, 1.06, len(x))
        plant.leaves.extend(
            [
                np.stack((roots - across, knee - 0.66 * across, knee + 0.66 * across, roots + across), axis=1),
                np.stack((knee - 0.66 * across, tips - 0.08 * across, tips + 0.08 * across, knee + 0.66 * across), axis=1),
            ]
        )
        plant.tints.extend([tint.astype(int), tint.astype(int)])
    plant.finish()
    return len(seats)


def _trim_scree_object(obj, remove_ranges):
    """Delete only the selected polygon ranges from an existing RearScree{j} mesh.

    Keeps all untouched polygons' exact world-space vertices, UVs and material IDs.
    """
    if not remove_ranges:
        return 0
    mesh = obj.data
    n_polys = len(mesh.polygons)
    assert len(mesh.loops) == 4 * n_polys, (obj.name, len(mesh.loops), n_polys)
    keep = np.ones(n_polys, dtype=bool)
    for p0, p1 in remove_ranges:
        keep[p0:p1] = False
    kept_idx = np.flatnonzero(keep)
    removed = int(n_polys - len(kept_idx))
    if removed == 0:
        return 0

    loc = obj.location.copy()
    old_verts = np.empty((len(mesh.vertices), 3), dtype="f")
    mesh.vertices.foreach_get("co", old_verts.ravel())
    old_p_verts = np.empty((n_polys, 4), dtype=np.int32)
    mesh.polygons.foreach_get("vertices", old_p_verts.ravel())
    old_p_mats = np.empty(n_polys, dtype=np.int32)
    mesh.polygons.foreach_get("material_index", old_p_mats)
    old_uv = np.empty((n_polys * 4, 2), dtype="f")
    mesh.uv_layers["Botanical"].data.foreach_get("uv", old_uv.ravel())
    old_uv = old_uv.reshape(n_polys, 4, 2)
    old_mats = [m for m in mesh.materials]

    kept_p_verts = old_p_verts[kept_idx]
    kept_mats = old_p_mats[kept_idx]
    kept_uv = old_uv[kept_idx].reshape(-1, 2)

    used_v, inv_v = np.unique(kept_p_verts.ravel(), return_inverse=True)
    new_verts = old_verts[used_v]
    new_faces = inv_v.reshape(-1, 4).tolist()

    # Keep only still-used materials, preserving order
    used_m, inv_m = np.unique(kept_mats, return_inverse=True)
    new_mats = [old_mats[int(i)] for i in used_m]

    new_mesh = bpy.data.meshes.new(mesh.name + "_trimmed")
    new_mesh.from_pydata(new_verts.tolist(), [], new_faces)
    for m in new_mats:
        new_mesh.materials.append(m)
    uv_layer = new_mesh.uv_layers.new(name="Botanical", do_init=False)
    uv_layer.data.foreach_set("uv", kept_uv.ravel())
    new_mesh.polygons.foreach_set("material_index", inv_m.astype(np.int32))
    new_mesh.update()

    old_name = mesh.name
    obj.data = new_mesh
    obj.location = loc
    bpy.data.meshes.remove(mesh, do_unlink=True)
    new_mesh.name = old_name
    return removed


def _replay_scree_candidates(ground, mats, walkways):
    """Exact deterministic replay of landscape.py:751-800 RearScree0..7 generation."""
    rng = np.random.default_rng(12887)
    all_recs = {j: [] for j in range(8)}
    scree_data = {}
    for j in range(8):
        srng = np.random.default_rng(3901 + j)
        poly_cursor = 0
        # Keep lists only when building fresh
        for patch_idx, (s, d) in enumerate(rng.uniform((-123 + j * 32, 107), (-91 + j * 32, 219), (800, 2))):
            x, y = xy(s, d)
            hit = ground(x, y)
            if not hit:
                continue
            z, up, gap = hit
            if gap < 0.47 or z < 14 or up < 0.23:
                continue
            patch = (
                sin(0.28 * s + 0.18 * d)
                + 0.67 * cos(0.46 * d - 0.08 * s)
                + 0.53 * sin(0.79 * s + 0.24 * d)
            )
            if patch < -0.27 and gap > 3.0 and rng.random() < 0.88:
                continue
            shade = int(rng.choice([0, 1, 2, 3, 4]))
            seat_idx = 0
            for a, b in rng.normal(0, 1.16, (rng.integers(2, 6), 2)):
                hit = ground(x + a, y + b)
                if not hit:
                    continue
                z, up, gap = hit
                reach = min(0.39 * gap, rng.uniform(0.32, 0.91) * (0.58 + 0.48 * up))
                if reach < 0.14:
                    continue
                n = int(srng.integers(13, 23))
                rng.normal(size=(n, 3))
                rng.uniform(0.14, 1.8, n)
                srng.normal(size=(n, 3))
                srng.uniform(0.64, 1.35, n)
                srng.uniform(0.35, 0.62, n)
                rng.integers(n, size=n * 2)
                rng.uniform(0.34, 0.95, (2 * n, 1))
                rng.normal(size=(2 * n, 3))
                srng.normal(size=(2 * n, 3))
                srng.uniform(0.64, 1.35, 2 * n)
                srng.uniform(0.35, 0.62, 2 * n)
                s_c, d_c = sd(x + a, y + b)
                if not meadow.clearing(s_c, d_c):
                    p0, p1 = poly_cursor, poly_cursor + 3 * n
                    poly_cursor = p1
                    zone = _zone_for(s_c, d_c)
                    selected = (
                        zone is not None
                        and gap >= 0.47
                        and _walk_clear(s_c, d_c, walkways, pad=2.0)
                    )
                    all_recs[j].append({
                        "j": j,
                        "patch": patch_idx,
                        "seat": seat_idx,
                        "root": (float(x + a), float(y + b), float(z)),
                        "sd": (float(s_c), float(d_c)),
                        "up": float(up),
                        "gap": float(gap),
                        "reach": float(reach),
                        "shade": shade,
                        "n": n,
                        "polys": (p0, p1),
                        "zone": zone,
                        "selected": bool(selected),
                    })
                seat_idx += 1
        scree_data[j] = poly_cursor
    return all_recs, scree_data


def _finish_near_additions(scene, group, selected_recs, terrain, stone, mats, walkways):
    scree_obj = scene.objects.get(bank_detail.STONE_NAME)
    scree_bvh = None
    if scree_obj is not None:
        m = scree_obj.data
        scree_bvh = BVHTree.FromPolygons(
            [scree_obj.matrix_world @ v.co for v in m.vertices],
            [tuple(p.vertices) for p in m.polygons],
        )

    wood_plant = _Plant(group, "RearShrubNear", 128871, mats, (), twigs=True)
    leaves_out, uvs_out, tints_out = [], [], []
    litter_leaves, litter_uvs, litter_tints = [], [], []
    chips_block = Block(LITTER_CHIPS)
    soil_sites = []
    replaced = []
    for rec in selected_recs:
        ok = _grow_branching_shrub(
            rec, wood_plant, leaves_out, uvs_out, tints_out,
            litter_leaves, litter_uvs, litter_tints,
            chips_block, scree_bvh, terrain, stone, walkways, soil_sites,
        )
        if ok:
            replaced.append(rec)

    wood_plant.finish()
    _write_leaves_obj(group, SHRUB_LEAVES, leaves_out, uvs_out, tints_out, mats)
    _write_leaves_obj(group, LITTER_LEAVES, litter_leaves, litter_uvs, litter_tints, mats)
    n_chips = len(chips_block.bm.faces) // 16
    if chips_block.bm.faces:
        chips_obj = chips_block.place(group)
        chips_obj["faces_per_bed"] = 16
    else:
        chips_block.bm.free()
    soil_verts = _write_shrub_soil_attr(scene, soil_sites)
    _apply_shrub_soil_shader()
    bridge_tufts = _build_bridge_bank_grass(group, terrain, stone, walkways)

    zone_counts = {}
    for rec in replaced:
        zname = rec["zone"]
        zone_counts[zname] = zone_counts.get(zname, 0) + 1

    return {
        "replaced_clumps": len(replaced),
        "replaced_by_zone": zone_counts,
        "removed_old_cards": sum(rec["polys"][1] - rec["polys"][0] for rec in replaced),
        "new_shrub_cards": len(leaves_out),
        "new_litter_cards": len(litter_leaves),
        "new_wood_polys": len(wood_plant.faces),
        "new_chips": n_chips,
        "bridge_grass_tufts": bridge_tufts,
        "soil_vertices": soil_verts,
        "manifest": replaced,
    }


def replace_in_scene(scene, group, terrain, stone, walkways):
    """Incrementally replace selected RearScree0..7 clumps on the accepted banks scene."""
    mats = [bpy.data.materials["STUDY_Foliage_" + name + "_Spray"] for name, _ in WOODLAND[:9]]

    def ground(x, y):
        origin = (x, y, 180.0)
        p, n, _, _ = terrain.ray_cast(origin, (0, 0, -1))
        if p is None or p.z < 8 or n.z < 0.14:
            return None
        if stone.ray_cast(origin, (0, 0, -1), 180.01 - p.z)[0] is not None:
            return None
        dist = stone.find_nearest(p, 12)[3]
        return p.z, n.z, 12 if dist is None else dist

    all_recs, scree_totals = _replay_scree_candidates(ground, mats, walkways)
    for j in range(8):
        obj = scene.objects[f"STUDY_Foliage_Leaves_RearScree{j}"]
        assert len(obj.data.polygons) == scree_totals[j], (
            f"RearScree{j} replay mismatch: {len(obj.data.polygons)} != {scree_totals[j]}"
        )

    selected = [r for j in range(8) for r in all_recs[j] if r["selected"]]
    stats = _finish_near_additions(scene, group, selected, terrain, stone, mats, walkways)

    # Remove ONLY the clumps that actually succeeded in building replacements.
    by_j = {j: [] for j in range(8)}
    for rec in stats["manifest"]:
        by_j[rec["j"]].append(rec["polys"])
    removed_total = 0
    for j in range(8):
        obj = scene.objects[f"STUDY_Foliage_Leaves_RearScree{j}"]
        removed_total += _trim_scree_object(obj, by_j[j])
    assert removed_total == stats["removed_old_cards"], (removed_total, stats["removed_old_cards"])
    return stats


def build_scree(scene, group, ground, terrain, stone, mats, walkways):
    """Fresh full-build replacement for landscape.py lines 751-800."""
    rng = np.random.default_rng(12887)
    all_selected = []
    scrub_count = 0
    for j in range(8):
        shrub = _Plant(group, f"RearScree{j}", 3901 + j, mats, [], twigs=True)
        poly_cursor = 0
        for patch_idx, (s, d) in enumerate(rng.uniform((-123 + j * 32, 107), (-91 + j * 32, 219), (800, 2))):
            x, y = xy(s, d)
            hit = ground(x, y)
            if not hit:
                continue
            z, up, gap = hit
            if gap < 0.47 or z < 14 or up < 0.23:
                continue
            patch = (
                sin(0.28 * s + 0.18 * d)
                + 0.67 * cos(0.46 * d - 0.08 * s)
                + 0.53 * sin(0.79 * s + 0.24 * d)
            )
            if patch < -0.27 and gap > 3.0 and rng.random() < 0.88:
                continue
            shade = int(rng.choice([0, 1, 2, 3, 4]))
            seat_idx = 0
            for a, b in rng.normal(0, 1.16, (rng.integers(2, 6), 2)):
                hit = ground(x + a, y + b)
                if not hit:
                    continue
                z, up, gap = hit
                reach = min(0.39 * gap, rng.uniform(0.32, 0.91) * (0.58 + 0.48 * up))
                if reach < 0.14:
                    continue
                n = shrub.rng.integers(13, 23)
                origin = np.tile((x + a, y + b, z - 0.028), (n, 1))
                direction = rng.normal(size=origin.shape)
                direction[:, 2] = rng.uniform(0.14, 1.8, n)
                shrub.spray(origin, reach, shade, 0.73, direction)
                stems = shrub.leaves[-1][rng.integers(n, size=n * 2)]
                tips = stems[:, 0] + (stems[:, 2] - stems[:, 0]) * rng.uniform(
                    0.34, 0.95, (2 * n, 1)
                )
                shrub.spray(
                    tips,
                    reach * 0.62,
                    shade,
                    0.72,
                    rng.normal(size=tips.shape) + (0, 0, 0.45),
                )
                s_c, d_c = sd(x + a, y + b)
                if meadow.clearing(s_c, d_c):
                    del shrub.leaves[-2:]
                    del shrub.tints[-2:]
                else:
                    zone = _zone_for(s_c, d_c)
                    selected = (
                        zone is not None
                        and gap >= 0.47
                        and _walk_clear(s_c, d_c, walkways, pad=2.0)
                    )
                    if selected:
                        # Record exact placeholder range then pop after keeping RNG synced.
                        del shrub.leaves[-2:]
                        del shrub.tints[-2:]
                        all_selected.append({
                            "j": j,
                            "patch": patch_idx,
                            "seat": seat_idx,
                            "root": (float(x + a), float(y + b), float(z)),
                            "sd": (float(s_c), float(d_c)),
                            "up": float(up),
                            "gap": float(gap),
                            "reach": float(reach),
                            "shade": shade,
                            "n": int(n),
                            "polys": (poly_cursor, poly_cursor + 3 * int(n)),
                            "zone": zone,
                            "selected": True,
                        })
                    poly_cursor += 3 * int(n)
                    scrub_count += 1
                seat_idx += 1
        shrub.finish()
    # Finish near shrubs + litter + bridge grass (expects RearScree stone already built when called after bank_detail)
    stats = _finish_near_additions(scene, group, all_selected, terrain, stone, mats, walkways)
    stats["scrub"] = scrub_count
    stats["rng"] = rng
    return stats
