#!/usr/bin/env python3
"""Phase 1 Master Greybox Assembler & Visual QA Renderer (Masterplan v2, Blender 5.3.1).

Assembles terrain/ascent (`greybox.terrain_and_ascent`) and campus architectural
massing (`greybox.campus_massing`) into a clean metric Blender scene strictly
matching the two full plates (`reference/above.png` and `reference/below.png`),
applies zone-coded clay/matte greybox materials, sets up calibrated daylight rigs
and locked QA cameras, saves `build/castle_greybox.blend`, and renders all Phase 1
QA plates, depth-tested visible-edge overlays, and the 6-frame eye-level walkthrough
contact sheet purely with Blender's `bpy.data.images` + `numpy` (zero PIL/YAML).

Usage:
    /Applications/Blender.app/Contents/MacOS/Blender \
        --background --factory-startup \
        --python src/greybox/build_greybox.py [-- --engine BLENDER_EEVEE|CYCLES]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector
import numpy as np


# ---------------------------------------------------------------------------
# Paths & sys.path bootstrap
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SPEC_PATH = REPO_ROOT / "specs" / "masterplan.json"
BLEND_OUT_PATH = REPO_ROOT / "build" / "castle_greybox.blend"
RENDER_DIR = REPO_ROOT / "renders" / "phase1"
WALKTHROUGH_TILE_DIR = REPO_ROOT / "build" / "qa" / "walkthrough"


# ---------------------------------------------------------------------------
# Compact 5x7 pixel bitmap font for pure-numpy labels (zero PIL dependency)
# ---------------------------------------------------------------------------
FONT_5X7: dict[str, tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "/": ("00001", "00010", "00100", "00100", "01000", "10000", "00000"),
    "%": ("11001", "11010", "00100", "00100", "01011", "10011", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
}


# ---------------------------------------------------------------------------
# Pure-Numpy + bpy.data.images image helpers
# ---------------------------------------------------------------------------
def load_png_rgba(path: Path) -> np.ndarray:
    """Load an image file into a top-down float32 (H, W, 4) array in [0, 1]."""
    img = bpy.data.images.load(str(path), check_existing=False)
    try:
        w, h = img.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = buf.reshape((h, w, 4))
        return arr[::-1].copy()
    finally:
        bpy.data.images.remove(img)


def save_png_rgba(arr_topdown: np.ndarray, path: Path) -> None:
    """Save a top-down float32 (H, W, 4) array in [0, 1] as PNG via bpy.data.images."""
    arr = np.clip(arr_topdown, 0.0, 1.0).astype(np.float32)
    h, w, c = arr.shape
    if c == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = arr
    else:
        rgba = arr
    bottom_up = np.ascontiguousarray(rgba[::-1]).ravel()
    path.parent.mkdir(parents=True, exist_ok=True)
    img = bpy.data.images.new(name=f"_tmp_{path.stem}", width=w, height=h, alpha=True)
    try:
        img.colorspace_settings.name = "sRGB"
        img.pixels.foreach_set(bottom_up)
        img.filepath_raw = str(path)
        img.file_format = "PNG"
        img.save()
    finally:
        bpy.data.images.remove(img)


def resize_bilinear(img: np.ndarray, target_h: int, target_w: int) -> np.ndarray:
    """Resize top-down (H, W, C) float32 image with vectorized bilinear interpolation."""
    src_h, src_w, _ = img.shape
    if src_h == target_h and src_w == target_w:
        return img.copy()

    ys = np.linspace(0.0, src_h - 1.0, target_h, dtype=np.float32)
    xs = np.linspace(0.0, src_w - 1.0, target_w, dtype=np.float32)

    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    y1 = np.minimum(y0 + 1, src_h - 1)
    x1 = np.minimum(x0 + 1, src_w - 1)

    fy = (ys - y0)[:, None, None]
    fx = (xs - x0)[None, :, None]

    top_left = img[y0[:, None], x0[None, :]]
    top_right = img[y0[:, None], x1[None, :]]
    bot_left = img[y1[:, None], x0[None, :]]
    bot_right = img[y1[:, None], x1[None, :]]

    top = top_left * (1.0 - fx) + top_right * fx
    bot = bot_left * (1.0 - fx) + bot_right * fx
    return (top * (1.0 - fy) + bot * fy).astype(np.float32)


def draw_label_pill(
    canvas: np.ndarray,
    text: str,
    x: int,
    y: int,
    scale: int = 2,
    fg: tuple[float, float, float] = (0.97, 0.97, 0.95),
    bg: tuple[float, float, float, float] = (0.05, 0.06, 0.08, 0.78),
) -> None:
    """Stamp crisp bitmap text inside a translucent dark pill onto a top-down RGBA canvas."""
    text_u = text.upper()
    char_w = 5 * scale
    char_h = 7 * scale
    gap = scale
    pad_x = 4 * scale
    pad_y = 3 * scale

    total_w = len(text_u) * (char_w + gap) - gap + 2 * pad_x
    total_h = char_h + 2 * pad_y

    h, w, _ = canvas.shape
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(w, x + total_w)
    y1 = min(h, y + total_h)
    if x1 <= x0 or y1 <= y0:
        return

    alpha = bg[3]
    bg_rgb = np.array(bg[:3], dtype=np.float32)
    canvas[y0:y1, x0:x1, :3] = canvas[y0:y1, x0:x1, :3] * (1.0 - alpha) + bg_rgb * alpha
    canvas[y0:y1, x0:x1, 3] = 1.0

    fg_rgb = np.array(fg, dtype=np.float32)
    cur_x = x + pad_x
    cur_y = y + pad_y
    for ch in text_u:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for row_idx, row_str in enumerate(glyph):
            for col_idx, bit in enumerate(row_str):
                if bit == "1":
                    px0 = cur_x + col_idx * scale
                    py0 = cur_y + row_idx * scale
                    px1 = min(w, px0 + scale)
                    py1 = min(h, py0 + scale)
                    if px0 >= 0 and py0 >= 0 and px1 > px0 and py1 > py0:
                        canvas[py0:py1, px0:px1, :3] = fg_rgb
        cur_x += char_w + gap


def build_reference_overlay_composite(ref_path, out_path, camera, mesh_data):
    from greybox.plate_visibility import visible_edges
    plate = load_png_rgba(ref_path)
    h,w = plate.shape[:2]
    deps = bpy.context.evaluated_depsgraph_get()
    matrix = camera.calc_matrix_camera(deps,x=w,y=h) @ camera.matrix_world.inverted()
    edges,_ = visible_edges(mesh_data,np.asarray(matrix),w,h)
    # One dark neighboring pixel keeps the cyan line legible over light masonry.
    plate[np.roll(edges,1,axis=1),:3] *= .25
    plate[edges,:3] = (0.,.93,1.)
    draw_label_pill(plate, camera.name+" | VISIBLE MESH EDGES", 12,h-46,scale=3)
    save_png_rgba(plate,out_path)
    return w,h


def build_walkthrough_contact_sheet(
    tile_entries: list[tuple[str, float, Path]],
    out_path: Path,
    cols: int = 3,
    rows: int = 2,
) -> tuple[int, int]:
    """Stitch 6 eye-level walkthrough tiles into a labeled 2x3 contact sheet."""
    assert len(tile_entries) == cols * rows, f"Expected {cols * rows} tiles, got {len(tile_entries)}"
    tiles = [load_png_rgba(path) for _, _, path in tile_entries]
    tile_h, tile_w, _ = tiles[0].shape
    border = 4

    canvas_w = cols * tile_w + (cols + 1) * border
    canvas_h = rows * tile_h + (rows + 1) * border
    canvas = np.zeros((canvas_h, canvas_w, 4), dtype=np.float32)
    canvas[:, :, :3] = np.array([0.07, 0.07, 0.08], dtype=np.float32)
    canvas[:, :, 3] = 1.0

    for idx, ((label, z_m, _), tile) in enumerate(zip(tile_entries, tiles)):
        r = idx // cols
        c = idx % cols
        if tile.shape[0] != tile_h or tile.shape[1] != tile_w:
            tile = resize_bilinear(tile, tile_h, tile_w)
        y0 = border + r * (tile_h + border)
        x0 = border + c * (tile_w + border)
        canvas[y0 : y0 + tile_h, x0 : x0 + tile_w] = tile
        short_label = label.replace("_", " ")
        draw_label_pill(canvas, f"{short_label} | Z={z_m:.1f}M", x=x0 + 8, y=y0 + 8, scale=2)

    save_png_rgba(canvas, out_path)
    return canvas_w, canvas_h


# ---------------------------------------------------------------------------
# Scene Initialization & Render Configuration
# ---------------------------------------------------------------------------
def clear_scene() -> None:
    """Remove all default objects, collections, and unused datablocks."""
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)

    if scene.world is None:
        scene.world = bpy.data.worlds.new("CastleWorld")


def configure_scene_units_and_color(scene: bpy.types.Scene) -> None:
    """Configure 1:1 metric units and Blender 5.3.1 AgX color management."""
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.resolution_percentage = 100


def select_cycles_gpu(
    scene: bpy.types.Scene,
    *,
    require_gpu: bool = False,
    allow_cpu: bool = False,
) -> str:
    """Select an available Cycles GPU backend without silent CPU fallback when required."""
    if allow_cpu:
        scene.cycles.device = "CPU"
        return "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    requested = os.environ.get("CYCLES_DEVICE_TYPE", "").strip().upper()
    default_order = ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI")
    candidates = tuple(dict.fromkeys(([requested] if requested else []) + list(default_order)))
    for backend in candidates:
        try:
            prefs.compute_device_type = backend
        except (TypeError, ValueError):
            continue
        prefs.get_devices()
        matches = [dev for dev in prefs.devices if dev.type == backend]
        if matches:
            for dev in prefs.devices:
                dev.use = dev.type == backend
            scene.cycles.device = "GPU"
            return backend
    if require_gpu:
        raise RuntimeError(
            f"No Cycles GPU device available (tried {candidates}). Refusing silent CPU fallback."
        )
    scene.cycles.device = "CPU"
    return "CPU"


def configure_render_engine(
    scene: bpy.types.Scene,
    engine: str,
    samples: int,
    *,
    require_gpu: bool = False,
    allow_cpu: bool = False,
) -> None:
    """Configure BLENDER_EEVEE or CYCLES GPU for Blender 5.3.1."""
    if engine == "CYCLES":
        scene.render.engine = "CYCLES"
        select_cycles_gpu(scene, require_gpu=require_gpu, allow_cpu=allow_cpu)
        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.03
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 6
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 2
        scene.cycles.transmission_bounces = 2
        scene.cycles.volume_bounces = 1
    else:
        scene.render.engine = "BLENDER_EEVEE"
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = max(16, min(samples, 64))
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True
        if hasattr(scene.eevee, "shadow_resolution_scale"):
            scene.eevee.shadow_resolution_scale = 1.0


def ensure_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    """Get or create a collection linked under `parent` (or scene master collection)."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    target_parent = parent if parent is not None else bpy.context.scene.collection
    if col.name not in target_parent.children:
        target_parent.children.link(col)
    return col


