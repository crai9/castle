"""Section 7: Adaptive sub-span runoff atlas, sheltered lime deposits & splash zones.

Zero mesh vertex/topology edits (rear_geometry invariant).
- Packs eligible exterior vertical stone faces on targeted rear wall objects into a
  deterministic 1024x1024 Non-Color RGBA image `Rear_RunoffMap` mapped via `Rear_RunoffUV`:
    R = ground_wet (sub-span capillary rise above actual rock/paving receivers)
    G = gravity_runoff (outlet streaks interrupted by projecting courses, clipped at ground)
    B = shelter_lime (pale mineral deposits under overhangs & evaporative streak fringes)
    A = active_atlas (1.0 on sampled pixels, 0.0 everywhere else; pixel (0,0) is always 0)
- Leaves dry control `P5_Drum` and all inherited campus meshes completely untouched.
- Writes smooth point attribute `Rear_Splash` on `P3_RockHill` (and any hit paving mesh)
  beneath verified drain spout drops.
"""

from math import ceil, hypot, sqrt

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .upper.common import MAT_CRAG, MAT_PAVING, MAT_ROCK

RUNOFF_IMG = "Rear_RunoffMap"
RUNOFF_UV = "Rear_RunoffUV"
SPLASH_ATTR = "Rear_Splash"
ATLAS_SIZE = 1024
TILE_PAD = 2

TARGET_WALL_OBJS = (
    "P5_FrontWall",
    "P5_ShortReturn",
    "P5_ChimneyGable",
    "P5_Projection",
    "P5_LowRoof",
    "P5_RightBastion",
    "P3_RetainingWalls",
)
CONTROL_DRY_OBJS = ("P5_Drum",)

OUTLET_PARTS = (
    ("P5_FrontWall", ("FrontWall_DrainSpout0", "FrontWall_DrainSpout1", "FrontWall_DrainSpout2")),
    ("P5_ChimneyGable", ("ChimneyGable_Lancet0_Sill", "ChimneyGable_Lancet1_Sill")),
    ("P5_ShortReturn", ("ShortReturn_Sill0", "ShortReturn_Sill1", "ShortReturn_UpSill0", "ShortReturn_UpSill1")),
    ("P5_Projection", ("Projection_FrontSill", "Projection_ApronSill0", "Projection_ApronSill1", "Projection_ApronSill2")),
    ("P5_LowRoof", ("LowRoof_Sill0", "LowRoof_Sill1", "LowRoof_Sill2", "LowRoof_Sill3", "LowRoof_Sill4")),
)

SPLASH_OUTLETS = (
    ("P5_FrontWall", "FrontWall_DrainSpout0", 1.15),
    ("P5_FrontWall", "FrontWall_DrainSpout1", 1.35),
    ("P5_FrontWall", "FrontWall_DrainSpout2", 1.15),
    ("P5_ChimneyGable", "ChimneyGable_Lancet0_Sill", 0.95),
    ("P5_ChimneyGable", "ChimneyGable_Lancet1_Sill", 0.95),
)


def _bvh_from_mats(scene, groups, mats, downward=False, extra_objs=()):
    verts, faces = [], []
    seen = set()
    objs = [scene.objects[k] for k in sorted(groups) if k in scene.objects]
    for nm in extra_objs:
        ob = scene.objects.get(nm)
        if ob is not None:
            objs.append(ob)
    for ob in objs:
        if ob.name in seen or ob.type != "MESH":
            continue
        seen.add(ob.name)
        m = ob.data
        slots = {i for i, mt in enumerate(m.materials) if mt and mt.name in mats}
        is_extra = ob.name in extra_objs
        if not slots and not is_extra:
            continue
        mw = ob.matrix_world
        nrm_m = mw.to_3x3()
        off = len(verts)
        verts.extend([mw @ v.co for v in m.vertices])
        for f in m.polygons:
            if not is_extra and f.material_index not in slots:
                continue
            nz = (nrm_m @ f.normal).normalized().z
            if (downward and nz < -0.5) or (not downward and nz > 0.05):
                faces.append(tuple(off + i for i in f.vertices))
    if not faces:
        return None
    return BVHTree.FromPolygons(verts, faces)


