#!/usr/bin/env python3
"""Render a 30-second aerial flythrough of the Gothic Hilltop Castle greybox.

Starts at the exact `CAM_REF_BELOW` pose (`reference/below.png`), sweeps smoothly
upward and westward across the finished hillside woodland, Grand Staircase,
Retaining Arcade, Hillside Gatehouse, Double Drum Bastion, Clock & Bell Tower,
Skybridge Arch, Round & Tall Grand Towers, Machicolated Keep, and Great Hall
south aisle & westwork—keeping unfinished northern plateau and outer terrain
areas hidden—and finishes at the exact `CAM_REF_ABOVE` pose (`reference/above.png`).

Usage:
    # Preview 30-frame contact sheet (1 frame per second)
    /Applications/Blender.app/Contents/MacOS/Blender \
        --background build/castle_greybox.blend --python-exit-code 1 \
        --python src/greybox/render_flythrough.py -- --preview-sheet

    # Render full 30-second 1080p 30fps H.264 MP4
    /Applications/Blender.app/Contents/MacOS/Blender \
        --background build/castle_greybox.blend --python-exit-code 1 \
        --python src/greybox/render_flythrough.py -- --render-video
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import bpy
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from greybox.build_greybox import draw_label_pill, load_png_rgba, save_png_rgba

SPEC_PATH = REPO_ROOT / "specs" / "masterplan.json"
DEFAULT_OUTPUT_MP4 = REPO_ROOT / "renders" / "phase1" / "castle_flythrough_30s.mp4"
DEFAULT_PREVIEW_DIR = REPO_ROOT / "build" / "flythrough"


# ---------------------------------------------------------------------------
# Smooth Centripetal Catmull-Rom Spline with Arc-Length Reparameterization
# ---------------------------------------------------------------------------
def _catmull_rom_segment(
    p0: np.ndarray,
    p1: np.ndarray,
    p2: np.ndarray,
    p3: np.ndarray,
    t: float,
    alpha: float = 0.5,
) -> np.ndarray:
    """Evaluate a centripetal Catmull-Rom segment between p1 and p2 for t in [0, 1]."""

    def _tj(ti: float, a: np.ndarray, b: np.ndarray) -> float:
        dist = float(np.linalg.norm(b - a))
        return ti + max(dist, 1e-4) ** alpha

    t0 = 0.0
    t1 = _tj(t0, p0, p1)
    t2 = _tj(t1, p1, p2)
    t3 = _tj(t2, p2, p3)
    tt = t1 + t * (t2 - t1)

    a1 = ((t1 - tt) / (t1 - t0)) * p0 + ((tt - t0) / (t1 - t0)) * p1
    a2 = ((t2 - tt) / (t2 - t1)) * p1 + ((tt - t1) / (t2 - t1)) * p2
    a3 = ((t3 - tt) / (t3 - t2)) * p2 + ((tt - t2) / (t3 - t2)) * p3

    b1 = ((t2 - tt) / (t2 - t0)) * a1 + ((tt - t0) / (t2 - t0)) * a2
    b2 = ((t3 - tt) / (t3 - t1)) * a2 + ((tt - t1) / (t3 - t1)) * a3

    return ((t2 - tt) / (t2 - t1)) * b1 + ((tt - t1) / (t2 - t1)) * b2


def sample_catmull_rom(points: np.ndarray, u: float) -> np.ndarray:
    """Sample a Catmull-Rom spline passing through all `points` for u in [0, 1]."""
    n = len(points)
    if n == 1:
        return points[0].copy()
    u_clamped = max(0.0, min(1.0, float(u)))
    if u_clamped <= 0.0:
        return points[0].copy()
    if u_clamped >= 1.0:
        return points[-1].copy()

    scaled = u_clamped * (n - 1)
    idx = min(int(math.floor(scaled)), n - 2)
    local_t = scaled - idx

    # Phantom endpoint extrapolation keeps zero overshoot at boundaries
    p1 = points[idx]
    p2 = points[idx + 1]
    p0 = points[idx - 1] if idx > 0 else (2.0 * p1 - p2)
    p3 = points[idx + 2] if idx + 2 < n else (2.0 * p2 - p1)
    return _catmull_rom_segment(p0, p1, p2, p3, local_t)


def quintic_smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def build_flight_waypoints(spec: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build exact flight control points anchored to CAM_REF_BELOW -> CAM_REF_ABOVE.

    Each waypoint is carefully placed on the South/Southwest side of the castle
    with pitch angles that showcase finished architecture and hide the empty
    northern plateau and outer terrain boundaries.
    """
    cams = {c["id"]: c for c in spec["reference_cameras"]}
    cam_below = cams["CAM_REF_BELOW"]
    cam_above = cams["CAM_REF_ABOVE"]

    # Control waypoints: (position_xyz, target_xyz, lens_mm)
    # P0 = exact CAM_REF_BELOW, P_last = exact CAM_REF_ABOVE
    waypoints: list[tuple[list[float], list[float], float]] = [
        # P0: Exact CAM_REF_BELOW — Sunken Lawn, robed figures, wooded hillside, skyline
        (
            list(cam_below["location_xyz"]),
            list(cam_below["target_xyz"]),
            float(cam_below["lens_mm"]),
        ),
        # P1: Glide forward & lift over Sunken Lawn toward Grand Staircase & wooded crag
        (
            [12.0, -160.0, 20.0],
            [10.0, -18.0, 56.0],
            28.6,
        ),
        # P2: Rise past wooded crag, Gatehouse, Drum Bastions & Clock/Bell Tower
        (
            [28.0, -118.0, 48.0],
            [18.0, 14.0, 86.0],
            29.8,
        ),
        # P3: Hero traverse facing Skybridge Arch, Round & Tall Grand Towers + Clock Tower
        (
            [18.0, -84.0, 72.0],
            [4.0, 22.0, 95.0],
            31.2,
        ),
        # P4: Sweep west across Machicolated Keep, Wisteria Gateway & Great Hall south flyers
        (
            [-18.0, -70.0, 82.0],
            [-24.0, 18.0, 84.5],
            33.0,
        ),
        # P5: Arc around SW shoulder revealing Great Hall westwork, 5-lancet bay & spires cleanly
        (
            [-66.0, -54.0, 88.0],
            [-35.0, 21.0, 81.5],
            35.2,
        ),
        # P6: Glide inward & up revealing Formal Gardens, Hollow Turret & Skylit Corridor
        (
            [-91.0, -32.0, 97.5],
            [-34.5, 24.2, 78.2],
            36.8,
        ),
        # P7: Exact CAM_REF_ABOVE — Hero golden-hour aerial view of Z01 Great Hall & Courtyards
        (
            list(cam_above["location_xyz"]),
            list(cam_above["target_xyz"]),
            float(cam_above["lens_mm"]),
        ),
    ]

    pos = np.array([w[0] for w in waypoints], dtype=np.float64)
    tgt = np.array([w[1] for w in waypoints], dtype=np.float64)
    lens = np.array([[w[2]] for w in waypoints], dtype=np.float64)
    return pos, tgt, lens