# ---------------------------------------------------------------------------
# Zone-Coded Clay / Matte Greybox Materials (Blender 5.3.1, no use_nodes=True)
# ---------------------------------------------------------------------------
def _get_principled(mat: bpy.types.Material) -> bpy.types.Node | None:
    if mat.node_tree is None:
        return None
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return node
    return None


def make_clay_material(
    name: str,
    base_color: tuple[float, float, float, float],
    roughness: float = 0.85,
    specular: float = 0.28,
    metallic: float = 0.0,
    alpha: float = 1.0,
    emission_color: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Create a matte clay/greybox Principled BSDF material without deprecated use_nodes."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    bsdf = _get_principled(mat)
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
        if emission_color is not None and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = base_color
    return mat


def create_greybox_material_library() -> dict[str, bpy.types.Material]:
    """Build standard zone-coded matte clay greybox materials for Z01/Z02/Z03."""
    return {
        "stone_z01": make_clay_material("MAT_GB_Stone_Z01", (0.56, 0.48, 0.37, 1.0), roughness=0.86),
        "stone_z02": make_clay_material("MAT_GB_Stone_Z02", (0.46, 0.43, 0.38, 1.0), roughness=0.88),
        "stone_z03": make_clay_material("MAT_GB_Stone_Z03", (0.52, 0.48, 0.41, 1.0), roughness=0.86),
        "slate_roof": make_clay_material("MAT_GB_SlateRoof", (0.14, 0.17, 0.22, 1.0), roughness=0.72, specular=0.35),
        "greenery": make_clay_material("MAT_GB_Greenery", (0.10, 0.18, 0.08, 1.0), roughness=0.92, specular=0.18),
        "lawn_grass": make_clay_material("MAT_GB_LawnGrass", (0.17, 0.28, 0.11, 1.0), roughness=0.92, specular=0.15),
        "terrain_rock": make_clay_material("MAT_GB_TerrainRock", (0.24, 0.23, 0.20, 1.0), roughness=0.93, specular=0.18),
        "walkway": make_clay_material("MAT_GB_Walkway", (0.58, 0.54, 0.46, 1.0), roughness=0.85, specular=0.25),
        "glass_window": make_clay_material("MAT_GB_GlassWindow", (0.05, 0.07, 0.10, 1.0), roughness=0.22, specular=0.55),
        "human_figure": make_clay_material("MAT_GB_HumanFigure", (0.09, 0.09, 0.11, 1.0), roughness=0.85),
        "heraldry_red": make_clay_material("MAT_GB_HeraldryRed", (0.48, 0.09, 0.08, 1.0), roughness=0.78),
        "interior_volume": make_clay_material(
            "MAT_GB_InteriorVolume",
            (0.0, 0.85, 1.0, 1.0),
            roughness=0.5,
            alpha=0.25,
            emission_color=(0.0, 0.85, 1.0, 1.0),
            emission_strength=0.4,
        ),
    }


def _infer_zone_key(obj: bpy.types.Object) -> str:
    col_names = " ".join(c.name.lower() for c in obj.users_collection)
    name_l = f"{obj.name.lower()} {col_names}"
    for z in ("z01", "z02", "z03"):
        if z in name_l:
            return f"stone_{z}"
    return "stone_z01"


def _classify_material_key(obj: bpy.types.Object) -> str:
    name_l = obj.name.lower()
    col_names = " ".join(c.name.lower() for c in obj.users_collection)

    if "interior_volumes" in col_names or name_l.startswith("int_") or "interior_vol" in name_l:
        return "interior_volume"
    if any(k in name_l for k in ("human", "figure", "robed", "person", "scale_ref")):
        return "human_figure"
    if any(k in name_l for k in ("shield", "herald", "banner")):
        return "heraldry_red"
    if any(k in name_l for k in ("window", "lancet", "oculus", "glass", "glazed", "skylight")):
        return "glass_window"
    if any(k in name_l for k in ("roof", "spire", "cone", "fleche", "dome", "gable_roof", "slate")):
        return "slate_roof"
    if any(k in name_l for k in ("lawn", "grass", "turf")):
        return "lawn_grass"
    if any(k in name_l for k in ("tree", "hedge", "boxwood", "ivy", "foliage", "canopy", "topiary", "bush", "wisteria", "garden_plant")):
        return "greenery"
    if any(k in name_l for k in ("terrain", "cliff", "crag", "rock", "hill", "valley", "slope", "ground_base")):
        return "terrain_rock"
    if any(k in name_l for k in ("stair", "step", "ramp", "walk", "path", "plaza", "courtyard_floor", "terrace_floor", "landing", "bridge_deck")):
        return "walkway"
    return _infer_zone_key(obj)


def harmonize_greybox_materials(mats: dict[str, bpy.types.Material]) -> None:
    """Assign zone-coded greybox materials and configure cyan wireframe interior volumes."""
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue

        col_names = {c.name for c in obj.users_collection}
        is_interior = "Interior_Volumes" in col_names or obj.name.startswith("INT_")

        if is_interior:
            obj.display_type = "WIRE"
            obj.color = (0.0, 0.85, 1.0, 0.45)
            obj.hide_render = True
            obj.data.materials.clear()
            obj.data.materials.append(mats["interior_volume"])
            continue

        has_assigned = any(slot.material is not None for slot in obj.material_slots)
        if not has_assigned:
            mat_key = _classify_material_key(obj)
            obj.data.materials.clear()
            obj.data.materials.append(mats[mat_key])


# ---------------------------------------------------------------------------
# Lighting Rig & 2 Calibrated Daylight Presets (Golden Hour, Overcast Day)
# ---------------------------------------------------------------------------
def _sun_rotation_from_az_el(azimuth_deg: float, elevation_deg: float) -> Any:
    """Compute rotation euler so a Blender SUN (-Z emission) shines FROM (azimuth, elevation).

    Azimuth convention: 0° = North (+Y), 90° = East (+X), 180° = South (-Y), 270° = West (-X).
    """
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    to_sun = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    return (-to_sun).to_track_quat("-Z", "Y").to_euler()


def setup_lighting_rig(lighting_col: bpy.types.Collection) -> dict[str, Any]:
    """Create the reusable directional key and soft sky-fill sun rig."""
    sun_data = bpy.data.lights.new(name="SUN_Key", type="SUN")
    sun_data.energy = 4.2
    sun_data.angle = math.radians(1.2)
    sun_obj = bpy.data.objects.new(name="SUN_Key", object_data=sun_data)
    sun_obj.location = Vector((0.0, 0.0, 200.0))
    lighting_col.objects.link(sun_obj)

    fill_data = bpy.data.lights.new(name="SUN_SoftFill", type="SUN")
    fill_data.energy = 0.0
    fill_data.angle = math.radians(16.0)
    fill_obj = bpy.data.objects.new(name="SUN_SoftFill", object_data=fill_data)
    fill_obj.location = Vector((0.0, 0.0, 190.0))
    lighting_col.objects.link(fill_obj)

    return {
        "sun_obj": sun_obj,
        "fill_obj": fill_obj,
    }


def _set_world_nishita(
    world: bpy.types.World,
    azimuth_deg: float,
    elevation_deg: float,
    strength: float = 0.09,
    air_density: float = 1.2,
    aerosol_density: float = 1.8,
    ozone_density: float = 1.0,
) -> None:
    """Configure Blender 5.3.1 physical multiple-scattering Nishita sky."""
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")

    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(elevation_deg)
    sky.sun_rotation = math.radians(azimuth_deg)
    sky.altitude = 120.0
    sky.air_density = air_density
    sky.aerosol_density = aerosol_density
    sky.ozone_density = ozone_density

    bg.inputs["Strength"].default_value = strength
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _set_world_gradient(
    world: bpy.types.World,
    horizon_rgb: tuple[float, float, float],
    zenith_rgb: tuple[float, float, float],
    strength: float = 0.90,
) -> None:
    """Configure a clean vertical gradient overcast sky dome."""
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_r = nt.nodes.new("ShaderNodeMapRange")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"

    map_r.clamp = True
    map_r.inputs["From Min"].default_value = 0.0
    map_r.inputs["From Max"].default_value = 0.45
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    mix.inputs[6].default_value = (*horizon_rgb, 1.0)
    mix.inputs[7].default_value = (*zenith_rgb, 1.0)
    bg.inputs["Strength"].default_value = strength

    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def apply_lighting_preset(
    scene: bpy.types.Scene,
    preset_id: str,
    spec: dict[str, Any],
    rig: dict[str, Any],
) -> None:
    """Switch scene lighting and world sky to a Masterplan v2 daylight preset."""
    presets = {p["id"]: p for p in spec.get("lighting_presets", [])}
    p = presets.get(preset_id, {})

    sun_obj: bpy.types.Object = rig["sun_obj"]
    fill_obj: bpy.types.Object = rig["fill_obj"]
    world = scene.world

    if preset_id == "LIGHT_GOLDEN_HOUR":
        az = float(p.get("sun_azimuth_deg", 245.0)) - 9.0
        el = max(18.0, float(p.get("sun_elevation_deg", 24.0)) - 3.5)
        sun_obj.rotation_euler = _sun_rotation_from_az_el(az, el)
        sun_obj.data.color = (1.0, 0.72, 0.40)
        sun_obj.data.energy = 5.8
        sun_obj.data.angle = math.radians(1.5)

        fill_obj.data.energy = 0.0
        _set_world_nishita(
            world,
            azimuth_deg=az,
            elevation_deg=el,
            strength=0.11,
            air_density=1.4,
            aerosol_density=2.4,
        )
        scene.view_settings.exposure = -0.55

    elif preset_id == "LIGHT_OVERCAST_DAY":
        az = float(p.get("sun_azimuth_deg", 180.0)) + 25.0
        el = float(p.get("sun_elevation_deg", 42.0)) + 6.0
        sun_obj.rotation_euler = _sun_rotation_from_az_el(az, el)
        sun_obj.data.color = (0.96, 0.98, 1.0)
        sun_obj.data.energy = 1.45
        sun_obj.data.angle = math.radians(22.0)

        fill_obj.data.energy = 0.0
        _set_world_gradient(
            world,
            horizon_rgb=(0.82, 0.84, 0.84),
            zenith_rgb=(0.72, 0.75, 0.78),
            strength=1.08,
        )
        scene.view_settings.exposure = -0.05

    else:
        sun_obj.rotation_euler = _sun_rotation_from_az_el(225.0, 35.0)
        sun_obj.data.color = (1.0, 0.96, 0.90)
        sun_obj.data.energy = 3.5
        fill_obj.data.energy = 0.0
        _set_world_nishita(world, azimuth_deg=225.0, elevation_deg=35.0, strength=0.10)
        scene.view_settings.exposure = -0.20


# ---------------------------------------------------------------------------
# QA Cameras (2 Locked Ref + 2 Ortho + 1 Animated 1.65m Player Eye)
# ---------------------------------------------------------------------------
def aim_object_at(
    obj: bpy.types.Object,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
) -> None:
    """Place `obj` at `location` and aim its local -Z axis toward `target` with +Y up."""
    loc_v = Vector(location)
    tgt_v = Vector(target)
    direction = tgt_v - loc_v
    obj.location = loc_v
    if direction.length > 1e-6:
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _create_camera(
    name: str,
    cam_col: bpy.types.Collection,
    cam_type: str = "PERSP",
    lens_mm: float = 35.0,
    sensor_width_mm: float = 36.0,
    ortho_scale: float = 260.0,
    clip_start: float = 0.1,
    clip_end: float = 1500.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name=name)
    cam_data.type = cam_type
    cam_data.sensor_width = sensor_width_mm
    cam_data.clip_start = clip_start
    cam_data.clip_end = clip_end
    if cam_type == "ORTHO":
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.lens = lens_mm

    cam_obj = bpy.data.objects.new(name=name, object_data=cam_data)
    cam_col.objects.link(cam_obj)
    return cam_obj


def _player_eye_target(waypoints: list[dict[str, Any]], idx: int) -> tuple[float, float, float]:
    """Compute a natural forward eye-level look target for waypoint `idx`."""
    wp = waypoints[idx]
    label = wp["label"]
    x, y, z = wp["xyz"]

    if label == "WP01_LawnCenter":
        # Look across sunken lawn toward Grand Staircase & upper skyline
        return (12.0, -90.0, 32.0)
    if label == "WP15_GreatHallWestPlaza":
        # Look straight East at the Great Hall West Portal & Twin Spires
        return (-48.0, 20.0, 72.0)

    if idx + 1 < len(waypoints):
        nx, ny, nz = waypoints[idx + 1]["xyz"]
        lift = 1.65 + max(0.0, (nz - z) * 0.25)
        return (nx, ny, nz + lift)

    return (x, y + 10.0, z + 1.65)


def create_qa_cameras(spec: dict[str, Any], cam_col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """Create all 5 Masterplan v2 QA cameras and keyframe CAM_PLAYER_EYE along all waypoints."""
    cameras: dict[str, bpy.types.Object] = {}

    # 1. Exact photogrammetrically locked reference cameras from specs/masterplan.json
    for cam_spec in spec.get("reference_cameras", []):
        cid = cam_spec["id"]
        cam_obj = _create_camera(
            name=cid,
            cam_col=cam_col,
            cam_type="PERSP",
            lens_mm=float(cam_spec["lens_mm"]),
            sensor_width_mm=float(cam_spec.get("sensor_width_mm", 36.0)),
            clip_start=0.2,
            clip_end=1500.0,
        )
        aim_object_at(cam_obj, tuple(cam_spec["location_xyz"]), tuple(cam_spec["target_xyz"]))
        cam_obj.lock_location = (True, True, True)
        cam_obj.lock_rotation = (True, True, True)
        cameras[cid] = cam_obj

    # 2. Orthographic top-down campus map camera (frames X:-85..+132, Y:-162..+66)
    cam_top = _create_camera(
        name="CAM_ORTHO_TOP",
        cam_col=cam_col,
        cam_type="ORTHO",
        ortho_scale=260.0,
        clip_start=0.5,
        clip_end=1000.0,
    )
    cam_top.location = Vector((22.0, -48.0, 260.0))
    cam_top.rotation_euler = (0.0, 0.0, 0.0)
    cam_top.lock_location = (True, True, True)
    cam_top.lock_rotation = (True, True, True)
    cameras["CAM_ORTHO_TOP"] = cam_top

    # 3. Orthographic South elevation camera (frames X:-85..+132, Z:0..142)
    cam_south = _create_camera(
        name="CAM_ORTHO_SOUTH",
        cam_col=cam_col,
        cam_type="ORTHO",
        ortho_scale=260.0,
        clip_start=0.5,
        clip_end=1000.0,
    )
    aim_object_at(cam_south, (22.0, -280.0, 72.0), (22.0, 0.0, 72.0))
    cam_south.lock_location = (True, True, True)
    cam_south.lock_rotation = (True, True, True)
    cameras["CAM_ORTHO_SOUTH"] = cam_south

    # 4. Playable 1.65m eye-level camera keyframed along all walkthrough waypoints
    waypoints = spec.get("playable_walkthrough_path", [])
    cam_player = _create_camera(
        name="CAM_PLAYER_EYE",
        cam_col=cam_col,
        cam_type="PERSP",
        lens_mm=28.0,
        sensor_width_mm=36.0,
        clip_start=0.1,
        clip_end=1000.0,
    )
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = max(1, len(waypoints))

    for idx, wp in enumerate(waypoints):
        frame = idx + 1
        x, y, z = wp["xyz"]
        eye_loc = (x, y, z + 1.65)
        tgt = _player_eye_target(waypoints, idx)
        aim_object_at(cam_player, eye_loc, tgt)
        cam_player.keyframe_insert(data_path="location", frame=frame)
        cam_player.keyframe_insert(data_path="rotation_euler", frame=frame)

    if waypoints:
        scene.frame_set(1)

    cameras["CAM_PLAYER_EYE"] = cam_player
    return cameras


# ---------------------------------------------------------------------------
# Rendering Pipeline
# ---------------------------------------------------------------------------
def _cleanup_stale_outputs() -> None:
    """Remove any stale v1 night renders or outdated walkthrough tiles."""
    if RENDER_DIR.exists():
        for stale in RENDER_DIR.glob("*night*"):
            if stale.is_file():
                stale.unlink()
    if WALKTHROUGH_TILE_DIR.exists():
        for stale in WALKTHROUGH_TILE_DIR.glob("*.png"):
            if stale.is_file():
                stale.unlink()


def _render_still(
    scene: bpy.types.Scene,
    cam_obj: bpy.types.Object,
    out_path: Path,
    width: int,
    height: int,
) -> float:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.camera = cam_obj
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.filepath = str(out_path)
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t0


def render_phase1_qa_suite(
    scene: bpy.types.Scene,
    spec: dict[str, Any],
    cameras: dict[str, bpy.types.Object],
    rig: dict[str, Any],
) -> dict[str, Any]:
    """Render both reference plates, visible-edge overlays, orthos, and walkthrough strip."""
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    WALKTHROUGH_TILE_DIR.mkdir(parents=True, exist_ok=True)
    _cleanup_stale_outputs()

    stats: dict[str, Any] = {"renders": {}, "overlays": {}, "walkthrough": {}}

    # 1. Active reference camera renders + visible-edge overlays (above & below only)
    ref_map = {
        "CAM_REF_ABOVE": ("ref_above_greybox.png", "overlay_above.png"),
        "CAM_REF_BELOW": ("ref_below_greybox.png", "overlay_below.png"),
    }
    from greybox.plate_visibility import evaluated_triangles
    mesh_data = evaluated_triangles(scene,bpy.context.evaluated_depsgraph_get())
    for cam_spec in spec.get("reference_cameras", []):
        cid = cam_spec["id"]
        if cid not in ref_map:
            continue
        gb_name, ov_name = ref_map[cid]
        width,height = cam_spec["resolution_px"]

        preset_id = cam_spec.get("lighting_preset", "LIGHT_GOLDEN_HOUR")
        apply_lighting_preset(scene, preset_id, spec, rig)

        gb_path = RENDER_DIR / gb_name
        dt = _render_still(scene, cameras[cid], gb_path, width, height)
        stats["renders"][gb_name] = {"path": str(gb_path), "size": [width, height], "seconds": round(dt, 2)}
        print(f"[assembler] Rendered {gb_name} ({width}x{height}, {preset_id}) in {dt:.2f}s")

        ref_path = REPO_ROOT / cam_spec["reference_image"]
        ov_path = RENDER_DIR / ov_name
        t0 = time.perf_counter()
        ov_w, ov_h = build_reference_overlay_composite(ref_path, ov_path, cameras[cid], mesh_data)
        ov_dt = time.perf_counter() - t0
        stats["overlays"][ov_name] = {"path": str(ov_path), "size": [ov_w, ov_h], "seconds": round(ov_dt, 2)}
        print(f"[assembler] Built {ov_name} ({ov_w}x{ov_h}) in {ov_dt:.2f}s")

    # 2. Orthographic top & south renders (golden-hour daylight)
    apply_lighting_preset(scene, "LIGHT_GOLDEN_HOUR", spec, rig)

    ortho_top_path = RENDER_DIR / "ortho_top.png"
    dt = _render_still(scene, cameras["CAM_ORTHO_TOP"], ortho_top_path, 1280, 1280)
    stats["renders"]["ortho_top.png"] = {"path": str(ortho_top_path), "size": [1280, 1280], "seconds": round(dt, 2)}
    print(f"[assembler] Rendered ortho_top.png (1280x1280) in {dt:.2f}s")

    ortho_south_path = RENDER_DIR / "ortho_south.png"
    dt = _render_still(scene, cameras["CAM_ORTHO_SOUTH"], ortho_south_path, 1600, 900)
    stats["renders"]["ortho_south.png"] = {"path": str(ortho_south_path), "size": [1600, 900], "seconds": round(dt, 2)}
    print(f"[assembler] Rendered ortho_south.png (1600x900) in {dt:.2f}s")

    # 3. 6-frame eye-level (1.65m) walkthrough contact sheet along Masterplan v2 ascent
    key_wp_labels = [
        "WP01_LawnCenter",
        "WP02_GrandStairFoot",
        "WP05_CragPavilionTurn",
        "WP07_HillsideGatehouse",
        "WP10_WisteriaGateway",
        "WP15_GreatHallWestPlaza",
    ]
    waypoints = spec.get("playable_walkthrough_path", [])
    wp_index = {wp["label"]: (idx + 1, wp) for idx, wp in enumerate(waypoints)}

    tile_entries: list[tuple[str, float, Path]] = []
    cam_player = cameras["CAM_PLAYER_EYE"]
    for label in key_wp_labels:
        if label not in wp_index:
            raise KeyError(f"Walkthrough waypoint {label!r} missing from specs/masterplan.json")
        frame, wp = wp_index[label]
        scene.frame_set(frame)
        tile_path = WALKTHROUGH_TILE_DIR / f"{label}.png"
        dt = _render_still(scene, cam_player, tile_path, 640, 360)
        tile_entries.append((label, float(wp["xyz"][2]), tile_path))
        print(f"[assembler] Rendered walkthrough tile {label} (frame {frame}, 640x360) in {dt:.2f}s")

    strip_path = RENDER_DIR / "walkthrough_strip.png"
    t0 = time.perf_counter()
    sw, sh = build_walkthrough_contact_sheet(tile_entries, strip_path, cols=3, rows=2)
    sdt = time.perf_counter() - t0
    stats["walkthrough"]["walkthrough_strip.png"] = {"path": str(strip_path), "size": [sw, sh], "seconds": round(sdt, 2)}
    print(f"[assembler] Built walkthrough_strip.png ({sw}x{sh}) in {sdt:.2f}s")

    # Restore default state (Golden Hour + CAM_REF_ABOVE)
    apply_lighting_preset(scene, "LIGHT_GOLDEN_HOUR", spec, rig)
    scene.camera = cameras["CAM_REF_ABOVE"]
    scene.frame_set(1)
    scene.render.resolution_x,scene.render.resolution_y = spec["reference_cameras"][0]["resolution_px"]
    return stats


# ---------------------------------------------------------------------------
# Main Assembly Entrypoint
# ---------------------------------------------------------------------------
def parse_cli_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Build Phase 1 Castle Greybox & QA Renders (Masterplan v2)")
    parser.add_argument(
        "--engine",
        choices=("BLENDER_EEVEE", "CYCLES"),
        default="BLENDER_EEVEE",
        help="Render engine for Phase 1 greybox QA renders (default: BLENDER_EEVEE)",
    )
    parser.add_argument("--samples", type=int, default=32, help="Render samples (default: 32)")
    parser.add_argument("--skip-renders", action="store_true", help="Assemble and save .blend without rendering")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_cli_args()
    t_start = time.perf_counter()

    with SPEC_PATH.open("r", encoding="utf-8") as fh:
        spec = json.load(fh)

    from greybox.terrain_and_ascent import build_terrain_and_ascent
    from greybox.campus_massing import build_campus_massing

    clear_scene()
    scene = bpy.context.scene
    configure_scene_units_and_color(scene)
    configure_render_engine(
        scene,
        engine=args.engine,
        samples=args.samples,
        require_gpu=(args.engine == "CYCLES" and not args.skip_renders),
    )

    terrain_col = ensure_collection("Terrain_And_Ascent")
    arch_col = ensure_collection("Campus_Architecture")
    lighting_col = ensure_collection("Lighting_Rig")
    cam_col = ensure_collection("QA_Cameras")

    print("[assembler] Building Masterplan v2 terrain & Z02 ascent...")
    terrain_meta = build_terrain_and_ascent(spec, terrain_col)
    print(f"[assembler] terrain_and_ascent returned keys: {sorted(terrain_meta.keys())}")

    print("[assembler] Building Masterplan v2 Z01/Z03 architectural massing...")
    arch_meta = build_campus_massing(spec, arch_col)
    print(f"[assembler] campus_massing returned keys: {sorted(arch_meta.keys())}")

    mats = create_greybox_material_library()
    harmonize_greybox_materials(mats)

    rig = setup_lighting_rig(lighting_col)
    cameras = create_qa_cameras(spec, cam_col)
    apply_lighting_preset(scene, "LIGHT_GOLDEN_HOUR", spec, rig)
    scene.camera = cameras["CAM_REF_ABOVE"]
    scene.render.resolution_x,scene.render.resolution_y = spec["reference_cameras"][0]["resolution_px"]

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    non_unit_scale = [
        o.name
        for o in mesh_objs
        if any(abs(s - 1.0) > 1e-4 for s in o.scale)
    ]
    print(
        f"[assembler] Scene totals: {len(mesh_objs)} meshes, "
        f"{total_verts:,} verts, {total_polys:,} polys"
    )
    if non_unit_scale:
        print(f"[assembler] WARNING: Non-unit scale detected on {len(non_unit_scale)} meshes: {non_unit_scale[:10]}")

    BLEND_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT_PATH))
    print(f"[assembler] Saved {BLEND_OUT_PATH}")

    render_stats: dict[str, Any] = {}
    if not args.skip_renders:
        render_stats = render_phase1_qa_suite(scene, spec, cameras, rig)

    total_sec = time.perf_counter() - t_start
    summary = {
        "schema_version": spec.get("schema_version", "2.0.0"),
        "blend_path": str(BLEND_OUT_PATH),
        "engine": args.engine,
        "samples": args.samples,
        "mesh_count": len(mesh_objs),
        "total_verts": total_verts,
        "total_polys": total_polys,
        "non_unit_scale_meshes": non_unit_scale,
        "cameras": sorted(cameras.keys()),
        "total_seconds": round(total_sec, 2),
        "qa_outputs": render_stats,
    }
    summary_path = REPO_ROOT / "build" / "qa" / "assembler_summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with summary_path.open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    print(f"[assembler] Complete in {total_sec:.2f}s. Summary written to {summary_path}")


if __name__ == "__main__":
    main()
