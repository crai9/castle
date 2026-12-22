"""Recover named solids in the saved revision. Only edit slots and corner data."""

# ruff: noqa: E402
from collections import defaultdict, Counter
import hashlib
import json
from math import atan2, pi
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from study import build, surfaces, masonry
from src.rear import finish_upper, finish_middle, finish_lower, weathering
from src.rear.upper.common import (
    MAT_DARK,
    MAT_PAVING,
    MAT_RETAINING,
    MAT_ROCK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    U_VEC,
)
from src.rear.foreground import assemble as assembly
from src.rear.mass import FRAME, xy
from src.rear.geometry.steps import APRON_POINTS, UPPER_FLIGHT

OUT = ROOT / "build/study/rear_finish"
SOURCE = ROOT / "build/study/pass5/revision/pass5.blend"
SPECIAL = {
    "GLASS": masonry.PANE,
    "METAL": masonry.LEAD,
    "WOOD": "STUDY_Hall_Oak",
    "VOID": "Rear_Recess",
}
PREFIX = ("P2Ctx_", "P3_", "P4_", "P5_")
DETAIL_OBJECT_NAMES = frozenset(
    {
        "STUDY_Masonry_CornerReturns",
        "STUDY_Timber_GateDetail",
        "STUDY_Iron_LampHardware",
        "STUDY_Iron_IdentityFixings",
        "STUDY_Foliage_WallIvy",
    }
)
DETAIL_OBJECT_PREFIXES = ("STUDY_Slate_Flash_",)
STRUCTURAL_OMIT_PREFIXES = (
    "FOL_",
    "STUDY_Foliage_",
    "STUDY_Ground_ValleyCanopy",
    "STUDY_ValleyAir",
    "STUDY_Slate_",
    "STUDY_Ascent_FOL_",
    "STUDY_Timber_",
    "STUDY_Iron_",
    "STUDY_Masonry_",
)


def base_geometry_objects(scene):
    """Return scene objects excluding planting and post-S3 detail additions."""
    planting = bpy.data.collections.get("Study • Rear planting")
    plant_names = set(planting.objects.keys()) if planting is not None else set()
    return [
        o
        for o in scene.objects
        if o.name not in plant_names
        and o.name not in DETAIL_OBJECT_NAMES
        and not o.name.startswith(DETAIL_OBJECT_PREFIXES)
    ]


def base_signature(scene):
    """Hash base rear geometry (including S3 slates/lead, excluding planting & detail solids)."""
    return signature(SimpleNamespace(objects=base_geometry_objects(scene)))

RADIAL_PREFIXES = (
    "DrumLeftBastion",
    "Drum",
    "RightLowDrum",
    "Cluster0",
    "Cluster1",
    "Cluster2",
    "Cluster3",
    "Retaining_CurtainTurn",
)
RADIAL_SKIP = ("Finial", "Accent", "Shield", "Post")


# S1 rear-only stone construction variants (strictly preserving 21 beds / 6.0 m
# on field/rubble stone and 13 beds / 5.4 m on dressings/quoins/copings).
S1_RUBBLE = "Rear_Rubble"
S1_QUOIN = "Rear_Quoin"
S1_COPING = "Rear_Coping"
S1_TRIM_MATS = (MAT_TRIM, S1_QUOIN, S1_COPING)
S1_WALL_MATS = (MAT_WALL, MAT_RETAINING, S1_RUBBLE, MAT_DARK)
S1_SPECS = {
    # mat_name: (shader_kind, width_m, height_m, rows, cols, linear_rgb, tint,
    #            drift, joint, tooth, contrast, mortar, x_jitter, seed_offset)
    S1_RUBBLE: (
        "Ashlar", 7.2, 6.0, 21, 9, (0.174, 0.154, 0.128), 0.94,
        0.088, 0.011, 0.0062, 0.24, 0.34, 0.19, 101,
    ),
    S1_QUOIN: (
        "Freestone", 6.4, 5.4, 13, 4, (0.280, 0.244, 0.196), 1.07,
        0.012, 0.0026, 0.0011, 0.062, 0.71, 0.055, 202,
    ),
    S1_COPING: (
        "Freestone", 6.4, 5.4, 13, 5, (0.256, 0.226, 0.184), 1.04,
        0.010, 0.0028, 0.0013, 0.075, 0.67, 0.065, 303,
    ),
}
INHERITED_RETAINING_OBJECTS = (
    "STR_AscentParapets",
    "STR_CragWatchPavilion",
    "STR_GrandStaircase_Balustrades",
    "STR_HillsideDrumBastion",
    "STR_HillsideDrumBastionEast",
    "STR_HillsideGatehouse",
    "STR_RetainingArcade",
    "STR_SunkenLawn_Walls",
    "STR_UpperCragSwitchbackWall",
)
# Inherited objects whose mesh vertices were edited after campus surfaces.project().
INHERITED_REPROJECT_OBJECTS = (
    "STUDY_Range_GardenArcade",
    "STR_CampusPlateauSlabs",
)
# Curved/battered towers receiving continuous cylindrical U mapping.
# Snap circumference to integer tiles only when |err| <= 8% (otherwise use exact
# arc length with the single closure seam aimed away from CAM_REAR_A).
CYLINDRICAL_INHERITED = (
    "STR_RoundGrandTower",
    "STR_EastConicalTower",
    "STR_EastSpireTower",
)
CYLINDRICAL_REAR_PREFIXES = (
    "DrumLeftBastion",
    "Drum",
    "RightLowDrum",
    "Cluster0",
    "Cluster1",
    "Cluster2",
    "Cluster3",
    "WestCone",
    "InnerCone",
    "LeftLantern",
    "HighCone",
)
_QUOIN_TOKENS = (
    "Quoin", "Pier", "Pilaster", "_Pil", "_Rib", "_But", "Jamb", "Arch",
    "_Leg", "_PL", "_PR", "Corner", "_Cheek", "Lancet", "_Order", "Column",
    "Post", "Mullion", "Tracery",
)
_COPING_TOKENS = (
    "Cap", "Coping", "Cope", "Sill", "Skew", "Drip", "Ridge", "Bevel",
    "Corbel", "Rail", "Lintel", "Scroll", "Band", "Course", "String",
    "Cornice", "Head", "Lip", "Curb", "Dentil", "Parapet", "Nose",
)
_REAR_A_CAM_XY = (180.027, 270.267)


def _s1_spec(mat_name):
    """Return (shader_kind, width_m, height_m, rows) for any masonry finish."""
    if mat_name in S1_SPECS:
        kind, w, h, rows = S1_SPECS[mat_name][:4]
        return kind, w, h, rows
    if mat_name in surfaces.FINISHES:
        kind = surfaces.FINISHES[mat_name][0]
        w, h, rows = surfaces.SWATCHES[kind][:3]
        return kind, w, h, rows
    return None


def _s1_material(part_name, base_mat):
    """Route retaining walls to rubble and trim parts to quoins/copings by construction."""
    if base_mat == MAT_RETAINING:
        return S1_RUBBLE
    if base_mat == MAT_TRIM:
        if any(tok in part_name for tok in _QUOIN_TOKENS):
            return S1_QUOIN
        if any(tok in part_name for tok in _COPING_TOKENS):
            return S1_COPING
    return base_mat


def s1_course_cuts(mat_name):
    """Return exact deterministic world-Z bed cut coordinates for a masonry material."""
    if mat_name in S1_SPECS:
        kind, _w, height, rows = S1_SPECS[mat_name][:4]
        drift = S1_SPECS[mat_name][7]
        seed_off = S1_SPECS[mat_name][13]
        rng = np.random.default_rng(678 + rows + seed_off)
    elif mat_name in surfaces.FINISHES:
        kind = surfaces.FINISHES[mat_name][0]
        _w, height, rows = surfaces.SWATCHES[kind][:3]
        drift = 0.0 if kind == "Slate" else (0.068 if kind == "Ashlar" else 0.019)
        rng = np.random.default_rng(678 + rows)
    else:
        raise ValueError(f"Unknown masonry material: {mat_name}")
    # Advance RNG identically to surfaces.swatch_core (field(360), field(112), field(844), fine, field(40), field(64), field(27))
    size = 1536
    for n in (360, 112, 844):
        rng.normal(size=(n, n))
    rng.normal(size=(size, size))
    for n in (40, 64, 27):
        rng.normal(size=(n, n))
    cuts = np.linspace(0.0, float(height), rows + 1)
    if kind != "Slate":
        cuts[1:-1] += rng.uniform(-drift, drift, rows - 1)
    return cuts, float(height)


def _make_packed_image(name, rgba, size):
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name], do_unlink=True)
    image = bpy.data.images.new(name, size, size, alpha=True)
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(np.clip(rgba, 0.0, 1.0).ravel())
    image.update()
    image.pack()
    return image


def meta_swatch(mat_name, size=1536):
    """Generate companion Non-Color meta map aligned pixel-for-pixel with the S1 swatch.

    R = stone mask [0,1], G = per-stone ID, B = physical height, A = quarry group.
    """
    if mat_name in S1_SPECS:
        (
            kind, width, height, rows, cols, color, _tint,
            drift, joint_base, tooth, contrast, mortar, x_jit, seed_off,
        ) = S1_SPECS[mat_name]
        rubble = kind == "Ashlar"
        carved = kind == "Freestone"
        _, meta, _ = surfaces.swatch_core(
            width, height, rows, cols, color, drift, joint_base, tooth,
            contrast, mortar, x_jit, 678 + rows + seed_off, rubble, carved,
            slate=False, size=size, fixed_shift=True,
            warm_biases=(0.042, 0.010, -0.056) if rubble else (0.048, 0.010, -0.062),
            pale_thresh=1.56, pale_gain=0.56,
            oxide_thresh=-1.40, oxide_biases=(0.10, -0.04, -0.22),
            pit_thresh=-1.22, pit_gain=0.120,
            loss_scale=0.004 if carved else 0.028,
            joint_denom=0.011 if rubble else 0.008,
            bevel_denom=0.032 if rubble else 0.024,
            stain_weights=(0.070, 0.086, 0.062, 0.112),
            carved_stain=0.65, rim_boost=0.15, relief_base=True,
            return_meta=True,
        )
    else:
        kind = surfaces.FINISHES[mat_name][0]
        width, height, rows, cols, color = surfaces.SWATCHES[kind]
        rubble = kind == "Ashlar"
        carved = kind == "Freestone"
        drift = 0.068 if rubble else 0.019
        tooth = 0.0014 if carved else 0.0036 if rubble else 0.002
        x_jit = 0.149 if rubble else 0.115
        contrast = {"Flags": 0.105, "Ashlar": 0.166, "Freestone": 0.066}[kind]
        mortar = 0.69 if carved else 0.38 if rubble else 0.43
        joint_base = 0.003 if carved else 0.006
        _, meta, _ = surfaces.swatch_core(
            width, height, rows, cols, color, drift, joint_base, tooth,
            contrast, mortar, x_jit, 678 + rows, rubble, carved,
            slate=False, size=size, return_meta=True,
        )
    return _make_packed_image(mat_name + "_Meta", meta, size)