class ArcLengthFlightPath:
    """Arc-length parameterized flight path with smooth holds at start and end."""

    def __init__(
        self,
        pos_pts: np.ndarray,
        tgt_pts: np.ndarray,
        lens_pts: np.ndarray,
        duration_s: float = 30.0,
        fps: int = 30,
        start_hold_s: float = 0.4,
        end_hold_s: float = 0.6,
        lut_samples: int = 2400,
    ) -> None:
        self.pos_pts = pos_pts
        self.tgt_pts = tgt_pts
        self.lens_pts = lens_pts
        self.duration_s = duration_s
        self.fps = fps
        self.total_frames = int(round(duration_s * fps))
        self.start_hold_s = start_hold_s
        self.end_hold_s = end_hold_s

        # Build position arc-length LUT so speed is silky uniform
        us = np.linspace(0.0, 1.0, lut_samples)
        pts = np.array([sample_catmull_rom(pos_pts, float(u)) for u in us])
        diffs = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        cum = np.concatenate([[0.0], np.cumsum(diffs)])
        self.total_distance_m = float(cum[-1])
        self.lut_u = us
        self.lut_s = cum / max(self.total_distance_m, 1e-6)

    def _time_to_spline_u(self, t_sec: float) -> float:
        move_dur = self.duration_s - self.start_hold_s - self.end_hold_s
        if t_sec <= self.start_hold_s:
            return 0.0
        if t_sec >= self.duration_s - self.end_hold_s:
            return 1.0
        raw = (t_sec - self.start_hold_s) / max(move_dur, 1e-6)
        # Smooth, unhurried ease-in-out that stays lively near both endpoints
        cosine_ease = 0.5 - 0.5 * math.cos(math.pi * raw)
        eased = 0.30 * quintic_smoothstep(raw) + 0.70 * cosine_ease
        return float(np.interp(eased, self.lut_s, self.lut_u))

    def evaluate_time(self, t_sec: float) -> tuple[Vector, Vector, float]:
        u = self._time_to_spline_u(t_sec)
        p = sample_catmull_rom(self.pos_pts, u)
        tgt = sample_catmull_rom(self.tgt_pts, u)
        lens = float(sample_catmull_rom(self.lens_pts, u)[0])
        return Vector(p.tolist()), Vector(tgt.tolist()), lens

    def evaluate_frame(self, frame: int) -> tuple[Vector, Vector, float]:
        if self.total_frames <= 1:
            t_sec = 0.0
        else:
            t_sec = ((frame - 1) / (self.total_frames - 1)) * self.duration_s
        return self.evaluate_time(t_sec)


