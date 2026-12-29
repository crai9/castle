"""Phase 1 Automated Verification & Playability Audit Suite (Masterplan v2).

Frozen camera verification (`reference/above.png` + `reference/below.png`).
Runs inside headless Blender 5.3.1:
    /Applications/Blender.app/Contents/MacOS/Blender --background \
        build/castle_greybox.blend --python src/verify/audit_phase1.py

Produces:
    - Human-readable audit summary on stdout
    - Machine-readable JSON report at build/qa/audit_report.json

Checks:
    Gate 1: Mesh Hygiene, UE5 Readiness, 32-Structure Presence & Banned-Element Check
    Gate 2: 1:1 Playable Walkthrough Capsule, Slope & Stair Geometry Audit (27 waypoints)
    Gate 3: Interior Socket, Clear Opening, Wall Thickness & Interior_Volumes Audit (9 sockets)
    Gate 4: 2-Reference Camera & Render Completeness Audit (zero night remnants)
"""

from __future__ import annotations

import datetime
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


# ---------------------------------------------------------------------------
# Configuration & Constants (Masterplan v2 — Strict 2-Reference)
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = Path(os.environ.get("CASTLE_MASTERPLAN", REPO_ROOT / "specs" / "masterplan.json"))
RENDER_DIR = Path(os.environ.get("CASTLE_QA_DIR", REPO_ROOT / "renders" / "phase1"))
REPORT_PATH = REPO_ROOT / "build" / "qa" / "audit_report.json"

SCALE_TOL = 1e-4

# Walkthrough audit parameters
STEP_SPACING_M = 0.5
MAX_GROUND_GAP_M = 0.25
MAX_CLIFF_JUMP_M = 0.25
STAIR_MAX_STEP_JUMP_M = 0.45
MAX_WALKABLE_SLOPE_DEG = 32.0
CAPSULE_HEIGHT_M = 1.80
CAPSULE_RADIUS_M = 0.34
HEADROOM_CHECK_M = 2.20

# Stair audit parameters
STAIR_MAX_RISER_M = 0.19
STAIR_MIN_TREAD_M = 0.30
STAIR_MIN_RISER_M = 0.05

# Interior socket audit parameters
OPENING_MARGIN_M = 0.25
WALL_THICKNESS_MIN_M = 1.60
WALL_THICKNESS_MAX_M = 2.00

REQUIRED_CAMERAS = [
    "CAM_REF_ABOVE",
    "CAM_REF_BELOW",
    "CAM_ORTHO_TOP",
    "CAM_ORTHO_SOUTH",
    "CAM_PLAYER_EYE",
]

EXPECTED_RENDERS = [
    "ref_above_greybox.png",
    "ref_below_greybox.png",
    "ortho_top.png",
    "ortho_south.png",
    "overlay_above.png",
    "overlay_below.png",
    "walkthrough_strip.png",
]

# Masterplan v2 strict exclusions (zero night.png, Curved Rotunda, North Curtain Wall, or invented v1 wings)
BANNED_NAME_TOKENS = (
    "cam_ref_night",
    "light_night",
    "night_beacon",
    "z04_",
    "z05_",
    "z06_",
    "curvedrotunda",
    "curvedlibraryrotunda",
    "conicalcitadelkeep",
    "rosewindowhall",
    "domedchapterhouse",
    "citadelarchbridge",
    "eastcloisterquad",
    "northcurtainwall",
    "t6_citadel",
)


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------


def get_object_collection_names(obj: bpy.types.Object) -> list[str]:
    """Return names of all collections directly or indirectly containing obj."""
    names = [c.name for c in obj.users_collection]
    parent_map: dict[str, list[str]] = defaultdict(list)

    def _walk(col: bpy.types.Collection) -> None:
        for child in col.children:
            parent_map[child.name].append(col.name)
            _walk(child)

    _walk(bpy.context.scene.collection)
    all_names = set(names)
    queue = list(names)
    while queue:
        cur = queue.pop()
        for p in parent_map.get(cur, []):
            if p not in all_names:
                all_names.add(p)
                queue.append(p)
    return sorted(all_names)


def is_interior_volume(obj: bpy.types.Object) -> bool:
    cols = get_object_collection_names(obj)
    if "Interior_Volumes" in cols:
        return True
    name_up = obj.name.upper()
    return name_up.startswith("INT_") or "INTERIOR_VOL" in name_up


def is_human_scale_figure(obj: bpy.types.Object) -> bool:
    cols = [c.lower() for c in get_object_collection_names(obj)]
    if any("human" in c or "figure" in c or "scale_ref" in c for c in cols):
        return True
    name_lo = obj.name.lower()
    keywords = ("human", "figure", "robed", "scale_ref", "scaleref", "person", "actor")
    return any(k in name_lo for k in keywords)


def is_open_surface_exempt(obj: bpy.types.Object) -> bool:
    """Return True if object is expected to be an open terrain sheet or foliage card."""
    # Only independent, upward-facing leaf quads qualify. Keep wire edges,
    # duplicate faces and winding defects subject to the checks in gate 1.
    if obj.get("foliage_cards") and (
        obj.name.startswith("STUDY_Foliage_Leaves_") or obj.name == "STUDY_Foliage_WallIvy"
    ):
        mesh = obj.data
        return (len(mesh.vertices) == len(mesh.edges) == 4 * len(mesh.polygons)
                and all(len(p.vertices) == 4 and p.area > 0 and p.normal.z >= -1e-5
                        for p in mesh.polygons))
    # The study includes closed lanterns in its ground layer and solid
    # trees in the valley. Both would match the legacy keyword list below.
    if obj.name.startswith("STUDY_"):
        return False
    name_lo = obj.name.lower()
    cols_lo = [c.lower() for c in get_object_collection_names(obj)]
    open_keywords = (
        "terrain",
        "valley",
        "ground",
        "cliff",
        "hillside",
        "landscape",
        "grass_plane",
        "backdrop",
        "horizon",
        "water",
        "mist",
        "fog",
    )
    if any(k in name_lo for k in open_keywords) and not name_lo.startswith("str_"):
        return True
    if any("terrain" in c for c in cols_lo) and not name_lo.startswith("str_"):
        return True
    return False


def is_stair_object_name(name: str) -> bool:
    lo = name.lower()
    return "stair" in lo or "step" in lo


def find_banned_token(name: str) -> str | None:
    lo = name.lower()
    for tok in BANNED_NAME_TOKENS:
        if tok in lo:
            return tok
    return None