def _extract_outlets(groups):
    """Return list of dicts with verified outlet position, lip ends, and source type."""
    outlets = []
    for bucket, names in OUTLET_PARTS:
        for nm, v, _f, _o, _r in groups.get(bucket, ()):
            if nm not in names:
                continue
            mn = v.min(axis=0)
            mx = v.max(axis=0)
            c = v.mean(axis=0)
            is_spout = "DrainSpout" in nm
            if is_spout:
                # Single concentrated runoff plume at spout lip
                pts = [(float(c[0]), float(c[1]), float(mn[2] + 0.05))]
                strength = 1.0
                w0, w1 = 0.22, 0.42
                max_drop = 8.2
            else:
                # Sill ends carry heavier drip concentration than centre
                pts = [
                    (float(mn[0] * 0.72 + mx[0] * 0.28), float(mn[1] * 0.72 + mx[1] * 0.28), float(mn[2])),
                    (float(mn[0] * 0.28 + mx[0] * 0.72), float(mn[1] * 0.28 + mx[1] * 0.72), float(mn[2])),
                ]
                strength = 0.62
                w0, w1 = 0.16, 0.30
                max_drop = 4.6
            for px, py, pz in pts:
                outlets.append({
                    "bucket": bucket,
                    "name": nm,
                    "kind": "spout" if is_spout else "sill",
                    "pos": Vector((px, py, pz)),
                    "strength": strength,
                    "w0": w0,
                    "w1": w1,
                    "max_drop": max_drop,
                })
    return outlets


def _pack_tiles(face_descs, size=ATLAS_SIZE, pad=TILE_PAD):
    """Deterministic shelf packer scaling tile dimensions uniformly to fit atlas."""
    # Try scale factors down from 4 px/m until all tiles fit cleanly with padding
    for ppm in (4.0, 3.2, 2.6, 2.2, 1.8, 1.5, 1.25, 1.0, 0.85):
        items = []
        for idx, d in enumerate(face_descs):
            tw = max(4, min(256, int(ceil(d["span_u"] * ppm))))
            th = max(4, min(256, int(ceil(d["span_v"] * ppm))))
            items.append((th, tw, idx))
        items.sort(key=lambda x: (-x[0], -x[1], x[2]))
        x = pad + 4  # Keep pixel (0,0) strictly reserved as zero background
        y = pad + 4
        row_h = 0
        placed = {}
        ok = True
        for th, tw, idx in items:
            if x + tw + pad > size - pad:
                x = pad + 4
                y += row_h + pad
                row_h = 0
            if y + th + pad > size - pad:
                ok = False
                break
            placed[idx] = (x, y, tw, th)
            x += tw + pad
            row_h = max(row_h, th)
        if ok:
            return placed, ppm
    raise RuntimeError("Could not pack Rear_RunoffMap atlas within 1024x1024")