def ensure_meta_swatches(mat_names):
    """Build or reuse companion *_Meta textures for requested masonry materials."""
    # Share identical layout meta across materials backed by the same base swatch image
    cache = {}
    out = {}
    for name in sorted(mat_names):
        if name in S1_SPECS:
            key = name
        elif name in surfaces.FINISHES:
            key = "BASE_" + surfaces.FINISHES[name][0]
        else:
            continue
        if key not in cache:
            img_name = key + "_Meta"
            existing = bpy.data.images.get(img_name)
            if existing is not None:
                cache[key] = existing
            else:
                img = meta_swatch(name)
                img.name = img_name
                cache[key] = img
        out[name] = cache[key]
    return out


def _s1_swatch(name, size=1536):
    """Generate a rear-only tileable metric masonry swatch matching S1 construction."""
    (
        kind, width, height, rows, cols, color, _tint,
        drift, joint_base, tooth, contrast, mortar, x_jit, seed_off,
    ) = S1_SPECS[name]
    rubble = kind == "Ashlar"
    carved = kind == "Freestone"
    rgba, meta, _ = surfaces.swatch_core(
        width, height, rows, cols, color, drift, joint_base, tooth,
        contrast, mortar, x_jit, 678 + rows + seed_off, rubble, carved,
        slate=False, size=size, fixed_shift=True,
        warm_biases=(0.042, 0.010, -0.056) if rubble else (0.048, 0.010, -0.062),
        pale_thresh=1.56, pale_gain=0.56,
        oxide_thresh=-1.40, oxide_biases=(0.10, -0.04, -0.22),
        pit_thresh=-1.22, pit_gain=0.120,
        loss_scale=0.004 if carved else 0.028,
        joint_denom=0.011 if rubble else 0.008,
        bevel_denom=0.032 if rubble else 0.024,
        stain_weights=(0.070, 0.086, 0.062, 0.112),
        carved_stain=0.65, rim_boost=0.15, relief_base=True,
        return_meta=True,
    )
    _make_packed_image(name + "_Meta", meta, size)
    return _make_packed_image(name + "_Img", rgba, size)


def materials():
    # A few occupied chambers, independent of the brighter path lamps.
    bpy.data.materials.new("Rear_WarmGlass")

    g = surfaces.Graph(bpy.data.materials.new(SPECIAL["VOID"]))
    grain = g.noise(g.node("NewGeometry", -4).outputs["Position"], 4.0)
    g.finish(g.mix(grain, (0.003, 0.003, 0.004, 1), (0.016, 0.013, 0.011, 1)), 0.98)
    # S3: Rear_Slate serves as the dark riven underlay beneath physical STUDY_Slate_* tiles.
    # Soften bump and darken slightly so narrow joints/hip cuts read cleanly with no double skin.
    g = surfaces.Graph(bpy.data.materials.new("Rear_Slate"))
    tex = g.node("TexImage", -4, image=bpy.data.images["Study_Slate"])
    pos = g.node("NewGeometry", -5).outputs["Position"]
    grain = g.noise(g.stretch(pos, (0.77, 0.77, 2.6)), 17.0, 4)
    clouds = g.noise(pos, 0.54, 6)
    tone = g.mix(
        g.spread(clouds, 0.25, 0.73), (0.34, 0.39, 0.44, 1), (0.68, 0.69, 0.66, 1)
    )
    colour = g.mix(1, tex.outputs["Color"], tone, 0, "MULTIPLY")
    g.bump(g.mix(0.13, tex.outputs["Alpha"], grain), 0.006)
    g.finish(colour, 0.78)

    # S1 rear-only stone construction materials (21/6.0 m rubble, 13/5.4 m quoin & coping).
    for mat_name, spec in S1_SPECS.items():
        if mat_name in bpy.data.materials:
            bpy.data.materials.remove(bpy.data.materials[mat_name], do_unlink=True)
        img_name = mat_name + "_Img"
        if img_name in bpy.data.images:
            bpy.data.images.remove(bpy.data.images[img_name], do_unlink=True)
        img = _s1_swatch(mat_name)
        mat = bpy.data.materials.new(mat_name)
        kind, _w, _h, _rows, _cols, rgb, tint = spec[:7]
        mat.diffuse_color = (*[x * tint for x in rgb], 1.0)
        sg = surfaces.Graph(mat)
        surfaces.masonry(sg, sg.node("NewGeometry", -5), img, tint, kind)


def inventory():
    groups = defaultdict(list)
    for factory, bucket, resolve in [
        (assembly.upper_parts, assembly.p3_asm._bucket_name, finish_upper.role),
        (assembly.approach_parts, assembly.p4_asm._p4_bucket_name, finish_middle.role),
        (assembly.foreground_parts, assembly._p5_bucket_name, finish_lower.role),
    ]:
        builder = factory()
        for name, (v, f) in builder.parts.items():
            orig = builder.materials[name]
            groups[bucket(name)].append((name, v, f, orig, resolve(name, orig)))
    return groups


def signature(scene):
    """Hash positions, topology and cameras independently of material slots."""
    h = hashlib.sha256()
    for ob in sorted(scene.objects, key=lambda ob: ob.name):
        if ob.type == "LIGHT":
            continue
        h.update(ob.name.encode())
        h.update(np.asarray(ob.matrix_world, dtype="f").tobytes())
        if ob.type == "CAMERA":
            h.update(
                str(
                    (
                        ob.data.lens,
                        ob.data.shift_x,
                        ob.data.shift_y,
                        ob.data.sensor_width,
                    )
                ).encode()
            )
        if ob.type == "MESH":
            mesh = ob.data
            for seq, key, n, dtype in [
                (mesh.vertices, "co", 3, "f"),
                (mesh.loops, "vertex_index", 1, "i"),
                (mesh.polygons, "loop_total", 1, "i"),
            ]:
                data = np.empty(len(seq) * n, dtype=dtype)
                seq.foreach_get(key, data)
                h.update(data)
    return h.hexdigest()


def _radial_key(name):
    for pref in RADIAL_PREFIXES:
        if name.startswith(pref + "_") or name == pref:
            if pref == "Retaining_CurtainTurn" or not any(
                k in name for k in RADIAL_SKIP
            ):
                return pref
    return None


def _compute_centres(groups):
    """Compute world-XY turret centres and mean radii from shaft/wall solids."""
    accum = defaultdict(list)
    for parts in groups.values():
        for name, v, _, _, _ in parts:
            key = _radial_key(name)
            if key is None:
                continue
            if name.endswith(("_Shaft", "_ParapetWall", "_Deck")) or name == key:
                accum[key].append(v[:, :2])
    return {
        k: np.vstack(vs).mean(axis=0).astype(float)
        for k, vs in accum.items()
    }


def _cyl_key(name):
    for pref in CYLINDRICAL_REAR_PREFIXES:
        if name.startswith(pref + "_") or name == pref:
            if not any(k in name for k in RADIAL_SKIP):
                return pref
    return None


def _compute_cyl_params(groups):
    """Compute (cx, cy, r_ref, seam_angle) for continuous cylindrical tower UVs."""
    accum = {}
    fallback = defaultdict(list)
    for parts in groups.values():
        for name, v, f, orig, role in parts:
            key = _cyl_key(name)
            if key is None or role not in (MAT_WALL, MAT_RETAINING):
                continue
            if name == f"{key}_Shaft" or name == key:
                accum[key] = [v[:, :2]]
            elif name.endswith(("_ParapetWall", "_ThroatCore")) or (
                key in ("WestCone", "InnerCone", "LeftLantern", "HighCone")
                and name.endswith(("_Drum", "_Body", "_Cylinder", "_Wall", "_Ring"))
            ):
                fallback[key].append(v[:, :2])
            elif key in ("WestCone", "InnerCone", "LeftLantern", "HighCone") and not any(
                s in name for s in ("Cap", "Slate", "Slit", "Light", "Glass", "Roof", "Flashing", "Return", "Gable")
            ):
                fallback[key].append(v[:, :2])
    params = {}
    for k in sorted(set(accum) | set(fallback)):
        vs = accum.get(k) or fallback.get(k)
        if not vs:
            continue
        pts = np.vstack(vs)
        cx, cy = float(pts[:, 0].mean()), float(pts[:, 1].mean())
        r_med = float(np.median(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)))
        if r_med < 0.35:
            continue
        # Place any un-snapped closure seam directly away from CAM_REAR_A.
        seam = atan2(cy - _REAR_A_CAM_XY[1], cx - _REAR_A_CAM_XY[0])
        params[k] = (cx, cy, r_med, seam, False)
    return params


def _cyl_ring_radius(rad_c, width, max_err=0.12, single_r=None):
    """Return (r_use, snapped) for a cylindrical ring keeping constant r per ring."""
    r_base = single_r if single_r is not None else round(rad_c / 0.45) * 0.45
    if r_base < 0.25:
        return rad_c, False
    circ = 2.0 * pi * r_base
    tiles = max(1, round(circ / width))
    err = abs(tiles * width - circ) / circ
    if err <= max_err and abs((tiles * width) / (2.0 * pi) - rad_c) / max(rad_c, 0.25) <= max_err:
        return (tiles * width) / (2.0 * pi), True
    return r_base, False


def _map_cylindrical_face(
    uv, face, pts_w, cx, cy, r_ref, seam, snapped, width, height, allow_taper=False
):
    """Map a curved/battered tower face continuously in cylindrical arc length & world Z.

    On battered/tapered rings (allow_taper=True and r variation > 10 mm), use local per-vertex radius
    and a front-centred angle phi in [-pi, +pi] so horizontal courses keep true
    arc length and the closure seam stays on the hidden return away from CAM_REAR_A.
    """
    c = sum(pts_w, Vector()) / len(pts_w)
    tc = atan2(c.y - cy, c.x - cx)
    radii = [float(np.hypot(p.x - cx, p.y - cy)) for p in pts_w]
    tapered = allow_taper and (max(radii) - min(radii)) > 0.01
    if tapered:
        phi_c = ((tc - seam) % (2.0 * pi)) - pi
        for i, p, rp in zip(face.loop_indices, pts_w, radii):
            ang = atan2(p.y - cy, p.x - cx)
            dtheta = ((ang - tc) + pi) % (2.0 * pi) - pi
            u_m = rp * (phi_c + dtheta)
            uv[i].uv = (u_m / width, p.z / height)
        return
    # Shift centre angle into [seam, seam + 2*pi) so every face sits on one branch.
    tc_u = seam + ((tc - seam) % (2.0 * pi))
    for i, p in zip(face.loop_indices, pts_w):
        ang = atan2(p.y - cy, p.x - cx)
        dtheta = ((ang - tc) + pi) % (2.0 * pi) - pi
        u_m = r_ref * (tc_u + dtheta - seam)
        uv[i].uv = (u_m / width, p.z / height)


def _fit_circle_2d(pts):
    """Exact 2D least-squares circle fit returning (cx, cy, r_mean, residual_std)."""
    uniq = sorted({(round(p.x, 4), round(p.y, 4)) for p in pts})
    if len(uniq) < 4:
        return None
    arr = np.asarray(uniq, dtype=float)
    xs, ys = arr[:, 0], arr[:, 1]
    A = np.column_stack((2.0 * xs, 2.0 * ys, np.ones_like(xs)))
    sol, _, _, _ = np.linalg.lstsq(A, xs * xs + ys * ys, rcond=None)
    cx, cy = float(sol[0]), float(sol[1])
    rs = np.hypot(xs - cx, ys - cy)
    r_mean = float(rs.mean())
    r_std = float(rs.std())
    return cx, cy, r_mean, r_std