class SceneRaycaster:
    """World-space BVH raycaster over solid/renderable scene meshes."""

    def __init__(self, exclude_humans: bool = True) -> None:
        self.verts: list[Vector] = []
        self.polys: list[tuple[int, int, int]] = []
        self.poly_obj_name: list[str] = []
        self.poly_is_stair: list[bool] = []
        self.included_objects: list[str] = []
        self.excluded_objects: list[str] = []

        depsgraph = bpy.context.evaluated_depsgraph_get()

        for obj in bpy.context.scene.objects:
            if obj.type != "MESH":
                continue
            if is_interior_volume(obj):
                self.excluded_objects.append(f"{obj.name} (interior_volume)")
                continue
            if obj.hide_render or obj.display_type in ("WIRE", "BOUNDS"):
                self.excluded_objects.append(f"{obj.name} (non_renderable)")
                continue
            if exclude_humans and is_human_scale_figure(obj):
                self.excluded_objects.append(f"{obj.name} (human_figure)")
                continue

            eval_obj = obj.evaluated_get(depsgraph)
            mesh = eval_obj.to_mesh()
            if mesh is None or len(mesh.vertices) == 0 or len(mesh.polygons) == 0:
                if mesh is not None:
                    eval_obj.to_mesh_clear()
                continue

            mesh.calc_loop_triangles()
            mat = eval_obj.matrix_world
            base_idx = len(self.verts)
            for v in mesh.vertices:
                self.verts.append(mat @ v.co)

            stair_flag = is_stair_object_name(obj.name)
            for tri in mesh.loop_triangles:
                i0, i1, i2 = tri.vertices
                self.polys.append((base_idx + i0, base_idx + i1, base_idx + i2))
                self.poly_obj_name.append(obj.name)
                self.poly_is_stair.append(stair_flag)

            eval_obj.to_mesh_clear()
            self.included_objects.append(obj.name)

        self.bvh = BVHTree.FromPolygons(self.verts, self.polys)

    def ray_cast(
        self, origin: Vector, direction: Vector, max_dist: float
    ) -> tuple[bool, Vector | None, Vector | None, float, str | None, bool]:
        """Single ray cast returning (hit, loc, normal, dist, obj_name, is_stair)."""
        d = direction.normalized()
        loc, normal, idx, dist = self.bvh.ray_cast(origin, d, max_dist)
        if loc is None or idx is None:
            return False, None, None, max_dist, None, False
        return True, loc, normal, dist, self.poly_obj_name[idx], self.poly_is_stair[idx]

    def ray_cast_all(
        self,
        origin: Vector,
        direction: Vector,
        max_dist: float,
        eps: float = 0.005,
        max_hits: int = 32,
    ) -> list[dict[str, Any]]:
        """Multi-hit raycast stepping forward past each hit."""
        d = direction.normalized()
        hits: list[dict[str, Any]] = []
        traveled = 0.0
        cur_origin = origin.copy()

        for _ in range(max_hits):
            remaining = max_dist - traveled
            if remaining <= eps:
                break
            loc, normal, idx, dist = self.bvh.ray_cast(cur_origin, d, remaining)
            if loc is None or idx is None:
                break
            total_dist = traveled + dist
            hits.append(
                {
                    "location": loc.copy(),
                    "normal": normal.copy(),
                    "distance": total_dist,
                    "object": self.poly_obj_name[idx],
                    "is_stair": self.poly_is_stair[idx],
                }
            )
            step = max(dist + eps, eps)
            traveled += step
            cur_origin = origin + d * traveled

        return hits

    def ground_support(self, origin: Vector, hits: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Resolve a vertical edge tied with the top of a tread at the same point.

        A BVH can return either face first. The 5 mm advance in ray_cast_all
        then skips the other one. Query adjacent faces only at a vertical hit
        and require the original XY to be inside an upward triangle at that Z.
        """
        for hit in hits:
            if hit["normal"].z > 0.30:
                return hit
            if abs(hit["normal"].z) > 1e-6:
                continue
            point = hit["location"]
            best = None
            for _, normal, idx, _ in self.bvh.find_nearest_range(point, 1e-5):
                if normal.z <= 0.30 or (best and normal.z <= best["normal"].z):
                    continue
                a, b, c = (self.verts[i] for i in self.polys[idx])
                # Signed area in XY. There is no lateral snap or gap tolerance.
                edges = [
                    (q.x - p.x) * (origin.y - p.y) - (q.y - p.y) * (origin.x - p.x)
                    for p, q in ((b, c), (c, a), (a, b))
                ]
                area = sum(edges)
                if min(edges) < 0 or area <= 0:
                    continue
                z = (edges[0] * a.z + edges[1] * b.z + edges[2] * c.z) / area
                if abs(z - point.z) <= 1e-6:
                    best = dict(hit, normal=normal, object=self.poly_obj_name[idx],
                                is_stair=self.poly_is_stair[idx])
            if best:
                return best
        return None


def build_single_object_bvh(objs: list[bpy.types.Object]) -> BVHTree | None:
    verts: list[Vector] = []
    polys: list[tuple[int, int, int]] = []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in objs:
        if obj.type != "MESH":
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        mesh = eval_obj.to_mesh()
        if mesh is None or len(mesh.vertices) == 0:
            if mesh is not None:
                eval_obj.to_mesh_clear()
            continue
        mesh.calc_loop_triangles()
        mat = eval_obj.matrix_world
        base = len(verts)
        for v in mesh.vertices:
            verts.append(mat @ v.co)
        for tri in mesh.loop_triangles:
            i0, i1, i2 = tri.vertices
            polys.append((base + i0, base + i1, base + i2))
        eval_obj.to_mesh_clear()
    if not polys:
        return None
    return BVHTree.FromPolygons(verts, polys)


# ---------------------------------------------------------------------------
# Gate 1: Mesh Hygiene, UE5 Readiness & Masterplan v2 Structure Compliance
# ---------------------------------------------------------------------------


def audit_gate1_mesh_hygiene(spec: dict[str, Any]) -> dict[str, Any]:
    mesh_objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    all_scene_objects = list(bpy.context.scene.objects)

    scale_failures: list[dict[str, Any]] = []
    empty_meshes: list[str] = []
    non_manifold_solid_failures: list[dict[str, Any]] = []
    non_manifold_open_notes: list[dict[str, Any]] = []
    normal_failures: list[dict[str, Any]] = []
    negative_det_failures: list[str] = []

    # Banned element check (objects & collections)
    banned_objects: list[dict[str, str]] = []
    for o in all_scene_objects:
        tok = find_banned_token(o.name)
        if tok is not None:
            banned_objects.append({"name": o.name, "type": o.type, "matched_token": tok})

    banned_collections: list[dict[str, str]] = []
    for c in bpy.data.collections:
        tok = find_banned_token(c.name)
        if tok is not None:
            banned_collections.append({"name": c.name, "matched_token": tok})

    total_verts = 0
    total_tris = 0
    total_non_manifold_edges_solid = 0
    total_non_manifold_edges_all = 0

    for obj in sorted(mesh_objects, key=lambda o: o.name):
        # 1a. Applied scale (1,1,1) ±1e-4 (local & world)
        local_err = max(abs(s - 1.0) for s in obj.scale)
        world_scale = obj.matrix_world.to_scale()
        world_err = max(abs(s - 1.0) for s in world_scale)
        if local_err > SCALE_TOL or world_err > SCALE_TOL:
            scale_failures.append(
                {
                    "object": obj.name,
                    "local_scale": [round(float(x), 6) for x in obj.scale],
                    "world_scale": [round(float(x), 6) for x in world_scale],
                }
            )

        if obj.matrix_world.determinant() < 0:
            negative_det_failures.append(obj.name)

        # 1b. Non-empty geometry
        mesh = obj.data
        if mesh is None or len(mesh.vertices) == 0 or len(mesh.polygons) == 0:
            empty_meshes.append(obj.name)
            continue

        total_verts += len(mesh.vertices)
        mesh.calc_loop_triangles()
        total_tris += len(mesh.loop_triangles)

        # 1c. Manifold & winding check via bmesh
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()

        wire_edges = 0
        boundary_edges = 0
        over_shared_edges = 0
        inconsistent_winding_edges = 0

        for e in bm.edges:
            n_faces = len(e.link_faces)
            if n_faces == 0:
                wire_edges += 1
            elif n_faces == 1:
                boundary_edges += 1
            elif n_faces > 2:
                over_shared_edges += 1
            elif not e.is_contiguous:
                inconsistent_winding_edges += 1

        nm_total = wire_edges + boundary_edges + over_shared_edges + inconsistent_winding_edges
        total_non_manifold_edges_all += nm_total

        open_exempt = is_open_surface_exempt(obj)
        if not open_exempt:
            total_non_manifold_edges_solid += nm_total
            if nm_total > 0:
                non_manifold_solid_failures.append(
                    {
                        "object": obj.name,
                        "non_manifold_total": nm_total,
                        "wire_edges": wire_edges,
                        "boundary_edges": boundary_edges,
                        "over_shared_edges": over_shared_edges,
                        "inconsistent_winding_edges": inconsistent_winding_edges,
                        "collections": [c.name for c in obj.users_collection],
                    }
                )
        else:
            bad_open = wire_edges + over_shared_edges + inconsistent_winding_edges
            if bad_open > 0:
                non_manifold_solid_failures.append(
                    {
                        "object": obj.name,
                        "non_manifold_total": bad_open,
                        "wire_edges": wire_edges,
                        "boundary_edges": boundary_edges,
                        "over_shared_edges": over_shared_edges,
                        "inconsistent_winding_edges": inconsistent_winding_edges,
                        "note": "open_surface_topology_defect",
                    }
                )
            elif boundary_edges > 0:
                non_manifold_open_notes.append(
                    {"object": obj.name, "boundary_edges": boundary_edges}
                )

        # 1d. Outward face normal sanity (per connected face island on closed shells)
        if nm_total == 0:
            visited: set[int] = set()
            inverted_islands = 0
            total_islands = 0
            total_signed_vol = 0.0

            bm_tri = bm.copy()
            bmesh.ops.triangulate(bm_tri, faces=bm_tri.faces[:])
            bm_tri.faces.ensure_lookup_table()
            bm_tri.verts.ensure_lookup_table()

            face_indices = {f: i for i, f in enumerate(bm_tri.faces)}
            for i, f in enumerate(bm_tri.faces):
                if i in visited:
                    continue
                total_islands += 1
                stack = [f]
                visited.add(i)
                island_faces = []
                while stack:
                    cur = stack.pop()
                    island_faces.append(cur)
                    for edge in cur.edges:
                        for nf in edge.link_faces:
                            ni = face_indices[nf]
                            if ni not in visited:
                                visited.add(ni)
                                stack.append(nf)
                # Shift by a local anchor to avoid float cancellation on small distant islands.
                ref = island_faces[0].verts[0].co
                island_vol = 0.0
                for cur in island_faces:
                    v0, v1, v2 = (v.co - ref for v in cur.verts)
                    island_vol += float(v0.dot(v1.cross(v2))) / 6.0
                total_signed_vol += island_vol
                if island_vol < -1e-4:
                    inverted_islands += 1

            bm_tri.free()
            if inverted_islands > 0:
                normal_failures.append(
                    {
                        "object": obj.name,
                        "reason": "inverted_closed_shell_normals",
                        "inverted_islands": inverted_islands,
                        "total_islands": total_islands,
                        "total_signed_volume": round(total_signed_vol, 4),
                    }
                )
        elif open_exempt and boundary_edges > 0:
            avg_nz = sum(
                float((obj.matrix_world.to_3x3() @ f.normal).normalized().z)
                for f in bm.faces
            ) / max(len(bm.faces), 1)
            if avg_nz < 0.0:
                normal_failures.append(
                    {
                        "object": obj.name,
                        "reason": "downward_facing_terrain_sheet",
                        "avg_normal_z": round(avg_nz, 4),
                    }
                )

        bm.free()

    # 1e. Zone collection organization (spec-driven for v2: Z01, Z02, Z03 + Interior_Volumes)
    required_collections = [z["id"] for z in spec.get("zones", [])] + ["Interior_Volumes"]
    all_collections = {c.name: len(c.all_objects) for c in bpy.data.collections}
    missing_collections = [c for c in required_collections if c not in all_collections]
    empty_required_collections = [
        c for c in required_collections if c in all_collections and all_collections[c] == 0
    ]

    # Loose mesh objects sitting directly in root Scene Collection
    root_loose_meshes = [
        o.name for o in bpy.context.scene.collection.objects if o.type == "MESH"
    ]

    # Interior volumes renderability check
    iv_col = bpy.data.collections.get("Interior_Volumes")
    renderable_interior_volumes: list[str] = []
    if iv_col is not None:
        for o in iv_col.all_objects:
            if o.type == "MESH" and not o.hide_render:
                renderable_interior_volumes.append(o.name)

    # 1f. Masterplan v2 structure presence check (all 32 spec structures represented)
    mesh_names_lo = [o.name.lower() for o in mesh_objects]
    expected_structure_ids = [
        s["id"] for z in spec.get("zones", []) for s in z.get("structures", [])
    ]
    missing_structures: list[str] = []
    for sid in expected_structure_ids:
        sid_lo = sid.lower()
        if not any(
            mn == sid_lo or mn.startswith(sid_lo + "_") or mn.startswith(sid_lo + ".")
            for mn in mesh_names_lo
        ):
            missing_structures.append(sid)

    passed = (
        len(mesh_objects) > 0
        and len(scale_failures) == 0
        and len(negative_det_failures) == 0
        and len(empty_meshes) == 0
        and len(non_manifold_solid_failures) == 0
        and len(normal_failures) == 0
        and len(missing_collections) == 0
        and len(empty_required_collections) == 0
        and len(root_loose_meshes) == 0
        and len(banned_objects) == 0
        and len(banned_collections) == 0
        and len(missing_structures) == 0
    )

    return {
        "passed": passed,
        "mesh_object_count": len(mesh_objects),
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "scale_failures_count": len(scale_failures),
        "scale_failures": scale_failures[:30],
        "negative_determinant_objects": negative_det_failures,
        "empty_meshes": empty_meshes,
        "non_manifold_solid_edges_total": total_non_manifold_edges_solid,
        "non_manifold_all_edges_total": total_non_manifold_edges_all,
        "non_manifold_solid_failures_count": len(non_manifold_solid_failures),
        "non_manifold_solid_failures": non_manifold_solid_failures[:30],
        "non_manifold_open_surface_notes": non_manifold_open_notes[:20],
        "normal_failures_count": len(normal_failures),
        "normal_failures": normal_failures[:30],
        "required_collections": required_collections,
        "collections_found": all_collections,
        "missing_required_collections": missing_collections,
        "empty_required_collections": empty_required_collections,
        "root_loose_meshes": root_loose_meshes,
        "renderable_interior_volumes_warning": renderable_interior_volumes,
        "expected_structures_count": len(expected_structure_ids),
        "missing_structures": missing_structures,
        "banned_objects": banned_objects,
        "banned_collections": banned_collections,
    }


# ---------------------------------------------------------------------------
# Gate 2: 1:1 Playable Walkthrough Capsule, Slope & Stair Geometry Audit
# ---------------------------------------------------------------------------


def audit_stair_geometry(spec: dict[str, Any]) -> dict[str, Any]:
    """Audit all staircase structures (GrandStaircase, CourtyardStairs, SunkenLawnLeftSteps)."""
    struct_specs: dict[str, dict[str, Any]] = {}
    for z in spec.get("zones", []):
        for s in z.get("structures", []):
            if s.get("roof_type") == "staircase" or s["id"] in {
                "STR_GrandStaircase",
                "STR_CourtyardStairs",
                "STR_SunkenLawnLeftSteps",
            }:
                struct_specs[s["id"]] = s

    results: dict[str, Any] = {}
    all_passed = True

    for sid in sorted(struct_specs.keys()):
        s_spec = struct_specs[sid]

        # Match exact stair object or step sub-meshes, excluding pure balustrades
        matched_objs = [
            o
            for o in bpy.context.scene.objects
            if o.type == "MESH"
            and (
                o.name == sid
                or o.name.startswith(sid + "_")
                or o.name.startswith(sid + ".")
                or sid.lower() in o.name.lower()
            )
            and not is_interior_volume(o)
        ]

        if not matched_objs:
            results[sid] = {"passed": False, "error": "mesh_object_not_found"}
            all_passed = False
            continue

        bvh = build_single_object_bvh(matched_objs)
        if bvh is None:
            results[sid] = {"passed": False, "error": "empty_stair_bvh"}
            all_passed = False
            continue

        cx, cy = s_spec["center_xy"]
        sx, sy = s_spec["size_xy"]
        base_z = float(s_spec["base_z"])
        eave_z = float(s_spec["eave_z"])
        expected_rise = eave_z - base_z

        along_x = s_spec.get("architectural_features", {}).get("ascent_axis") == "X"
        if along_x:
            cx,cy,sx,sy = cy,cx,sy,sx
        y_start = cy - sy * 0.5 - 0.5
        y_end = cy + sy * 0.5 + 0.5
        dy_scan = 0.01
        n_scan = int(round((y_end - y_start) / dy_scan)) + 1

        profile: list[tuple[float, float]] = []
        down = Vector((0.0, 0.0, -1.0))
        z_cast = eave_z + 2.0
        for i in range(n_scan):
            y = y_start + i * dy_scan
            loc, normal, idx, dist = bvh.ray_cast(
                Vector((y,cx,z_cast) if along_x else (cx,y,z_cast)), down, expected_rise + 4.0
            )
            if loc is not None and normal is not None and normal.z > 0.7:
                profile.append((y, float(loc.z)))

        if len(profile) < 20:
            results[sid] = {
                "passed": False,
                "matched_objects": [o.name for o in matched_objs],
                "error": f"insufficient_horizontal_stair_hits ({len(profile)})",
            }
            all_passed = False
            continue

        plateaus: list[dict[str, float]] = []
        cur_y0, cur_z = profile[0]
        cur_y1 = cur_y0
        cur_z_sum = cur_z
        cur_count = 1

        for y, z in profile[1:]:
            if abs(z - (cur_z_sum / cur_count)) <= 0.006 and (y - cur_y1) <= 0.05:
                cur_y1 = y
                cur_z_sum += z
                cur_count += 1
            else:
                plateaus.append(
                    {
                        "y_start": cur_y0,
                        "y_end": cur_y1,
                        "depth": cur_y1 - cur_y0 + dy_scan,
                        "z": cur_z_sum / cur_count,
                    }
                )
                cur_y0 = y
                cur_y1 = y
                cur_z_sum = z
                cur_count = 1

        plateaus.append(
            {
                "y_start": cur_y0,
                "y_end": cur_y1,
                "depth": cur_y1 - cur_y0 + dy_scan,
                "z": cur_z_sum / cur_count,
            }
        )

        valid_plateaus = [p for p in plateaus if p["depth"] >= 0.05]

        risers: list[float] = []
        treads: list[float] = []
        landings: list[float] = []

        for idx_p in range(len(valid_plateaus)):
            p = valid_plateaus[idx_p]
            if idx_p > 0:
                dz = p["z"] - valid_plateaus[idx_p - 1]["z"]
                if dz > 0.02:
                    risers.append(dz)
            if p["depth"] > 1.0:
                landings.append(p["depth"])
            else:
                if 0 < idx_p < len(valid_plateaus) - 1 or p["depth"] >= 0.20:
                    treads.append(p["depth"])

        if not risers or not treads:
            results[sid] = {
                "passed": False,
                "matched_objects": [o.name for o in matched_objs],
                "error": "no_discrete_steps_detected (possible smooth ramp)",
                "plateau_count": len(valid_plateaus),
            }
            all_passed = False
            continue

        min_riser = min(risers)
        max_riser = max(risers)
        avg_riser = sum(risers) / len(risers)
        min_tread = min(treads)
        max_tread = max(treads)
        avg_tread = sum(treads) / len(treads)
        measured_total_rise = valid_plateaus[-1]["z"] - valid_plateaus[0]["z"]

        riser_ok = max_riser <= STAIR_MAX_RISER_M and min_riser >= STAIR_MIN_RISER_M
        tread_ok = min_tread >= STAIR_MIN_TREAD_M
        rise_ok = abs(measured_total_rise - expected_rise) <= 0.015
        expected_count = s_spec["architectural_features"]["riser_count"]
        rise_ok = rise_ok and len(risers)==expected_count

        stair_pass = riser_ok and tread_ok and rise_ok
        if not stair_pass:
            all_passed = False

        results[sid] = {
            "passed": stair_pass,
            "matched_objects": [o.name for o in matched_objs],
            "riser_count": len(risers),
            "tread_count": len(treads),
            "landing_count": len(landings),
            "landing_depths_m": [round(x, 3) for x in landings],
            "min_riser_m": round(min_riser, 4),
            "max_riser_m": round(max_riser, 4),
            "avg_riser_m": round(avg_riser, 4),
            "min_tread_m": round(min_tread, 4),
            "max_tread_m": round(max_tread, 4),
            "avg_tread_m": round(avg_tread, 4),
            "expected_total_rise_m": round(expected_rise, 3),
            "measured_total_rise_m": round(measured_total_rise, 3),
            "riser_ok": riser_ok,
            "tread_ok": tread_ok,
            "total_rise_ok": rise_ok,
        }

    return {"passed": all_passed, "details": results}


def audit_gate2_walkthrough(spec: dict[str, Any], rc: SceneRaycaster) -> dict[str, Any]:
    waypoints = spec.get("playable_walkthrough_path", [])
    if len(waypoints) < 2:
        return {"passed": False, "error": "missing_playable_walkthrough_path"}

    down = Vector((0.0, 0.0, -1.0))
    up = Vector((0.0, 0.0, 1.0))

    ground_gaps: list[dict[str, Any]] = []
    cliff_jumps: list[dict[str, Any]] = []
    slope_violations: list[dict[str, Any]] = []
    headroom_violations: list[dict[str, Any]] = []
    lateral_violations: list[dict[str, Any]] = []
    waypoint_ground_report: list[dict[str, Any]] = []

    samples_checked = 0
    prev_hit_z: float | None = None
    prev_xy: tuple[float, float] | None = None
    prev_is_stair: bool = False

    lateral_dirs = [
        Vector((math.cos(a), math.sin(a), 0.0))
        for a in [i * (math.pi / 4.0) for i in range(8)]
    ]
    headroom_offsets = [
        Vector((0.0, 0.0, 0.0)),
        Vector((CAPSULE_RADIUS_M, 0.0, 0.0)),
        Vector((-CAPSULE_RADIUS_M, 0.0, 0.0)),
        Vector((0.0, CAPSULE_RADIUS_M, 0.0)),
        Vector((0.0, -CAPSULE_RADIUS_M, 0.0)),
    ]

    # Masterplan v2 includes all 15 explicit walkable waypoints verbatim (WP14 rounds Great Hall SW corner)
    for seg_idx in range(len(waypoints) - 1):
        wp_a = waypoints[seg_idx]
        wp_b = waypoints[seg_idx + 1]
        p_a = Vector(wp_a["xyz"])
        p_b = Vector(wp_b["xyz"])
        seg_label = f"{wp_a['label']}->{wp_b['label']}"

        seg_vec = p_b - p_a
        seg_len = seg_vec.length
        n_steps = max(1, int(math.ceil(seg_len / STEP_SPACING_M)))
        seg_dir_xy = Vector((seg_vec.x, seg_vec.y, 0.0))
        if seg_dir_xy.length > 1e-6:
            seg_dir_xy.normalize()
        seg_right_xy = Vector((seg_dir_xy.y, -seg_dir_xy.x, 0.0))

        start_step = 0 if seg_idx == 0 else 1
        prev_sample_ground: Vector | None = None

        for step in range(start_step, n_steps + 1):
            t = step / n_steps
            p = p_a.lerp(p_b, t)
            samples_checked += 1

            # --- 2a. Downward ground support raycast ---
            cast_origin = Vector((p.x, p.y, p.z + 1.60))
            hits = rc.ray_cast_all(cast_origin, down, max_dist=5.60)
            ground_hit = rc.ground_support(cast_origin, hits)

            if ground_hit is None:
                ground_gaps.append(
                    {
                        "segment": seg_label,
                        "xyz_expected": [round(float(c), 3) for c in p],
                        "reason": "no_walkable_ground_within_range",
                    }
                )
                prev_hit_z = None
                prev_xy = None
                prev_sample_ground = None
                continue

            gz = float(ground_hit["location"].z)
            g_obj = ground_hit["object"]
            g_is_stair = bool(ground_hit["is_stair"])

            if step == 0:
                waypoint_ground_report.append(
                    {
                        "waypoint": wp_a["label"],
                        "expected_z": round(float(p_a.z), 3),
                        "actual_z": round(gz, 3),
                        "delta_z": round(gz - float(p_a.z), 3),
                        "surface": g_obj,
                    }
                )
            if step == n_steps:
                waypoint_ground_report.append(
                    {
                        "waypoint": wp_b["label"],
                        "expected_z": round(float(p_b.z), 3),
                        "actual_z": round(gz, 3),
                        "delta_z": round(gz - float(p_b.z), 3),
                        "surface": g_obj,
                    }
                )

            if prev_hit_z is not None and prev_xy is not None:
                dz = abs(gz - prev_hit_z)
                dxy = math.hypot(p.x - prev_xy[0], p.y - prev_xy[1])
                on_stairs = g_is_stair or prev_is_stair
                jump_limit = STAIR_MAX_STEP_JUMP_M if on_stairs else MAX_CLIFF_JUMP_M
                if dz > jump_limit:
                    cliff_jumps.append(
                        {
                            "segment": seg_label,
                            "xyz": [round(float(p.x), 3), round(float(p.y), 3), round(gz, 3)],
                            "prev_z": round(prev_hit_z, 3),
                            "delta_z": round(dz, 3),
                            "limit_m": jump_limit,
                            "surface": g_obj,
                            "on_stairs": on_stairs,
                        }
                    )
                if not on_stairs and dxy > 0.10:
                    slope_deg = math.degrees(math.atan2(dz, dxy))
                    if slope_deg > MAX_WALKABLE_SLOPE_DEG:
                        slope_violations.append(
                            {
                                "segment": seg_label,
                                "xyz": [round(float(p.x), 3), round(float(p.y), 3), round(gz, 3)],
                                "slope_deg": round(slope_deg, 2),
                                "limit_deg": MAX_WALKABLE_SLOPE_DEG,
                                "surface": g_obj,
                            }
                        )

            # --- 2b. Headroom raycasts up to 2.20m ---
            for off in headroom_offsets:
                ox, oy = float(off.x), float(off.y)
                ray_z_start = gz + 0.20
                if (ox != 0.0 or oy != 0.0) and g_is_stair:
                    loc_hit, loc_pt, loc_n, _, _, loc_stair = rc.ray_cast(
                        Vector((p.x + ox, p.y + oy, gz + 0.50)), down, 0.70
                    )
                    if loc_hit and loc_pt is not None and loc_stair and loc_n.z > 0.7:
                        ray_z_start = max(ray_z_start, float(loc_pt.z) + 0.10)
                h_origin = Vector((p.x + ox, p.y + oy, ray_z_start))
                h_max_dist = (gz + HEADROOM_CHECK_M) - ray_z_start
                if h_max_dist <= 0.05:
                    continue
                hit, h_loc, h_norm, h_dist, h_obj, _ = rc.ray_cast(
                    h_origin, up, h_max_dist
                )
                if hit and h_loc is not None:
                    clearance = float(h_loc.z) - gz
                    headroom_violations.append(
                        {
                            "segment": seg_label,
                            "xyz": [round(float(p.x), 3), round(float(p.y), 3), round(gz, 3)],
                            "clearance_m": round(clearance, 3),
                            "required_m": HEADROOM_CHECK_M,
                            "hit_object": h_obj,
                        }
                    )
                    break

            # --- 2c. Lateral capsule clearance (R=0.34m, H=1.80m) ---
            sample_lateral_hit = None
            for z_off in (0.45, 1.05, 1.65):
                c_origin = Vector((p.x, p.y, gz + z_off))
                for ldir in lateral_dirs:
                    hit, l_loc, _, l_dist, l_obj, _ = rc.ray_cast(
                        c_origin, ldir, CAPSULE_RADIUS_M
                    )
                    if hit and l_loc is not None:
                        sample_lateral_hit = {
                            "segment": seg_label,
                            "xyz": [round(float(p.x), 3), round(float(p.y), 3), round(gz, 3)],
                            "check_z": round(gz + z_off, 3),
                            "hit_dist_m": round(float(l_dist), 3),
                            "required_radius_m": CAPSULE_RADIUS_M,
                            "hit_object": l_obj,
                            "check_type": "radial",
                        }
                        break
                if sample_lateral_hit is not None:
                    break

            if sample_lateral_hit is None and prev_sample_ground is not None:
                delta_3d = Vector((p.x, p.y, gz)) - prev_sample_ground
                sweep_len = delta_3d.length
                if sweep_len > 1e-4:
                    sweep_dir = delta_3d.normalized()
                    for z_off in (0.55, 1.15, 1.65):
                        for lat_off in (0.0, -0.28, 0.28):
                            s_orig = (
                                prev_sample_ground
                                + Vector((0.0, 0.0, z_off))
                                + seg_right_xy * lat_off
                            )
                            hit, s_loc, _, s_dist, s_obj, _ = rc.ray_cast(
                                s_orig, sweep_dir, sweep_len
                            )
                            if hit and s_loc is not None:
                                sample_lateral_hit = {
                                    "segment": seg_label,
                                    "xyz": [
                                        round(float(s_loc.x), 3),
                                        round(float(s_loc.y), 3),
                                        round(float(s_loc.z), 3),
                                    ],
                                    "hit_dist_m": round(float(s_dist), 3),
                                    "hit_object": s_obj,
                                    "check_type": "forward_sweep",
                                }
                                break
                        if sample_lateral_hit is not None:
                            break

            if sample_lateral_hit is not None:
                lateral_violations.append(sample_lateral_hit)

            prev_hit_z = gz
            prev_xy = (float(p.x), float(p.y))
            prev_is_stair = g_is_stair
            prev_sample_ground = Vector((p.x, p.y, gz))

    stair_audit = audit_stair_geometry(spec)
    waypoint_z_warnings = [
        w for w in waypoint_ground_report if abs(w["delta_z"]) > 0.60
    ]

    passed = (
        len(ground_gaps) == 0
        and len(cliff_jumps) == 0
        and len(slope_violations) == 0
        and len(headroom_violations) == 0
        and len(lateral_violations) == 0
        and stair_audit["passed"]
        and not waypoint_z_warnings
    )

    return {
        "passed": passed,
        "waypoints_checked": len(waypoints),
        "samples_checked": samples_checked,
        "step_spacing_m": STEP_SPACING_M,
        "ground_gaps_count": len(ground_gaps),
        "ground_gaps": ground_gaps[:30],
        "cliff_jumps_count": len(cliff_jumps),
        "cliff_jumps": cliff_jumps[:30],
        "slope_violations_count": len(slope_violations),
        "slope_violations": slope_violations[:30],
        "headroom_violations_count": len(headroom_violations),
        "headroom_violations": headroom_violations[:30],
        "lateral_violations_count": len(lateral_violations),
        "lateral_violations": lateral_violations[:30],
        "waypoint_ground_alignment": waypoint_ground_report,
        "waypoint_z_warnings": waypoint_z_warnings,
        "stairs": stair_audit,
    }


# ---------------------------------------------------------------------------
# Gate 3: Interior Socket & Wall Thickness Audit
# ---------------------------------------------------------------------------


def measure_wall_thickness_at_point(
    rc: SceneRaycaster, point: Vector, normal: Vector, probe_half_span: float = 4.5
) -> dict[str, Any]:
    """Cast a multi-hit ray through a wall along -normal and measure solid thickness."""
    start = point + normal * probe_half_span
    hits = rc.ray_cast_all(start, -normal, max_dist=probe_half_span * 2.0)

    spans: list[dict[str, Any]] = []
    depth = 0
    entry_hit = None
    for h in hits:
        dot = float(h["normal"].dot(normal))
        if dot > 0.25:
            if depth == 0:
                entry_hit = h
            depth += 1
        elif dot < -0.25 and depth > 0:
            depth -= 1
            if depth == 0 and entry_hit is not None:
                thickness = h["distance"] - entry_hit["distance"]
                mid_dist = 0.5 * (entry_hit["distance"] + h["distance"])
                offset_from_socket = abs(mid_dist - probe_half_span)
                spans.append(
                    {
                        "thickness_m": round(float(thickness), 3),
                        "offset_from_socket_m": round(float(offset_from_socket), 3),
                        "entry_obj": entry_hit["object"],
                        "exit_obj": h["object"],
                    }
                )
                entry_hit = None

    if not spans:
        return {"found": False, "thickness_m": None, "hits_count": len(hits)}

    best = min(spans, key=lambda s: s["offset_from_socket_m"])
    return {"found": True, **best, "all_spans": spans}


def audit_gate3_interior_sockets(
    spec: dict[str, Any], rc: SceneRaycaster
) -> dict[str, Any]:
    sockets = spec.get("interior_sockets", [])
    iv_col = bpy.data.collections.get("Interior_Volumes")
    iv_objects = (
        {o.name: o for o in iv_col.all_objects if o.type == "MESH"}
        if iv_col is not None
        else {}
    )

    socket_reports: list[dict[str, Any]] = []
    all_passed = True

    for sock in sockets:
        sid = sock["id"]
        pos = Vector(sock["position_xyz"])
        n_xy = Vector((sock["normal_xy"][0], sock["normal_xy"][1], 0.0)).normalized()
        tangent = Vector((-n_xy.y, n_xy.x, 0.0))
        req_w, req_h = float(sock["opening_wh_m"][0]), float(sock["opening_wh_m"][1])
        req_t = float(sock["wall_thickness_m"])
        floor_z = float(sock["floor_z_m"])
        vol_id = sock["interior_volume_id"]

        probe_front = 1.1
        probe_back = req_t + 1.5
        probe_len = probe_front + probe_back

        def _is_clear_ray(u_off: float, z_above_floor: float) -> tuple[bool, str | None]:
            orig = pos + tangent * u_off + Vector((0.0, 0.0, z_above_floor)) + n_xy * probe_front
            hit, loc, _, dist, obj_name, _ = rc.ray_cast(orig, -n_xy, probe_len)
            if hit:
                return False, obj_name
            return True, None

        center_mid_clear, center_mid_blocker = _is_clear_ray(0.0, min(1.5, req_h * 0.5))
        center_upper_clear, center_upper_blocker = _is_clear_ray(0.0, req_h * 0.5)

        scan_step = 0.10
        z_width_probe = min(1.2, req_h * 0.4)
        left_clear = 0.0
        for i in range(1, int((req_w * 0.75 + 1.0) / scan_step) + 1):
            u = -i * scan_step
            ok, _ = _is_clear_ray(u, z_width_probe)
            if ok:
                left_clear = abs(u)
            else:
                break
        right_clear = 0.0
        for i in range(1, int((req_w * 0.75 + 1.0) / scan_step) + 1):
            u = i * scan_step
            ok, _ = _is_clear_ray(u, z_width_probe)
            if ok:
                right_clear = abs(u)
            else:
                break
        measured_width = (left_clear + right_clear) if center_mid_clear else 0.0

        measured_height = 0.0
        for i in range(1, int((req_h + 1.5) / scan_step) + 1):
            zh = i * scan_step
            ok, _ = _is_clear_ray(0.0, zh)
            if ok:
                measured_height = zh
            else:
                break

        core_w = min(req_w - 0.30, max(1.40, req_w * 0.6))
        core_h = min(req_h - 0.30, 2.60)
        core_blocked_by: list[str] = []
        for u in (-core_w * 0.5, 0.0, core_w * 0.5):
            for zh in (0.4, 1.3, core_h):
                ok, blk = _is_clear_ray(u, zh)
                if not ok and blk is not None:
                    core_blocked_by.append(blk)

        opening_ok = (
            center_mid_clear
            and center_upper_clear
            and measured_width >= (req_w - OPENING_MARGIN_M)
            and measured_height >= (req_h - OPENING_MARGIN_M)
            and len(core_blocked_by) == 0
        )

        jamb_u = req_w * 0.5 + 0.65
        jamb_z = min(1.5, req_h * 0.5)
        lintel_z = req_h + 0.75

        probes = {
            "left_jamb": measure_wall_thickness_at_point(
                rc, pos - tangent * jamb_u + Vector((0.0, 0.0, jamb_z)), n_xy
            ),
            "right_jamb": measure_wall_thickness_at_point(
                rc, pos + tangent * jamb_u + Vector((0.0, 0.0, jamb_z)), n_xy
            ),
            "above_lintel": measure_wall_thickness_at_point(
                rc, pos + Vector((0.0, 0.0, lintel_z)), n_xy
            ),
        }

        if sid == "SOCK_RoundGrandTower_Base":
            tower = next(s for zone in spec["zones"] for s in zone["structures"]
                         if s["id"]=="STR_RoundGrandTower")
            # Measure radial thickness outside the splayed door reveal. A ray
            # parallel to the doorway axis measures a chord through this shell.
            for side,sign in (("left_jamb",-1),("right_jamb",1)):
                ang = math.radians(270+sign*38)
                outward = Vector((math.cos(ang),math.sin(ang),0))
                point = Vector((*tower["center_xy"],floor_z+jamb_z))+outward*tower["radius"]
                probes[side] = measure_wall_thickness_at_point(rc,point,outward)
        all_measured = [v["thickness_m"] for v in probes.values() if v["found"]]
        valid_thicknesses = [t for t in all_measured if WALL_THICKNESS_MIN_M <= t <= WALL_THICKNESS_MAX_M]
        wall_thickness_ok = (len(valid_thicknesses)==len(probes)
                             and any(abs(t-req_t)<=.005 for t in valid_thicknesses))

        matched_vol_obj = iv_objects.get(vol_id)
        if matched_vol_obj is None:
            for k, v in iv_objects.items():
                if k.startswith(vol_id) or vol_id in k:
                    matched_vol_obj = v
                    break

        vol_info: dict[str, Any] = {"expected_id": vol_id, "found": False}
        vol_ok = False
        if matched_vol_obj is not None:
            bbox_world = [
                matched_vol_obj.matrix_world @ Vector(corner)
                for corner in matched_vol_obj.bound_box
            ]
            min_v = Vector(
                (
                    min(c.x for c in bbox_world),
                    min(c.y for c in bbox_world),
                    min(c.z for c in bbox_world),
                )
            )
            max_v = Vector(
                (
                    max(c.x for c in bbox_world),
                    max(c.y for c in bbox_world),
                    max(c.z for c in bbox_world),
                )
            )
            size_v = max_v - min_v
            clamped = Vector(
                (
                    max(min_v.x, min(pos.x, max_v.x)),
                    max(min_v.y, min(pos.y, max_v.y)),
                    max(min_v.z, min(pos.z, max_v.z)),
                )
            )
            dist_to_socket = (clamped - pos).length
            floor_delta = abs(min_v.z - floor_z)
            vol_ok = (
                size_v.x > 0.5
                and size_v.y > 0.5
                and size_v.z > 1.5
                and dist_to_socket <= 15.0
                and floor_delta <= 3.0
            )
            vol_info = {
                "expected_id": vol_id,
                "matched_object": matched_vol_obj.name,
                "found": True,
                "size_xyz": [round(float(x), 2) for x in size_v],
                "min_z": round(float(min_v.z), 2),
                "dist_to_socket_m": round(float(dist_to_socket), 2),
                "floor_delta_m": round(float(floor_delta), 2),
                "hide_render": bool(matched_vol_obj.hide_render),
            }

        sock_pass = opening_ok and wall_thickness_ok and vol_ok
        if not sock_pass:
            all_passed = False

        socket_reports.append(
            {
                "id": sid,
                "passed": sock_pass,
                "opening_ok": opening_ok,
                "wall_thickness_ok": wall_thickness_ok,
                "interior_volume_ok": vol_ok,
                "required_wh_m": [req_w, req_h],
                "measured_wh_m": [round(measured_width, 2), round(measured_height, 2)],
                "center_clear": center_mid_clear and center_upper_clear,
                "center_blocker": center_mid_blocker or center_upper_blocker,
                "core_blocked_by": sorted(set(core_blocked_by)),
                "required_wall_thickness_m": req_t,
                "valid_wall_thicknesses_m": valid_thicknesses,
                "all_measured_thicknesses_m": all_measured,
                "wall_probes": {
                    k: {"found": v.get("found"), "thickness_m": v.get("thickness_m")}
                    for k, v in probes.items()
                },
                "interior_volume": vol_info,
            }
        )

    return {
        "passed": all_passed,
        "sockets_checked": len(sockets),
        "sockets_passed": sum(1 for s in socket_reports if s["passed"]),
        "interior_volumes_collection_present": iv_col is not None,
        "interior_volumes_count": len(iv_objects),
        "sockets": socket_reports,
    }


# ---------------------------------------------------------------------------
# Gate 4: 2-Reference Camera & Render Completeness Audit
# ---------------------------------------------------------------------------


def audit_gate4_cameras_and_renders(spec: dict[str, Any]) -> dict[str, Any]:
    ref_cam_specs = {c["id"]: c for c in spec.get("reference_cameras", [])}
    camera_details: dict[str, Any] = {}
    missing_cameras: list[str] = []
    cam_issues: list[str] = []

    for cam_name in REQUIRED_CAMERAS:
        obj = bpy.data.objects.get(cam_name)
        if obj is None or obj.type != "CAMERA":
            missing_cameras.append(cam_name)
            camera_details[cam_name] = {"exists": False}
            continue

        cam_data = obj.data
        info: dict[str, Any] = {
            "exists": True,
            "type": cam_data.type,
            "location": [round(float(x), 3) for x in obj.location],
            "lens_mm": round(float(cam_data.lens), 2) if cam_data.type == "PERSP" else None,
            "ortho_scale": round(float(cam_data.ortho_scale), 2)
            if cam_data.type == "ORTHO"
            else None,
            "clip_start": round(float(cam_data.clip_start), 3),
            "clip_end": round(float(cam_data.clip_end), 1),
        }

        if cam_name in ("CAM_ORTHO_TOP", "CAM_ORTHO_SOUTH") and cam_data.type != "ORTHO":
            cam_issues.append(f"{cam_name}: expected ORTHO camera, got {cam_data.type}")

        if cam_name in ref_cam_specs:
            rc_spec = ref_cam_specs[cam_name]
            spec_loc = Vector(rc_spec["location_xyz"])
            loc_diff = (obj.location - spec_loc).length
            lens_diff = abs(float(cam_data.lens) - float(rc_spec["lens_mm"]))
            expected = (Vector(rc_spec["target_xyz"])-spec_loc).to_track_quat("-Z","Y")
            rotation_error = expected.rotation_difference(obj.matrix_world.to_quaternion()).angle
            info["rotation_error_rad"] = round(rotation_error,6)
            if (loc_diff > .0001 or lens_diff > .0001 or rotation_error > .0001
                    or abs(cam_data.sensor_width-rc_spec["sensor_width_mm"]) > .0001
                    or cam_data.type != "PERSP" or cam_data.sensor_fit != "AUTO"
                    or cam_data.shift_x or cam_data.shift_y
                    or not all(obj.lock_location) or not all(obj.lock_rotation)):
                cam_issues.append(f"{cam_name} differs from its frozen projection")
            info["spec_location_diff_m"] = round(float(loc_diff), 3)
            info["spec_lens_diff_mm"] = round(float(lens_diff), 2)

        camera_details[cam_name] = info

    scene = bpy.context.scene
    player = bpy.data.objects.get("CAM_PLAYER_EYE")
    original_frame = scene.frame_current
    eye_errors = []
    if player:
        for i, wp in enumerate(spec["playable_walkthrough_path"],1):
            scene.frame_set(i)
            eye_errors.append((player.matrix_world.translation-Vector(wp["xyz"])-Vector((0,0,1.65))).length)
        scene.frame_set(original_frame)
        camera_details["CAM_PLAYER_EYE"]["max_waypoint_eye_error_m"] = max(eye_errors)
        if max(eye_errors)>.001:
            cam_issues.append("Eye-level camera misses a walkthrough stop")
    if scene.render.pixel_aspect_x != scene.render.pixel_aspect_y or scene.render.resolution_percentage != 100:
        cam_issues.append("Reference pixels must be square at 100% render scale")

    # Ensure zero banned night cameras exist in scene
    banned_cameras = [
        o.name
        for o in bpy.data.objects
        if o.type == "CAMERA" and "night" in o.name.lower()
    ]

    renders_dir = RENDER_DIR
    renders_status: dict[str, Any] = {}
    missing_renders: list[str] = []
    for fname in EXPECTED_RENDERS:
        fpath = renders_dir / fname
        if fpath.is_file() and fpath.stat().st_size > 0:
            import struct
            with fpath.open("rb") as stream:
                header = stream.read(24)
            dimensions = struct.unpack(">II",header[16:24]) if header[:8] == b"\x89PNG\r\n\x1a\n" else (0,0)
            renders_status[fname] = {"exists": True, "size_bytes": fpath.stat().st_size, "size_px": dimensions}
            for camera in ref_cam_specs.values():
                side = camera["id"].split("_")[-1].lower()
                if side in fname and list(dimensions) != camera["resolution_px"]:
                    cam_issues.append(f"{fname} has incorrect plate dimensions")
        else:
            renders_status[fname] = {"exists": False, "size_bytes": 0}
            missing_renders.append(fname)

    stale_night_renders = sorted(
        p.name for p in renders_dir.glob("*night*") if p.is_file()
    ) if renders_dir.is_dir() else []

    passed = (
        len(missing_cameras) == 0
        and len(cam_issues) == 0
        and len(banned_cameras) == 0
        and len(missing_renders) == 0
        and len(stale_night_renders) == 0
    )

    return {
        "passed": passed,
        "required_cameras_count": len(REQUIRED_CAMERAS),
        "missing_cameras": missing_cameras,
        "banned_cameras": banned_cameras,
        "camera_issues": cam_issues,
        "cameras": camera_details,
        "missing_renders": missing_renders,
        "stale_night_renders": stale_night_renders,
        "renders": renders_status,
    }


# ---------------------------------------------------------------------------
# Main Runner
# ---------------------------------------------------------------------------


def main() -> None:
    if not SPEC_PATH.is_file():
        print(f"[ERROR] Spec file not found: {SPEC_PATH}", file=sys.stderr)
        sys.exit(1)

    with SPEC_PATH.open("r", encoding="utf-8") as f:
        spec = json.load(f)

    rc = SceneRaycaster(exclude_humans=True)

    gate1 = audit_gate1_mesh_hygiene(spec)
    gate2 = audit_gate2_walkthrough(spec, rc)
    gate3 = audit_gate3_interior_sockets(spec, rc)
    gate4 = audit_gate4_cameras_and_renders(spec)

    overall_pass = (
        gate1["passed"] and gate2["passed"] and gate3["passed"] and gate4["passed"]
    )

    report = {
        "schema_version": spec.get("schema_version", "2.0.0"),
        "overall_pass": overall_pass,
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "blender_version": ".".join(str(x) for x in bpy.app.version),
        "blend_file": bpy.data.filepath,
        "raycaster": {
            "included_mesh_count": len(rc.included_objects),
            "excluded_mesh_count": len(rc.excluded_objects),
            "total_bvh_triangles": len(rc.polys),
        },
        "gates": {
            "gate1_mesh_hygiene": gate1,
            "gate2_walkthrough_and_stairs": gate2,
            "gate3_interior_sockets": gate3,
            "gate4_cameras_and_renders": gate4,
        },
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=" * 72)
    print(f"PHASE 1 AUDIT SUMMARY (v{spec.get('schema_version')}) — OVERALL: {'PASS' if overall_pass else 'FAIL'}")
    print("=" * 72)
    print(
        f"Gate 1 (Mesh Hygiene):       {'PASS' if gate1['passed'] else 'FAIL'} | "
        f"meshes={gate1['mesh_object_count']} tris={gate1['total_triangles']} "
        f"scale_err={gate1['scale_failures_count']} "
        f"nm_solid_objs={gate1['non_manifold_solid_failures_count']} "
        f"norm_err={gate1['normal_failures_count']} "
        f"missing_cols={len(gate1['missing_required_collections'])} "
        f"missing_strs={len(gate1['missing_structures'])} "
        f"banned={len(gate1['banned_objects']) + len(gate1['banned_collections'])}"
    )
    print(
        f"Gate 2 (Walkthrough/Stairs): {'PASS' if gate2['passed'] else 'FAIL'} | "
        f"wps={gate2['waypoints_checked']} samples={gate2['samples_checked']} "
        f"gaps={gate2['ground_gaps_count']} "
        f"cliffs={gate2['cliff_jumps_count']} "
        f"slopes={gate2['slope_violations_count']} "
        f"headroom={gate2['headroom_violations_count']} "
        f"lateral={gate2['lateral_violations_count']} "
        f"stairs={'PASS' if gate2['stairs']['passed'] else 'FAIL'}"
    )
    print(
        f"Gate 3 (Interior Sockets):   {'PASS' if gate3['passed'] else 'FAIL'} | "
        f"passed={gate3['sockets_passed']}/{gate3['sockets_checked']} "
        f"int_vols={gate3['interior_volumes_count']}"
    )
    print(
        f"Gate 4 (Cameras & Renders):  {'PASS' if gate4['passed'] else 'FAIL'} | "
        f"missing_cams={gate4['missing_cameras']} "
        f"banned_cams={gate4['banned_cameras']} "
        f"missing_renders={gate4['missing_renders']} "
        f"stale_night={gate4['stale_night_renders']}"
    )
    print(f"Report written to: {REPORT_PATH}")
    print("=" * 72)
    if not overall_pass:
        raise RuntimeError("Phase 1 audit failed. See audit_report.json for the measurements.")


if __name__ == "__main__":
    main()