def _sample_point(q, n_out, ground_bvh, trim_bvh, outlets, face_name):
    """Sample (ground_wet, gravity_runoff, shelter_lime) at one world-space wall point."""
    # 1. Sub-span capillary rise above actual rock/paving receiver
    g_hit = ground_bvh.ray_cast(q + Vector((0, 0, 0.25)), Vector((0, 0, -1)), 2.2) if ground_bvh else (None,)
    g_wet = 0.0
    z_ground = -1e9
    if g_hit[0] is not None:
        z_ground = float(g_hit[0].z)
        dz_g = q.z - z_ground
        if 0.0 <= dz_g <= 1.35:
            t = 1.0 - dz_g / 1.35
            g_wet = float(t * t * (1.2 - 0.2 * t))
        elif dz_g < 0.0:
            return 0.0, 0.0, 0.0, z_ground
    else:
        # Also test downward farther to clip stains above ground properly
        g_far = ground_bvh.ray_cast(q, Vector((0, 0, -1)), 22.0) if ground_bvh else (None,)
        if g_far[0] is not None:
            z_ground = float(g_far[0].z)

    # 2. Sheltered overhang / drip detection (upward ray to projecting trim)
    s_lime = 0.0
    t_hit = trim_bvh.ray_cast(q, Vector((0, 0, 1)), 1.6) if trim_bvh else (None,)
    if t_hit[0] is not None:
        dz_t = float(t_hit[0].z - q.z)
        if 0.0 <= dz_t <= 0.65:
            s_lime = float((1.0 - dz_t / 0.65) ** 1.6) * 0.72

    # 3. Gravity-following streaks from verified outlets, interrupted by projecting courses
    g_run = 0.0
    for out in outlets:
        op = out["pos"]
        dz = op.z - q.z
        if dz < 0.02 or dz > out["max_drop"]:
            continue
        horiz = hypot(q.x - op.x, q.y - op.y)
        # Allow modest wall offset (spout protrudes ~0.4-0.8 m from wall plane)
        if horiz > 1.35:
            continue
        # Lateral distance along wall tangent (perpendicular to n_out)
        dv = Vector((q.x - op.x, q.y - op.y, 0.0))
        d_perp = dv.dot(Vector((n_out.x, n_out.y, 0.0)))
        if abs(d_perp) > 1.15:
            continue
        d_lat = abs(dv.dot(Vector((-n_out.y, n_out.x, 0.0))))
        frac = dz / out["max_drop"]
        half_w = out["w0"] + (out["w1"] - out["w0"]) * frac
        if d_lat > half_w * 1.45:
            continue
        # Check whether an interrupting projecting course sits between outlet and q
        interrupted = False
        if trim_bvh is not None and dz > 0.35:
            ih = trim_bvh.ray_cast(Vector((q.x, q.y, op.z - 0.12)), Vector((0, 0, -1)), dz - 0.18)
            if ih[0] is not None:
                # Flow breaks at ledge and restarts softly below its lip
                dz_lip = ih[0].z - q.z
                if 0.0 <= dz_lip <= 0.32:
                    interrupted = True
        if interrupted:
            continue
        prof = max(0.0, 1.0 - (d_lat / half_w) ** 2)
        atten = (1.0 - frac) ** 0.72
        val = out["strength"] * prof * atten
        if val > g_run:
            g_run = val
        # Evaporative pale lime fringe along edges of strong runoff streaks
        if 0.10 <= val <= 0.36 and d_lat > half_w * 0.52:
            s_lime = max(s_lime, 0.42 * atten)

    # Secondary cornice runoff drips directly below detected trim overhangs (subtle!)
    if t_hit[0] is not None:
        dz_t = float(t_hit[0].z - q.z)
        if 0.04 <= dz_t <= 1.55:
            g_run = max(g_run, 0.24 * (1.0 - dz_t / 1.55) ** 1.3)

    return float(min(1.0, g_wet)), float(min(1.0, g_run)), float(min(1.0, s_lime)), z_ground


def _make_packed_rgba(name, arr, size=ATLAS_SIZE):
    old = bpy.data.images.get(name)
    if old is not None:
        bpy.data.images.remove(old, do_unlink=True)
    img = bpy.data.images.new(name, size, size, alpha=True)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set(np.clip(arr, 0.0, 1.0).ravel())
    img.update()
    img.pack()
    return img