def fix_tapered_ashlar(scene, targets=("P4_InnerCone", "P5_Cluster0", "P5_Cluster1", "P5_Cluster2", "P5_Cluster3", "STR_EastConicalTower")):
    """Re-unwrap only proven visible battered/tapered Ashlar rings (>15% stretch).

    Recovers exact circular tower axis per ring via 2D least-squares circle fit
    on bottom-ring vertices (immune to asymmetric slits or attached wings).
    Leaves STR_EastSpireTower (0 visible px) and all non-tapered faces untouched.
    """
    stats = {}
    for nm in targets:
        ob = scene.objects.get(nm)
        if ob is None or ob.type != "MESH" or "Study_Metres" not in ob.data.uv_layers:
            continue
        mesh = ob.data
        uvl = mesh.uv_layers["Study_Metres"].data
        mats = [m.name if m else "" for m in mesh.materials]
        mw = ob.matrix_world
        nm_mat = mw.to_3x3().inverted_safe().transposed()
        # Group sloped Ashlar faces by (z_min, z_max) ring
        rings = defaultdict(list)
        for f in mesh.polygons:
            if f.area < 1e-4:
                continue
            mn = mats[f.material_index] if f.material_index < len(mats) else ""
            spec = _s1_spec(mn)
            if spec is None or spec[0] != "Ashlar":
                continue
            nw = (nm_mat @ f.normal).normalized()
            if not (0.0001 <= abs(nw.z) < 0.7):
                continue
            pts_w = [mw @ mesh.vertices[i].co for i in f.vertices]
            zs = [p.z for p in pts_w]
            rkey = (round(min(zs), 2), round(max(zs), 2))
            rings[rkey].append((f, pts_w, spec))
        fixed = 0
        max_after = 0.0
        centers = []
        for rkey, items in sorted(rings.items()):
            z_lo = rkey[0]
            bot_pts = [p for _, pts_w, _ in items for p in pts_w if abs(p.z - z_lo) < 0.08]
            fit = _fit_circle_2d(bot_pts)
            if fit is None or fit[3] >= 0.05:
                continue
            cx, cy, r_mean, r_std = fit
            seam = atan2(cy - _REAR_A_CAM_XY[1], cx - _REAR_A_CAM_XY[0])
            ring_fixed = 0
            for f, pts_w, spec in items:
                radii = [float(np.hypot(p.x - cx, p.y - cy)) for p in pts_w]
                if (max(radii) - min(radii)) <= 0.01:
                    continue
                uvs_before = [uvl[i].uv for i in f.loop_indices]
                err_b = 0.0
                for k in range(len(pts_w)):
                    dp = (pts_w[(k + 1) % len(pts_w)] - pts_w[k]).length
                    if dp < 0.05:
                        continue
                    du = (uvs_before[(k + 1) % len(pts_w)][0] - uvs_before[k][0]) * spec[1]
                    dv = (uvs_before[(k + 1) % len(pts_w)][1] - uvs_before[k][1]) * spec[2]
                    err_b = max(err_b, abs(float(np.hypot(du, dv)) / dp - 1.0))
                if err_b <= 0.15:
                    continue
                _map_cylindrical_face(
                    uvl, f, pts_w, cx, cy, radii[0], seam, False, spec[1], spec[2], allow_taper=True
                )
                uvs_after = [uvl[i].uv for i in f.loop_indices]
                err_a = 0.0
                for k in range(len(pts_w)):
                    dp = (pts_w[(k + 1) % len(pts_w)] - pts_w[k]).length
                    if dp < 0.05:
                        continue
                    du = (uvs_after[(k + 1) % len(pts_w)][0] - uvs_after[k][0]) * spec[1]
                    dv = (uvs_after[(k + 1) % len(pts_w)][1] - uvs_after[k][1]) * spec[2]
                    err_a = max(err_a, abs(float(np.hypot(du, dv)) / dp - 1.0))
                max_after = max(max_after, err_a)
                fixed += 1
                ring_fixed += 1
            if ring_fixed:
                centers.append({"z": list(rkey), "c": [round(cx, 3), round(cy, 3)], "r_std": round(r_std, 5), "n": ring_fixed})
        stats[nm] = {"faces_fixed": fixed, "max_err_after": round(max_after, 4), "rings": centers}
    return stats


def _reproject_inherited(scene):
    """Reproject edited inherited campus meshes and wrap curved inherited towers."""
    # 1. Reproject meshes modified after original surfaces.project() (GardenArcade +65 m,
    #    CampusPlateauSlabs -14 m / X=85 m trim).
    for nm in INHERITED_REPROJECT_OBJECTS:
        ob = scene.objects.get(nm)
        if ob is None or ob.type != "MESH":
            continue
        mesh = ob.data
        if mesh.users > 1:
            ob.data = mesh = mesh.copy()
        for layer in list(mesh.uv_layers):
            if layer.name == "Study_Metres":
                mesh.uv_layers.remove(layer)
        surfaces.project(ob)

    # 2. Route inherited retaining/hillside wall objects to Rear_Rubble (same 21/6.0 m).
    rubble_mat = bpy.data.materials.get(S1_RUBBLE)
    if rubble_mat is not None:
        for nm in INHERITED_RETAINING_OBJECTS:
            ob = scene.objects.get(nm)
            if ob is None or ob.type != "MESH":
                continue
            mesh = ob.data
            if MAT_RETAINING not in [m.name if m else "" for m in mesh.materials]:
                continue
            if mesh.users > 1:
                ob.data = mesh = mesh.copy()
            idx = mesh.materials.find(MAT_RETAINING)
            mesh.materials[idx] = rubble_mat

    # 3. Continuous cylindrical U mapping on curved inherited towers (fixes 1,122+ seams).
    cyl_stats = {}
    for nm in CYLINDRICAL_INHERITED:
        ob = scene.objects.get(nm)
        if ob is None or ob.type != "MESH" or "Study_Metres" not in ob.data.uv_layers:
            continue
        mesh = ob.data
        if mesh.users > 1:
            ob.data = mesh = mesh.copy()
        uvl = mesh.uv_layers["Study_Metres"].data
        mw = ob.matrix_world
        nm_mat = mw.to_3x3().inverted_safe().transposed()
        mats = [m.name if m else "" for m in mesh.materials]
        wall_pts = []
        for f in mesh.polygons:
            mn = mats[f.material_index] if f.material_index < len(mats) else ""
            if mn not in (MAT_WALL, MAT_RETAINING, S1_RUBBLE):
                continue
            nw = (nm_mat @ f.normal).normalized()
            if abs(nw.z) < 0.3:
                wall_pts.extend([mw @ mesh.vertices[i].co for i in f.vertices])
        if not wall_pts:
            continue
        arr = np.array(wall_pts)
        # Known exact axis for STR_RoundGrandTower (excludes its attached curtain wing
        # that would otherwise pull the mean centre off-axis by ~0.58 m).
        if nm == "STR_RoundGrandTower":
            cx, cy = 7.20, 26.00
        else:
            cx, cy = float(arr[:, 0].mean()), float(arr[:, 1].mean())
            rs0 = np.hypot(arr[:, 0] - cx, arr[:, 1] - cy)
            core = arr[rs0 <= np.percentile(rs0, 75)]
            if len(core) >= 8:
                cx, cy = float(core[:, 0].mean()), float(core[:, 1].mean())
        rs_all = np.hypot(arr[:, 0] - cx, arr[:, 1] - cy)
        r_med = float(np.median(rs_all[rs_all <= np.percentile(rs_all, 85)]))
        circ = 2.0 * pi * r_med
        tiles = max(1, round(circ / 7.2))
        snap_err = abs(tiles * 7.2 - circ) / circ
        snapped = snap_err <= 0.10
        r_ref = (tiles * 7.2) / (2.0 * pi) if snapped else r_med
        seam = atan2(cy - _REAR_A_CAM_XY[1], cx - _REAR_A_CAM_XY[0])
        mapped = 0
        for f in mesh.polygons:
            mn = mats[f.material_index] if f.material_index < len(mats) else ""
            spec = _s1_spec(mn)
            if spec is None or mn not in (MAT_WALL, MAT_RETAINING, S1_RUBBLE):
                continue
            nw = (nm_mat @ f.normal).normalized()
            if abs(nw.z) >= 0.3:
                continue
            # Skip non-cylindrical wing/parapet faces far from the drum radius.
            pts_w = [mw @ mesh.vertices[i].co for i in f.vertices]
            c = sum(pts_w, Vector()) / len(pts_w)
            rad_v = Vector((c.x - cx, c.y - cy, 0.0))
            rad_c = rad_v.length
            if abs(rad_c - r_med) > max(0.85, 0.25 * r_med):
                continue
            if rad_c > 0.2 and abs(nw.dot(rad_v / rad_c)) >= 0.90:
                single = r_ref if nm in ("STR_EastConicalTower", "STR_EastSpireTower") else None
                r_use, snap_b = _cyl_ring_radius(rad_c, spec[1], max_err=0.10, single_r=single)
                _map_cylindrical_face(uvl, f, pts_w, cx, cy, r_use, seam, snap_b, spec[1], spec[2])
                mapped += 1
            else:
                u_hat = Vector((-nw.y, nw.x, 0.0))
                if u_hat.length > 1e-6:
                    u_hat.normalize()
                    for li, p in zip(f.loop_indices, pts_w):
                        uvl[li].uv = (p.dot(u_hat) / spec[1], p.z / spec[2])
                    mapped += 1
        cyl_stats[nm] = {
            "r_med": round(r_med, 3),
            "r_ref": round(r_ref, 3),
            "snapped": snapped,
            "snap_err_pct": round(snap_err * 100.0, 2),
            "faces_mapped": mapped,
        }
    return cyl_stats


def _road_curve():
    """Dense world-XY polyline + cumulative arc length along ApproachRoad."""
    pts_sd = assembly.p4_road.ROAD_CENTRELINE[:, :2]
    w_pts = np.array([xy(s, d) for s, d in pts_sd], dtype=float)
    dense = [w_pts[0]]
    for a, b in zip(w_pts, w_pts[1:]):
        for t in (0.25, 0.5, 0.75, 1.0):
            dense.append((1.0 - t) * a + t * b)
    dense = np.array(dense, dtype=float)
    seg = np.diff(dense, axis=0)
    lens = np.linalg.norm(seg, axis=1)
    arc = np.concatenate(([0.0], np.cumsum(lens)))
    return dense, seg, lens, arc


def _project_to_polyline(p2, dense, seg, lens, arc):
    """Return (s_arc, signed_lateral) of 2D point p2 against dense polyline."""
    v = p2 - dense[:-1]
    t = np.clip(np.einsum("ij,ij->i", v, seg) / np.maximum(lens * lens, 1e-12), 0.0, 1.0)
    proj = dense[:-1] + t[:, None] * seg
    diff = p2 - proj
    d2 = np.einsum("ij,ij->i", diff, diff)
    idx = int(np.argmin(d2))
    tang = seg[idx] / max(lens[idx], 1e-9)
    nrm = np.array([-tang[1], tang[0]])
    s_arc = float(arc[idx] + t[idx] * lens[idx])
    lat = float(np.dot(p2 - proj[idx], nrm))
    return s_arc, lat


