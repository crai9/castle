#!/usr/bin/env python3
"""Extract exact 2D plan (XY) and south-elevation (XZ) silhouettes from build/castle_greybox.blend.

Run via headless Blender 5.2.1:
    /Applications/Blender.app/Contents/MacOS/Blender -b build/castle_greybox.blend \
        --python-exit-code 1 -P src/extract_blender_plan.py

Writes specs/phase1/blender_plan_geometry.json for pure-Python SVG generation
(src/render_phase0_plan.py) without requiring Blender at render/CI time.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "specs" / "masterplan.json"
OUT_PATH = ROOT / "specs" / "phase1" / "blender_plan_geometry.json"

AUX_GROUPS = {
    "STR_AscentWalkway": [
        "STR_AscentWalkway_Lower",
        "STR_AscentWalkway_Mid",
        "STR_AscentWalkway_Upper",
    ],
    "STR_AscentParapets": ["STR_AscentParapets"],
    "STR_CampusPlateauSlabs": ["STR_CampusPlateauSlabs"],
}

PARENT_OVERRIDES = {
    "STR_CragWatchPavilion_Roof": "STR_CragWatchPavilion",
    "STR_GrandStaircase_Balustrades": "STR_GrandStaircase",
    "STR_HillsideGatehouse_Roof": "STR_HillsideGatehouse",
    "STR_SunkenLawn_Walls": "STR_SunkenLawn",
    "STR_SunkenLawn_Hedges": "STR_SunkenLawn",
}


def collect_world_triangles(objs: list[bpy.types.Object]) -> np.ndarray:
    """Return (N, 3, 3) float64 world-space triangle coordinates for objs."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    tris_list = []
    for obj in objs:
        eval_obj = obj.evaluated_get(depsgraph)
        mesh = eval_obj.to_mesh()
        if mesh is None or len(mesh.vertices) == 0:
            if mesh is not None:
                eval_obj.to_mesh_clear()
            continue
        mesh.calc_loop_triangles()
        mat = np.array(eval_obj.matrix_world, dtype=np.float64)
        verts = np.empty((len(mesh.vertices), 3), dtype=np.float64)
        mesh.vertices.foreach_get("co", verts.ravel())
        verts_w = verts @ mat[:3, :3].T + mat[:3, 3]
        if len(mesh.loop_triangles) > 0:
            idx = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
            mesh.loop_triangles.foreach_get("vertices", idx.ravel())
            tris_list.append(verts_w[idx])
        eval_obj.to_mesh_clear()
    if not tris_list:
        return np.zeros((0, 3, 3), dtype=np.float64)
    return np.concatenate(tris_list, axis=0)


def rasterize_2d(tris_2d: np.ndarray, step: float = 0.18) -> tuple[np.ndarray, float, float, float]:
    """Rasterize (N, 3, 2) 2D triangles onto a padded boolean grid."""
    u_min = float(tris_2d[:, :, 0].min()) - step * 2.0
    v_min = float(tris_2d[:, :, 1].min()) - step * 2.0
    u_max = float(tris_2d[:, :, 0].max()) + step * 2.0
    v_max = float(tris_2d[:, :, 1].max()) + step * 2.0

    nu = max(4, int(math.ceil((u_max - u_min) / step)) + 1)
    nv = max(4, int(math.ceil((v_max - v_min) / step)) + 1)
    mask = np.zeros((nv, nu), dtype=bool)

    us = u_min + (np.arange(nu) + 0.5) * step
    vs = v_min + (np.arange(nv) + 0.5) * step

    # Filter degenerate projected triangles
    p0 = tris_2d[:, 0, :]
    p1 = tris_2d[:, 1, :]
    p2 = tris_2d[:, 2, :]
    area2 = (p1[:, 0] - p0[:, 0]) * (p2[:, 1] - p0[:, 1]) - (p1[:, 1] - p0[:, 1]) * (p2[:, 0] - p0[:, 0])
    valid = np.abs(area2) > 1e-6

    for tri, a2 in zip(tris_2d[valid], area2[valid]):
        x0, y0 = tri[0]
        x1, y1 = tri[1]
        x2, y2 = tri[2]
        if a2 < 0:
            x1, y1, x2, y2 = x2, y2, x1, y1

        ix0 = max(0, int(math.floor((min(x0, x1, x2) - u_min) / step)))
        ix1 = min(nu - 1, int(math.ceil((max(x0, x1, x2) - u_min) / step)))
        iy0 = max(0, int(math.floor((min(y0, y1, y2) - v_min) / step)))
        iy1 = min(nv - 1, int(math.ceil((max(y0, y1, y2) - v_min) / step)))
        if ix1 < ix0 or iy1 < iy0:
            continue

        gx = us[ix0 : ix1 + 1][None, :]
        gy = vs[iy0 : iy1 + 1][:, None]

        e0 = (x1 - x0) * (gy - y0) - (y1 - y0) * (gx - x0)
        e1 = (x2 - x1) * (gy - y1) - (y2 - y1) * (gx - x1)
        e2 = (x0 - x2) * (gy - y2) - (y0 - y2) * (gx - x2)
        eps = -1e-6
        inside = (e0 >= eps) & (e1 >= eps) & (e2 >= eps)
        mask[iy0 : iy1 + 1, ix0 : ix1 + 1] |= inside

    return mask, u_min, v_min, step