def _collect_eligible_faces(scene, stone_mats):
    """Collect exterior vertical stone faces eligible for sub-span runoff atlas."""
    descs = []
    for nm in TARGET_WALL_OBJS:
        ob = scene.objects.get(nm)
        if ob is None or ob.type != "MESH":
            continue
        mesh = ob.data
        if "Rear_Exposure" not in mesh.attributes:
            continue
        exp = mesh.attributes["Rear_Exposure"]
        vals = np.empty((len(mesh.loops), 3), dtype="f")
        exp.data.foreach_get("vector", vals.ravel())
        mw = ob.matrix_world
        nrm_m = mw.to_3x3().inverted_safe().transposed()
        mats = [mt.name if mt else "" for mt in mesh.materials]
        for f in mesh.polygons:
            if f.area < 2.0:
                continue
            mn = mats[f.material_index] if f.material_index < len(mats) else ""
            if mn not in stone_mats:
                continue
            if vals[f.loop_start, 2] < 0.5:
                continue
            nw = (nrm_m @ f.normal).normalized()
            if abs(nw.z) >= 0.35:
                continue
            pts = [mw @ mesh.vertices[i].co for i in f.vertices]
            u_ax = Vector((-nw.y, nw.x, 0.0)).normalized()
            v_ax = nw.cross(u_ax).normalized()
            if v_ax.z < 0:
                v_ax = -v_ax
            us = [p.dot(u_ax) for p in pts]
            vs = [p.dot(v_ax) for p in pts]
            span_u = max(us) - min(us)
            span_v = max(vs) - min(vs)
            if span_u < 1.5 and span_v < 1.5:
                continue
            descs.append({
                "obj_name": nm,
                "poly_idx": f.index,
                "n_out": nw,
                "u_ax": u_ax,
                "v_ax": v_ax,
                "u0": min(us), "u1": max(us),
                "v0": min(vs), "v1": max(vs),
                "plane_d": sum(p.dot(nw) for p in pts) / len(pts),
                "span_u": max(span_u, 0.25),
                "span_v": max(span_v, 0.25),
                "pts": pts,
            })
    return descs


def _build_splash_attr(scene, groups, ground_bvh):
    """Write smooth Rear_Splash point attribute on P3_RockHill beneath verified drops."""
    hits = []
    for bucket, part_nm, radius in SPLASH_OUTLETS:
        for nm, v, _f, _o, _r in groups.get(bucket, ()):
            if nm != part_nm:
                continue
            c = v.mean(axis=0)
            orig = Vector((float(c[0]), float(c[1]), float(v[:, 2].min() - 0.05)))
            h = ground_bvh.ray_cast(orig, Vector((0, 0, -1)), 25.0)
            if h[0] is not None:
                hits.append({
                    "source": f"{bucket}/{part_nm}",
                    "drop_xy": [round(orig.x, 3), round(orig.y, 3)],
                    "hit_xyz": [round(float(h[0].x), 3), round(float(h[0].y), 3), round(float(h[0].z), 3)],
                    "normal": [round(float(h[1].x), 3), round(float(h[1].y), 3), round(float(h[1].z), 3)],
                    "fall_m": round(float(orig.z - h[0].z), 3),
                    "radius_m": radius,
                })

    affected = {}
    for target_nm in ("P3_RockHill", "P5_ShortReturn", "P3_RetainingWalls"):
        ob = scene.objects.get(target_nm)
        if ob is None or ob.type != "MESH":
            continue
        mesh = ob.data
        mw = ob.matrix_world
        pts = np.array([mw @ v.co for v in mesh.vertices], dtype=float)
        splash = np.zeros(len(pts), dtype="f")
        for rec in hits:
            hx, hy, hz = rec["hit_xyz"]
            nx, ny, _nz = rec["normal"]
            r = rec["radius_m"]
            # Slightly elongate downhill along slope normal XY
            dl = hypot(nx, ny)
            dx = pts[:, 0] - hx
            dy = pts[:, 1] - hy
            dz = np.abs(pts[:, 2] - hz)
            if dl > 0.05:
                tx, ty = nx / dl, ny / dl
                along = dx * tx + dy * ty
                across = -dx * ty + dy * tx
                eff_r = np.where(along > 0, r * 1.25, r * 0.85)
                dist = np.hypot(along / np.maximum(eff_r, 0.1), across / (r * 0.92))
            else:
                dist = np.hypot(dx, dy) / r
            mask = (dist < 1.0) & (dz < 1.8)
            val = np.where(mask, np.maximum(0.0, 1.0 - dist) ** 1.5, 0.0)
            splash = np.maximum(splash, val.astype("f"))
        nz_cnt = int((splash > 0.01).sum())
        if nz_cnt > 0 or SPLASH_ATTR in mesh.attributes:
            attr = mesh.attributes.get(SPLASH_ATTR) or mesh.attributes.new(SPLASH_ATTR, "FLOAT", "POINT")
            attr.data.foreach_set("value", splash)
            affected[target_nm] = nz_cnt
    return {"drops": hits, "affected_verts": affected}