def _dominant_edge_axis(pts, normal):
    """Pick the true local longitudinal axis on a quad/polygon face (avoids mitre diagonals)."""
    k = len(pts)
    if k == 4:
        # Compare opposite edge pairs so a mitred trapezoid aligns to its parallel
        # outer/inner wall edges rather than a slanted mitre cut.
        e0 = pts[1] - pts[0]
        e2 = pts[2] - pts[3]
        e1 = pts[2] - pts[1]
        e3 = pts[3] - pts[0]
        pairs = []
        for a, b in ((e0, e2), (e1, e3)):
            na = a.length
            nb = b.length
            if na < 1e-5 or nb < 1e-5:
                continue
            da, db = a / na, b / nb
            if da.dot(db) < 0:
                db = -db
            # Score by parallelism first, then combined length.
            pairs.append((da.dot(db), na + nb, (da + db)))
        if pairs:
            # Prefer horizontal/parallel pair on sloped bevels and mitres.
            pairs.sort(key=lambda item: (round(item[0], 3), item[1]), reverse=True)
            cand = pairs[0][2]
            cand = cand - normal * cand.dot(normal)
            if cand.length > 1e-6:
                return cand.normalized()
    # General polygon fallback: longest edge projected onto face plane.
    best = None
    best_len = 0.0
    for i in range(k):
        e = pts[(i + 1) % k] - pts[i]
        e = e - normal * e.dot(normal)
        if e.length > best_len:
            best_len = e.length
            best = e
    if best is not None and best_len > 1e-6:
        return best.normalized()
    up = Vector((0, 0, 1)) if abs(normal.z) < 0.9 else Vector((1, 0, 0))
    return normal.cross(up).normalized()


def _map_radial_face(uv, mesh, face, pts, centre, width, height):
    """Map one face around a turret/bend axis with radial joints & exact metre scale."""
    cx, cy = float(centre[0]), float(centre[1])
    c = sum(pts, Vector()) / len(pts)
    rc = max(0.05, float(np.hypot(c.x - cx, c.y - cy)))
    tc = atan2(c.y - cy, c.x - cx)
    rad_hat = Vector(((c.x - cx) / rc, (c.y - cy) / rc, 0.0))
    tang_hat = Vector((-rad_hat.y, rad_hat.x, 0.0))
    n = face.normal
    if abs(n.z) < 0.0001:
        # Pure vertical face (curved outer rim OR radial end-cap wedge):
        # horizontal face tangent ensures zero collapse on radial joint faces,
        # and world Z preserves continuous masonry courses.
        u_hat = Vector((-n.y, n.x, 0.0))
        if u_hat.length > 1e-6:
            u_hat.normalize()
        else:
            u_hat = tang_hat
        u_base = rc * tc if abs(n.dot(rad_hat)) >= 0.5 else rc
        for i, p in zip(face.loop_indices, pts):
            uv[i].uv = ((u_base + (p - c).dot(u_hat)) / width, p.z / height)
    else:
        # Flat or bevelled coping/walk ring: local tangent vs true radial/slope axis
        # gives zero UV stretch while keeping joints strictly radial around the bend.
        t_proj = tang_hat - n * tang_hat.dot(n)
        u_hat = t_proj.normalized() if t_proj.length > 0.25 else _dominant_edge_axis(pts, n)
        v_hat = n.cross(u_hat).normalized()
        if v_hat.dot(rad_hat) < 0:
            v_hat = -v_hat
        for i, p in zip(face.loop_indices, pts):
            rel = p - c
            uv[i].uv = (
                (rc * tc + rel.dot(u_hat)) / width,
                (rc + rel.dot(v_hat)) / height,
            )


def _planar_local(uv, face, pts, u_hat, width, height):
    """Project one face onto orthonormal (u_hat, v_hat) in metres."""
    n = face.normal
    u = u_hat - n * u_hat.dot(n)
    if u.length < 1e-6:
        u = _dominant_edge_axis(pts, n)
    else:
        u = u.normalized()
    v = n.cross(u).normalized()
    for i, p in zip(face.loop_indices, pts):
        uv[i].uv = (p.dot(u) / width, p.dot(v) / height)


def _ensure_wear_attrs(mesh):
    for attr in ("Study_Nosing", "Study_Riser"):
        if attr not in mesh.attributes:
            mesh.attributes.new(attr, "FLOAT", "CORNER")


def map_part(mesh, faces, name, role, centres=None, cyl_params=None):
    # Unroll successive horizontal loft edges in metres. One closure seam,
    # even on a many-sided drum. Vertical beds share world Z across solids.
    uv = mesh.uv_layers["Study_Metres"].data
    rkey = _radial_key(name) if centres else None
    centre = centres.get(rkey) if rkey else None
    ckey = _cyl_key(name) if cyl_params else None
    cpar = cyl_params.get(ckey) if ckey else None
    is_curb_chain = name.startswith(("TerraceSteps_Curb",))
    run = 0.0
    last = None
    curb_s = 0.0
    curb_last = None
    for face in faces:
        mat = mesh.materials[face.material_index].name
        spec = _s1_spec(mat)
        if spec is None:
            continue
        kind, width, height, _rows = spec
        n = face.normal
        pts = [mesh.vertices[i].co for i in face.vertices]
        if mat == MAT_SLATE and 0.001 < n.z < 0.99999:
            u = Vector((-n.y, n.x, 0)).normalized()
            v = n.cross(u)
            origin = min(pts, key=lambda p: p.z)
            for i, p in zip(face.loop_indices, pts):
                uv[i].uv = (p.dot(u) / width, (p - origin).dot(v) / (22 * 0.189))
        elif cpar is not None and mat in (MAT_WALL, MAT_RETAINING, S1_RUBBLE) and abs(n.z) < 0.3:
            # Continuous cylindrical arc length & world Z across curved turrets/drums.
            # Keep non-radial faces (e.g. merlon sides / slit reveals) tangent-aligned.
            cx, cy, r_med, seam, _ = cpar
            fc = sum(pts, Vector()) / len(pts)
            rad_hat = Vector((fc.x - cx, fc.y - cy, 0.0))
            rad_c = rad_hat.length
            if rad_c > 0.2 and abs(n.dot(rad_hat / rad_c)) >= 0.90:
                r_use, snap_b = _cyl_ring_radius(rad_c, width, max_err=0.12)
                _map_cylindrical_face(uv, face, pts, cx, cy, r_use, seam, snap_b, width, height)
                continue
            u_hat = Vector((-n.y, n.x, 0.0))
            if u_hat.length > 1e-6:
                u_hat.normalize()
                for i, p in zip(face.loop_indices, pts):
                    uv[i].uv = (p.dot(u_hat) / width, p.z / height)
        elif mat in S1_TRIM_MATS and centre is not None:
            _map_radial_face(uv, mesh, face, pts, centre, width, height)
        elif mat in S1_TRIM_MATS and is_curb_chain and len(pts) == 4:
            # Continuous metric run along swept stair curb & apron.
            u_hat = _dominant_edge_axis(pts, n)
            v_hat = n.cross(u_hat).normalized()
            if curb_last is None or (curb_last - pts[0]).length > 1.0:
                curb_s = 0.0
            for i, p in zip(face.loop_indices, pts):
                uv[i].uv = ((curb_s + (p - pts[0]).dot(u_hat)) / width, p.dot(v_hat) / height)
            curb_s += (pts[1] - pts[0]).length
            curb_last = pts[1]
        elif abs(n.z) < 0.0001 and len(pts) == 4 and abs(pts[0].z - pts[1].z) < 0.0001:
            a, b = pts[:2]
            if last is None or (last - a).length > 0.001:
                run = a.x * 0.64 + a.y * 0.77
            for i, p in zip(face.loop_indices, pts):
                uv[i].uv = (
                    (run + (p - a).dot((b - a).normalized())) / width,
                    p.z / height,
                )
            run += (b - a).length
            last = b
        elif mat in S1_TRIM_MATS and face.area >= 1e-6:
            # Align every coping, cap, bevel, skew, drip, sill, ridge, and scroll face
            # to its local travel/mitre axis at 13 courses / 5.4 m (Freestone/Quoin/Coping).
            u_hat = _dominant_edge_axis(pts, n)
            _planar_local(uv, face, pts, u_hat, width, height)


def _step_front_indices(name):
    if name.startswith("TerraceSteps_"):
        return {6, 7}
    if name.startswith("Retaining_Bend"):
        return {4, 5}
    return {5, 6}  # Retaining_RockToeStep*, LowerSteps_HillFlag*