def trace_mask_contours(mask: np.ndarray, u_min: float, v_min: float, step: float) -> list[list[tuple[float, float]]]:
    """Trace exact closed boundary loops around True cells on the pixel grid."""
    nv, nu = mask.shape
    # Directed boundary edges around filled cells (CCW outer loops, CW holes)
    adj: dict[tuple[int, int], list[tuple[int, int]]] = defaultdict(list)

    # Horizontal boundaries
    # Bottom edge of filled cell (r, c): (c, r) -> (c+1, r)
    # Top edge of filled cell (r, c): (c+1, r+1) -> (c, r+1)
    # Left edge of filled cell (r, c): (c, r+1) -> (c, r)
    # Right edge of filled cell (r, c): (c+1, r) -> (c+1, r+1)
    rows, cols = np.nonzero(mask)
    for r, c in zip(rows.tolist(), cols.tolist()):
        if r == 0 or not mask[r - 1, c]:
            adj[(c, r)].append((c + 1, r))
        if r == nv - 1 or not mask[r + 1, c]:
            adj[(c + 1, r + 1)].append((c, r + 1))
        if c == 0 or not mask[r, c - 1]:
            adj[(c, r + 1)].append((c, r))
        if c == nu - 1 or not mask[r, c + 1]:
            adj[(c + 1, r)].append((c + 1, r + 1))

    visited: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    loops: list[list[tuple[float, float]]] = []

    for start, nxt_list in list(adj.items()):
        for nxt in nxt_list:
            if (start, nxt) in visited:
                continue
            loop_grid = [start]
            prev, cur = start, nxt
            visited.add((prev, cur))
            while cur != start:
                loop_grid.append(cur)
                candidates = [p for p in adj[cur] if (cur, p) not in visited]
                if not candidates:
                    break
                if len(candidates) == 1:
                    chosen = candidates[0]
                else:
                    # Prefer turning right (keeps outer/inner loops separated at saddle corners)
                    dx, dy = cur[0] - prev[0], cur[1] - prev[1]
                    right = (dy, -dx)
                    straight = (dx, dy)
                    left = (-dy, dx)
                    order = [right, straight, left]
                    chosen = min(
                        candidates,
                        key=lambda p: order.index((p[0] - cur[0], p[1] - cur[1]))
                        if (p[0] - cur[0], p[1] - cur[1]) in order
                        else 9,
                    )
                visited.add((cur, chosen))
                prev, cur = cur, chosen

            if len(loop_grid) >= 4:
                pts = [(u_min + x * step, v_min + y * step) for x, y in loop_grid]
                loops.append(pts)

    return loops