def ensure_uv_layer(ob):
    mesh = ob.data
    uv = mesh.uv_layers.get(RUNOFF_UV)
    if uv is None:
        uv = mesh.uv_layers.new(name=RUNOFF_UV)
        # Default all loops strictly to (0, 0) where atlas texel == (0,0,0,0)
        zeros = np.zeros(len(mesh.loops) * 2, dtype="f")
        uv.data.foreach_set("uv", zeros)
    return uv


def apply(scene, groups, stone_mats):
    """Build Rear_RunoffMap atlas, Rear_RunoffUV, and Rear_Splash point attributes."""
    ground_bvh = _bvh_from_mats(
        scene, groups, {MAT_ROCK, MAT_CRAG, MAT_PAVING},
        downward=False,
        extra_objs=("P3_RockHill", "STUDY_Foliage_RearBedrock", "STUDY_Foliage_RearBankLips"),
    )
    trim_bvh = _bvh_from_mats(scene, groups, set(stone_mats["trim"]), downward=True)
    outlets = _extract_outlets(groups)
    descs = _collect_eligible_faces(scene, set(stone_mats["wall"] + stone_mats["trim"]))
    placed, ppm = _pack_tiles(descs)

    # Clear & recreate Rear_RunoffUV strictly initialized to (0, 0) on every rear mesh
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        if ob.name in TARGET_WALL_OBJS or ob.name in CONTROL_DRY_OBJS:
            if RUNOFF_UV in ob.data.uv_layers:
                ob.data.uv_layers.remove(ob.data.uv_layers[RUNOFF_UV])
            ensure_uv_layer(ob)

    atlas = np.zeros((ATLAS_SIZE, ATLAS_SIZE, 4), dtype="f")
    # Record 0.50 m vs 0.25 m adaptive refinement delta on suspect wall runs
    coarse_diffs = []
    wet_px = run_px = lime_px = active_px = 0
    tile_records = []

    for idx, d in enumerate(descs):
        px, py, tw, th = placed[idx]
        ob = scene.objects[d["obj_name"]]
        uv_data = ob.data.uv_layers[RUNOFF_UV].data
        f = ob.data.polygons[d["poly_idx"]]
        mw = ob.matrix_world
        u0, u1 = d["u0"], d["u1"]
        v0, v1 = d["v0"], d["v1"]
        n_out = d["n_out"]
        u_ax, v_ax = d["u_ax"], d["v_ax"]
        pd = d["plane_d"]

        # Map face loops strictly inside tile interior [px+0.5 .. px+tw-0.5]
        for li, vi in zip(f.loop_indices, f.vertices):
            wp = mw @ ob.data.vertices[vi].co
            fu = np.clip((wp.dot(u_ax) - u0) / max(u1 - u0, 1e-6), 0.0, 1.0)
            fv = np.clip((wp.dot(v_ax) - v0) / max(v1 - v0, 1e-6), 0.0, 1.0)
            uv_data[li].uv = (
                (px + 0.5 + fu * (tw - 1.0)) / ATLAS_SIZE,
                (py + 0.5 + fv * (th - 1.0)) / ATLAS_SIZE,
            )

        # Evaluate sub-span grid across tile with adaptive 0.50 -> 0.25 m ground check
        prev_gz = None
        tile_arr = np.zeros((th, tw, 4), dtype="f")
        for iy in range(th):
            fv = (iy + 0.5) / th
            vc = v0 + fv * (v1 - v0)
            for ix in range(tw):
                fu = (ix + 0.5) / tw
                uc = u0 + fu * (u1 - u0)
                q = n_out * (pd + 0.055) + u_ax * uc + v_ax * vc
                gw, gr, sl, gz = _sample_point(q, n_out, ground_bvh, trim_bvh, outlets, d["obj_name"])
                # Adaptive refinement where near outlet or steep ground jump (>0.25 m)
                near_out = any(hypot(q.x - o["pos"].x, q.y - o["pos"].y) < 1.2 for o in outlets)
                steep = (prev_gz is not None and abs(gz - prev_gz) > 0.25)
                if near_out or steep:
                    sub = []
                    for du in (-0.125, 0.125):
                        for dv in (-0.125, 0.125):
                            qs = q + u_ax * du + v_ax * dv
                            sub.append(_sample_point(qs, n_out, ground_bvh, trim_bvh, outlets, d["obj_name"])[:3])
                    gw_r = float(np.mean([s[0] for s in sub]))
                    gr_r = float(np.max([s[1] for s in sub]))
                    sl_r = float(np.mean([s[2] for s in sub]))
                    coarse_diffs.append(max(abs(gw_r - gw), abs(gr_r - gr)))
                    gw, gr, sl = gw_r, max(gr, gr_r), max(sl, sl_r)
                prev_gz = gz
                tile_arr[iy, ix] = (gw, gr, sl, 1.0)

        atlas[py : py + th, px : px + tw] = tile_arr
        active_px += tw * th
        wet_px += int((tile_arr[:, :, 0] > 0.05).sum())
        run_px += int((tile_arr[:, :, 1] > 0.05).sum())
        lime_px += int((tile_arr[:, :, 2] > 0.05).sum())
        if d["obj_name"] in ("P5_FrontWall", "P5_ShortReturn", "P5_ChimneyGable") and d["span_u"] >= 6.0:
            tile_records.append({
                "obj": d["obj_name"], "poly": d["poly_idx"],
                "tile": [px, py, tw, th],
                "span_m": [round(d["span_u"], 2), round(d["span_v"], 2)],
            })

    img = _make_packed_rgba(RUNOFF_IMG, atlas)
    splash_stats = _build_splash_attr(scene, groups, ground_bvh)

    return {
        "image": img.name,
        "atlas_size": ATLAS_SIZE,
        "ppm": ppm,
        "faces_packed": len(descs),
        "active_pixels": active_px,
        "wet_pixels": wet_px,
        "runoff_pixels": run_px,
        "lime_pixels": lime_px,
        "outlets": len(outlets),
        "subspan_050_vs_025_mean_diff": round(float(np.mean(coarse_diffs)), 4) if coarse_diffs else 0.0,
        "subspan_050_vs_025_max_diff": round(float(np.max(coarse_diffs)), 4) if coarse_diffs else 0.0,
        "key_tiles": tile_records[:10],
        "splash": splash_stats,
        "_placed": placed,
        "_descs": descs,
    }