# ---------------------------------------------------------------------------
# Scene Setup, Clearance Audit & EEVEE Quality Configuration
# ---------------------------------------------------------------------------
def configure_flythrough_scene(
    scene: bpy.types.Scene,
    width: int,
    height: int,
    fps: int,
    taa_samples: int = 32,
) -> None:
    """Configure EEVEE + AgX + anti-z-fighting in memory (never overwrites .blend)."""
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.fps_base = 1.0

    # Color management matching Phase 1 AgX pipeline
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.55
    scene.view_settings.gamma = 1.0

    # Crisp, flicker-free EEVEE 5.2 settings
    eevee = scene.eevee
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = taa_samples
    if hasattr(eevee, "use_raytracing"):
        eevee.use_raytracing = True
    if hasattr(eevee, "use_shadows"):
        eevee.use_shadows = True
    if hasattr(eevee, "shadow_resolution_scale"):
        eevee.shadow_resolution_scale = 2.0
    if hasattr(eevee, "shadow_step_count"):
        eevee.shadow_step_count = 12
    if hasattr(eevee, "shadow_ray_count"):
        eevee.shadow_ray_count = 2

    # Crisp sun shadows without coarse blocky acne on courtyard slabs
    sun_obj = bpy.data.objects.get("SUN_Key")
    if sun_obj is not None and sun_obj.type == "LIGHT":
        sun = sun_obj.data
        if hasattr(sun, "shadow_maximum_resolution"):
            sun.shadow_maximum_resolution = 0.05
        if hasattr(sun, "shadow_filter_radius"):
            sun.shadow_filter_radius = 1.5
        if hasattr(sun, "use_shadow_jitter"):
            sun.use_shadow_jitter = True

    # In-memory 0.10m courtyard slab lift prevents EEVEE rasterizer z-fighting
    # against the underlying TER_MainCliffCampus mesh without modifying disk .blend.
    slabs = bpy.data.objects.get("STR_CampusPlateauSlabs")
    if slabs is not None:
        slabs.location.z += 0.10


def create_flythrough_camera(path: ArcLengthFlightPath) -> bpy.types.Object:
    """Create and keyframe CAM_FLYTHROUGH across every frame with hemisphere-safe quaternions."""
    existing = bpy.data.objects.get("CAM_FLYTHROUGH")
    if existing is not None:
        bpy.data.objects.remove(existing, do_unlink=True)

    cam_data = bpy.data.cameras.new(name="CAM_FLYTHROUGH")
    cam_data.type = "PERSP"
    cam_data.sensor_width = 36.0
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start = 1.0
    cam_data.clip_end = 1200.0

    cam_obj = bpy.data.objects.new(name="CAM_FLYTHROUGH", object_data=cam_data)
    cam_obj.rotation_mode = "QUATERNION"
    bpy.context.scene.collection.objects.link(cam_obj)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = path.total_frames

    prev_q: Quaternion | None = None
    for frame in range(1, path.total_frames + 1):
        pos, tgt, lens = path.evaluate_frame(frame)
        direction = tgt - pos
        q = direction.to_track_quat("-Z", "Y")
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q = -q
        prev_q = q.copy()

        cam_obj.location = pos
        cam_obj.rotation_quaternion = q
        cam_data.lens = lens

        cam_obj.keyframe_insert(data_path="location", frame=frame)
        cam_obj.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        cam_data.keyframe_insert(data_path="lens", frame=frame)

    scene.camera = cam_obj
    return cam_obj