def step_finish(mesh, faces, name, centres=None, road_curve=None):
    """Align every paving surface, swept road, stair flight, apron and radial walk."""
    uv = mesh.uv_layers["Study_Metres"].data
    paving_faces = [
        f for f in faces if mesh.materials[f.material_index].name in (MAT_PAVING, *S1_TRIM_MATS)
    ]
    if not paving_faces:
        return

    # 1. Swept curved ApproachRoad_Deck -> per-station orthonormal local road frame
    #    anchored to cumulative centreline arc length (0% curve stretch, exact 13/7.8 m).
    if name == "ApproachRoad_Deck":
        v_start = min(i for f in faces for i in f.vertices)
        # Top grid is 54 stations x 3 columns (left, crown, right) at v_start + row*3 + col.
        n_top = sum(1 for i in {idx for f in faces for idx in f.vertices} if mesh.vertices[i].co.z > 55.0)
        n_rows = n_top // 3
        centres_3d = [
            Vector(mesh.vertices[v_start + r * 3 + 1].co) for r in range(n_rows)
        ]
        arc_s = [0.0]
        for a, b in zip(centres_3d, centres_3d[1:]):
            arc_s.append(arc_s[-1] + (b - a).length)
        for face in faces:
            if mesh.materials[face.material_index].name != MAT_PAVING:
                continue
            if face.normal.z < 0.7:
                continue
            rows = [(j - v_start) // 3 for j in face.vertices if j >= v_start and j < v_start + n_rows * 3]
            r0 = max(0, min(n_rows - 2, min(rows))) if rows else 0
            c0 = centres_3d[r0]
            t_vec = centres_3d[r0 + 1] - c0
            t_proj = t_vec - face.normal * t_vec.dot(face.normal)
            t_hat = t_proj.normalized() if t_proj.length > 1e-6 else _dominant_edge_axis(
                [mesh.vertices[j].co for j in face.vertices], face.normal
            )
            n_hat = t_hat.cross(face.normal).normalized()
            s0 = arc_s[r0]
            for i, j in zip(face.loop_indices, face.vertices):
                rel = mesh.vertices[j].co - c0
                uv[i].uv = (rel.dot(n_hat) / 7.8, (s0 + rel.dot(t_hat)) / 7.8)
        return

    # 2. Lower bridge & ramp flags (including true 3D slope run on the 8.2% ramp!).
    if name.startswith(("LowerSteps_Flag", "LowerShelf_Flag")):
        from src.rear.geometry.traverse import LEFT

        across = Vector(
            (*(LEFT @ FRAME if name.startswith("LowerSteps") else FRAME[1]), 0)
        ).normalized()
        for face in faces:
            if mesh.materials[face.material_index].name != MAT_PAVING or face.normal.z < 0.7:
                continue
            run = across.cross(face.normal).normalized()
            for i, j in zip(face.loop_indices, face.vertices):
                p = mesh.vertices[j].co
                uv[i].uv = (p.dot(across) / 7.8, p.dot(run) / 7.8)
        return

    # 3. Stepped flights with front-edge nosings & riser wear (clamped to foot-traffic edges).
    if name.startswith(
        (
            "TerraceSteps_Flag",
            "TerraceSteps_Nose",
            "Retaining_RockToeStep",
            "LowerSteps_HillFlag",
            "Retaining_BendStep",
            "Retaining_BendNose",
        )
    ):
        _ensure_wear_attrs(mesh)
        front_local = _step_front_indices(name)
        start = min(i for f in faces for i in f.vertices)
        front = {start + i for i in front_local}
        for face in faces:
            if face.normal.z < 0.999 or len(face.vertices) != 4:
                continue
            points = [mesh.vertices[i].co for i in face.vertices]
            edge = [p for p, i in zip(points, face.vertices) if i in front]
            if len(edge) != 2:
                continue
            a, b = edge
            along = (b - a).normalized()
            row = round(a.z * 5.4)
            mat_name = mesh.materials[face.material_index].name
            spec = _s1_spec(mat_name)
            w, h, rows = spec[1], spec[2], spec[3]
            for other in faces:
                if other.index != face.index and not front.issubset(other.vertices):
                    continue
                if other.index != face.index and other.normal.z < -0.5:
                    continue
                for i, j in zip(other.loop_indices, other.vertices):
                    p = mesh.vertices[j].co
                    down = max(0.0, a.z - p.z)
                    dist = (p - a).cross(along).length
                    mesh.attributes["Study_Nosing"].data[i].value = max(
                        0.0, 1.0 - dist / 0.11
                    )
                    mesh.attributes["Study_Riser"].data[i].value = (
                        down if other.index != face.index else 0.0
                    )
                    if (
                        mesh.materials[other.material_index].name == mat_name
                    ):
                        uv[i].uv = (
                            p.dot(along) / w,
                            (row + 0.35) / rows
                            + (dist if other.index == face.index else -down) / h,
                        )
        return

    # 4. TerraceSteps extended open apron, beds & fan (continuous with TerraceSteps run).
    if name.startswith(
        ("TerraceSteps_Apron", "TerraceSteps_Bed")
    ):
        a0 = Vector((*xy(*APRON_POINTS[0]), 0.0))
        a1 = Vector((*xy(*APRON_POINTS[-1]), 0.0))
        run_hat = (a1 - a0).normalized()
        across = Vector((-run_hat.y, run_hat.x, 0.0))
        for face in faces:
            if mesh.materials[face.material_index].name != MAT_PAVING or face.normal.z < 0.7:
                continue
            r_dir = across.cross(face.normal).normalized()
            for i, j in zip(face.loop_indices, face.vertices):
                p = mesh.vertices[j].co
                uv[i].uv = (p.dot(across) / 7.8, p.dot(r_dir) / 7.8)
        return

    # 5. Contour-fitted meadow-slope interrupted path flags (MidSlopeRetaining_Path{A,B}Flag*).
    if name.startswith("MidSlopeRetaining_Path"):
        if "PathA" in name:
            p0, p1 = xy(61.80, 170.80), xy(65.80, 172.00)
        else:
            p0, p1 = xy(68.20, 172.80), xy(72.40, 174.40)
        run_hat = Vector((*(p1 - p0), 0.0)).normalized()
        across = Vector((-run_hat.y, run_hat.x, 0.0))
        _ensure_wear_attrs(mesh)
        for face in faces:
            mat_name = mesh.materials[face.material_index].name
            if mat_name not in (MAT_PAVING, *S1_TRIM_MATS) or face.normal.z < 0.7:
                continue
            w, h = _s1_spec(mat_name)[1:3]
            r_dir = across.cross(face.normal).normalized()
            pts = [mesh.vertices[j].co for j in face.vertices]
            min_r = min(p.dot(run_hat) for p in pts)
            for i, j in zip(face.loop_indices, face.vertices):
                p = mesh.vertices[j].co
                uv[i].uv = (p.dot(across) / w, p.dot(r_dir) / h)
                # Subtle worn arris only at the downhill step edge of each flag.
                d_edge = max(0.0, p.dot(run_hat) - min_r)
                mesh.attributes["Study_Nosing"].data[i].value = max(
                    0.0, 1.0 - d_edge / 0.11
                )
        return

    # 6. Radial walk benches around drums (Drum, DrumLeftBastion, RightLowDrum).
    if "WalkBench" in name and centres:
        rkey = _radial_key(name)
        centre = centres.get(rkey) if rkey else None
        if centre is not None:
            for face in faces:
                if mesh.materials[face.material_index].name != MAT_PAVING or face.normal.z < 0.7:
                    continue
                pts = [mesh.vertices[j].co for j in face.vertices]
                _map_radial_face(uv, mesh, face, pts, centre, 7.8, 7.8)
            return

    # 7. Remaining walkable MAT_PAVING decks, aprons, terraces, shelves, yards & wall walks.
    #    Choose each solid's true local architectural frame (never world-XY fallback!).
    top_faces = [
        f
        for f in faces
        if mesh.materials[f.material_index].name == MAT_PAVING and f.normal.z >= 0.7
    ]
    if not top_faces:
        return
    u_fixed = None
    if name == "HighRange_RoofDeck" or name.startswith("HighBlock_Bay"):
        u_fixed = Vector((float(U_VEC[0]), float(U_VEC[1]), 0.0)).normalized()
    elif name.startswith(("Retaining_EastHeadDeck", "Retaining_EastFootDeck")):
        from src.rear.geometry import curtain

        p0, p1 = xy(*curtain.TOP[:2]), xy(*curtain.TOE)
        u_fixed = Vector((*(p1 - p0), 0.0)).normalized()
    elif name.startswith(("FrontWall_InnerApron", "Retaining_Bend", "Retaining_HeadYard")):
        u_fixed = Vector((float(FRAME[0, 0]), float(FRAME[0, 1]), 0.0)).normalized()
    elif name.endswith("_Deck") and _radial_key(name) is not None:
        u_fixed = Vector((float(FRAME[0, 0]), float(FRAME[0, 1]), 0.0)).normalized()
    elif name.startswith("IntermediateCourtyard"):
        u_fixed = Vector((float(U_VEC[0]), float(U_VEC[1]), 0.0)).normalized()
    elif name.startswith(("UpperLandingTerrace", "NWLanding", "NWApron")):
        u_fixed = Vector((float(FRAME[0, 0]), float(FRAME[0, 1]), 0.0)).normalized()
    else:
        # Derive dominant horizontal edge axis from largest top face (handles
        # 24 deg Chimney/ShortReturn, 31 deg RightBastion, FrontWall_WallWalk*,
        # CurtainWalk*, WestShelf*, LowShelf*, ForeBench*, LowBench*, Shelf*).
        biggest = max(top_faces, key=lambda f: f.area)
        bpts = [mesh.vertices[j].co for j in biggest.vertices]
        u_fixed = _dominant_edge_axis(bpts, biggest.normal)
    for face in top_faces:
        pts = [mesh.vertices[j].co for j in face.vertices]
        _planar_local(uv, face, pts, u_fixed, 7.8, 7.8)


def bell_metal(obj):
    """Weathered bronze on the casting, burnished edges on raised mouldings."""
    mesh = obj.data
    assert len(mesh.materials) == 1 and mesh.materials[0].name == masonry.LEAD
    for name, dark, bright, rough, metallic in (
        ("Rear_CastBell", (0.08, 0.047, 0.027, 1), (0.28, 0.21, 0.11, 1), 0.42, 0.72),
        ("Rear_BellLip", (0.33, 0.20, 0.077, 1), (0.64, 0.47, 0.21, 1), 0.29, 0.81),
    ):
        material = bpy.data.materials.new(name)
        g = surfaces.Graph(material)
        grain = g.noise(g.node("NewGeometry", -4).outputs["Position"], 9.0, 4)
        g.bump(grain, 0.005)
        g.finish(g.mix(g.spread(grain, 0.3, 0.7), dark, bright), rough, metallic)
        mesh.materials.append(material)

    for face in mesh.polygons:
        x, y, z = obj.matrix_world @ face.center
        radius = np.hypot(x - 65, y - 16)
        if radius < 0.35:
            continue  # Keep the darker clapper and spindle.
        polished = (radius > 1.68 and z < 112.58) or (
            radius > 1 and (112.69 < z < 112.77 or 114.54 < z < 114.78)
        )
        face.material_index = 2 if polished else 1


def finish(scene, out=OUT):
    groups = inventory()
    assert set(groups) == {o.name for o in scene.objects if o.name.startswith(PREFIX)}
    centres = _compute_centres(groups)
    cyl_params = _compute_cyl_params(groups)
    road_curve = _road_curve()
    materials()
    bell_metal(scene.objects["Rear_Bell"])
    inherited_cyl = _reproject_inherited(scene)
    audit = {}
    dark_roles = Counter()
    paving_mapped = Counter()
    s1_mats_count = Counter()
    for key, parts in groups.items():
        ob = scene.objects[key]
        mesh = ob.data
        actual = np.empty(len(mesh.vertices) * 3, dtype="f")
        mesh.vertices.foreach_get("co", actual)
        np.testing.assert_array_equal(
            actual, np.vstack([p[1] for p in parts]).astype("f").ravel()
        )
        offset = base = 0
        ranges = []
        counts = Counter()
        s1_face_swaps = []
        for name, v, f, orig, role in parts:
            if orig == MAT_DARK:
                dark_roles[role] += 1
            faces = mesh.polygons[offset : offset + len(f)]
            offset += len(f)
            for face, indices in zip(faces, f):
                assert list(face.vertices) == [base + i for i in indices], (key, name)
                assert mesh.materials[face.material_index].name == orig, (
                    key,
                    name,
                    orig,
                    mesh.materials[face.material_index].name,
                )
                mat = SPECIAL.get(role, role)
                if role == MAT_SLATE and abs(face.normal.z) < 0.0001:
                    mat = MAT_WALL
                if (
                    role == MAT_PAVING
                    and face.normal.z < 0.7
                    and (
                        np.ptp(v[list(indices), 2]) > 0.4
                        or name.startswith(("LowerShelf_", "LowerSteps_"))
                    )
                ):
                    mat = MAT_RETAINING
                s1_mat = _s1_material(name, mat)
                if s1_mat != mat:
                    s1_face_swaps.append((face.index, s1_mat))
                    s1_mats_count[s1_mat] += 1
                if mat not in mesh.materials:
                    mesh.materials.append(bpy.data.materials[mat])
                face.material_index = mesh.materials.find(mat)
                counts["Rear_Slate" if mat == MAT_SLATE else s1_mat] += 1
            base += len(v)
            ranges.append((faces, name, role))
        assert offset == len(mesh.polygons)
        if key == "P3_GardenArcadeRear":
            ob["study_patina"] = 1.0
        # Run surfaces.project() while every face still carries its base surfaces.FINISHES
        # material so no face falls back to scale=1.0, then swap to S1 construction slots.
        surfaces.project(ob)
        for fidx, s1_mat in s1_face_swaps:
            if s1_mat not in mesh.materials:
                mesh.materials.append(bpy.data.materials[s1_mat])
            mesh.polygons[fidx].material_index = mesh.materials.find(s1_mat)
        for faces, name, role in ranges:
            if role in surfaces.FINISHES:
                map_part(mesh, faces, name, role, centres=centres, cyl_params=cyl_params)
                if role == MAT_PAVING or name.startswith(
                    ("TerraceSteps_Nose", "Retaining_BendNose", "MidSlopeRetaining_Path")
                ):
                    step_finish(mesh, faces, name, centres=centres, road_curve=road_curve)
                    paving_mapped[key] += 1
        if MAT_SLATE in mesh.materials:
            mesh.materials[mesh.materials.find(MAT_SLATE)] = bpy.data.materials[
                "Rear_Slate"
            ]
        for idx in reversed(range(len(mesh.materials))):
            if not any(p.material_index == idx for p in mesh.polygons):
                mesh.materials.pop(index=idx)
        audit[key] = {"solids": len(parts), "faces": dict(counts)}
    # S3: Build physical 189 mm lapped slate tiles and lead ridge/hip/valley/eave trim
    # over every rear Rear_Slate roof deck (reusing STUDY_RivenSlate & masonry.LEAD).
    from src.rear import roofing as rear_roofing

    rear_roof_objs = [
        scene.objects[key]
        for key in sorted(groups)
        if key in scene.objects
        and any(m and m.name == "Rear_Slate" for m in scene.objects[key].data.materials)
    ]
    s3_stats = rear_roofing.build_rear_slates(rear_roof_objs, "Rear_Slate")
    taper_stats = fix_tapered_ashlar(scene)
    meta_images = ensure_meta_swatches(S1_WALL_MATS + S1_TRIM_MATS)
    exposure = weathering.apply(scene, groups, S1_WALL_MATS, S1_TRIM_MATS, S1_SPECS, meta_images=meta_images)
    from src.rear import paving_wear

    paving_wear.apply(scene, groups)
    rear_roofing.apply_rear_slate_finish(scene, groups)
    rear_roofing.build_rear_flashing(scene, groups)
    from src.rear import timber_iron, runoff, identity, bank_detail

    timber_iron.apply(scene, groups)
    runoff_stats = runoff.apply(scene, groups, {"wall": S1_WALL_MATS, "trim": S1_TRIM_MATS})
    identity.apply(scene, groups, runoff_stats=runoff_stats, enable=True)
    # Refresh bank rock shader & bank-lip tint if bank objects already exist
    if "P3_RockHill" in scene.objects and MAT_ROCK in bpy.data.materials:
        bank_detail._stone_shader(bank_detail._BankGraph(bpy.data.materials[MAT_ROCK]))
        bank_detail.ensure_bank_lip_material(scene)
    weathering.apply_stone_materials(
        set(S1_WALL_MATS + S1_TRIM_MATS) & {m.name for k in groups for m in scene.objects[k].data.materials},
        S1_SPECS,
        meta_images=meta_images,
    )
    for key in ("P5_ShortReturn", "P3_RetainingWalls", "P4_ApproachParapets"):
        mesh = scene.objects[key].data
        audit[key]["faces"] = dict(Counter(mesh.materials[p.material_index].name for p in mesh.polygons))
    (out / "parts.json").write_text(json.dumps(audit, indent=2))
    (out / "s2s4_summary.json").write_text(
        json.dumps(
            {
                "s1_rear_faces": dict(sorted(s1_mats_count.items())),
                "s1_inherited_cyl": inherited_cyl,
                "s1_rear_cyl": {
                    k: {
                        "r_ref": round(p[2], 3),
                        "snapped": p[4],
                    }
                    for k, p in sorted(cyl_params.items())
                },
                "s2_dark_roles": dict(sorted(dark_roles.items())),
                "s3_slates": s3_stats,
                "s5_exposure": exposure,
                "s4_paving_parts_mapped": dict(sorted(paving_mapped.items())),
                "s4_radial_centres": {
                    k: [round(float(x), 3) for x in c]
                    for k, c in sorted(centres.items())
                },
            },
            indent=2,
        )
        + "\n"
    )


def views():
    s, d, z = UPPER_FLIGHT[-1]
    bend = assembly.p4_road.ROAD_CENTRELINE[41]
    lp = assembly.descent.LOWER_FLIGHT
    return {
        "lantern": ([70, 207, 99], [0, 139, 94], 23),
        "middle": ([123, 207, 93], [62, 125, 72], 32),
        "roofs": ([33, 98, 123], [62, 77, 84], 38),
        "join": ([-48, 66, 115], [4, 123, 80], 35),
        "terraces": ([53, 190, 83], [12, 146, 71], 45),
        "slates": ([19, 148, 137], [6, 130, 125], 42),
        "road": ([*xy(*bend[:2]), bend[2] + 1.65], [85, 44, 75], 22),
        "stair": ([*xy(s, d), z + 1.65], [*xy(33, 206), 65.3], 19),
        "walk": ([*xy(-24, 171.05), 51.65], [*xy(-6, 170.5), 55], 21),
        "descent": (
            [*xy(*lp[-1, :2]), lp[-1, 2] + 1.65],
            [*xy(*lp[0, :2]), lp[0, 2] + 0.65],
            25,
        ),
        "gate": ([*xy(-22, 152), 53.4615 + 1.65], [*xy(-18, 172), 63], 22),
    }


def render(scene, names, preview, out=OUT, scale=1.0):
    build.configure_render_engine(scene, "CYCLES", 4 if preview else 16, require_gpu=True)
    scene.render.use_persistent_data = True
    cam = bpy.data.objects.new(
        "Rear inspection", bpy.data.cameras.new("Rear inspection")
    )
    scene.collection.objects.link(cam)
    previous = None
    for name in names:
        overcast = name in (
            "A",
            "B",
            "walk",
            "middle",
            "gate",
            "lantern",
            "terraces",
            "stair",
            "descent",
            "below",
            "road",
            "roofs",
            "slates",
        )
        if previous != overcast:
            build.view(scene, "below" if overcast else "above", 1)
            previous = overcast
        scene.cycles.samples = (
            4 if preview else (12 if name in ("A", "B", "above", "below") else 16)
        )
        if name in ("A", "B"):
            scene.camera = scene.objects["CAM_REAR_" + name]
            w, h = 6356, 3256
        elif name in ("above", "below"):
            build.view(scene, name, 1)
            w, h = scene.render.resolution_x, scene.render.resolution_y
        else:
            p, q, lens = views()[name]
            cam.location = p
            cam.rotation_euler = (
                (Vector(q) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
            )
            cam.data.lens = lens
            cam.data.clip_end = 2000
            scene.camera = cam
            w, h = 1920, 1080
        if preview:
            w, h = 640, round(h * 640 / w)
        scene.render.resolution_x = round(w * scale)
        scene.render.resolution_y = round(h * scale)
        scene.render.filepath = str(
            out / (("test_" if preview else "") + name + ".png")
        )
        bpy.ops.render.render(write_still=True)


def verify_s2_openings(scene, groups):
    """Verify explicit S2 dark roles and positive reveal depth via BVHTree grazing rays."""
    all_roles = {}
    dark_counts = Counter()
    for parts in groups.values():
        for name, v, f, orig, role in parts:
            if orig == MAT_DARK:
                all_roles[name] = (role, v, f)
                dark_counts[role] += 1

    # Assert expected explicit classifications (no silent catch-alls).
    for nm, (role, _, _) in all_roles.items():
        if nm.startswith(
            ("WestCone_Slit_", "InnerCone_Slit_", "MiddleSpire_Slit", "EastWingReturn_", "HighNeedle_Loop")
        ) and not nm.endswith("_Foundation"):
            assert role == "VOID", (nm, role)
        if nm.endswith("_Tympanum"):
            assert role == MAT_DARK, (nm, role)

    # Build BVHTree of architectural shells (excluding foliage/slates/air).
    omit = (
        "FOL_",
        "STUDY_Foliage_",
        "STUDY_Ground_ValleyCanopy",
        "STUDY_ValleyAir",
        "STUDY_Slate_",
        "STUDY_Ascent_FOL_",
    )
    deps = bpy.context.evaluated_depsgraph_get()
    verts, faces, tri_mat, obj_names, tri_obj = [], [], [], [], []
    mat_names, mmap = [], {}
    voff = 0
    for ob in scene.objects:
        if ob.type != "MESH" or ob.hide_render or ob.name.startswith(omit):
            continue
        ev = ob.evaluated_get(deps)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        if not mesh.loop_triangles:
            ev.to_mesh_clear()
            continue
        mw = ob.matrix_world
        co = np.array([mw @ vx.co for vx in mesh.vertices], dtype=np.float64)
        oid = len(obj_names)
        obj_names.append(ob.name)
        omats = [m.name if m else "" for m in mesh.materials]
        verts.append(co)
        tris = np.array([t.vertices for t in mesh.loop_triangles], dtype=np.int32) + voff
        faces.append(tris)
        voff += len(co)
        tri_obj.extend([oid] * len(tris))
        for t in mesh.loop_triangles:
            mn = omats[t.material_index] if t.material_index < len(omats) else ""
            if mn not in mmap:
                mmap[mn] = len(mat_names)
                mat_names.append(mn)
            tri_mat.append(mmap[mn])
        ev.to_mesh_clear()
    bvh = BVHTree.FromPolygons(
        np.vstack(verts).tolist(), np.vstack(faces).tolist(), all_triangles=True
    )
    tri_mat = np.array(tri_mat)
    stone_mats = {MAT_WALL, MAT_RETAINING, S1_RUBBLE, *S1_TRIM_MATS}

    # Probe representative openings across every zone listed in S2.
    sample_names = [
        "WestCone_Slit_0_0",
        "InnerCone_Slit_0_0",
        "EastWingReturn_Slit0",
        "EastWingReturn_UpSlit0",
        "EastWingReturn_EastSlit0",
        # EastWingReturn_SouthSlit0/1 sit buried inside STR_EastGothicWing (2.3-4.8 m inside backfaces).
        "LeftGable_Win_Glass",
        "LeftShoulder_Bay0_0_0_Glass",
        "LeftLantern_PaneStage1_0",
        "Middle_WinBack_0",
        "Middle_WinBack_3",
        "Middle_YardLow_0",
        "MiddleSpire_Slit0_0",
        "BackRoof_Slit_0",
        "Step_WestSlits_0",
        "EndGable_LowSlit_0",
        "Cross_CheekLight_0",
        "HighLantern_GreatGlass",
        "HighLantern_Chamber1_0Glass",
        "HighRange_NE_Bay0Reveal",
        "HighBlock_Triple0Glass0",
        "HighBlock_CragTurret_Slit0",
        "HighNeedle_Loop0_0",
        "Projection_FrontBackL",
        "Projection_FrontBackR",
        "Projection_LeftNiche",
        "Projection_Rear_Slit",
        "Projection_Apron_Slit0",
        "ChimneyGable_Lancet0",
        "LowRoof_Light0",
        "ShortReturn_Shadow",
        "ShortReturn_Slit0",
        "ShortReturn_Up_Slit0",
        "ShortReturn_Rear_Slit0",
        "RightBastion_Slit0",
        "FrontWall_Outshot_Slit",
        "Retaining_Stop0Slit",
        "Retaining_Stop3Slit",
        "Retaining_WatchSlit",
        "Retaining_MiddleWatchSlot",
        "Retaining_ScrollNiche",
    ]
    results = []
    for nm in sample_names:
        if nm not in all_roles:
            continue
        role, v, f = all_roles[nm]
        # Measure reveal depth directly against each opening's surrounding stone jamb/hood/wall
        # along both opposite outward directions; choose the exposed exterior face.
        best_area = 0.0
        best_c = best_n = None
        for poly in f:
            pts = v[list(poly)]
            if len(pts) < 3:
                continue
            cr = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            area = 0.5 * float(np.linalg.norm(cr))
            if area > best_area:
                best_area = area
                best_c = Vector(pts.mean(axis=0))
                best_n = Vector(cr / (2.0 * area))
        if best_c is None:
            continue
        # Pick the true exterior face of the opening solid by testing both opposite
        # largest faces starting 0.02 m outside the solid. If a ray exits a parent
        # wall from inside (hit normal points same way as ray, i.e. backface), that
        # face is embedded inside masonry rather than facing exterior air.
        def _side_clearance(sign):
            n_dir = best_n * sign
            plane_d = float(np.max([Vector(p).dot(n_dir) for p in v]))
            origin = best_c + n_dir * (plane_d - best_c.dot(n_dir) + 0.02)
            up_t = Vector((0, 0, 1)) if abs(n_dir.z) < 0.9 else Vector((1, 0, 0))
            side_t = n_dir.cross(up_t).normalized()
            clear = 0.0
            outward_hits = 0
            backface_hits = 0
            # Straight-up parity test (exits minus enters to sky) detects origins trapped
            # inside closed masonry shells even when another solid (e.g. a roof wedge) overlaps above.
            if abs(n_dir.z) < 0.85:
                up_z = Vector((0.0, 0.0, 1.0))
                cur_z = origin.copy()
                net_exits = 0
                for _ in range(16):
                    ht_up = bvh.ray_cast(cur_z, up_z, 100.0)
                    if ht_up[0] is None:
                        break
                    net_exits += 1 if ht_up[1].dot(up_z) > 0 else -1
                    cur_z = ht_up[0] + up_z * 0.002
                if net_exits > 0:
                    backface_hits += 1
            du_off = min(0.12, half_w * 0.4) if half_w > 0.05 else 0.0
            for du in (0.0, du_off, -du_off) if du_off > 0.01 else (0.0,):
                ht = bvh.ray_cast(origin + side_t * du, n_dir, 30.0)
                if ht[0] is None:
                    clear = 30.0
                    outward_hits += 1
                else:
                    if ht[1].dot(n_dir) > 0:
                        backface_hits += 1
                    else:
                        outward_hits += 1
                    clear = max(clear, float(ht[3]))
            return (backface_hits == 0, outward_hits, clear), plane_d

        # Compute tang/half_w before _side_clearance so narrow slits never clip their own jambs.
        _up_pre = Vector((0, 0, 1)) if abs(best_n.z) < 0.9 else Vector((1, 0, 0))
        _tang_pre = best_n.cross(_up_pre).normalized()
        half_w = 0.5 * float(np.ptp([Vector(p).dot(_tang_pre) for p in v]))

        sp, dp_ext = _side_clearance(1.0)
        sn, dn_ext = _side_clearance(-1.0)
        if sp >= sn:
            out_n, ext_plane = best_n, dp_ext
        else:
            out_n, ext_plane = -best_n, dn_ext
        c_ext = best_c + out_n * (ext_plane - best_c.dot(out_n))
        up = Vector((0, 0, 1)) if abs(out_n.z) < 0.9 else Vector((1, 0, 0))
        tang = out_n.cross(up).normalized()
        bitang = tang.cross(out_n).normalized()
        half_w = 0.5 * float(np.ptp([Vector(p).dot(tang) for p in v]))
        half_h = 0.5 * float(np.ptp([Vector(p).dot(bitang) for p in v]))
        # Sample surrounding stone jambs, sill, lintel, and wall face.
        stone_offsets = []
        for du, dv in (
            (half_w + 0.04, 0.0),
            (-(half_w + 0.04), 0.0),
            (half_w + 0.09, 0.0),
            (-(half_w + 0.09), 0.0),
            (half_w + 0.16, 0.0),
            (-(half_w + 0.16), 0.0),
            (0.0, half_h + 0.06),
            (0.0, -(half_h + 0.06)),
        ):
            orig = c_ext + out_n * 1.2 + tang * du + bitang * dv
            hit = bvh.ray_cast(orig, -out_n, 1.5)
            if hit[0] is not None and mat_names[tri_mat[hit[2]]] in stone_mats:
                stone_offsets.append(float(hit[0].dot(out_n) - ext_plane))
        # Cast grazing ray (~35 deg off outward normal) toward near-jamb point so it tests
        # stone jamb -> reveal -> recessed backing ordering.
        graz_dir = (-out_n * np.cos(np.deg2rad(35.0)) - tang * np.sin(np.deg2rad(35.0))).normalized()
        g_target = c_ext + tang * max(0.0, half_w - 0.03)
        g_orig = g_target - graz_dir * 1.2
        g_seq = []
        cur = g_orig
        rem = 1.8
        for _ in range(4):
            gh = bvh.ray_cast(cur, graz_dir, rem)
            if gh[0] is None:
                break
            g_seq.append((mat_names[tri_mat[gh[2]]], round(float(gh[3]), 4)))
            cur = gh[0] + graz_dir * 0.002
            rem -= gh[3] + 0.002
            if g_seq[-1][0] not in stone_mats:
                break
        max_rev_mm = round(max(stone_offsets) * 1000.0, 1) if stone_offsets else None
        results.append(
            {
                "name": nm,
                "role": role,
                "reveal_max_mm": max_rev_mm,
                "stone_hits": len(stone_offsets),
                "grazing_35_seq": g_seq,
            }
        )
        assert max_rev_mm is not None and max_rev_mm >= 50.0, (
            f"S2 reveal too shallow on {nm}: {max_rev_mm} mm ({g_seq})"
        )
    return {"dark_role_counts": dict(sorted(dark_counts.items())), "probes": results}


def verify_s4_paving_and_coping(scene, groups):
    """Verify S4 metric UV scale, non-stretched faces, wear bounds and zero floating nosings."""
    paving_max = 0.0
    trim_max = 0.0
    paving_bad = []
    trim_bad = []
    non_stair_wear = []
    paving_faces = 0
    trim_faces = 0
    for key in sorted(groups):
        mesh = scene.objects[key].data
        if "Study_Metres" not in mesh.uv_layers:
            continue
        uvl = mesh.uv_layers["Study_Metres"].data
        # Check non-zero Study_Nosing exists only on stair/path meshes.
        if "Study_Nosing" in mesh.attributes and key not in (
            "P3_TerraceSteps",
            "P3_RetainingWalls",
            "P5_LowerSteps",
            "P5_MidSlopeRetaining",
        ):
            vals = np.empty(len(mesh.loops), dtype="f")
            mesh.attributes["Study_Nosing"].data.foreach_get("value", vals)
            if vals.max() > 1e-4:
                non_stair_wear.append((key, float(vals.max())))
        for face in mesh.polygons:
            if face.area < 1e-4:
                continue
            mat = mesh.materials[face.material_index].name
            if mat not in (MAT_PAVING, *S1_TRIM_MATS):
                continue
            pts = [mesh.vertices[i].co for i in face.vertices]
            uvs = [uvl[i].uv for i in face.loop_indices]
            assert all(np.isfinite(x) for pair in uvs for x in pair), (key, face.index)
            w_exp, h_exp = (7.8, 7.8) if mat == MAT_PAVING else (6.4, 5.4)
            ratios = []
            for k in range(len(pts)):
                dp = (pts[(k + 1) % len(pts)] - pts[k]).length
                if dp < 0.05:
                    continue
                du = (uvs[(k + 1) % len(pts)][0] - uvs[k][0]) * w_exp
                dv = (uvs[(k + 1) % len(pts)][1] - uvs[k][1]) * h_exp
                ratios.append(float(np.hypot(du, dv)) / dp)
            if not ratios:
                continue
            err = max(abs(r - 1.0) for r in ratios)
            if mat == MAT_PAVING:
                paving_faces += 1
                paving_max = max(paving_max, err)
                if err > 0.15:
                    paving_bad.append((key, face.index, round(err, 4)))
            else:
                trim_faces += 1
                trim_max = max(trim_max, err)
                if err > 0.15:
                    trim_bad.append((key, face.index, round(err, 4)))
    assert not non_stair_wear, f"Unexpected Study_Nosing outside stairs: {non_stair_wear}"
    assert not paving_bad, f"MAT_PAVING UV scale >15% error: {paving_bad[:10]}"
    assert not trim_bad, f"MAT_TRIM UV scale >15% error: {trim_bad[:10]}"

    # Zero floating nosing lips on TerraceSteps & BendStep flights.
    all_parts = {
        name: v for parts in groups.values() for name, v, _, _, _ in parts
    }
    nosing_checked = 0
    min_overlap = 99.0
    for i in range(1, 44):
        n_key, f_key = f"TerraceSteps_Nose{i}", f"TerraceSteps_Flag{i}"
        if n_key in all_parts and f_key in all_parts:
            ov = float(all_parts[f_key][:, 2].max() - all_parts[n_key][:, 2].min())
            assert ov >= 0.01, (n_key, ov)
            min_overlap = min(min_overlap, ov)
            nosing_checked += 1
    for i in range(11):
        n_key, f_key = f"Retaining_BendNose{i}", f"Retaining_BendStep{i}"
        ov = float(all_parts[f_key][:, 2].max() - all_parts[n_key][:, 2].min())
        assert ov >= 0.01, (n_key, ov)
        min_overlap = min(min_overlap, ov)
        nosing_checked += 1

    return {
        "paving_faces_checked": paving_faces,
        "paving_max_edge_err": round(paving_max, 4),
        "trim_faces_checked": trim_faces,
        "trim_max_edge_err": round(trim_max, 4),
        "non_stair_wear_meshes": non_stair_wear,
        "nosings_checked": nosing_checked,
        "min_nosing_vertical_overlap_m": round(min_overlap, 4),
    }


def verify_s1_stone_scale(scene, groups):
    """Audit S1 bed counts, world Z, face categories, inherited fixes and round-tower seams."""
    cat_stats = defaultdict(lambda: {"faces": 0, "bad_scale": 0, "bad_z": 0, "max_err": 0.0, "max_z": 0.0})
    landmarks = {}
    check_lms = (
        "STR_EastGothicWing", "STR_EastConicalTower", "STR_EastSpireTower",
        "STR_SkybridgeArch", "STR_RoundGrandTower", "STR_TallGrandTower",
        "STR_ClockBellTower", "STUDY_Skyline_EastRange", "STUDY_Skyline_EastLanterns",
        "Rear_BelfryCrown", "Rear_BelfryDressings", "STUDY_Range_GardenArcade",
        "STR_CampusPlateauSlabs", "P4_EastWingReturn", "P5_Drum",
        "P5_DrumLeftBastion", "P5_LowerShelf", "P5_LowerSteps", "P3_RetainingWalls",
        "P3_GardenArcadeRear",
    )
    for ob in sorted(scene.objects, key=lambda o: o.name):
        if ob.type != "MESH" or ob.hide_render:
            continue
        is_rear = ob.name in groups
        if not is_rear and ob.name not in check_lms:
            continue
        mesh = ob.data
        uvl = mesh.uv_layers.get("Study_Metres")
        mats = [m.name if m else "" for m in mesh.materials]
        mw = ob.matrix_world
        nm_mat = mw.to_3x3().inverted_safe().transposed()
        lm_beds = defaultdict(list)
        if uvl is not None:
            for f in mesh.polygons:
                if f.area < 1e-4:
                    continue
                mn = mats[f.material_index] if f.material_index < len(mats) else ""
                spec = _s1_spec(mn)
                if spec is None or spec[0] == "Slate":
                    continue
                kind, w_sw, h_sw, rows_sw = spec
                nw = (nm_mat @ f.normal).normalized()
                anz = abs(nw.z)
                fcat = (
                    ("vert_quad" if len(f.vertices) == 4 else "vert_other")
                    if anz < 0.0001
                    else ("sloped" if anz < 0.7 else "flat")
                )
                grp = "rear" if is_rear else "inherited"
                ckey = f"{grp}:{fcat}:{kind}"
                st = cat_stats[ckey]
                st["faces"] += 1
                pts = [mw @ mesh.vertices[i].co for i in f.vertices]
                uvs = [uvl.data[i].uv for i in f.loop_indices]
                ferr = 0.0
                for k in range(len(pts)):
                    dp = (pts[(k + 1) % len(pts)] - pts[k]).length
                    if dp < 0.05:
                        continue
                    du = (uvs[(k + 1) % len(pts)][0] - uvs[k][0]) * w_sw
                    dv = (uvs[(k + 1) % len(pts)][1] - uvs[k][1]) * h_sw
                    ferr = max(ferr, abs(float(np.hypot(du, dv)) / dp - 1.0))
                st["max_err"] = max(st["max_err"], ferr)
                if ferr > 0.15:
                    st["bad_scale"] += 1
                if kind == "Ashlar" and anz < 0.0001:
                    mz = max(abs(p.z - u[1] * h_sw) for p, u in zip(pts, uvs))
                    st["max_z"] = max(st["max_z"], mz)
                    if mz > 0.025:
                        st["bad_z"] += 1
                if ob.name in check_lms and anz <= 0.05 and f.area >= 0.1:
                    dz = max(p.z for p in pts) - min(p.z for p in pts)
                    dv = max(u[1] for u in uvs) - min(u[1] for u in uvs)
                    if dz >= 0.5 and kind in ("Ashlar", "Freestone"):
                        lm_beds[f"{mn}({kind})"].append(
                            (dv * rows_sw / dz) * (6.0 if kind == "Ashlar" else 5.4)
                        )
        if ob.name in check_lms:
            landmarks[ob.name] = {
                k: round(float(np.median(vs)), 3) for k, vs in sorted(lm_beds.items())
            }

    # Verify zero stretch & world-Z regressions on reprojected inherited meshes & rear walls.
    assert cat_stats["rear:vert_quad:Ashlar"]["bad_z"] == 0
    assert cat_stats["rear:vert_other:Ashlar"]["bad_z"] == 0
    assert cat_stats["inherited:vert_quad:Ashlar"]["bad_z"] == 0, cat_stats["inherited:vert_quad:Ashlar"]
    assert cat_stats["inherited:vert_quad:Ashlar"]["bad_scale"] == 0, cat_stats["inherited:vert_quad:Ashlar"]
    assert landmarks["STUDY_Range_GardenArcade"]["MAT_Greybox_Stone_Warm(Ashlar)"] == 21.0, landmarks["STUDY_Range_GardenArcade"]

    # Round-tower seam continuity (position-matched vertical edges with |nz| < 0.3).
    seams = {}
    for nm in ("STR_RoundGrandTower", "STR_EastConicalTower", "STR_EastSpireTower", "P5_Drum", "P4_WestCone", "P4_InnerCone"):
        ob = scene.objects.get(nm)
        if ob is None or "Study_Metres" not in ob.data.uv_layers:
            continue
        mesh = ob.data
        uvl = mesh.uv_layers["Study_Metres"].data
        mats = [m.name if m else "" for m in mesh.materials]
        mw = ob.matrix_world
        nm_mat = mw.to_3x3().inverted_safe().transposed()
        edges = defaultdict(list)
        for f in mesh.polygons:
            mn = mats[f.material_index] if f.material_index < len(mats) else ""
            if mn not in (MAT_WALL, MAT_RETAINING, S1_RUBBLE):
                continue
            if abs((nm_mat @ f.normal).normalized().z) > 0.3:
                continue
            vi = list(f.vertices)
            li = list(f.loop_indices)
            for k in range(len(vi)):
                p0 = mw @ mesh.vertices[vi[k]].co
                p1 = mw @ mesh.vertices[vi[(k + 1) % len(vi)]].co
                if abs(p0.z - p1.z) < 0.2:
                    continue
                k0 = (round(p0.x, 3), round(p0.y, 3), round(p0.z, 3))
                k1 = (round(p1.x, 3), round(p1.y, 3), round(p1.z, 3))
                if k0 <= k1:
                    edges[(k0, k1)].append(uvl[li[k]].uv[0])
                else:
                    edges[(k1, k0)].append(uvl[li[(k + 1) % len(vi)]].uv[0])
        paired = [r for r in edges.values() if len(r) == 2]
        jumps = [abs((r[0] - r[1] + 0.5) % 1.0 - 0.5) * 7.2 for r in paired]
        seams[nm] = {
            "paired": len(paired),
            "jumps_gt_5cm": sum(j > 0.05 for j in jumps),
            "max_jump_m": round(max(jumps), 3) if jumps else 0.0,
        }
    return {
        "categories": {
            k: {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items()}
            for k, v in sorted(cat_stats.items())
        },
        "landmarks": landmarks,
        "seams": seams,
    }


def verify(scene, out=OUT, source=SOURCE):
    """Check saved assignments, metric beds, slate pitch, S2 reveals, S4 UVs and contacts."""
    from src.rear.approach import belfry

    belfry.verify(scene)
    groups = inventory()
    parts = json.loads((out / "parts.json").read_text())
    assert set(parts) == {ob.name for ob in scene.objects if ob.name.startswith(PREFIX)}
    stats = Counter()
    for key, record in parts.items():
        mesh = scene.objects[key].data
        counts = Counter()
        for mat in mesh.materials:
            assert mat and mat.node_tree and len(mat.node_tree.nodes) > 2, (key, mat)
        for face in mesh.polygons:
            mat = mesh.materials[face.material_index].name
            counts[mat] += 1
            slate = mat == "Rear_Slate"
            if mat not in surfaces.FINISHES and mat not in S1_SPECS and not slate:
                continue
            layer = mesh.uv_layers["Study_Metres"]
            assert layer.active_render
            uv = [layer.data[i].uv for i in face.loop_indices]
            assert all(np.isfinite(x) for pair in uv for x in pair)
            if face.area < 1e-6:
                continue
            if slate and 0.001 < face.normal.z < 0.99999:
                pitch = Vector((0, 0, 1)) - face.normal * face.normal.z
                axis = pitch.normalized()
                pts = [mesh.vertices[i].co for i in face.vertices]
                for p, t in zip(pts, uv):
                    assert (
                        abs((p - pts[0]).dot(axis) - (t.y - uv[0].y) * 22 * 0.189)
                        < 0.001
                    ), key
                stats["slopes"] += 1
            elif mat in (MAT_WALL, MAT_RETAINING, S1_RUBBLE) and abs(face.normal.z) < 0.0001:
                for i, t in zip(face.vertices, uv):
                    assert abs(mesh.vertices[i].co.z - t.y * 6) < 0.025, (
                        key,
                        face.index,
                    )
                stats["walls"] += 1
            stats["mapped_faces"] += 1
        assert counts == record["faces"], (key, counts, record)
        stats["solids"] += record["solids"]
    assert stats["slopes"] and stats["walls"]
    s1 = verify_s1_stone_scale(scene, groups)
    s2 = verify_s2_openings(scene, groups)
    s4 = verify_s4_paving_and_coping(scene, groups)
    from src.rear import identity, paving_wear, roofing as rear_roofing, runoff, timber_iron, windows

    s3 = rear_roofing.verify_rear_slates(scene)
    s6_flash = rear_roofing.verify_rear_flashing(scene)
    w_win = windows.verify(scene, groups)
    p_trf = paving_wear.verify(scene, groups)
    ti_v = timber_iron.verify(scene, groups)
    r_v = runoff.verify(scene, groups)
    id_v = identity.verify(scene, groups)
    assembly.p3_asm.write_json(
        out / "s2s4_verify.json",
        {
            "s1": s1,
            "s2": s2,
            "s3": s3,
            "s4": s4,
            "s6_flash": s6_flash,
            "windows": w_win,
            "traffic": p_trf,
            "timber_iron": ti_v,
            "runoff": r_v,
            "identity": id_v,
        },
    )
    stats.update(weathering.verify(scene, groups, S1_WALL_MATS + S1_TRIM_MATS))
    print("Reopened finishes", stats, flush=True)
    print("S1 round seams:", s1["seams"], flush=True)
    print("S2 dark roles:", s2["dark_role_counts"], f"probes={len(s2['probes'])}", flush=True)
    print("S4 UVs & nosings:", s4, flush=True)
    objects = [o for o in scene.objects if not o.name.startswith(STRUCTURAL_OMIT_PREFIXES)]
    data = assembly.evaluated_triangles(
        assembly.SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get()
    )
    assembly.p3_asm.write_json(out / "probes.json", assembly.probes(data, "revision"))
    if (source.parent / "probes.json").exists():
        assert json.loads((out / "probes.json").read_text()) == json.loads(
            (source.parent / "probes.json").read_text()
        )
    assembly.p3_asm.write_json(
        out / "coverage.json",
        dict(stats, meshes=len(parts), geometry=scene["rear_geometry"]),
    )
    sys.argv.append("--geometry-only")
    assembly.check.main()


def main(args):
    scene = bpy.context.scene
    OUT.mkdir(exist_ok=True)
    if args[0] == "build":
        assert Path(bpy.data.filepath) == SOURCE
        pre_names = {o.name for o in scene.objects}
        pre_digest = signature(scene)
        finish(scene)
        assert (
            signature(SimpleNamespace(objects=[o for o in scene.objects if o.name in pre_names]))
            == pre_digest
        )
        scene["rear_geometry"] = base_signature(scene)
        scene.render.filepath = "//A.png"
        build.lights(scene, True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(OUT / "rear_finish.blend"), compress=True
        )
        args = args[1:]
    if args:
        assert scene["rear_geometry"] == base_signature(scene)
        if args[0] == "verify":
            verify(scene)
        else:
            render(scene, args[1:], args[0] == "preview")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :])