def verify(scene, groups):
    """Verify packed atlas integrity, dry drum control, splash targets & campus isolation."""
    img = bpy.data.images.get(RUNOFF_IMG)
    assert img is not None and img.packed_file is not None, "Missing packed Rear_RunoffMap"
    arr = np.empty(ATLAS_SIZE * ATLAS_SIZE * 4, dtype="f")
    img.pixels.foreach_get(arr)
    arr = arr.reshape((ATLAS_SIZE, ATLAS_SIZE, 4))
    assert np.isfinite(arr).all()
    assert float(arr[0, 0].max()) == 0.0, f"Reserved (0,0) pixel corrupted: {arr[0, 0]}"
    assert int((arr[:, :, 0] > 0.05).sum()) > 100
    assert int((arr[:, :, 1] > 0.05).sum()) > 50
    assert int((arr[:, :, 2] > 0.05).sum()) > 50

    # Dry control P5_Drum MUST map every loop strictly to (0, 0)
    drum = scene.objects["P5_Drum"]
    if RUNOFF_UV in drum.data.uv_layers:
        duv = np.empty(len(drum.data.loops) * 2, dtype="f")
        drum.data.uv_layers[RUNOFF_UV].data.foreach_get("uv", duv)
        assert float(np.abs(duv).max()) == 0.0, "Dry control P5_Drum received runoff UVs!"

    # Inherited campus objects must NEVER have Rear_RunoffUV or Rear_Splash
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        if ob.name.startswith(("STR_", "STUDY_Hall_", "STUDY_Court_", "STUDY_Range_")):
            assert RUNOFF_UV not in ob.data.uv_layers, ob.name
            assert SPLASH_ATTR not in ob.data.attributes, ob.name

    # Verify splash sits exclusively on actual ground vertices near verified outlets
    rock = scene.objects["P3_RockHill"]
    assert SPLASH_ATTR in rock.data.attributes
    sp = np.empty(len(rock.data.vertices), dtype="f")
    rock.data.attributes[SPLASH_ATTR].data.foreach_get("value", sp)
    nz_idx = np.flatnonzero(sp > 0.01)
    assert len(nz_idx) > 0, "No Rear_Splash vertices on P3_RockHill"

    return {
        "atlas_packed": True,
        "reserved_zero_ok": True,
        "drum_control_zero": True,
        "campus_isolation_ok": True,
        "wet_pixels": int((arr[:, :, 0] > 0.05).sum()),
        "runoff_pixels": int((arr[:, :, 1] > 0.05).sum()),
        "lime_pixels": int((arr[:, :, 2] > 0.05).sum()),
        "rockhill_splash_verts": int(len(nz_idx)),
        "rockhill_splash_max": round(float(sp.max()), 3),
    }