def audit_camera_clearance(path: ArcLengthFlightPath, sample_step: int = 3) -> dict[str, Any]:
    """Verify minimum distance from the camera path to every visible mesh in the scene."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bvhs: list[tuple[str, BVHTree, Any]] = []
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        col_names = {c.name for c in obj.users_collection}
        if "Interior_Volumes" in col_names or obj.name.startswith("INT_"):
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        mesh = eval_obj.to_mesh()
        try:
            if len(mesh.polygons) == 0:
                continue
            bvh = BVHTree.FromPolygons(
                [eval_obj.matrix_world @ v.co for v in mesh.vertices],
                [p.vertices[:] for p in mesh.polygons],
            )
            bvhs.append((obj.name, bvh, eval_obj.matrix_world.copy()))
        finally:
            eval_obj.to_mesh_clear()

    min_dist = float("inf")
    min_frame = 1
    min_obj = ""
    min_pos = Vector((0.0, 0.0, 0.0))

    for frame in range(1, path.total_frames + 1, sample_step):
        pos, _, _ = path.evaluate_frame(frame)
        for name, bvh, _ in bvhs:
            hit_loc, _, _, dist = bvh.find_nearest(pos)
            if hit_loc is not None and dist < min_dist:
                min_dist = dist
                min_frame = frame
                min_obj = name
                min_pos = pos.copy()

    return {
        "min_clearance_m": round(float(min_dist), 3),
        "closest_frame": min_frame,
        "closest_time_s": round((min_frame - 1) / path.fps, 2),
        "closest_object": min_obj,
        "camera_pos_xyz": [round(min_pos.x, 2), round(min_pos.y, 2), round(min_pos.z, 2)],
    }


# ---------------------------------------------------------------------------
# Preview Contact Sheet & Full MP4 Rendering
# ---------------------------------------------------------------------------
def render_preview_contact_sheet(
    scene: bpy.types.Scene,
    path: ArcLengthFlightPath,
    out_dir: Path,
    tile_w: int = 480,
    tile_h: int = 270,
    taa_samples: int = 16,
) -> Path:
    """Render 30 evenly spaced frames (t = 0s .. 30s) and stitch into a 5x6 sheet."""
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = out_dir / "preview_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    configure_flythrough_scene(scene, tile_w, tile_h, path.fps, taa_samples=taa_samples)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # 30 tiles: t = 0.0s to 30.0s inclusive (step = 30 / 29 s)
    n_tiles = 30
    cols, rows = 5, 6
    tile_paths: list[tuple[float, int, Path]] = []

    t0 = time.time()
    for i in range(n_tiles):
        frame = 1 + int(round(i * (path.total_frames - 1) / (n_tiles - 1)))
        t_sec = ((frame - 1) / max(1, path.total_frames - 1)) * path.duration_s
        scene.frame_set(frame)
        fpath = frames_dir / f"tile_{i:02d}_f{frame:04d}.png"
        scene.render.filepath = str(fpath)
        bpy.ops.render.render(write_still=True)
        tile_paths.append((t_sec, frame, fpath))

    border = 4
    canvas_w = cols * tile_w + (cols + 1) * border
    canvas_h = rows * tile_h + (rows + 1) * border
    canvas = np.zeros((canvas_h, canvas_w, 4), dtype=np.float32)
    canvas[:, :, :3] = (0.06, 0.06, 0.07)
    canvas[:, :, 3] = 1.0

    for idx, (t_sec, frame, fpath) in enumerate(tile_paths):
        r = idx // cols
        c = idx % cols
        tile = load_png_rgba(fpath)
        y0 = border + r * (tile_h + border)
        x0 = border + c * (tile_w + border)
        canvas[y0 : y0 + tile_h, x0 : x0 + tile_w] = tile
        draw_label_pill(canvas, f"T={t_sec:04.1f}S | F{frame:03d}", x=x0 + 6, y=y0 + 6, scale=2)

    sheet_path = out_dir / "preview_sheet.png"
    save_png_rgba(canvas, sheet_path)
    print(f"[flythrough] Saved 30-frame preview sheet to {sheet_path} in {time.time() - t0:.1f}s")
    return sheet_path


def render_mp4_video(
    scene: bpy.types.Scene,
    path: ArcLengthFlightPath,
    output_mp4: Path,
    width: int = 1920,
    height: int = 1080,
    taa_samples: int = 32,
) -> None:
    """Render the full 30-second MP4 animation using Blender's built-in FFmpeg."""
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    configure_flythrough_scene(scene, width, height, path.fps, taa_samples=taa_samples)

    scene.render.filepath = str(output_mp4)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.image_settings.color_mode = "RGB"

    ffmpeg = scene.render.ffmpeg
    ffmpeg.format = "MPEG4"
    ffmpeg.codec = "H264"
    ffmpeg.constant_rate_factor = "HIGH"
    ffmpeg.ffmpeg_preset = "GOOD"
    ffmpeg.gopsize = path.fps  # 1-second keyframe interval for crisp scrubbing
    ffmpeg.use_max_b_frames = True
    ffmpeg.max_b_frames = 2
    ffmpeg.audio_codec = "NONE"

    scene.frame_start = 1
    scene.frame_end = path.total_frames
    scene.frame_step = 1

    print(
        f"[flythrough] Rendering {path.total_frames} frames ({path.duration_s:.1f}s @ {path.fps}fps) "
        f"at {width}x{height} -> {output_mp4}"
    )
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    elapsed = time.time() - t0
    size_mb = output_mp4.stat().st_size / (1024 * 1024) if output_mp4.exists() else 0.0
    print(
        f"[flythrough] Render complete in {elapsed:.1f}s "
        f"({elapsed / path.total_frames:.2f}s/frame), output size: {size_mb:.2f} MB"
    )


