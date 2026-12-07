"""Great Hall Phase 1 Detail Pass (Pass 2) — Labeled Grid Crops, Edge Overlays & Before/After Suite.

Zero external dependencies beyond stdlib + numpy + repo C rasterizer (plate_visibility.py).
Run with Blender's bundled Python (or any Python 3.10+ with NumPy):
    /Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 \
        src/verify/great_hall_pass2_review.py before
    /Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 \
        src/verify/great_hall_pass2_review.py after
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "verify"))

from below_trees_audit import draw_cross, draw_line, draw_rect, draw_text, read_png_rgb, write_png_rgb
from greybox.plate_visibility import visible_edges

SPEC_PATH = ROOT / "specs" / "phase1" / "great_hall_pass2.json"
CACHE_DIR = ROOT / "build" / "great_hall_pass2"
OUT_DIR = ROOT / "renders" / "phase1" / "great_hall_pass2"


def load_plate_cached(rel_path: str, cache_name: str) -> np.ndarray:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    src = ROOT / rel_path
    npy = CACHE_DIR / f"{cache_name}.npy"
    if npy.exists() and npy.stat().st_mtime >= src.stat().st_mtime:
        return np.load(npy)
    arr = read_png_rgb(src)
    np.save(npy, arr)
    return arr


def _object_hashes(scene: dict[str, Any]) -> dict[str, str]:
    v = scene["v"]
    f = scene["f"]
    ids = scene["ids"]
    names = [str(n) for n in scene["names"]]
    out: dict[str, str] = {}
    for idx, name in enumerate(names):
        sel = f[ids == idx]
        if len(sel) == 0:
            out[name] = "empty"
            continue
        tris = np.round(v[sel].astype(np.float64), 4)
        flat = tris.reshape(-1, 9)
        order = np.lexsort(flat.T)
        out[name] = hashlib.sha256(flat[order].tobytes()).hexdigest()[:16]
    return out


def generate_grid_crops(spec: dict[str, Any]) -> None:
    plate = load_plate_cached(spec["authoritative_plate"], "above_plate")
    out = OUT_DIR / "grid_crops"
    out.mkdir(parents=True, exist_ok=True)
    for name, (x0, y0, x1, y1) in spec["crops"].items():
        sub = plate[y0:y1, x0:x1].copy()
        ch, cw, _ = sub.shape
        step = 100 if cw > 1500 else 50
        for gx in range((x0 // step + 1) * step, x1, step):
            lx = gx - x0
            major = gx % (step * 2) == 0
            alpha = 0.42 if major else 0.22
            col = np.array([255, 255, 120] if major else [160, 235, 255], dtype=np.float32)
            sub[:, lx] = (sub[:, lx] * (1.0 - alpha) + col * alpha).astype(np.uint8)
        for gy in range((y0 // step + 1) * step, y1, step):
            ly = gy - y0
            major = gy % (step * 2) == 0
            alpha = 0.42 if major else 0.22
            col = np.array([255, 255, 120] if major else [160, 235, 255], dtype=np.float32)
            sub[ly, :] = (sub[ly, :] * (1.0 - alpha) + col * alpha).astype(np.uint8)
        scale = 2 if cw > 1500 else 1
        for gx in range((x0 // step + 1) * step, x1 - 30, step):
            lx = gx - x0
            draw_text(sub, str(gx), lx + 2, 2, scale, (255, 255, 140))
            draw_text(sub, str(gx), lx + 2, ch - 12 * scale, scale, (255, 255, 140))
        for gy in range((y0 // step + 1) * step, y1 - 14, step):
            ly = gy - y0
            draw_text(sub, str(gy), 2, ly + 2, scale, (255, 255, 140))
            draw_text(sub, str(gy), cw - 32 * scale, ly + 2, scale, (255, 255, 140))
        write_png_rgb(sub, out / f"{name}_grid.png")


def _build_overlay_image(plate: np.ndarray, edges: np.ndarray, ids: np.ndarray, names: list[str], dim: float = 0.58) -> np.ndarray:
    hall_idx = names.index("STR_GreatHall")
    hall_edges = edges & (ids == hall_idx)
    other_edges = edges & (ids != hall_idx)
    ov = (plate.astype(np.float32) * dim).astype(np.uint8)
    ov[other_edges] = np.array([215, 185, 55], dtype=np.uint8)
    # 1px dark shadow on right of hall edges for crispness against bright stone
    sh = np.roll(hall_edges, 1, axis=1) & (~hall_edges)
    ov[sh] = (ov[sh].astype(np.float32) * 0.25).astype(np.uint8)
    ov[hall_edges] = np.array([0, 255, 255], dtype=np.uint8)
    return ov


def _hstack_labeled(panels: list[tuple[str, np.ndarray]], gap: int = 8) -> np.ndarray:
    h = max(p.shape[0] for _, p in panels)
    bar = 26
    total_w = sum(p.shape[1] for _, p in panels) + gap * (len(panels) - 1)
    canvas = np.full((h + bar, total_w, 3), 20, dtype=np.uint8)
    x = 0
    for label, img in panels:
        ph, pw, _ = img.shape
        canvas[bar : bar + ph, x : x + pw] = img
        scale = 2 if pw >= 700 else 1
        draw_text(canvas, label, x + 6, 4, scale, (255, 255, 220), bg=(20, 20, 20))
        x += pw + gap
    return canvas


def run_stage(stage: str, spec: dict[str, Any]) -> dict[str, Any]:
    sdir = CACHE_DIR / stage
    scene = dict(np.load(sdir / "scene.npz"))
    mat_above = np.array(json.loads((sdir / "above.json").read_text()), dtype=np.float64)
    w, h = spec["frame_px"]
    plate_above = load_plate_cached(spec["authoritative_plate"], "above_plate")
    edges, ids, depth = visible_edges(scene, mat_above, w, h, with_depth=True)
    names = [str(n) for n in scene["names"]]
    ov_above = _build_overlay_image(plate_above, edges, ids, names)

    stage_out = OUT_DIR / stage
    stage_out.mkdir(parents=True, exist_ok=True)

    # Full-frame high-contrast above overlay (downscaled 2x for quick viewing + full crop saved)
    draw_text(ov_above, f"GREAT HALL PASS 2 | {stage.upper()} | CYAN=STR_GREATHALL, YELLOW=OTHER", 16, h - 38, 3, (255, 255, 255))
    write_png_rgb(ov_above, stage_out / f"full_above_{stage}_edges.png")

    # Clean render crops if above.png exists
    clean_above = None
    clean_path = sdir / "above.png"
    if clean_path.exists():
        clean_above = load_plate_cached(str(clean_path.relative_to(ROOT)), f"{stage}_clean_above")

    # Also compute below.png skyline regression overlay
    below_hall_px = None
    if (sdir / "below.json").exists():
        mat_below = np.array(json.loads((sdir / "below.json").read_text()), dtype=np.float64)
        bw, bh = spec["secondary_frame_px"]
        plate_below = load_plate_cached(spec["secondary_plate"], "below_plate")
        b_edges, b_ids = visible_edges(scene, mat_below, bw, bh)
        ov_below = _build_overlay_image(plate_below, b_edges, b_ids, names)
        draw_text(ov_below, f"BELOW SKYLINE CHECK | {stage.upper()} | CYAN=STR_GREATHALL", 10, bh - 26, 2, (255, 255, 255))
        write_png_rgb(ov_below, stage_out / f"full_below_{stage}_edges.png")
        below_hall_px = int((b_ids == names.index("STR_GreatHall")).sum())

    # Save per-region crops + ref-vs-greybox side-by-side
    for name, (x0, y0, x1, y1) in spec["crops"].items():
        ref_crop = plate_above[y0:y1, x0:x1]
        ov_crop = ov_above[y0:y1, x0:x1]
        write_png_rgb(ov_crop, stage_out / f"{name}_{stage}_edges.png")
        if clean_above is not None:
            ren_crop = clean_above[y0:y1, x0:x1]
            write_png_rgb(ren_crop, stage_out / f"{name}_{stage}_render.png")
            sbs = _hstack_labeled([
                (f"REF ABOVE ({name})", ref_crop),
                (f"{stage.upper()} RENDER", ren_crop),
                (f"{stage.upper()} EDGES", ov_crop),
            ])
            write_png_rgb(sbs, stage_out / f"{name}_{stage}_triptych.png")

    # Compute summary metrics & invariance check
    hall_idx = names.index("STR_GreatHall")
    hall_tri_count = int((scene["ids"] == hall_idx).sum())
    hall_visible_px_above = int((ids == hall_idx).sum())
    hashes = _object_hashes(scene)
    cam_data = json.loads((sdir / "cameras.json").read_text()) if (sdir / "cameras.json").exists() else None

    report: dict[str, Any] = {
        "stage": stage,
        "hall_triangles": hall_tri_count,
        "hall_visible_px_above": hall_visible_px_above,
        "hall_visible_px_below": below_hall_px,
        "object_hashes": hashes,
        "camera_sha256": hashlib.sha256(json.dumps(cam_data, sort_keys=True).encode()).hexdigest()[:16] if cam_data else None,
    }

    if stage == "after":
        before_json = OUT_DIR / "before" / "metrics_before.json"
        if before_json.exists():
            b_rep = json.loads(before_json.read_text())
            b_hashes = b_rep["object_hashes"]
            changed = sorted(k for k in (set(b_hashes) | set(hashes)) if b_hashes.get(k) != hashes.get(k))
            report["changed_objects_vs_before"] = changed
            report["camera_lock_matches_before"] = (report["camera_sha256"] == b_rep.get("camera_sha256"))
            report["hall_triangles_delta"] = hall_tri_count - b_rep["hall_triangles"]

        # Build Before vs After comparison sheets!
        cmp_out = OUT_DIR / "compare"
        cmp_out.mkdir(parents=True, exist_ok=True)
        b_sdir = CACHE_DIR / "before"
        b_scene = dict(np.load(b_sdir / "scene.npz"))
        b_mat = np.array(json.loads((b_sdir / "above.json").read_text()), dtype=np.float64)
        b_edges, b_ids = visible_edges(b_scene, b_mat, w, h)
        b_names = [str(n) for n in b_scene["names"]]
        b_ov = _build_overlay_image(plate_above, b_edges, b_ids, b_names)
        b_clean = load_plate_cached(str((b_sdir / "above.png").relative_to(ROOT)), "before_clean_above") if (b_sdir / "above.png").exists() else None

        for name, (x0, y0, x1, y1) in spec["crops"].items():
            ref_crop = plate_above[y0:y1, x0:x1]
            panels = [
                (f"REFERENCE ({name})", ref_crop),
                ("BEFORE EDGES", b_ov[y0:y1, x0:x1]),
                ("AFTER EDGES", ov_above[y0:y1, x0:x1]),
            ]
            write_png_rgb(_hstack_labeled(panels), cmp_out / f"{name}_before_after_edges.png")
            if b_clean is not None and clean_above is not None:
                panels_ren = [
                    (f"REFERENCE ({name})", ref_crop),
                    ("BEFORE RENDER", b_clean[y0:y1, x0:x1]),
                    ("AFTER RENDER", clean_above[y0:y1, x0:x1]),
                ]
                write_png_rgb(_hstack_labeled(panels_ren), cmp_out / f"{name}_before_after_render.png")

    (stage_out / f"metrics_{stage}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "object_hashes"}, indent=2))
    return report


def render_oblique_views(stage: str) -> None:
    """Render clean solid Workbench studio views of STR_GreatHall (run inside Blender)."""
    import bpy
    from mathutils import Vector

    out = OUT_DIR / stage
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    for obj in scene.objects:
        if obj.type == "MESH":
            obj.hide_render = obj.name != "STR_GreatHall"
    cam = scene.camera.copy()
    cam.data = cam.data.copy()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (0.82, 0.80, 0.76)
    scene.display.shading.studio_light = "paint.sl"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 900
    scene.render.resolution_percentage = 100
    cam.data.type = "ORTHO"
    views = [
        ("oblique_westwork", (-84.0, 2.0, 96.0), (-56.0, 19.5, 81.0), 26.0),
        ("oblique_bay_and_turrets", (-80.0, 4.0, 86.0), (-57.5, 20.0, 77.5), 22.0),
        ("oblique_south_buttresses", (-72.0, -14.0, 86.0), (-44.0, 10.5, 76.5), 24.0),
        ("oblique_cloister_porch", (-52.0, -4.0, 72.0), (-35.5, 9.8, 67.5), 12.0),
    ]
    for name, eye, target, span in views:
        cam.location = eye
        cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = span
        scene.render.filepath = str(out / f"{name}.png")
        bpy.ops.render.render(write_still=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("grid", "before", "after", "oblique"))
    ap.add_argument("--stage", default="after")
    args = ap.parse_args(argv)
    if args.mode == "oblique":
        render_oblique_views(args.stage)
        return
    spec = json.loads(SPEC_PATH.read_text())
    if args.mode == "grid":
        generate_grid_crops(spec)
        print(f"Wrote grid crops to {OUT_DIR / 'grid_crops'}")
    else:
        run_stage(args.mode, spec)


if __name__ == "__main__":
    main()