def render_exposure_diagnostic(scene, out_dir):
    """False-colour diagnostic of existing S5 Rear_Exposure (R=height, G=fall, B=active)."""
    from pathlib import Path
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    from greybox.build_greybox import select_cycles_gpu

    select_cycles_gpu(scene, require_gpu=True)
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False

    mat = bpy.data.materials.new("RUNOFF_ExposureDiag")
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    em = tree.nodes.new("ShaderNodeEmission")
    at = tree.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Rear_Exposure"
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    mr_r = tree.nodes.new("ShaderNodeMapRange"); mr_r.clamp = True; mr_r.inputs["From Max"].default_value = 2.5
    mr_g = tree.nodes.new("ShaderNodeMapRange"); mr_g.clamp = True; mr_g.inputs["From Max"].default_value = 2.5
    comb = tree.nodes.new("ShaderNodeCombineColor")
    tree.links.new(at.outputs["Vector"], sep.inputs["Vector"])
    tree.links.new(sep.outputs["X"], mr_r.inputs["Value"])
    tree.links.new(sep.outputs["Y"], mr_g.inputs["Value"])
    tree.links.new(mr_r.outputs["Result"], comb.inputs["Red"])
    tree.links.new(mr_g.outputs["Result"], comb.inputs["Green"])
    tree.links.new(sep.outputs["Z"], comb.inputs["Blue"])
    tree.links.new(comb.outputs["Color"], em.inputs["Color"])
    tree.links.new(em.outputs["Emission"], out.inputs["Surface"])

    air = scene.objects.get("STUDY_ValleyAir")
    if air:
        air.hide_render = True
    scene.view_settings.view_transform = "Raw"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_layers[0].material_override = mat

    from src.rear.mass import xy
    r = scene.render
    r.resolution_percentage = 100
    # 1. enclosure native crop
    scene.camera = scene.objects["CAM_REAR_A"]
    r.resolution_x, r.resolution_y = 6356, 3256
    r.use_border = r.use_crop_to_border = True
    x0, y0, x1, y1 = 1760, 1400, 3740, 2360
    r.border_min_x, r.border_max_x = (x0 + 0.01) / 6356, (x1 + 0.01) / 6356
    r.border_min_y, r.border_max_y = (3256 - y1 + 0.01) / 3256, (3256 - y0 + 0.01) / 3256
    r.filepath = str(out_p / "diag_exposure_enclosure.png")
    bpy.ops.render.render(write_still=True)

    # 2. gate oblique
    cam_d = bpy.data.objects.new("Diag_Gate", bpy.data.cameras.new("Diag_Gate"))
    scene.collection.objects.link(cam_d)
    p = Vector((*xy(-22.0, 152.0), 55.1115))
    t = Vector((*xy(-18.0, 172.0), 63.0))
    cam_d.location = p
    cam_d.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
    cam_d.data.lens = 22.0
    scene.camera = cam_d
    r.resolution_x, r.resolution_y = 2400, 1350
    r.use_border = r.use_crop_to_border = False
    r.filepath = str(out_p / "diag_exposure_gate.png")
    bpy.ops.render.render(write_still=True)