def verify_endpoints(path: ArcLengthFlightPath, spec: dict[str, Any]) -> None:
    """Assert Frame 1 == CAM_REF_BELOW and final frame == CAM_REF_ABOVE."""
    cams = {c["id"]: c for c in spec["reference_cameras"]}
    p_start, t_start, l_start = path.evaluate_frame(1)
    p_end, t_end, l_end = path.evaluate_frame(path.total_frames)

    b_loc = Vector(cams["CAM_REF_BELOW"]["location_xyz"])
    b_tgt = Vector(cams["CAM_REF_BELOW"]["target_xyz"])
    b_lens = float(cams["CAM_REF_BELOW"]["lens_mm"])

    a_loc = Vector(cams["CAM_REF_ABOVE"]["location_xyz"])
    a_tgt = Vector(cams["CAM_REF_ABOVE"]["target_xyz"])
    a_lens = float(cams["CAM_REF_ABOVE"]["lens_mm"])

    assert (p_start - b_loc).length < 1e-4, f"Start pos mismatch: {p_start} vs {b_loc}"
    assert (t_start - b_tgt).length < 1e-4, f"Start tgt mismatch: {t_start} vs {b_tgt}"
    assert abs(l_start - b_lens) < 1e-4, f"Start lens mismatch: {l_start} vs {b_lens}"
    assert (p_end - a_loc).length < 1e-4, f"End pos mismatch: {p_end} vs {a_loc}"
    assert (t_end - a_tgt).length < 1e-4, f"End tgt mismatch: {t_end} vs {a_tgt}"
    assert abs(l_end - a_lens) < 1e-4, f"End lens mismatch: {l_end} vs {a_lens}"
    print(
        f"[flythrough] Endpoints verified: F1 == CAM_REF_BELOW, "
        f"F{path.total_frames} == CAM_REF_ABOVE | Path length: {path.total_distance_m:.1f} m"
    )


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 30s Gothic Castle flythrough.")
    parser.add_argument("--preview-sheet", action="store_true", help="Render 30-frame preview contact sheet.")
    parser.add_argument("--render-video", action="store_true", help="Render full 30s H.264 MP4 video.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_MP4, help="Output MP4 path.")
    parser.add_argument("--preview-dir", type=Path, default=DEFAULT_PREVIEW_DIR, help="Preview output dir.")
    parser.add_argument("--width", type=int, default=1920, help="Video width.")
    parser.add_argument("--height", type=int, default=1080, help="Video height.")
    parser.add_argument("--fps", type=int, default=30, help="Video frame rate.")
    parser.add_argument("--duration", type=float, default=30.0, help="Duration in seconds.")
    parser.add_argument("--samples", type=int, default=32, help="EEVEE TAA render samples.")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    if not args.preview_sheet and not args.render_video:
        args.preview_sheet = True

    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    pos_pts, tgt_pts, lens_pts = build_flight_waypoints(spec)
    path = ArcLengthFlightPath(
        pos_pts=pos_pts,
        tgt_pts=tgt_pts,
        lens_pts=lens_pts,
        duration_s=args.duration,
        fps=args.fps,
    )
    verify_endpoints(path, spec)

    scene = bpy.context.scene
    create_flythrough_camera(path)
    clearance = audit_camera_clearance(path)
    print(f"[flythrough] Clearance audit: {json.dumps(clearance)}")

    if args.preview_sheet:
        render_preview_contact_sheet(scene, path, args.preview_dir)
    if args.render_video:
        render_mp4_video(
            scene,
            path,
            args.output,
            width=args.width,
            height=args.height,
            taa_samples=args.samples,
        )


if __name__ == "__main__":
    main()