def _perp_dist(pt: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    denom = math.hypot(dx, dy)
    if denom < 1e-12:
        return math.hypot(pt[0] - a[0], pt[1] - a[1])
    return abs(dy * pt[0] - dx * pt[1] + b[0] * a[1] - b[1] * a[0]) / denom


def simplify_closed_polygon(pts: list[tuple[float, float]], tol: float) -> list[tuple[float, float]]:
    """Collapse collinear edges, smooth staircase artifacts lightly, then Douglas-Peucker."""
    if len(pts) < 4:
        return pts

    # 1. Remove strictly collinear grid vertices
    clean: list[tuple[float, float]] = []
    n = len(pts)
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        cross = (p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0])
        if abs(cross) > 1e-9:
            clean.append(p1)
    if len(clean) < 3:
        return pts

    # 2. Closed Douglas-Peucker starting from the two farthest points
    m = len(clean)
    best_i = 0
    best_j = m // 2
    max_d = -1.0
    p0 = clean[0]
    for i in range(1, m):
        d = (clean[i][0] - p0[0]) ** 2 + (clean[i][1] - p0[1]) ** 2
        if d > max_d:
            max_d = d
            best_i = i
    pi = clean[best_i]
    max_d = -1.0
    for j in range(m):
        d = (clean[j][0] - pi[0]) ** 2 + (clean[j][1] - pi[1]) ** 2
        if d > max_d:
            max_d = d
            best_j = j

    def dp(chain: list[tuple[float, float]]) -> list[tuple[float, float]]:
        if len(chain) <= 2:
            return chain
        a, b = chain[0], chain[-1]
        idx = -1
        md = -1.0
        for k in range(1, len(chain) - 1):
            d = _perp_dist(chain[k], a, b)
            if d > md:
                md = d
                idx = k
        if md > tol:
            left = dp(chain[: idx + 1])
            right = dp(chain[idx:])
            return left[:-1] + right
        return [a, b]

    if best_i > best_j:
        best_i, best_j = best_j, best_i
    chain1 = clean[best_i : best_j + 1]
    chain2 = clean[best_j:] + clean[: best_i + 1]
    res = dp(chain1)[:-1] + dp(chain2)[:-1]
    return res if len(res) >= 3 else clean


def poly_area(pts: list[tuple[float, float]]) -> float:
    n = len(pts)
    return 0.5 * sum(
        pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1]
        for i in range(n)
    )


def extract_silhouettes(
    tris_w: np.ndarray,
    axes: tuple[int, int],
    step: float = 0.20,
    tol: float = 0.22,
    min_area: float = 0.35,
) -> list[list[list[float]]]:
    if len(tris_w) == 0:
        return []
    tris_2d = tris_w[:, :, list(axes)]
    mask, u_min, v_min, st = rasterize_2d(tris_2d, step=step)
    raw_loops = trace_mask_contours(mask, u_min, v_min, st)
    out = []
    for lp in raw_loops:
        if abs(poly_area(lp)) < min_area:
            continue
        simp = simplify_closed_polygon(lp, tol=tol)
        if len(simp) >= 3 and abs(poly_area(simp)) >= min_area:
            out.append([[round(x, 2), round(y, 2)] for x, y in simp])
    return out


def extract_terrain_profile(x_min: float = -90.0, x_max: float = 136.0, dx: float = 2.0) -> list[list[float]]:
    """Sample south-facing hillside elevation profile from TER_MainCliffCampus & TER_CragOutcrops."""
    objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and o.name in ("TER_MainCliffCampus", "TER_CragOutcrops")
    ]
    tris = collect_world_triangles(objs)
    # Keep vertices on the campus/hillside south of the rear plateau rim (Y <= 40m)
    verts = tris.reshape(-1, 3)
    verts = verts[(verts[:, 1] >= -170.0) & (verts[:, 1] <= 40.0)]
    xs = np.arange(x_min, x_max + 0.01, dx)
    pts = []
    for x in xs:
        sel = verts[np.abs(verts[:, 0] - x) <= dx * 0.75]
        z = float(sel[:, 2].max()) if len(sel) > 0 else 0.0
        pts.append([round(float(x), 2), round(max(0.0, z), 2)])
    return pts


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text())
    struct_zone = {
        s["id"]: z["id"]
        for z in spec["zones"]
        for s in z["structures"]
    }

    # Map Blender mesh objects to structure IDs
    struct_objs: dict[str, list[bpy.types.Object]] = defaultdict(list)
    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        if obj.type != "MESH":
            continue
        if obj.name in struct_zone:
            struct_objs[obj.name].append(obj)
        elif obj.name in PARENT_OVERRIDES:
            struct_objs[PARENT_OVERRIDES[obj.name]].append(obj)

    structures_out = {}
    for sid, zid in struct_zone.items():
        objs = struct_objs.get(sid, [])
        tris = collect_world_triangles(objs)
        if len(tris) == 0:
            continue
        vmin = tris.reshape(-1, 3).min(axis=0)
        vmax = tris.reshape(-1, 3).max(axis=0)
        bbox = [round(float(v), 2) for v in (*vmin, *vmax)]
        # Use finer step for small turrets/stairs, slightly coarser for giant lawns
        span = max(vmax[0] - vmin[0], vmax[1] - vmin[1])
        step_xy = 0.16 if span < 20.0 else (0.22 if span < 50.0 else 0.30)
        step_xz = 0.22 if (vmax[2] - vmin[2]) < 30.0 else 0.28

        # For STR_SunkenLawn, extract the main grass slab + walls/hedges separately?
        # Here we extract the combined silhouette for plan and elevation, plus exact inner walls for detail.
        plan_polys = extract_silhouettes(tris, (0, 1), step=step_xy, tol=step_xy * 1.1)
        elev_polys = extract_silhouettes(tris, (0, 2), step=step_xz, tol=step_xz * 1.1)
        structures_out[sid] = {
            "zone_id": zid,
            "objects": [o.name for o in objs],
            "bbox_xyz": bbox,
            "center_xyz": [
                round(float(0.5 * (vmin[0] + vmax[0])), 2),
                round(float(0.5 * (vmin[1] + vmax[1])), 2),
                round(float(0.5 * (vmin[2] + vmax[2])), 2),
            ],
            "size_xyz": [
                round(float(vmax[0] - vmin[0]), 2),
                round(float(vmax[1] - vmin[1]), 2),
                round(float(vmax[2] - vmin[2]), 2),
            ],
            "plan_xy": plan_polys,
            "elev_xz": elev_polys,
        }

    # Auxiliary structures (walkways, plateau slab, lawn walls/hedges for plan crispness)
    aux_out = {}
    for gid, names in AUX_GROUPS.items():
        objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
        tris = collect_world_triangles(objs)
        if len(tris) == 0:
            continue
        vmin = tris.reshape(-1, 3).min(axis=0)
        vmax = tris.reshape(-1, 3).max(axis=0)
        step = 0.35 if gid == "STR_CampusPlateauSlabs" else 0.22
        aux_out[gid] = {
            "objects": names,
            "bbox_xyz": [round(float(v), 2) for v in (*vmin, *vmax)],
            "plan_xy": extract_silhouettes(tris, (0, 1), step=step, tol=step * 1.15),
        }

    # Also extract SunkenLawn walls+hedges separately so the enclosed court reads crisply
    lawn_border_objs = [
        bpy.data.objects[n]
        for n in ("STR_SunkenLawn_Walls", "STR_SunkenLawn_Hedges")
        if n in bpy.data.objects
    ]
    if lawn_border_objs:
        tris = collect_world_triangles(lawn_border_objs)
        aux_out["STR_SunkenLawn_Border"] = {
            "objects": [o.name for o in lawn_border_objs],
            "plan_xy": extract_silhouettes(tris, (0, 1), step=0.22, tol=0.25),
        }

    # Compute zone bounding boxes from actual Blender structures
    zone_bounds = {}
    for z in spec["zones"]:
        zid = z["id"]
        zs = [v["bbox_xyz"] for v in structures_out.values() if v["zone_id"] == zid]
        zone_bounds[zid] = [
            min(b[0] for b in zs),
            min(b[1] for b in zs),
            min(b[2] for b in zs),
            max(b[3] for b in zs),
            max(b[4] for b in zs),
            max(b[5] for b in zs),
        ]

    payload = {
        "source_blend": "build/castle_greybox.blend",
        "note": "Extracted directly from evaluated Blender meshes so 2D plan/elevation silhouettes match castle_greybox.blend.",
        "zone_bounds_xyz": zone_bounds,
        "terrain_south_profile_xz": extract_terrain_profile(),
        "structures": structures_out,
        "auxiliary": aux_out,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, separators=(",", ":")))
    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes, {len(structures_out)} structures)")


if __name__ == "__main__":
    main()
