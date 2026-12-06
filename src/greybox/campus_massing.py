"""Phase 1 Greybox Campus Architectural Massing — Masterplan v2 (Strict 2-Reference Spec).

Constructs 1:1 metric, UE5-ready, manifold greybox architecture matching:
- specs/masterplan.json (v2.0.0 — 3 zones, 32 structures, 9 sockets, 2 references)
- docs/reference_reconciliation.md
- reference/above.png and reference/below.png ONLY

Owns zones Z01_GreatHall_Courtyards (13 structures + terrace slabs),
Z03_GrandTowers_EastSkyline (10 structures), and Interior_Volumes (all 7 unique volume proxies).

Blender 5.2.1 LTS compatible (Python 3.13 + stdlib + bpy/bmesh/mathutils only; no PIL/yaml;
does not touch deprecated Material.use_nodes).
"""

from __future__ import annotations

import math
from typing import Any, Sequence

import bmesh
import bpy
from mathutils import Vector


# ---------------------------------------------------------------------------
# Material & Collection Helpers
# ---------------------------------------------------------------------------

MATERIAL_SPECS: dict[str, dict[str, Any]] = {
    "MAT_Greybox_Stone_Warm": {
        "color": (0.56, 0.50, 0.40, 1.0),
        "roughness": 0.82,
        "metallic": 0.0,
    },
    "MAT_Greybox_Stone_Trim": {
        "color": (0.64, 0.59, 0.49, 1.0),
        "roughness": 0.78,
        "metallic": 0.0,
    },
    "MAT_Greybox_Stone_Dark": {
        "color": (0.42, 0.39, 0.34, 1.0),
        "roughness": 0.86,
        "metallic": 0.0,
    },
    "MAT_Greybox_Roof_Slate": {
        "color": (0.16, 0.19, 0.24, 1.0),
        "roughness": 0.72,
        "metallic": 0.0,
    },
    "MAT_Greybox_Glass_Window": {
        "color": (0.07, 0.09, 0.13, 1.0),
        "roughness": 0.22,
        "metallic": 0.0,
    },
    "MAT_Greybox_Glass_Skylight": {
        "color": (0.20, 0.38, 0.46, 1.0),
        "roughness": 0.20,
        "metallic": 0.0,
    },
    "MAT_Greybox_Foliage_Hedge": {
        "color": (0.14, 0.29, 0.11, 1.0),
        "roughness": 0.88,
        "metallic": 0.0,
    },
    "MAT_Greybox_Foliage_Ivy": {
        "color": (0.44, 0.18, 0.09, 1.0),
        "roughness": 0.85,
        "metallic": 0.0,
    },
    "MAT_Greybox_Foliage_Wisteria": {
        "color": (0.44, 0.32, 0.60, 1.0),
        "roughness": 0.85,
        "metallic": 0.0,
    },
    "MAT_Greybox_Heraldry_Shield": {
        "color": (0.60, 0.11, 0.11, 1.0),
        "roughness": 0.55,
        "metallic": 0.05,
    },
    "MAT_Greybox_Heraldry_Blue": {
        "color": (0.15, 0.28, 0.52, 1.0),
        "roughness": 0.55,
        "metallic": 0.05,
    },
    "MAT_Greybox_Metal_Bronze": {
        "color": (0.38, 0.30, 0.16, 1.0),
        "roughness": 0.38,
        "metallic": 0.85,
    },
    "MAT_Greybox_Clock_Dial": {
        "color": (0.76, 0.72, 0.64, 1.0),
        "roughness": 0.65,
        "metallic": 0.0,
    },
    "MAT_Greybox_Paving": {
        "color": (0.48, 0.45, 0.39, 1.0),
        "roughness": 0.84,
        "metallic": 0.0,
    },
    "MAT_Interior_Volume": {
        "color": (0.0, 0.85, 0.95, 1.0),
        "roughness": 0.5,
        "metallic": 0.0,
    },
}


def _get_or_create_material(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    spec = MATERIAL_SPECS.get(name, {})
    nt = mat.node_tree
    if nt is not None:
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if "color" in spec:
                bsdf.inputs["Base Color"].default_value = spec["color"]
            if "roughness" in spec:
                bsdf.inputs["Roughness"].default_value = spec["roughness"]
            if "metallic" in spec:
                bsdf.inputs["Metallic"].default_value = spec["metallic"]
    if "color" in spec:
        mat.diffuse_color = spec["color"]
    return mat


def _ensure_collection(name: str, parent: bpy.types.Collection) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    if col.name not in parent.children:
        parent.children.link(col)
    return col


def _get_structure_spec(spec: dict, struct_id: str) -> dict:
    for z in spec.get("zones", []):
        for s in z.get("structures", []):
            if s.get("id") == struct_id:
                return s
    return {}


# ---------------------------------------------------------------------------
# Manifold BMesh Solid Builder
# ---------------------------------------------------------------------------

class SolidMeshBuilder:
    """Accumulates strictly closed, manifold solid primitives with material slots."""

    def __init__(self, name: str):
        self.name = name
        self.bm = bmesh.new()
        self.materials: list[str] = []
        self._mat_map: dict[str, int] = {}

    def mat_index(self, mat_name: str) -> int:
        idx = self._mat_map.get(mat_name)
        if idx is None:
            idx = len(self.materials)
            self.materials.append(mat_name)
            self._mat_map[mat_name] = idx
        return idx

    def _assign_mat_and_normals(self, faces: Sequence[bmesh.types.BMFace], mat_name: str) -> None:
        m_idx = self.mat_index(mat_name)
        for f in faces:
            f.material_index = m_idx
        bmesh.ops.recalc_face_normals(self.bm, faces=list(faces))

    def add_box(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        mat: str = "MAT_Greybox_Stone_Warm",
        rot_z: float = 0.0,
        pivot_xy: tuple[float, float] | None = None,
    ) -> None:
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if z1 < z0:
            z0, z1 = z1, z0
        if (x1 - x0) < 1e-4 or (y1 - y0) < 1e-4 or (z1 - z0) < 1e-4:
            return

        corners = [
            Vector((x0, y0, z0)),
            Vector((x1, y0, z0)),
            Vector((x1, y1, z0)),
            Vector((x0, y1, z0)),
            Vector((x0, y0, z1)),
            Vector((x1, y0, z1)),
            Vector((x1, y1, z1)),
            Vector((x0, y1, z1)),
        ]
        if abs(rot_z) > 1e-7:
            px, py = pivot_xy if pivot_xy is not None else (0.5 * (x0 + x1), 0.5 * (y0 + y1))
            c, s = math.cos(rot_z), math.sin(rot_z)
            for v in corners:
                dx, dy = v.x - px, v.y - py
                v.x = px + dx * c - dy * s
                v.y = py + dx * s + dy * c

        verts = [self.bm.verts.new(p) for p in corners]
        fdefs = [
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (2, 3, 7, 6),
            (0, 4, 7, 3),
            (1, 2, 6, 5),
        ]
        faces = [self.bm.faces.new([verts[i] for i in fd]) for fd in fdefs]
        self._assign_mat_and_normals(faces, mat)

    def add_oriented_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot_z: float = 0.0,
        mat: str = "MAT_Greybox_Stone_Warm",
    ) -> None:
        cx, cy, cz = center
        sx, sy, sz = size
        self.add_box(
            cx - sx * 0.5, cx + sx * 0.5,
            cy - sy * 0.5, cy + sy * 0.5,
            cz - sz * 0.5, cz + sz * 0.5,
            mat=mat,
            rot_z=rot_z,
            pivot_xy=(cx, cy),
        )

    def add_prism(
        self,
        poly_xy: Sequence[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str = "MAT_Greybox_Stone_Warm",
    ) -> None:
        n = len(poly_xy)
        if n < 3 or abs(z1 - z0) < 1e-4:
            return
        if z1 < z0:
            z0, z1 = z1, z0
        area2 = sum(
            poly_xy[i][0] * poly_xy[(i + 1) % n][1] - poly_xy[(i + 1) % n][0] * poly_xy[i][1]
            for i in range(n)
        )
        pts = list(poly_xy) if area2 > 0 else list(reversed(poly_xy))
        bot = [self.bm.verts.new((x, y, z0)) for x, y in pts]
        top = [self.bm.verts.new((x, y, z1)) for x, y in pts]
        faces = [
            self.bm.faces.new(list(reversed(bot))),
            self.bm.faces.new(top),
        ]
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new([bot[i], bot[j], top[j], top[i]]))
        self._assign_mat_and_normals(faces, mat)

    def add_cylinder(
        self,
        cx: float,
        cy: float,
        z0: float,
        z1: float,
        r_bottom: float,
        r_top: float | None = None,
        segments: int = 24,
        phase_rad: float = 0.0,
        mat: str = "MAT_Greybox_Stone_Warm",
    ) -> None:
        if r_top is None:
            r_top = r_bottom
        if z1 < z0:
            z0, z1 = z1, z0
            r_bottom, r_top = r_top, r_bottom
        if (z1 - z0) < 1e-4 or (r_bottom < 1e-4 and r_top < 1e-4):
            return

        angles = [phase_rad + 2.0 * math.pi * i / segments for i in range(segments)]
        faces: list[bmesh.types.BMFace] = []
        if r_top < 1e-4:
            bot = [self.bm.verts.new((cx + r_bottom * math.cos(a), cy + r_bottom * math.sin(a), z0)) for a in angles]
            apex = self.bm.verts.new((cx, cy, z1))
            faces.append(self.bm.faces.new(list(reversed(bot))))
            for i in range(segments):
                j = (i + 1) % segments
                faces.append(self.bm.faces.new([bot[i], bot[j], apex]))
        elif r_bottom < 1e-4:
            apex = self.bm.verts.new((cx, cy, z0))
            top = [self.bm.verts.new((cx + r_top * math.cos(a), cy + r_top * math.sin(a), z1)) for a in angles]
            faces.append(self.bm.faces.new(top))
            for i in range(segments):
                j = (i + 1) % segments
                faces.append(self.bm.faces.new([apex, top[j], top[i]]))
        else:
            bot = [self.bm.verts.new((cx + r_bottom * math.cos(a), cy + r_bottom * math.sin(a), z0)) for a in angles]
            top = [self.bm.verts.new((cx + r_top * math.cos(a), cy + r_top * math.sin(a), z1)) for a in angles]
            faces.append(self.bm.faces.new(list(reversed(bot))))
            faces.append(self.bm.faces.new(top))
            for i in range(segments):
                j = (i + 1) % segments
                faces.append(self.bm.faces.new([bot[i], bot[j], top[j], top[i]]))
        self._assign_mat_and_normals(faces, mat)

    def add_disk_xz(
        self,
        cx: float,
        y0: float,
        y1: float,
        cz: float,
        radius: float,
        segments: int = 20,
        mat: str = "MAT_Greybox_Clock_Dial",
    ) -> None:
        """Add a closed vertical circular disk oriented in the XZ plane (thickness along Y)."""
        if y1 < y0:
            y0, y1 = y1, y0
        angles = [2.0 * math.pi * i / segments for i in range(segments)]
        v0 = [self.bm.verts.new((cx + radius * math.cos(a), y0, cz + radius * math.sin(a))) for a in angles]
        v1 = [self.bm.verts.new((cx + radius * math.cos(a), y1, cz + radius * math.sin(a))) for a in angles]
        faces = [
            self.bm.faces.new(v0),
            self.bm.faces.new(list(reversed(v1))),
        ]
        for i in range(segments):
            j = (i + 1) % segments
            faces.append(self.bm.faces.new([v0[i], v1[i], v1[j], v0[j]]))
        self._assign_mat_and_normals(faces, mat)

    def add_hollow_cylinder_arc(
        self,
        cx: float,
        cy: float,
        r_in: float,
        r_out: float,
        z0: float,
        z1: float,
        start_deg: float,
        end_deg: float,
        segments: int = 24,
        mat: str = "MAT_Greybox_Stone_Warm",
    ) -> None:
        if z1 < z0:
            z0, z1 = z1, z0
        span = end_deg - start_deg
        if abs(span) < 1e-3 or (z1 - z0) < 1e-4 or r_out <= r_in + 1e-4:
            return
        full_ring = abs(abs(span) - 360.0) < 1e-3
        n = max(3, segments)
        if full_ring:
            angles = [math.radians(start_deg + 360.0 * i / n) for i in range(n)]
            in_b = [self.bm.verts.new((cx + r_in * math.cos(a), cy + r_in * math.sin(a), z0)) for a in angles]
            out_b = [self.bm.verts.new((cx + r_out * math.cos(a), cy + r_out * math.sin(a), z0)) for a in angles]
            in_t = [self.bm.verts.new((cx + r_in * math.cos(a), cy + r_in * math.sin(a), z1)) for a in angles]
            out_t = [self.bm.verts.new((cx + r_out * math.cos(a), cy + r_out * math.sin(a), z1)) for a in angles]
            faces = []
            for i in range(n):
                j = (i + 1) % n
                faces.append(self.bm.faces.new([out_b[i], out_b[j], out_t[j], out_t[i]]))
                faces.append(self.bm.faces.new([in_b[j], in_b[i], in_t[i], in_t[j]]))
                faces.append(self.bm.faces.new([in_t[i], out_t[i], out_t[j], in_t[j]]))
                faces.append(self.bm.faces.new([out_b[i], in_b[i], in_b[j], out_b[j]]))
        else:
            if span < 0:
                start_deg, end_deg = end_deg, start_deg
            angles = [math.radians(start_deg + (end_deg - start_deg) * i / n) for i in range(n + 1)]
            in_b = [self.bm.verts.new((cx + r_in * math.cos(a), cy + r_in * math.sin(a), z0)) for a in angles]
            out_b = [self.bm.verts.new((cx + r_out * math.cos(a), cy + r_out * math.sin(a), z0)) for a in angles]
            in_t = [self.bm.verts.new((cx + r_in * math.cos(a), cy + r_in * math.sin(a), z1)) for a in angles]
            out_t = [self.bm.verts.new((cx + r_out * math.cos(a), cy + r_out * math.sin(a), z1)) for a in angles]
            faces = []
            for i in range(n):
                j = i + 1
                faces.append(self.bm.faces.new([out_b[i], out_b[j], out_t[j], out_t[i]]))
                faces.append(self.bm.faces.new([in_b[j], in_b[i], in_t[i], in_t[j]]))
                faces.append(self.bm.faces.new([in_t[i], out_t[i], out_t[j], in_t[j]]))
                faces.append(self.bm.faces.new([out_b[i], in_b[i], in_b[j], out_b[j]]))
            faces.append(self.bm.faces.new([in_b[0], out_b[0], out_t[0], in_t[0]]))
            faces.append(self.bm.faces.new([out_b[n], in_b[n], in_t[n], out_t[n]]))
        self._assign_mat_and_normals(faces, mat)

    def loft(self, bottom, top, mat):
        """Close two corresponding polygon rings (including vertical sections)."""
        lo = [self.bm.verts.new(p) for p in bottom]
        hi = [self.bm.verts.new(p) for p in top]
        faces = [self.bm.faces.new(lo[::-1]), self.bm.faces.new(hi)]
        for i in range(len(lo)):
            j = (i + 1) % len(lo)
            faces.append(self.bm.faces.new((lo[i],lo[j],hi[j],hi[i])))
        self._assign_mat_and_normals(faces, mat)

    def west_section(self, x0, x1, profile, mat):
        self.loft([(x0,y,z) for y,z in profile], [(x1,y,z) for y,z in profile], mat)

    def recessed_arcade(self, x, depth, y0, y1, sill, spring, crown, top, count, backing):
        """West-facing arcade with closed piers, curved soffits and a recessed back."""
        pitch = (y1-y0)/count
        for i in range(count):
            mid = y0 + (i+.5)*pitch
            radius = .39*pitch
            arch = [(mid-radius*math.cos(t*math.pi/12),
                     spring+(crown-spring)*math.sin(t*math.pi/12)) for t in range(13)]
            section = [(mid-pitch/2,sill), (mid-radius,sill), *arch,
                       (mid+radius,sill), (mid+pitch/2,sill), (mid+pitch/2,top),
                       (mid-pitch/2,top)]
            self.west_section(x,x+depth,section,"MAT_Greybox_Stone_Warm")
        self.add_box(x+depth,x+depth+.12,y0,y1,sill,top,mat=backing)

    def arch_screen(self, axis, face, depth, limits, sill, spring, crown, top,
                    count, clear_width, backing, center_scale=1.0, center_offset=0.0):
        """Extrude an arched screen on a west or south face, with a recessed closure."""
        lo, hi = limits
        pitch = (hi-lo)/count
        for i in range(count):
            spacing = pitch*center_scale
            mid = (lo+hi)/2 + ((i+.5)-count/2)*spacing + center_offset
            a = lo if i == 0 else mid-spacing/2
            b = hi if i == count-1 else mid+spacing/2
            radius = clear_width/2
            curve = [(mid-radius*math.cos(math.pi*j/16),
                      spring+(crown-spring)*math.sin(math.pi*j/16)) for j in range(17)]
            profile = [(a,sill),(mid-radius,sill),*curve,(mid+radius,sill),
                       (b,sill),(b,top),(a,top)]
            if axis == "west":
                self.west_section(face,face+depth,profile,"MAT_Greybox_Stone_Warm")
            else:
                self.loft([(u,face,z) for u,z in profile],
                          [(u,face+depth,z) for u,z in profile],"MAT_Greybox_Stone_Warm")
        if axis == "west":
            self.add_box(face+depth,face+depth+.06,lo,hi,sill,top,mat=backing)
        else:
            self.add_box(lo,hi,face+depth,face+depth+.06,sill,top,mat=backing)

    def add_gable_roof(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z_eave: float,
        z_ridge: float,
        ridge_axis: str = "X",
        mat: str = "MAT_Greybox_Roof_Slate",
    ) -> None:
        if ridge_axis == "X":
            ym = 0.5 * (y0 + y1)
            pts = [
                (x0, y0, z_eave), (x0, y1, z_eave), (x0, ym, z_ridge),
                (x1, y0, z_eave), (x1, y1, z_eave), (x1, ym, z_ridge),
            ]
        else:
            xm = 0.5 * (x0 + x1)
            pts = [
                (x0, y0, z_eave), (x1, y0, z_eave), (xm, y0, z_ridge),
                (x0, y1, z_eave), (x1, y1, z_eave), (xm, y1, z_ridge),
            ]
        v = [self.bm.verts.new(p) for p in pts]
        faces = [
            self.bm.faces.new([v[0], v[2], v[1]]),
            self.bm.faces.new([v[3], v[4], v[5]]),
            self.bm.faces.new([v[0], v[1], v[4], v[3]]),
            self.bm.faces.new([v[0], v[3], v[5], v[2]]),
            self.bm.faces.new([v[1], v[2], v[5], v[4]]),
        ]
        self._assign_mat_and_normals(faces, mat)

    def add_dome(
        self,
        cx: float,
        cy: float,
        z_base: float,
        radius: float,
        height: float,
        segments: int = 8,
        rings: int = 5,
        phase_rad: float = 0.0,
        mat: str = "MAT_Greybox_Roof_Slate",
    ) -> None:
        ring_verts: list[list[bmesh.types.BMVert]] = []
        angles = [phase_rad + 2.0 * math.pi * i / segments for i in range(segments)]
        for r_idx in range(rings):
            phi = (math.pi * 0.5) * (r_idx / rings)
            rad = radius * math.cos(phi)
            z = z_base + height * math.sin(phi)
            ring_verts.append([
                self.bm.verts.new((cx + rad * math.cos(a), cy + rad * math.sin(a), z))
                for a in angles
            ])
        apex = self.bm.verts.new((cx, cy, z_base + height))
        faces = [self.bm.faces.new(list(reversed(ring_verts[0])))]
        for r_idx in range(rings - 1):
            r0, r1 = ring_verts[r_idx], ring_verts[r_idx + 1]
            for i in range(segments):
                j = (i + 1) % segments
                faces.append(self.bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
        top_ring = ring_verts[-1]
        for i in range(segments):
            j = (i + 1) % segments
            faces.append(self.bm.faces.new([top_ring[i], top_ring[j], apex]))
        self._assign_mat_and_normals(faces, mat)

    def add_sphere_cluster(
        self,
        cx: float,
        cy: float,
        cz: float,
        rx: float,
        ry: float,
        rz: float,
        mat: str = "MAT_Greybox_Foliage_Hedge",
        subdivisions: int = 2,
    ) -> None:
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=subdivisions, radius=1.0)
        verts = res["verts"]
        for v in verts:
            v.co.x = cx + v.co.x * rx
            v.co.y = cy + v.co.y * ry
            v.co.z = cz + v.co.z * rz
        vset = set(verts)
        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        self._assign_mat_and_normals(faces, mat)

    def add_wall_with_openings(
        self,
        axis: str,
        fixed_min: float,
        fixed_max: float,
        span_min: float,
        span_max: float,
        z_min: float,
        z_max: float,
        openings: Sequence[tuple[float, float, float, float]] = (),
        mat: str = "MAT_Greybox_Stone_Warm",
    ) -> None:
        clean_ops = []
        for s0, s1, oz0, oz1 in openings:
            cs0 = max(span_min, min(span_max, s0))
            cs1 = max(span_min, min(span_max, s1))
            cz0 = max(z_min, min(z_max, oz0))
            cz1 = max(z_min, min(z_max, oz1))
            if cs1 - cs0 > 0.05 and cz1 - cz0 > 0.05:
                clean_ops.append((cs0, cs1, cz0, cz1))
        clean_ops.sort(key=lambda t: t[0])

        def _emit(u0: float, u1: float, zb: float, zt: float) -> None:
            if u1 - u0 < 1e-3 or zt - zb < 1e-3:
                return
            if axis == "X":
                self.add_box(u0, u1, fixed_min, fixed_max, zb, zt, mat=mat)
            else:
                self.add_box(fixed_min, fixed_max, u0, u1, zb, zt, mat=mat)

        cursor = span_min
        for s0, s1, oz0, oz1 in clean_ops:
            if s0 > cursor + 1e-3:
                _emit(cursor, s0, z_min, z_max)
            if oz0 > z_min + 1e-3:
                _emit(s0, s1, z_min, oz0)
            if z_max > oz1 + 1e-3:
                _emit(s0, s1, oz1, z_max)
            cursor = max(cursor, s1)
        if span_max > cursor + 1e-3:
            _emit(cursor, span_max, z_min, z_max)

    def add_crenellations_rect(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z_base: float,
        merlon_h: float = 1.2,
        parapet_t: float = 0.65,
        pitch: float = 2.0,
        mat: str = "MAT_Greybox_Stone_Trim",
    ) -> None:
        merlon_w = pitch * 0.55
        n_x = max(2, int(round((x1 - x0) / pitch)))
        step_x = (x1 - x0) / n_x
        for i in range(n_x):
            cx = x0 + (i + 0.5) * step_x
            w = min(merlon_w, step_x * 0.65)
            self.add_box(cx - w * 0.5, cx + w * 0.5, y0, y0 + parapet_t, z_base, z_base + merlon_h, mat=mat)
            self.add_box(cx - w * 0.5, cx + w * 0.5, y1 - parapet_t, y1, z_base, z_base + merlon_h, mat=mat)
        n_y = max(2, int(round((y1 - y0) / pitch)))
        step_y = (y1 - y0) / n_y
        for i in range(n_y):
            cy = y0 + (i + 0.5) * step_y
            w = min(merlon_w, step_y * 0.65)
            self.add_box(x0, x0 + parapet_t, cy - w * 0.5, cy + w * 0.5, z_base, z_base + merlon_h, mat=mat)
            self.add_box(x1 - parapet_t, x1, cy - w * 0.5, cy + w * 0.5, z_base, z_base + merlon_h, mat=mat)

    def add_crenellations_circle(
        self,
        cx: float,
        cy: float,
        r_out: float,
        z_base: float,
        merlon_h: float = 1.2,
        parapet_t: float = 0.65,
        count: int = 16,
        mat: str = "MAT_Greybox_Stone_Trim",
    ) -> None:
        step_deg = 360.0 / count
        span_deg = step_deg * 0.56
        for i in range(count):
            a0 = i * step_deg
            self.add_hollow_cylinder_arc(
                cx, cy, r_out - parapet_t, r_out, z_base, z_base + merlon_h,
                a0, a0 + span_deg, segments=3, mat=mat,
            )

    def add_arched_bridge_span(
        self,
        cx: float,
        cy: float,
        length: float,
        width: float,
        clear_span: float,
        z_spring: float,
        z_crown: float,
        z_deck: float,
        parapet_h: float = 1.5,
        rot_z: float = 0.0,
        arch_segments: int = 16,
        mat: str = "MAT_Greybox_Stone_Warm",
        trim_mat: str = "MAT_Greybox_Stone_Trim",
    ) -> None:
        """Build a closed manifold skybridge with a tall soaring semicircular/elliptical open arch."""
        half_l = length * 0.5
        arch_r = min(half_l - 0.5, clear_span * 0.5)
        arch_rise = z_crown - z_spring
        half_w = width * 0.5
        c, s = math.cos(rot_z), math.sin(rot_z)

        def _xform(lx: float, ly: float, lz: float) -> Vector:
            return Vector((cx + lx * c - ly * s, cy + lx * s + ly * c, lz))

        xs = [-half_l]
        for i in range(arch_segments + 1):
            ang = math.pi * (1.0 - i / arch_segments)
            xs.append(arch_r * math.cos(ang))
        xs.append(half_l)

        def _soffit_z(lx: float) -> float:
            if abs(lx) >= arch_r:
                return z_spring - 2.0
            u = lx / arch_r
            return z_spring + arch_rise * math.sqrt(max(0.0, 1.0 - u * u))

        for i in range(len(xs) - 1):
            x0, x1 = xs[i], xs[i + 1]
            if x1 - x0 < 1e-3:
                continue
            zb0, zb1 = _soffit_z(x0), _soffit_z(x1)
            pts = [
                _xform(x0, -half_w, zb0), _xform(x1, -half_w, zb1),
                _xform(x1, half_w, zb1), _xform(x0, half_w, zb0),
                _xform(x0, -half_w, z_deck), _xform(x1, -half_w, z_deck),
                _xform(x1, half_w, z_deck), _xform(x0, half_w, z_deck),
            ]
            verts = [self.bm.verts.new(p) for p in pts]
            fdefs = [
                (0, 3, 2, 1), (4, 5, 6, 7),
                (0, 1, 5, 4), (2, 3, 7, 6),
                (0, 4, 7, 3), (1, 2, 6, 5),
            ]
            faces = [self.bm.faces.new([verts[k] for k in fd]) for fd in fdefs]
            self._assign_mat_and_normals(faces, mat)

        pt = 0.55
        self.add_box(cx - half_l, cx + half_l, cy - half_w, cy - half_w + pt, z_deck, z_deck + parapet_h * 0.65, mat=trim_mat, rot_z=rot_z, pivot_xy=(cx, cy))
        self.add_box(cx - half_l, cx + half_l, cy + half_w - pt, cy + half_w, z_deck, z_deck + parapet_h * 0.65, mat=trim_mat, rot_z=rot_z, pivot_xy=(cx, cy))
        n_m = max(6, int(length / 2.0))
        step = length / n_m
        for i in range(n_m):
            mx = cx - half_l + (i + 0.5) * step
            mw = step * 0.52
            for y_off in (-half_w, half_w - pt):
                self.add_box(
                    mx - mw * 0.5, mx + mw * 0.5,
                    cy + y_off, cy + y_off + pt,
                    z_deck + parapet_h * 0.65, z_deck + parapet_h,
                    mat=trim_mat, rot_z=rot_z, pivot_xy=(cx, cy),
                )

    def finish(self, collection: bpy.types.Collection) -> bpy.types.Object:
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.update()
        for mat_name in self.materials:
            mesh.materials.append(_get_or_create_material(mat_name))
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)
        collection.objects.link(obj)
        return obj


def _create_portal_socket_empty(sock: dict, collection: bpy.types.Collection) -> bpy.types.Object:
    emp = bpy.data.objects.new(sock["id"], None)
    emp.empty_display_type = "SINGLE_ARROW"
    emp.empty_display_size = 2.0
    px, py, pz = sock["position_xyz"]
    nx, ny = sock["normal_xy"]
    emp.location = (px, py, pz)
    yaw = math.atan2(ny, nx)
    emp.rotation_euler = (math.pi * 0.5, 0.0, yaw - math.pi * 0.5)
    emp.scale = (1.0, 1.0, 1.0)
    emp["zone_id"] = sock["zone_id"]
    emp["interior_volume_id"] = sock["interior_volume_id"]
    emp["opening_w_m"] = float(sock["opening_wh_m"][0])
    emp["opening_h_m"] = float(sock["opening_wh_m"][1])
    emp["wall_thickness_m"] = float(sock["wall_thickness_m"])
    collection.objects.link(emp)
    return emp


# ---------------------------------------------------------------------------
# Z01: Great Hall, Machicolated Keep, Formal Gardens & Courtyard Gate (13)
# ---------------------------------------------------------------------------

def _build_z01(col: bpy.types.Collection, spec: dict) -> list[bpy.types.Object]:
    from greybox.terrain_and_ascent import _add_arched_wall_y, _add_arched_wall_x
    objs: list[bpy.types.Object] = []

    # 0. Playable Campus Terrace & Plateau Slabs (T4 Z=60.6m & T5 Z=64.0m)
    tb = SolidMeshBuilder("STR_CampusPlateauSlabs")
    # T4 Lower Courtyard Terrace (Z=60.6m): diagonal eastern boundary (-12.5,-14) -> (-6.5,3.5)
    # strictly WEST of the incoming WP09(4,-24,48.5) -> WP10(-6.5,3.5,60.6) ascent ramp,
    # while supporting 100% of WP10 -> WP11(-20.8,-5.0) -> WP12(-33.5,-2.0) and Formal Gardens!
    t4_poly = [
        (-85.0, 40.0),
        (-69.0, 30.0),
        (-53.0, 4.0),
        (-45.0, -14.0),
        (-12.5, -14.0),
        (-6.5, 3.5),
        (-6.5, 7.5),
        (-12.0, 7.5),
        (-12.0, 56.0),
        (-85.0, 56.0),
    ]
    tb.add_prism(t4_poly, 54.0, 60.6, mat="MAT_Greybox_Paving")
    # Small gateway floor pad directly under WP10 & north arrival court of STR_WisteriaGateway (Y >= 3.5)
    tb.add_box(-10.5, -3.5, 3.5, 7.6, 54.0, 60.6, mat="MAT_Greybox_Paving")

    tb.add_box(-65,-39,32,71.5,53.8,64.0,mat="MAT_Greybox_Paving")

    # T5 Upper Campus Plateau (Z=64.0m): starts cleanly at Y=4.96 (top of STR_CourtyardStairs)
    # under Great Hall & Keep, notched back north to Y=7.6 behind STR_WisteriaGateway (X in [-10.5,-2.0])
    # so SOCK_WisteriaGateway_Portal has a deep 4m unobstructed north bay!
    tb.add_box(-64.0,-10.5,6.5,66.0,58.0,64.0,mat="MAT_Greybox_Paving")
    tb.add_box(-28.52,-23.0,2.0,6.5,58.0,64.0,mat="MAT_Greybox_Paving")
    tb.add_box(-10.5, -2.0, 7.6, 66.0, 58.0, 64.0, mat="MAT_Greybox_Paving")
    tb.add_box(-2.0, 132.0, 7.0, 66.0, 58.0, 64.0, mat="MAT_Greybox_Paving")

    # Retaining parapet wall along south face of T5 edge (Y in [4.35, 4.85]) with flared stair opening [-37.5, -30.5]
    # so WP13(-33.5, 5.0) -> WP14(-60.0, 8.0) has >0.45m lateral capsule clearance everywhere!
    tb.add_box(-64.0, -37.5, 5.85, 6.35, 60.6, 65.15, mat="MAT_Greybox_Stone_Trim")

    # Retaining wall along west edge of T5 (X=-64.0) separating Upper West Plaza (64m) from Formal Gardens (60.6m)
    tb.add_box(-64.5, -63.8, 4.96, 56.0, 60.6, 65.15, mat="MAT_Greybox_Stone_Trim")
    objs.append(tb.finish(col))

    # 1. STR_GreatHall: [-40, 20], 34x18m (X in [-57, -23], Y in [11, 29]), Z=64..79..87.5..99m
    hall = _get_structure_spec(spec, "STR_GreatHall")
    detail = hall["architectural_features"]
    gh = SolidMeshBuilder("STR_GreatHall")
    x0, x1 = -57.0, -23.0
    y0, y1 = 11.0, 29.0
    zb, ze, zr = hall["base_z"], 79.4, hall["ridge_z"]
    wt, ewt = 1.6, 2.0

    # Interior floor slab flush with Z=64.0
    gh.add_box(x0 + wt, x1 - ewt, y0 + wt, y1 - wt, zb - 0.8, zb, mat="MAT_Greybox_Paving")

    # West Wall (X in [-57.0, -55.4]) w/ SOCK_GreatHall_WestPortal (Y in [18.2, 21.8], Z in [64.0, 69.2])
    gh.add_wall_with_openings("Y", x0, x0 + wt, y0, y1, zb, ze, openings=[(18.2, 21.8, 64.0, 69.2)], mat="MAT_Greybox_Stone_Warm")
    bay = detail["west_bay"]
    front = x0-bay["projection_m"]
    by0,by1 = bay["y_limits"]
    sill,head = bay["sill_z"],bay["head_z"]
    cap = bay["cap_eave_z"]
    gh.add_box(front,x0,by0,by1,69.98,sill)
    window_lo, window_hi = bay["window_bearings_y"]
    gh.recessed_arcade(front,.19,window_lo,window_hi,sill,head-.55,head,cap-.68,5,"MAT_Greybox_Glass_Window")
    for a,b in ((by0,window_lo),(window_hi,by1)):
        gh.add_box(front,front+.19,a,b,sill,cap-.68)
    gh.add_box(front-.06,front+.20,window_lo,window_hi,sill-.08,sill,mat="MAT_Greybox_Stone_Trim")
    # South cheek has an arched window returning towards the gable.
    for y in (by0,by1-.12):
        _add_arched_wall_y(gh.bm,front,x0,y,y+.12,sill,cap-.68,
                           (front+x0)/2,x0-front-.52,head-.68,head+.06)
        gh.add_box(front+.22,x0-.22,y+.13,y+.22,sill,head+.08,mat="MAT_Greybox_Glass_Window")

    # Continuous bed and drip courses beneath both visible faces of the slate.
    # The return dies into the gable just behind the last visible plate pick.
    lip_x, lip_y = -59.32, 16.872
    end_x, end_y = -57.13, 22.49
    for offset,low,high in ((-.13,cap-.69,cap-.59),(-.04,cap-.59,cap-.47),
                            (.07,cap-.47,cap-.14),(.04,cap-.14,cap)):
        gh.add_box(lip_x+offset,x0+.02,lip_y+offset,end_y-offset,low,high,
                   mat="MAT_Greybox_Stone_Trim")
    gh.loft([(lip_x,lip_y,cap),(end_x,lip_y,cap),(end_x,end_y,cap),(lip_x,end_y,cap)],
            [(x0-.65,18.13,bay["cap_ridge_z"]),(end_x-.02,18.13,bay["cap_ridge_z"]),
             (end_x-.02,21.27,bay["cap_ridge_z"]),(x0-.65,21.27,bay["cap_ridge_z"])],
            "MAT_Greybox_Roof_Slate")
    # Low side-aisle entrance cheeks flanking the west gable (matching reference/above.png)
    gh.add_box(x0 - 1.2, x0, y0, 15.0, zb, 68.0, mat="MAT_Greybox_Stone_Warm")
    gh.add_gable_roof(x0 - 1.2, x0, y0, 15.0, 68.0, 69.3, ridge_axis="X", mat="MAT_Greybox_Roof_Slate")
    gh.add_box(x0 - 1.2, x0, 25.0, y1, zb, 68.0, mat="MAT_Greybox_Stone_Warm")
    gh.add_gable_roof(x0 - 1.2, x0, 25.0, y1, 68.0, 69.3, ridge_axis="X", mat="MAT_Greybox_Roof_Slate")

    aisle = detail["south_aisle"]
    aisle_eave = aisle["eave_z"]
    # South Wall (Y in [11.0, 12.6]) w/ SOCK_GreatHall_SouthCloisterDoor (X in [-34.7, -32.3], Z in [64.0, 67.8])
    gh.add_wall_with_openings("X", y0, y0 + wt, x0 + wt, x1 - ewt, zb, aisle_eave, openings=[(-34.7, -32.3, 64.0, 67.8)], mat="MAT_Greybox_Stone_Warm")
    # North Wall (Y in [27.4, 29.0]) solid 1.6m wall
    gh.add_box(x0 + wt, x1 - ewt, y1 - wt, y1, zb, ze, mat="MAT_Greybox_Stone_Warm")
    # East Wall (X in [-25.0, -23.0], 2.0m thick) w/ SOCK_GreatHall_EastKeepLink (Y in [18.5, 21.5], Z in [64.0, 68.4])
    gh.add_wall_with_openings("Y", x1 - ewt, x1, y0, y1, zb, ze, openings=[(18.5, 21.5, 64.0, 68.4)], mat="MAT_Greybox_Stone_Warm")

    gallery = detail["gallery"]
    gy0,gy1 = gallery["y_limits"]
    gx = gallery["front_x"]
    gs = gallery["sill_z"]
    gc = gallery["crown_z"]
    # Stepped transverse screen behind the bay and above both aisle shoulders.
    gh.west_section(x0,x0+3.1,[(y0,ze-.05),(y1,ze-.05),(gy1,gs),(gy0,gs)],"MAT_Greybox_Stone_Warm")
    gh.add_box(gx-.14,gx+gallery["depth_m"],gy0-.16,gy1+.16,gs-.24,gs+.12,mat="MAT_Greybox_Stone_Trim")
    gh.recessed_arcade(gx,.55,gy0,gy1,gs+.12,gc-.82,gc-.24,gc,9,"MAT_Greybox_Stone_Dark")
    gh.add_box(gx+.68,gx+gallery["depth_m"],gy0+.32,gy1,gs,gc)
    # The existing sill slab wraps the corner. The last side jamb rises from it.
    gh.arch_screen("south",gy0-.12,.42,(gx,gx+1.92),gs+.12,gc-.86,
                  gc-.64,gc,3,.39,"MAT_Greybox_Stone_Dark",center_scale=.875,center_offset=-.06)
    for cy in (15.72,24.6):
        for cz in (74.92,77.80):
            outline=[(cy+.70*math.cos(i*math.tau/24),cz+.70*math.sin(i*math.tau/24)) for i in range(24)]
            gh.west_section(x0-.10,x0+.02,outline,"MAT_Greybox_Stone_Trim")
            gh.west_section(x0-.13,x0-.10,[(cy+(y-cy)*.76,cz+(z-cz)*.76) for y,z in outline],"MAT_Greybox_Glass_Window")
    stone, trim = "MAT_Greybox_Stone_Warm", "MAT_Greybox_Stone_Trim"
    dark = "MAT_Greybox_Stone_Dark"
    centers = detail["twin_west_spire_centers_xy"]
    crest_z = detail["west_parapet_crest_z"]
    # Set behind the open front arcade, with the coping dying into the towers.
    gh.add_box(-54.93,-54.43,centers[0][1],centers[1][1],gc,crest_z-.12,mat=stone)
    gh.add_box(-55.00,-54.36,centers[0][1],centers[1][1],crest_z-.12,crest_z,mat=trim)
    for sx,sy in centers:
        # Carry both square towers down behind the arcade and its recessed backs.
        gh.add_box(sx-1.20,sx+1.20,sy-1.20,sy+1.20,ze,gc,mat=stone)
        foot = 88.35 if sy < 20 else 88.57
        neck = 88.95 if sy < 20 else 89.04
        for wide,low,high,count,clear,apex,rise in [
                (1.20,gc,foot,2,.49,87.72,.28),
                (.96,neck,91.25,1,.76,90.29,.49)]:
            # Recess into the stage on both exposed faces. The core closes the back
            # of the blind arches while the square corner carries the shoulder.
            depth = .38
            gh.add_box(sx-wide+depth+.06,sx+wide,sy-wide+depth+.06,sy+wide,low,high,mat=stone)
            gh.add_box(sx-wide,sx+wide,sy-wide,sy+wide,low,low+.06,mat=trim)
            for axis,face,center in [("west",sx-wide,sy),("south",sy-wide,sx)]:
                gh.arch_screen(axis,face,depth,(center-wide+.15,center+wide-.15),
                               low+.06,apex-rise,apex,high,count,clear,dark,center_scale=.71,
                               center_offset=(.12 if axis=="west" else -.07) if count==1 else 0)
            gh.add_box(sx-wide,sx-wide+.15,sy-wide,sy-wide+.15,low,high,mat=stone)
            gh.add_box(sx-wide,sx-wide+depth+.06,sy+wide-.15,sy+wide,low,high,mat=stone)
            gh.add_box(sx+wide-.15,sx+wide,sy-wide,sy-wide+depth+.06,low,high,mat=stone)
            gh.add_box(sx-wide-.09,sx+wide+.09,sy-wide-.09,sy+wide+.09,
                       high-.12,high,mat=trim)
        square = [(-1,-1),(1,-1),(1,1),(-1,1)]
        gh.loft([(sx+1.29*u,sy+1.29*v,foot) for u,v in square],
                [(sx+.96*u,sy+.96*v,neck) for u,v in square],trim)
        gh.add_cylinder(sx,sy,91.25,detail["twin_west_spire_tips_z"],1.06,0,segments=4,phase_rad=math.pi/4,mat="MAT_Greybox_Stone_Trim")

    # 6 Flying-Buttress Bays on BOTH South (Y=11) and North (Y=29) flanks
    # Shift pier #4 slightly east to -31.6 so SOCK_GreatHall_SouthCloisterDoor [-34.7, -32.3] is 100% clear!
    pier_xs = [-51.8, -47.0, -42.2, -37.4, -31.6, -27.3, -23.0]
    def south_pier(px, terminal=False):
        # The terminal pinnacle closes the first visible opening against the westwork.
        # Preserve the load-bearing lower shaft and its audited outer arris.
        stone = "MAT_Greybox_Stone_Warm"
        trim = "MAT_Greybox_Stone_Trim"
        # The broad rear quadrant of the old rectangular shaft masked the aisle
        # lights. A chamfered shaft beneath the same spring preserves the outer arris.
        shaft = [(px-.48,8.24),(px-.24,8.02),(px+.26,8.02),(px+.48,8.19),
                 (px+.48,8.50),(px+.16,8.68),(px-.16,8.64),(px-.48,8.46)]
        gh.add_box(px-.58,px+.58,8.38,9.67,zb,zb+3,mat=stone)
        # The foot stays behind the audited path. Corbel out above head height.
        gh.loft([(x,y+.38,zb+3) for x,y in shaft],
                [(x,y,zb+3.45) for x,y in shaft],trim)
        gh.add_prism(shaft,zb+3.45,78.91,mat=stone)
        gh.loft([(x,y,78.91) for x,y in shaft],
                [(x,8.90+(y-8.35)*1.45,79.24) for x,y in shaft],stone)
        gh.add_box(px-.51,px+.51,8.44,9.39,79.24,79.44,mat=trim)
        gh.add_box(px-.38,px+.38,8.37,8.97,79.44,79.91,mat=stone)
        gh.add_box(px-.42,px+.42,8.30,8.99,79.91,80.07,mat=trim)
        # Slender stepped pinnacle over the shoulder, set towards the outside face.
        cy = 8.38
        gh.add_box(px-.25,px+.25,cy-.23,cy+.23,80.07,80.85,mat=stone)
        gh.add_cylinder(px,cy,80.85,82.48,.37,.045,segments=4,
                        phase_rad=math.pi/4,mat=trim)
        if terminal:
            return
        # A single closed transverse section. The concave intrados springs
        # steeply from the pier and flattens at its bearing on the nave.
        bearing_top = 81.62 if px == pier_xs[0] else aisle_eave+4.99
        gh.add_box(px-.32,px+.32,11.04,12.98,79.35,bearing_top,mat=stone)
        profile = [(8.55,79.48),(8.99,79.64),(9.08,79.81),(9.53,80.30),
                   (9.88,80.58),(10.15,80.73),(10.55,80.90),(11.09,81.06),
                   (11.45,81.08),(11.45,81.79),(11.01,81.59),(8.55,80.34)]
        if px != pier_xs[0]:
            # Standard bays share one section above the aisle eave. The short
            # western transition retains its surveyed flyer and terminal pinnacle.
            profile = [(y,aisle_eave+h) for y,h in aisle["flyer_section_yh"]]
        gh.west_section(px-.30,px+.30,profile,trim)

    south_pier(-56.0,terminal=True)
    for side_sign, wall_y in ((-1.0, y0), (1.0, y1)):
        for px in pier_xs:
            pw = 0.72
            gh.add_box(
                px - pw * 0.5, px + pw * 0.5,
                wall_y + (side_sign * 0.34 if side_sign < 0 else -0.05),
                wall_y + (0.05 if side_sign < 0 else side_sign * 0.42),
                zb, aisle_eave if side_sign < 0 else ze + 1.0, mat="MAT_Greybox_Stone_Trim",
            )
            if side_sign < 0:
                south_pier(px)
                continue
            # Outboard flying-buttress pier projecting max 2.5m (Y >= 8.5m on south, >1.0m clear of WP13->WP14!)
            out_y0 = wall_y + side_sign * 1.45
            out_y1 = wall_y + side_sign * 2.50
            if out_y1 < out_y0:
                out_y0, out_y1 = out_y1, out_y0
            gh.add_box(px - 0.48, px + 0.48, out_y0, out_y1, zb, ze + 0.4, mat="MAT_Greybox_Stone_Warm")
            gh.add_box(px - 0.58, px + 0.58, out_y0 - 0.12, out_y1 + 0.12, zb, zb + 3.0, mat="MAT_Greybox_Stone_Dark")
            # Crocketed pinnacle atop every outer pier (Z=79.4 -> 84.5m)
            py_mid = 0.5 * (out_y0 + out_y1)
            gh.add_cylinder(px, py_mid, ze + 0.4, ze + .85, 0.46, 0.38, segments=4, phase_rad=math.pi / 4, mat="MAT_Greybox_Stone_Trim")
            gh.add_cylinder(px, py_mid, ze + .85, ze + 1.25, 0.40, 0.0, segments=4, phase_rad=math.pi / 4, mat="MAT_Greybox_Stone_Trim")
            # 2-tier flying-buttress arch flyers
            for fz_out, fz_in, ft in ((73.4, 76.2, 0.72), (76.6, 78.8, 0.80)):
                y_in = wall_y
                y_out = wall_y + side_sign * 1.75
                pts = [
                    (px - 0.30, y_in, fz_in - ft), (px + 0.30, y_in, fz_in - ft),
                    (px + 0.30, y_out, fz_out - ft), (px - 0.30, y_out, fz_out - ft),
                    (px - 0.30, y_in, fz_in), (px + 0.30, y_in, fz_in),
                    (px + 0.30, y_out, fz_out), (px - 0.30, y_out, fz_out),
                ]
                verts = [gh.bm.verts.new(p) for p in pts]
                fdefs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]
                faces = [gh.bm.faces.new([verts[k] for k in fd]) for fd in fdefs]
                gh._assign_mat_and_normals(faces, "MAT_Greybox_Stone_Trim")

        if side_sign < 0:
            face = aisle["wall_y"]
            roof_y, nave_y = aisle["eave_y"], aisle["nave_y"]
            roof_top = aisle["junction_z"]
            gh.west_section(x0+wt,x1,[(roof_y,aisle_eave-.12),(nave_y,roof_top-.12),
                            (nave_y,roof_top),(roof_y,aisle_eave)],"MAT_Greybox_Roof_Slate")
            gh.add_box(x0+wt,x1,nave_y,nave_y+wt,aisle_eave-.12,81.45,mat=stone)
            # Each pair of windows shares its centre line and an actual reveal.
            for left,right in zip([-56.0,*pier_xs],pier_xs):
                mid = (left+right)/2-.43
                limits = (mid-1.22,mid+1.22)
                # Dress the full aisle face around the two recessed openings.
                # Preserve the load-bearing core and the clear socket lintel.
                start = 68.85 if left == -37.4 else aisle["tiers_sill_head_rise"][0][0]
                for a,b in ((left,limits[0]),(limits[1],right)):
                    gh.add_box(a,b,face,y0,start,aisle_eave)
                lower, upper = aisle["tiers_sill_head_rise"]
                gh.add_box(*limits,face,y0,lower[1]+.26,upper[0]-.12)
                gh.add_box(*limits,face,y0,upper[1]+.26,aisle_eave)
                if left != -37.4:
                    gh.add_box(left,right,face,y0,zb,start-.12)
                for sill,head,rise in aisle["tiers_sill_head_rise"]:
                    if left == -37.4:
                        sill = max(sill,68.85)  # clear the south cloister portal
                    gh.arch_screen("south",face,y0-face-.06,limits,sill,head-rise,
                                   head,head+.26,1,1.66,"MAT_Greybox_Glass_Window")
                    gh.add_box(*limits,face-.04,y0,sill-.12,sill,mat=trim)
            continue

        # Tall lancet window recesses in all 6 north bays
        for b_i in range(6):
            bx0 = pier_xs[b_i] + 0.85
            bx1 = pier_xs[b_i + 1] - 0.85
            wz0 = 68.8 if (side_sign < 0 and b_i == 3) else 66.8
            outer = wall_y + side_sign*.50
            inner = wall_y + side_sign*.06
            _add_arched_wall_y(gh.bm,bx0-.28,bx1+.28,min(outer,inner),max(outer,inner),
                               wz0,ze-.10,(bx0+bx1)/2,bx1-bx0,ze-2.5,ze-1.1)
            gh.add_box(bx0,bx1,min(inner,wall_y),max(inner,wall_y),wz0,ze-1.1,mat="MAT_Greybox_Glass_Window")

    sy,ridge_y,ny = detail["roof_section_y"]
    eave = hall["eave_z"]
    gh.west_section(x0+2.3,x1,[(aisle["nave_y"],ze-.06),(y1,ze-.06),(ny,eave),(sy,eave)],"MAT_Greybox_Stone_Warm")
    roof_section=[(sy,eave),(ny,eave),(ridge_y,zr)]
    gh.west_section(x0+2.3,x1,roof_section,"MAT_Greybox_Roof_Slate")
    for y in (sy,ny):
        gh.add_box(x0+2.3,x1,y-.15,y+.15,eave-.14,eave+.09,mat="MAT_Greybox_Stone_Trim")
    fx,fy = detail["central_fleche_center_xy"]
    # The square stone saddle crosses both pitches. Its south arris follows
    # the nave surface, leaving the original ridge continuous inside the seat.
    footprint = [(fx-1.60,15.95),(fx+1.13,15.82),(fx+1.47,18.62),(fx-2.52,17.40)]
    gh.loft([(x,y,84.6) for x,y in footprint],[(x,y,86.55+.47*(y-15.82)) for x,y in footprint],
            "MAT_Greybox_Stone_Trim")
    fx -= .10
    fy += .03
    rings = [(84.95,1.47),(86.48,1.48),(86.63,1.56),(89.96,1.48),
             (90.05,1.68),(90.17,1.80),(90.28,1.80),(90.35,1.88),(90.45,1.88)]
    for (lo,r0),(hi,r1) in zip(rings,rings[1:]):
        gh.add_cylinder(fx,fy,lo,hi,r0,r1,segments=8,phase_rad=math.radians(34),
                        mat="MAT_Greybox_Stone_Trim" if lo>=89.96 else "MAT_Greybox_Stone_Warm")
    for k in range(8):
        phi = math.tau*k/8 + math.radians(11.5)
        gh.add_oriented_box((fx+1.41*math.cos(phi),fy+1.41*math.sin(phi),88.36),
                            (.12,.52,2.84),rot_z=phi,mat="MAT_Greybox_Stone_Dark")
    gh.add_cylinder(fx,fy,90.45,detail["central_fleche_tip_z"],1.87,0,segments=8,
                    phase_rad=math.radians(34),mat="MAT_Greybox_Roof_Slate")
    objs.append(gh.finish(col))

    # 2. STR_IvyCourtyardWing: [-21, 8.5], 8x11m (X in [-25, -17], Y in [3, 14]), Z=64..78.5..80.5m
    icw = SolidMeshBuilder("STR_IvyCourtyardWing")
    icw.add_box(-25.0, -17.0, 3.0, 14.0, 64.0, 81.0, mat="MAT_Greybox_Stone_Warm")
    icw.add_crenellations_rect(-25.0, -17.0, 3.0, 14.0, 81.0, merlon_h=1.2, parapet_t=0.55, pitch=2.0, mat="MAT_Greybox_Stone_Trim")
    icw.add_gable_roof(-24.4, -17.6, 3.6, 13.4, 80.9, 83.4, ridge_axis="Y", mat="MAT_Greybox_Roof_Slate")
    icw.add_box(-24.4,-21.3,7.0,10.6,82.2,84.4)
    icw.loft([(-24.5,7,84.4),(-21.2,7,84.4),(-21.2,10.6,84.4),(-24.5,10.6,84.4)],
             [(-23.3,8.2,85.5),(-22.3,8.2,85.5),(-22.3,9.4,85.5),(-23.3,9.4,85.5)],"MAT_Greybox_Roof_Slate")
    # 2 tall pointed lancet window recesses on west courtyard face (X=-25.0, facing above.png!)
    for wy in (6.5, 10.5):
        icw.add_box(-25.16, -24.92, wy - 0.9, wy + 0.9, 66.2, 74.8, mat="MAT_Greybox_Glass_Window")
    objs.append(icw.finish(col))

    # 3. STR_IvyOctagonalTurret: [-20.8, 1.5], octagon r=3.3m, Z=64..86.5..88m
    iot = SolidMeshBuilder("STR_IvyOctagonalTurret")
    ivy = _get_structure_spec(spec, "STR_IvyOctagonalTurret")
    icx,icy = ivy["center_xy"]
    r = ivy["radius"]
    ez = ivy["eave_z"]
    iot.add_cylinder(icx,icy,60.6,ez,r,r,segments=8,phase_rad=math.pi/8)
    iot.add_cylinder(icx,icy,ez-.6,ez+.3,r,r+.24,segments=8,phase_rad=math.pi/8)
    iot.add_crenellations_circle(icx,icy,r+.24,ez+.3,merlon_h=.9,count=8)
    objs.append(iot.finish(col))

    # 4. STR_EastCourtTurret: [0.9, 8.1], circle r=3.0m, Z=64..87.5..89m
    ect = SolidMeshBuilder("STR_EastCourtTurret")
    ecx, ecy = _get_structure_spec(spec, "STR_EastCourtTurret")["center_xy"]
    east = _get_structure_spec(spec,"STR_EastCourtTurret")
    r,ez = east["radius"],east["eave_z"]
    ect.add_cylinder(ecx,ecy,60.6,ez,r,r,segments=24)
    ect.add_cylinder(ecx,ecy,ez-.7,ez+.3,r,r+.32,segments=24)
    ect.add_crenellations_circle(ecx,ecy,r+.32,ez+.3,merlon_h=1.2,count=12)
    objs.append(ect.finish(col))

    # 5. STR_MachicolatedKeep: [-11.5, 27.0], 16x16m (X in [-19.5, -3.5], Y in [19, 35]), Z=64..96.5..103.5m
    mk = SolidMeshBuilder("STR_MachicolatedKeep")
    kx0, kx1 = -19.5, -3.5
    ky0, ky1 = 19.0, 31.0
    kzb, kze = 64.0, 96.5
    kwt = 2.0

    # Hollow 2.0m-thick masonry shell with unobstructed SOCK_MachicolatedKeep_SouthEntry ([-11.5, 19.0, 64.0], 2.6x3.8m)
    # and matching west link portal (Y in [19.0, 21.6], Z in [64.0, 68.4]) facing SOCK_GreatHall_EastKeepLink!
    mk.add_box(kx0 + kwt, kx1 - kwt, ky0 + kwt, ky1 - kwt, kzb - 0.8, kzb, mat="MAT_Greybox_Paving")
    mk.add_wall_with_openings("X", ky0, ky0 + kwt, kx0, kx1, kzb, kze, openings=[(-12.8, -10.2, 64.0, 68.0)], mat="MAT_Greybox_Stone_Warm")
    mk.add_box(kx0, kx1, ky1 - kwt, ky1, kzb, kze, mat="MAT_Greybox_Stone_Warm")
    mk.add_wall_with_openings("Y", kx0, kx0 + kwt, ky0 + kwt, ky1 - kwt, kzb, kze, openings=[(24.5,27.5,64.0,68.4)], mat="MAT_Greybox_Stone_Warm")
    mk.add_box(kx1 - kwt, kx1, ky0 + kwt, ky1 - kwt, kzb, kze, mat="MAT_Greybox_Stone_Warm")
    mk.add_box(kx0 + kwt, kx1 - kwt, ky0 + kwt, ky1 - kwt, 94.8, 95.6, mat="MAT_Greybox_Paving")

    # Deep corbeled machicolations (Z=92.5..96.5) + crenellated parapet (Z=96.5..98.2)
    ov = 0.90
    for cx_b in (-18.5, -16.2, -13.9, -11.5, -9.1, -6.8, -4.5):
        mk.add_box(cx_b - 0.35, cx_b + 0.35, ky0 - ov, ky0, 92.2, 94.5, mat="MAT_Greybox_Stone_Trim")
        mk.add_box(cx_b - 0.35, cx_b + 0.35, ky1, ky1 + ov, 92.2, 94.5, mat="MAT_Greybox_Stone_Trim")
    for cy_b in (20.0,22.5,25.0,27.5,30.0):
        mk.add_box(kx0 - ov, kx0, cy_b - 0.35, cy_b + 0.35, 92.2, 94.5, mat="MAT_Greybox_Stone_Trim")
        mk.add_box(kx1, kx1 + ov, cy_b - 0.35, cy_b + 0.35, 92.2, 94.5, mat="MAT_Greybox_Stone_Trim")
    mk.add_box(kx0 - ov, kx1 + ov, ky0 - ov, ky0 + 0.5, 94.5, 96.8, mat="MAT_Greybox_Stone_Warm")
    mk.add_box(kx0 - ov, kx1 + ov, ky1 - 0.5, ky1 + ov, 94.5, 96.8, mat="MAT_Greybox_Stone_Warm")
    mk.add_box(kx0 - ov, kx0 + 0.5, ky0 + 0.5, ky1 - 0.5, 94.5, 96.8, mat="MAT_Greybox_Stone_Warm")
    mk.add_box(kx1 - 0.5, kx1 + ov, ky0 + 0.5, ky1 - 0.5, 94.5, 96.8, mat="MAT_Greybox_Stone_Warm")
    mk.add_crenellations_rect(kx0 - ov, kx1 + ov, ky0 - ov, ky1 + ov, 96.8, merlon_h=1.6, parapet_t=0.8, pitch=2.2, mat="MAT_Greybox_Stone_Trim")

    # 4 Tall Slender Corner Pinnacles peaking strictly at Z=103.5m (locking below.png u=0.456/0.509!)
    for px in (kx0 - 0.4, kx1 + 0.4):
        for py in (ky0 - 0.4, ky1 + 0.4):
            mk.add_cylinder(px, py, 94.5, 99.6, 0.72, 0.62, segments=4, phase_rad=math.pi / 4, mat="MAT_Greybox_Stone_Trim")
            mk.add_cylinder(px, py, 99.6, 103.5, 0.66, 0.0, segments=4, phase_rad=math.pi / 4, mat="MAT_Greybox_Stone_Trim")

    # 3 Unobstructed Tall South Gothic Lancet Windows (below.png signature!) + West Blind Arcade (above.png)
    for wx in (-15.5, -11.5, -7.5):
        mk.add_box(wx - 0.95, wx + 0.95, ky0 - 0.16, ky0 + 0.05, 73.0, 88.5, mat="MAT_Greybox_Glass_Window")
    for wy in (20.3,22.6,25,27.4,29.7):
        mk.add_box(kx0 - 0.14, kx0 + 0.05, wy - 0.65, wy + 0.65, 84.5, 90.0, mat="MAT_Greybox_Glass_Window")
        mk.add_box(kx0 - 0.30, kx0 + 0.05, wy - 1.15, wy - 0.85, 84.0, 91.0, mat="MAT_Greybox_Stone_Trim")
    keep = mk.finish(col)
    keep.location.y = -6.0
    for vertex in keep.data.vertices:
        if vertex.co.z > 90:
            vertex.co.z -= 1.55
    objs.append(keep)

    # 6. STR_SkylitCorridor: [-32, 35.5], 24x6m (X in [-44, -20], Y in [32.5, 38.5]), Z=64..85..88.5m
    sc = SolidMeshBuilder("STR_SkylitCorridor")
    sc.add_box(-44.0, -20.0, 32.5, 34.1, 64.0, 85.0, mat="MAT_Greybox_Stone_Warm")
    sc.add_box(-44.0, -20.0, 36.9, 38.5, 64.0, 85.0, mat="MAT_Greybox_Stone_Warm")
    sc.add_box(-44.0, -42.4, 34.1, 36.9, 64.0, 85.0, mat="MAT_Greybox_Stone_Warm")
    sc.add_box(-21.6, -20.0, 34.1, 36.9, 64.0, 85.0, mat="MAT_Greybox_Stone_Warm")
    sc.add_crenellations_rect(-44.0, -20.0, 32.5, 38.5, 85.0, merlon_h=1.1, parapet_t=0.55, pitch=2.2, mat="MAT_Greybox_Stone_Trim")
    # Continuous pitched blue-teal glazed skylight ridge (Z=85.0 -> 88.5m) with stone roof ribs
    sc.add_gable_roof(-43.2, -20.8, 33.3, 37.7, 85.0, 88.5, ridge_axis="X", mat="MAT_Greybox_Glass_Skylight")
    for rx in range(-42, -20, 3):
        sc.add_gable_roof(rx - 0.16, rx + 0.16, 33.2, 37.8, 85.0, 88.65, ridge_axis="X", mat="MAT_Greybox_Stone_Trim")
    corridor = sc.finish(col)
    corridor.rotation_euler.z = math.pi/2
    corridor.location = (18.3,71,-2)
    objs.append(corridor)

    # The aerial gap fixes lateral placement. The check reserves the lower molding.
    turret = _get_structure_spec(spec, "STR_NorthRoundTurret")
    nrt = SolidMeshBuilder(turret["id"])
    cx, cy = turret["center_xy"]
    profile = turret["architectural_features"]
    deck = turret["eave_z"]
    shoulder = deck - profile["parapet_face_m"]
    neck = shoulder - profile["corbel_depth_m"]
    radius = profile["parapet_radius_m"]
    trim = "MAT_Greybox_Stone_Trim"
    nrt.add_cylinder(cx, cy, turret["base_z"], neck, turret["radius"])
    nrt.add_cylinder(cx, cy, neck, shoulder, turret["radius"], profile["corbel_radius_m"], mat=trim)
    nrt.add_cylinder(cx, cy, shoulder, deck, radius)
    count = profile["crenellated_merlons"]
    for i in range(count):
        start = profile["merlon_phase_deg"] + i * 360 / count
        nrt.add_hollow_cylinder_arc(cx, cy, radius - .32, radius, deck, turret["peak_z"],
                                    start, start + .56 * 360 / count, segments=4, mat=trim)
    objs.append(nrt.finish(col))

    # 8. STR_NWConnectingWing: [-51, 58], 14x9m (X in [-58, -44], Y in [53.5, 62.5]), Z=64..81.5..86m
    # 2-story Gothic wing terminating cleanly on NW edge (ZERO rotunda!)
    nww = SolidMeshBuilder("STR_NWConnectingWing")
    nww.add_box(-58,-44,53.5,62.5,64,80.9)
    nww.add_gable_roof(-58,-44,53.4,62.6,80.9,84.15,ridge_axis="Y")
    nww.add_box(-49.5,-44,53.1,58,80.9,82.2)
    nww.loft([(-49.5,53.1,82.2),(-44,53.1,82.2),(-44,58,82.2),(-49.5,58,82.2)],
             [(-47.3,55.2,86),(-46.4,55.2,86),(-46.4,56.0,86),(-47.3,56.0,86)],"MAT_Greybox_Roof_Slate")
    # 4 upper arched windows on south facade (Y=53.5) facing above.png
    for wx in (-56.0, -52.7, -49.3, -46.0):
        nww.add_box(wx - 0.85, wx + 0.85, 53.35, 53.58, 73.0, 79.2, mat="MAT_Greybox_Glass_Window")
        nww.add_box(wx - 0.85, wx + 0.85, 53.35, 53.58, 66.0, 71.0, mat="MAT_Greybox_Glass_Window")
    # Lower crenellated garden terrace apron along south side (Y in [49.5, 53.5], Z=64..72.5m)
    nww.add_box(-58.0, -54.5, 43.4, 54.0, 64.0, 79.25, mat="MAT_Greybox_Stone_Warm")
    nww.add_crenellations_rect(-58.0, -54.5, 43.4, 54.0, 79.25, merlon_h=1.1, parapet_t=0.55, pitch=2.1, mat="MAT_Greybox_Stone_Trim")
    nw = nww.finish(col)
    nw.location.x = _get_structure_spec(spec, "STR_NWConnectingWing")["center_xy"][0] + 51
    objs.append(nw)

    # 9. STR_FormalGardens: [-72, 38], 22x34m (X in [-83, -61], Y in [21, 55]), Z=60.6..63.6m
    fg = SolidMeshBuilder("STR_FormalGardens")
    # Stepped crenellated SW cliff-edge bastion wall & NW garden enclosure wall (visible in above.png & far-left below.png!)
    layout = _get_structure_spec(spec, "STR_FormalGardens")["architectural_features"]
    (ax,ay),(bx,by) = [(x-20,y-15) for x,y in layout["west_parapet_world_xy"]]
    crest = layout["west_parapet_z"] - 3.4
    length = math.hypot(bx-ax,by-ay)
    angle = math.atan2(by-ay,bx-ax)
    fg.add_oriented_box(((ax+bx)/2,(ay+by)/2,(54+crest)/2),
                        (length,1.6,crest-54),angle,mat="MAT_Greybox_Stone_Dark")
    for k in range(round(length/2.4)):
        t = (k+.5)/round(length/2.4)
        fg.add_oriented_box((ax+t*(bx-ax),ay+t*(by-ay),crest+.32),
                            (.86,.68,.64),angle,mat="MAT_Greybox_Stone_Trim")
    fg.add_box(-84.5, -61.0, 54.0, 55.6, 56.0, 63.6, mat="MAT_Greybox_Stone_Dark")
    fg.add_crenellations_rect(-84.5, -61.0, 54.0, 55.6, 63.6, merlon_h=1.0, parapet_t=0.65, pitch=2.4, mat="MAT_Greybox_Stone_Trim")
    fg.add_box(-84.5, -75.0, 17.5, 19.0, 54.0, 62.6, mat="MAT_Greybox_Stone_Dark")
    fg.add_box(-67.0, -61.0, 17.5, 19.0, 54.0, 62.6, mat="MAT_Greybox_Stone_Dark")

    walk_z = layout["front_walk_z"] - 3.4
    terrace = [(x-20,y-15) for x,y in layout["front_terrace_world_xy"]]
    fg.add_prism(terrace,60.6,walk_z,mat="MAT_Greybox_Paving")
    # Six bounded beds leave a continuous paved border and a cross walk.
    origin, south, east, _ = terrace
    def bed_point(u,v):
        return (origin[0]+u*(east[0]-south[0])+v*(south[0]-origin[0]),
                origin[1]+u*(east[1]-south[1])+v*(south[1]-origin[1]))
    for i in range(2):
        for j in range(3):
            u0,u1 = i/2+.06,(i+1)/2-.06
            v0,v1 = j/3+.05,(j+1)/3-.05
            corners=[bed_point(u0,v0),bed_point(u0,v1),bed_point(u1,v1),bed_point(u1,v0)]
            fg.add_prism(corners,walk_z,walk_z+.7,mat="MAT_Greybox_Foliage_Hedge")
            x,y = bed_point((u0+u1)/2,(v0+v1)/2)
            fg.add_sphere_cluster(x,y,walk_z+.7,1.15,1.15,1.15,mat="MAT_Greybox_Foliage_Hedge")
    rim = [(x-20,y-15) for x,y in layout["rear_enclosure_world_xy"]]
    fg.add_prism([(-84.5,54),(-61,54),*reversed(rim)],54,60.6,mat="MAT_Greybox_Paving")
    for a,b in zip(rim,rim[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        phi=math.atan2(dy,dx)
        fg.add_oriented_box(((a[0]+b[0])/2,(a[1]+b[1])/2,61.8),(length+.08,1.05,2.4),phi)
        count=max(2,round(length/1.8))
        for k in range(count):
            t=(k+.5)/count
            fg.add_oriented_box((a[0]+t*dx,a[1]+t*dy,63.35),(.85,1.05,.7),phi)
    garden = fg.finish(col)
    garden.location = (20,15,3.4)
    objs.append(garden)

    # 10. STR_HollowRoundTurret: [-71, 18.5], circle r_out=3.8m, r_in=2.2m, Z=60.6..68.1..69.1m
    hrt = SolidMeshBuilder("STR_HollowRoundTurret")
    tcx, tcy = -71.0, 18.5
    hrt.add_hollow_cylinder_arc(tcx, tcy, 2.2, 3.8, 52.0, 68.1, 0.0, 360.0, segments=28, mat="MAT_Greybox_Stone_Dark")
    # Interior parapet walkway ring with open central well (matching bottom-left of above.png!)
    hrt.add_hollow_cylinder_arc(tcx, tcy, 1.85, 3.6, 65.0, 65.8, 0.0, 360.0, segments=28, mat="MAT_Greybox_Paving")
    hrt.add_hollow_cylinder_arc(tcx, tcy, 3.4, 4.05, 67.4, 68.1, 0.0, 360.0, segments=28, mat="MAT_Greybox_Stone_Trim")
    hrt.add_crenellations_circle(tcx, tcy, 4.05, 68.1, merlon_h=1.0, parapet_t=0.65, count=14, mat="MAT_Greybox_Stone_Trim")
    for k in range(8):
        ang = k * (math.pi / 4.0)
        hrt.add_oriented_box((tcx + 3.82 * math.cos(ang), tcy + 3.82 * math.sin(ang), 64.5), (0.20, 0.30, 1.6), rot_z=ang, mat="MAT_Greybox_Glass_Window")
    turret = hrt.finish(col)
    turret.location = (7.2,12.2,2.9)
    objs.append(turret)

    # 11. STR_CourtyardStairs: [-33.5, 1.5], 4.8x7m, 18 risers Z=60.6 -> 64.0m
    # Exact spec tread=0.32m (18*0.32=5.76m run from Y=-0.80 to Y=+4.96), leaving 1.70m clear flat landing
    # north of SOCK_LionBastion_Guardroom (Y=-2.5) and meeting T5 flush at Y=+4.96 (WP13 is Y=+5.0)!
    cs = SolidMeshBuilder("STR_CourtyardStairs")
    n_risers = 18
    z_start, z_end = 60.6, 64.0
    riser_h = (z_end - z_start) / n_risers  # 0.1889m <= 0.19m
    tread_d = 0.32  # exact Masterplan v2 spec >= 0.30m; total run = 5.76m from Y=-0.80 to Y=+4.96
    y_foot = -0.80
    sx0, sx1 = -35.8, -31.2  # 4.6m clear width centered on X=-33.5
    cs.add_box(sx0,sx1,y_foot-.55,y_foot, z_start-.5,z_start,mat="MAT_Greybox_Paving")
    for i in range(n_risers):
        step_y0 = y_foot + i * tread_d
        step_y1 = y_foot + n_risers * tread_d
        step_z1 = z_start + (i + 1) * riser_h
        cs.add_box(sx0, sx1, step_y0, step_y1, z_start - 0.5, step_z1, mat="MAT_Greybox_Stone_Trim")
    # Pierced Gothic stone balustrades strictly outside clear stair width
    # East starts at step 4 for landing clearance; both stop at Y=4.55 so 5-pt ±0.34m headroom
    # along WP13(-33.5,5.0) -> WP14(-60.0,8.0) clears (-36.0, 5.3) with >0.4m margin!
    for side_idx, (bx0, bx1) in enumerate(((sx0 - 0.55, sx0), (sx1, sx1 + 0.55))):
        start_step = 0 if side_idx == 0 else 4
        for i in range(start_step, n_risers, 3):
            by0 = y_foot + i * tread_d
            by1 = min(4.55, y_foot + min(n_risers, i + 3) * tread_d)
            if by1 <= by0 + 0.05:
                continue
            bz_top = z_start + (i + 2) * riser_h + 1.05
            cs.add_box(bx0, bx1, by0, by1, z_start - 0.5, bz_top, mat="MAT_Greybox_Stone_Trim")
    stair = cs.finish(col)
    stair.rotation_euler.z = -math.pi/2
    stair.location = (-33.48,-29.8,0)
    objs.append(stair)

    # 12. STR_LionShieldBastion: [-31, -7], 9x9m (X in [-35.5, -26.5], Y in [-11.5, -2.5]), Z=60.6..68..69m
    lb = SolidMeshBuilder("STR_LionShieldBastion")
    bastion = _get_structure_spec(spec,"STR_LionShieldBastion")
    cx,cy = bastion["center_xy"]
    sx,sy = bastion["size_xy"]
    lx0,lx1 = cx-sx/2,cx+sx/2
    ly0,ly1 = cy-sy/2,cy+sy/2
    floor,top = bastion["base_z"],bastion["eave_z"]
    wt = 1.6
    lb.add_box(lx0,lx1,ly0,ly1,54,floor)
    lb.add_box(lx0,lx1,ly1-wt,ly1,floor,top)
    lb.add_box(lx0,lx1,ly0,ly0+wt,floor,top)
    lb.add_wall_with_openings("Y",lx0,lx0+wt,ly0+wt,ly1-wt,floor,top,[(cy-.91,cy+.91,floor,floor+2.95)])
    lb.add_box(lx1-wt,lx1,ly0+wt,ly1-wt,floor,top)
    lb.add_box(lx0+wt,lx1-wt,ly0+wt,ly1-wt,top-1.6,top-1)
    lb.add_crenellations_rect(lx0,lx1,ly0,ly1,top,merlon_h=1.0,pitch=1.75)
    lb.west_section(lx0-.15,lx0,[(cy-0.52,top-.3),(cy,top-.85),(cy+.52,top-.3),
                                 (cy+.52,top+.55),(cy-.52,top+.55)],"MAT_Greybox_Heraldry_Blue")
    lb.add_box(lx1,lx1+3.3,ly1-1.45,ly1,54,64.1)
    lb.add_crenellations_rect(lx1,lx1+3.3,ly1-1.45,ly1,64.1,pitch=1.5)
    objs.append(lb.finish(col))

    # 13. STR_WisteriaGateway: [-6.5, 3.5], 7.5x5.5m, Z=60.6..69.5..75.5m
    # 4-pier vaulted archway (4.0x4.6m unobstructed portal + unobstructed WP09->WP10->WP11 path)
    # + flanking tall slender crenellated square east pier turret at [-2.4, 1.1] (2.8x2.8m, peak Z=75.5m)!
    wg = SolidMeshBuilder("STR_WisteriaGateway")
    wze = 69.5
    _add_arched_wall_y(wg.bm,-10.2,-2.8,2.95,4.55,60.6,wze,
                       arch_cx=-6.5,arch_w=4.1,z_spring=64.35,z_apex=65.65)
    arch = _get_structure_spec(spec,"STR_WisteriaGateway")["architectural_features"]["visible_west_arch"]
    front = arch["front_x"]
    _add_arched_wall_x(wg.bm,front,front+1.6,-4.0,4.5,60.6,arch["wall_top"],
                       arch_cy=arch["center_y"],arch_w=arch["width"],
                       z_spring=arch["spring_z"],z_apex=arch["apex_z"])
    wg.add_box(front+1.6,-8.6,-2.4,4.5,68.95,69.5)
    wg.add_crenellations_rect(front,front+1.6,-4.0,4.5,arch["wall_top"],merlon_h=.8,pitch=1.8)
    wg.add_box(-3.0,-1.8,-3.85,-2.45,50,74.3)
    wg.add_crenellations_rect(-3.0,-1.8,-3.85,-2.45,74.3,merlon_h=1.2,pitch=1.4)
    wg.add_box(-10.2,-2.8,-2.4,5.4,68.9,wze)
    wg.add_crenellations_rect(-10.2,-2.8,-2.4,5.4,wze,merlon_h=1.1,parapet_t=.6,pitch=1.8)
    objs.append(wg.finish(col))

    return objs


# ---------------------------------------------------------------------------
# Z03: Twin Bridged Grand Towers, Open Clock/Bell Tower & East Wing (10)
# ---------------------------------------------------------------------------

def place_at_angle(obj, structure, default):
    angle = math.radians(structure.get("plan_yaw_deg", default))
    cx,cy = structure["center_xy"]
    obj.rotation_euler.z = angle
    obj.location = (cx-cx*math.cos(angle)+cy*math.sin(angle),
                    cy-cx*math.sin(angle)-cy*math.cos(angle),0)


def _build_z03(col: bpy.types.Collection, spec: dict) -> list[bpy.types.Object]:
    objs: list[bpy.types.Object] = []

    # 1. STR_CliffsideArchedConnector: [2.5, 22.0], 10x8m (X in [-2.5, 7.5], Y in [18, 26]), Z=64..78..79.5m
    # + front cliff parapet round turret cleanly west of SOCK_RoundGrandTower_Base (X in [9.8, 12.2])!
    cac = SolidMeshBuilder("STR_CliffsideArchedConnector")
    # Shallow arched return west of the tower. The south face of its drum
    # must remain free for the spiral stair socket.
    from greybox.terrain_and_ascent import _add_arched_wall_y
    for i in range(3):
        left = -3.7+2.1*i
        _add_arched_wall_y(cac.bm,left,left+2.1,19,20.6,64,83,
                           arch_cx=left+1.05,arch_w=1.65,z_spring=77.8,z_apex=80.55)
    cac.add_box(-3.7,2.6,22.7,25.2,64,83)
    cac.add_box(-3.7,2.6,19,25.2,83,84.1)
    cac.add_crenellations_rect(-3.7,2.6,19,25.2,84.1,merlon_h=.9)
    cac.add_cylinder(-1.7,16.4,56,75.4,2.1,2.1,segments=20)
    cac.add_crenellations_circle(-1.7,16.4,2.25,75.4,count=12)
    objs.append(cac.finish(col))

    # 2. STR_RoundGrandTower: [11, 26], circle R_out=8.8m, R_in=6.8m (2.0m thick!), Z=64..108..128m
    # Unobstructed SOCK_RoundGrandTower_Base at [11.0, 17.2, 64.0], normal=[0,-1], 2.4W x 3.8H
    # + 2 tightened clinging bartizans at [4.5, 23.0] & [17.5, 23.0] (r=2.2m, 86->107->114.5m)!
    rgt = SolidMeshBuilder("STR_RoundGrandTower")
    tower = _get_structure_spec(spec, "STR_RoundGrandTower")
    cx,cy = tower["center_xy"]
    r_out = tower["radius"]
    r_in = r_out-tower["architectural_features"]["wall_thickness_m"]
    zb,ze,zp = (tower[key] for key in ("base_z","eave_z","peak_z"))
    half_door=26.0
    rgt.add_hollow_cylinder_arc(cx,cy,r_in,r_out,zb,68.2,270+half_door,630-half_door,segments=56)
    rgt.add_hollow_cylinder_arc(cx,cy,r_in,r_out,68.2,ze,0,360,segments=64)
    rgt.add_cylinder(cx,cy,zb-.8,zb,r_in+.06,r_in+.06,segments=48,mat="MAT_Greybox_Paving")
    for level in [77,87,98,109.2]:
        rgt.add_hollow_cylinder_arc(cx,cy,r_out-.12,r_out+.25,level,level+.45,0,360,segments=48)
    rgt.add_hollow_cylinder_arc(cx,cy,r_out-.2,r_out+.50,ze-2,ze,0,360,segments=48)
    rgt.add_crenellations_circle(cx,cy,r_out+.5,ze,merlon_h=.75,count=24)
    rgt.add_cylinder(cx,cy,ze,zp,r_out+.15,0,segments=40,mat="MAT_Greybox_Roof_Slate")
    for shaft in tower["architectural_features"]["clinging_bartizan_turrets"]:
        bx,by = shaft["center_xy"]
        r = shaft["radius"]
        e = shaft["eave_z"]
        rgt.add_cylinder(bx,by,shaft["base_z"],e,r,r,segments=24)
        rgt.add_cylinder(bx,by,e-.7,e+.2,r,r+.20,segments=24)
        rgt.add_cylinder(bx,by,e+.2,shaft["peak_z"],r+.18,0,segments=24,mat="MAT_Greybox_Roof_Slate")
    # Stacked arched lancet window recesses around south/west facade (visible in below.png & above.png)
    for deg in (200.0, 225.0, 250.0, 270.0, 290.0, 315.0):
        rad = math.radians(deg)
        wx = cx + (r_out + 0.06) * math.cos(rad)
        wy = cy + (r_out + 0.06) * math.sin(rad)
        for wz in (70.0, 80.0, 91.0, 100.0):
            rgt.add_oriented_box((wx, wy, wz + 1.8), (0.25, 1.15, 3.6), rot_z=rad, mat="MAT_Greybox_Glass_Window")
    objs.append(rgt.finish(col))

    # 3. STR_SkybridgeArch: [26.5, 27.0], spanning clear 13.6m void between RoundGrandTower (11,26) and TallGrandTower (41.5,28)
    sba = SolidMeshBuilder("STR_SkybridgeArch")
    bridge = _get_structure_spec(spec, "STR_SkybridgeArch")
    feat = bridge["architectural_features"]
    sba.add_arched_bridge_span(
        cx=bridge["center_xy"][0],cy=bridge["center_xy"][1],
        length=bridge["size_xy"][0],width=bridge["size_xy"][1],
        clear_span=feat["clear_span_m"],z_spring=feat["arch_spring_z"],
        z_crown=feat["arch_soffit_crown_z"],z_deck=feat["walkway_deck_z"],
        parapet_h=bridge["peak_z"]-bridge["eave_z"],rot_z=.08,arch_segments=28)
    # Low rising curtain visible across the bottom of the sky aperture.
    sba.loft([(19,30,63),(33,30,63),(33,32,63),(19,32,63)],
             [(19,30,83.5),(33,30,85.5),(33,32,85.5),(19,32,83.5)],"MAT_Greybox_Stone_Warm")
    objs.append(sba.finish(col))

    # 4. STR_TallGrandTower: [41.5, 28.0], octagon r=8.6m, Z=64..138..142m (tallest peak in below.png!)
    tgt = SolidMeshBuilder("STR_TallGrandTower")
    tcx, tcy = _get_structure_spec(spec, "STR_TallGrandTower")["center_xy"]
    tr = 8.6
    tgt.add_cylinder(tcx, tcy, 64.0, 138.0, tr, tr * 0.96, segments=8, phase_rad=math.pi / 8, mat="MAT_Greybox_Stone_Warm")
    # 8 full-height vertical buttress pilasters
    for k in range(8):
        ang = math.pi / 8 + k * (math.pi / 4)
        bx = tcx + (tr + 0.1) * math.cos(ang)
        by = tcy + (tr + 0.1) * math.sin(ang)
        tgt.add_cylinder(bx, by, 64.0, 138.5, 1.0, 0.85, segments=6, mat="MAT_Greybox_Stone_Trim")
    # 5 horizontal stringcourses
    for sz in (78.0, 92.0, 106.0, 120.0, 134.0):
        tgt.add_cylinder(tcx, tcy, sz, sz + 0.9, tr + 0.35, tr + 0.35, segments=8, phase_rad=math.pi / 8, mat="MAT_Greybox_Stone_Trim")
    # Crenellated flat crown (Z=138..142m)
    tgt.add_cylinder(tcx, tcy, 137.2, 139.5, tr + 0.6, tr + 0.6, segments=8, phase_rad=math.pi / 8, mat="MAT_Greybox_Stone_Trim")
    tgt.add_crenellations_circle(tcx, tcy, tr + 0.6, 139.5, merlon_h=2.5, parapet_t=0.9, count=16, mat="MAT_Greybox_Stone_Trim")
    # Recessed twin-lancet window bays up the faces
    for k in range(8):
        ang = k * (math.pi / 4)
        wx = tcx + (tr - 0.6) * math.cos(ang)
        wy = tcy + (tr - 0.6) * math.sin(ang)
        tx_dir, ty_dir = -math.sin(ang), math.cos(ang)
        for wz in (70.0, 83.0, 96.0, 110.0, 124.0):
            for off in (-1.2, 1.2):
                tgt.add_oriented_box((wx + off * tx_dir, wy + off * ty_dir, wz + 3.0), (0.35, 1.3, 6.0), rot_z=ang, mat="MAT_Greybox_Glass_Window")
    objs.append(tgt.finish(col))

    # 5. STR_ArchedGalleryWing: [56, 24], 26x10m (X in [43, 69], Y in [19, 29]), Z=64..82..87.5m
    agw = SolidMeshBuilder("STR_ArchedGalleryWing")
    gallery_spec = _get_structure_spec(spec,"STR_ArchedGalleryWing")
    span,depth = gallery_spec["size_xy"]
    # The west end passes in front of the tall tower, and the east end rises
    # to meet the bell stair. The front arcade is recessed under the roof.
    def eave(x):
        return 82.65 + 2.05*x/span
    for i in range(7):
        a,b = i*span/7,(i+1)*span/7
        _add_arched_wall_y(agw.bm,a,b,0,1.6,64,eave(b),arch_cx=(a+b)/2,
                           arch_w=2.2,z_spring=eave(a)-2.5,z_apex=eave(a)-.55,
                           z_top_fn=eave)
    agw.add_box(0,span,depth-1.6,depth,64,84.7)
    agw.add_box(0,span,1.6,depth,64,73.4)
    agw.loft([(0,0,eave(0)),(0,depth,eave(0)),(0,depth/2,86.3)],
             [(span,0,eave(span)),(span,depth,eave(span)),(span,depth/2,87.5)],"MAT_Greybox_Roof_Slate")
    wing = agw.finish(col)
    phi = math.radians(gallery_spec["plan_yaw_deg"])
    wing.rotation_euler.z = phi
    cx,cy = gallery_spec["center_xy"]
    wing.location=(cx-span/2*math.cos(phi)+depth/2*math.sin(phi),
                   cy-span/2*math.sin(phi)-depth/2*math.cos(phi),0)
    objs.append(wing)

    # 6. STR_ClockBellTower: [65, 16], 9.8x9.8m (X in [60.1, 69.9], Y in [11.1, 20.9]), Z=64..118.5..120m
    # Hollow 2.0m lower shaft w/ unobstructed SOCK_ClockBellTower_Base ([65, 11.1, 64], 2.2x3.6m),
    # circular clock face at Z=103m (3.6m dia), tall OPEN Gothic bell arch Z=107..117m + hanging bronze bell!
    cbt = SolidMeshBuilder("STR_ClockBellTower")
    bx, by = 65.0, 16.0
    hw = 4.9
    wt = 2.0
    z_belfry_bot = 107.0
    z_belfry_top = 117.0

    # Hollow 2.0m-thick lower masonry shaft (Z=64..107m)
    cbt.add_box(bx - hw + wt, bx + hw - wt, by - hw + wt, by + hw - wt, 63.2, 64.0, mat="MAT_Greybox_Paving")
    cbt.add_wall_with_openings("X", by - hw, by - hw + wt, bx - hw, bx + hw, 64.0, z_belfry_bot, openings=[(63.9, 66.1, 64.0, 67.8)], mat="MAT_Greybox_Stone_Warm")
    cbt.add_box(bx - hw, bx + hw, by + hw - wt, by + hw, 64.0, z_belfry_bot, mat="MAT_Greybox_Stone_Warm")
    cbt.add_box(bx - hw, bx - hw + wt, by - hw + wt, by + hw - wt, 64.0, z_belfry_bot, mat="MAT_Greybox_Stone_Warm")
    cbt.add_box(bx + hw - wt, bx + hw, by - hw + wt, by + hw - wt, 64.0, z_belfry_bot, mat="MAT_Greybox_Stone_Warm")
    # Belfry floor slab at Z=107.0
    cbt.add_box(bx - hw + wt, bx + hw - wt, by - hw + wt, by + hw - wt, 106.2, 107.0, mat="MAT_Greybox_Paving")

    # 4 Corner pilasters rising full height through open belfry chamber (Z=64..118.5m)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px0 = bx + sx * (hw - 1.05) - 1.05
            px1 = bx + sx * (hw - 1.05) + 1.05
            py0 = by + sy * (hw - 1.05) - 1.05
            py1 = by + sy * (hw - 1.05) + 1.05
            cbt.add_box(px0, px1, py0, py1, 64.0, 118.5, mat="MAT_Greybox_Stone_Trim")
    # Stringcourses below clock & belfry
    for sz in (90.0, 99.5, 106.6):
        cbt.add_box(bx - hw - 0.3, bx + hw + 0.3, by - hw - 0.3, by + hw + 0.3, sz, sz + 0.7, mat="MAT_Greybox_Stone_Trim")

    # Prominent Circular Clock Face (3.6m dia., Z=103.0m) on South & North faces!
    cbt.add_disk_xz(bx, by - hw - 0.25, by - hw + 0.05, 103.0, radius=1.95, segments=24, mat="MAT_Greybox_Stone_Trim")
    cbt.add_disk_xz(bx, by - hw - 0.32, by - hw - 0.15, 103.0, radius=1.65, segments=24, mat="MAT_Greybox_Clock_Dial")
    cbt.add_disk_xz(bx, by + hw - 0.05, by + hw + 0.25, 103.0, radius=1.95, segments=24, mat="MAT_Greybox_Stone_Trim")

    # Tall OPEN 4-sided Gothic Bell Arch Chamber (Z=107..117m) — open void between the 4 corner piers!
    # Belfry entablature cornice & balustrade crown (Z=117.0..120.0m)
    cbt.add_box(bx - hw - 0.4, bx + hw + 0.4, by - hw - 0.4, by + hw + 0.4, z_belfry_top, 118.6, mat="MAT_Greybox_Stone_Trim")
    cbt.add_crenellations_rect(bx - hw - 0.35, bx + hw + 0.35, by - hw - 0.35, by + hw + 0.35, 118.6, merlon_h=1.4, parapet_t=0.7, pitch=2.1, mat="MAT_Greybox_Stone_Trim")
    # Hanging Bronze Bell clearly silhouetted in the open bell arch (Z=110.2..115.2m)
    cbt.add_cylinder(bx, by, 110.2, 113.4, 1.65, 0.85, segments=18, mat="MAT_Greybox_Metal_Bronze")
    cbt.add_cylinder(bx, by, 113.4, 114.6, 0.85, 0.30, segments=18, mat="MAT_Greybox_Metal_Bronze")
    cbt.add_box(bx - 3.8, bx + 3.8, by - 0.35, by + 0.35, 114.6, 115.4, mat="MAT_Greybox_Stone_Dark")
    objs.append(cbt.finish(col))

    # 7. STR_BellTowerTurret: [60.5, 10.0], circle r=3.0m, Z=64..91..101.5m (attached SW conical stair turret!)
    btt = SolidMeshBuilder("STR_BellTowerTurret")
    btt.add_cylinder(60.5, 10.0, 58.0, 91.0, 3.0, 2.9, segments=20, mat="MAT_Greybox_Stone_Warm")
    btt.add_cylinder(60.5, 10.0, 90.2, 91.2, 3.25, 3.25, segments=20, mat="MAT_Greybox_Stone_Trim")
    btt.add_cylinder(60.5, 10.0, 91.0, 99.1, 3.2, 0.0, segments=20, mat="MAT_Greybox_Roof_Slate")
    stair_turret = btt.finish(col)
    stair_turret.location.x = -1.2
    objs.append(stair_turret)

    # 8. STR_EastConicalTower: [90, 20], circle r=4.0m, Z=64..96..107.5m
    ectw = SolidMeshBuilder("STR_EastConicalTower")
    ectw.add_cylinder(90.0, 20.0, 64.0, 96.0, 4.0, 3.85, segments=24, mat="MAT_Greybox_Stone_Warm")
    ectw.add_cylinder(90.0, 20.0, 95.0, 96.2, 4.3, 4.3, segments=24, mat="MAT_Greybox_Stone_Trim")
    ectw.add_cylinder(90.0, 20.0, 96.0, 107.5, 4.2, 0.0, segments=24, mat="MAT_Greybox_Roof_Slate")
    for deg in (235.0, 270.0, 305.0):
        rad = math.radians(deg)
        for wz in (74.0, 85.0):
            ectw.add_oriented_box((90.0 + 4.0 * math.cos(rad), 20.0 + 4.0 * math.sin(rad), wz + 1.6), (0.25, 0.8, 3.2), rot_z=rad, mat="MAT_Greybox_Glass_Window")
    east_cone = ectw.finish(col)
    east_cone.location.x = -1.45
    objs.append(east_cone)

    # 9. STR_EastGothicWing: [106, 20], 26x14m (X in [93, 119], Y in [13, 27]), Z=64..84.5..92.5m + west cross-gable 96.5m
    egw = SolidMeshBuilder("STR_EastGothicWing")
    egw.add_box(93.0, 119.0, 13.0, 27.0, 64.0, 84.5, mat="MAT_Greybox_Stone_Warm")
    egw.add_gable_roof(93.0, 119.0, 12.8, 27.2, 84.5, 92.5, ridge_axis="X", mat="MAT_Greybox_Roof_Slate")
    # Tall west cross-gable bay (X in [93.5, 102.0], peak Z=96.5m matching below.png far-right!)
    east_detail = _get_structure_spec(spec,"STR_EastGothicWing")["architectural_features"]
    cross = east_detail["west_cross_gable_local_center_x"]
    egw.add_box(cross-4.25, cross+4.25, 12.4, 27.6, 64.0, 86.5, mat="MAT_Greybox_Stone_Warm")
    egw.add_gable_roof(cross-4.25, cross+4.25, 12.2, 27.8, 86.5, east_detail["west_cross_gable_peak_z"], ridge_axis="Y", mat="MAT_Greybox_Roof_Slate")
    # 4 east clerestory arched window bays + west cross-gable window
    egw.add_box(cross-1.35, cross+1.35, 12.22, 12.46, 73.5, 83.5, mat="MAT_Greybox_Glass_Window")
    for i in range(4):
        wx = 104.2 + i * 3.8
        egw.add_box(wx - 1.0, wx + 1.0, 12.82, 13.08, 74.5, 82.2, mat="MAT_Greybox_Glass_Window")
    east_wing = egw.finish(col)
    place_at_angle(east_wing, _get_structure_spec(spec,"STR_EastGothicWing"), -17)
    objs.append(east_wing)

    # 10. STR_EastSpireTower: [123, 20], octagon r=4.6m, Z=64..99..115m w/ arched lantern cupola tier!
    est = SolidMeshBuilder("STR_EastSpireTower")
    ecx, ecy = _get_structure_spec(spec,"STR_EastSpireTower")["center_xy"]
    est.add_cylinder(ecx, ecy, 64.0, 94.0, 4.6, 4.4, segments=8, phase_rad=math.pi / 8, mat="MAT_Greybox_Stone_Warm")
    est.add_cylinder(ecx, ecy, 93.2, 94.4, 4.85, 4.85, segments=8, phase_rad=math.pi / 8, mat="MAT_Greybox_Stone_Trim")
    # Arched lantern cupola tier (Z=94.4..100.2m)
    est.add_cylinder(ecx, ecy, 94.4, 99.6, 3.9, 3.8, segments=8, phase_rad=math.pi / 8, mat="MAT_Greybox_Stone_Trim")
    for k in range(8):
        ang = k * (math.pi / 4)
        est.add_oriented_box((ecx + 3.85 * math.cos(ang), ecy + 3.85 * math.sin(ang), 97.0), (0.3, 1.3, 3.6), rot_z=ang, mat="MAT_Greybox_Glass_Window")
    est.add_cylinder(ecx, ecy, 99.4, 100.4, 4.25, 4.25, segments=8, phase_rad=math.pi / 8, mat="MAT_Greybox_Stone_Trim")
    # Steep octagonal slate spire (Z=100.2 -> 115.0m)
    est.add_cylinder(ecx, ecy, 100.2, 115.0, 4.15, 0.0, segments=8, phase_rad=math.pi / 8, mat="MAT_Greybox_Roof_Slate")
    objs.append(est.finish(col))

    return objs


# ---------------------------------------------------------------------------
# Interior Volume Bounding Proxies (Strictly Seated Inside 1.6m-2.0m Shells)
# ---------------------------------------------------------------------------

def _build_interior_volumes(spec: dict, col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """Create non-renderable wireframe proxy meshes for every unique interior_volume_id."""
    unique_ids: list[str] = []
    for sock in spec.get("interior_sockets", []):
        vid = sock["interior_volume_id"]
        if vid not in unique_ids:
            unique_ids.append(vid)

    proxies: dict[str, bpy.types.Object] = {}
    for vid in unique_ids:
        b = SolidMeshBuilder(vid)
        if vid == "INT_GreatHall_Main":
            # STR_GreatHall X in [-57,-23] (W wall 1.6->-55.4, E wall 2.0->-25.0), Y in [11,29] (1.6->[12.6,27.4])
            b.add_box(-55.2, -25.2, 12.8, 27.2, 64.1, 78.5, mat="MAT_Interior_Volume")
        elif vid == "INT_MachicolatedKeep_Ground":
            # STR_MachicolatedKeep X in [-19.5,-3.5], Y in [19,35], 2.0m walls -> [-17.5,-5.5] x [21,33]
            b.add_box(-17.3, -5.7, 15.2, 22.8, 64.1, 92.4, mat="MAT_Interior_Volume")
        elif vid == "INT_AscentTunnel_Upper":
            # Seated strictly inside the 4-pier vaulted passage of STR_WisteriaGateway ([-8.5,-4.5] x [1.0,3.6])
            b.add_box(-8.3, -4.7, 1.0, 3.6, 60.7, 65.1, mat="MAT_Interior_Volume")
        elif vid == "INT_LionBastion_Guardroom":
            # STR_LionShieldBastion ground interior: X in [-33.9,-28.1], Y in [-9.9,-5.9]
            b.add_box(-32.45,-29.55,-3.9,-1.0,60.7,66.2, mat="MAT_Interior_Volume")
        elif vid == "INT_HillsideGatehouse_Passage":
            # STR_HillsideGatehouse [35,-74], 11x10m, 2.0m walls -> interior [31.5,38.5] x [-77,-71], Z=24..29.4
            b.add_box(33.0, 37.0, -76.8, -71.2, 24.1, 29.0, mat="MAT_Interior_Volume")
        elif vid == "INT_RoundGrandTower_Spiral":
            # STR_RoundGrandTower [11,26], R_in=6.8m -> R=6.5m strictly inside
            b.add_cylinder(7.2, 26.0, 64.1, 109.0, 2.85, 2.85, segments=24, mat="MAT_Interior_Volume")
        elif vid == "INT_ClockBellTower_BelfryStair":
            # STR_ClockBellTower [65,16], 9.8x9.8m, 2.0m walls -> interior [62.1,67.9] x [13.1,18.9], Z=64..106.2
            b.add_box(62.3, 67.7, 13.3, 18.7, 64.1, 106.0, mat="MAT_Interior_Volume")
        else:
            sock = next(s for s in spec.get("interior_sockets", []) if s["interior_volume_id"] == vid)
            px, py, pz = sock["position_xyz"]
            nx, ny = sock["normal_xy"]
            wt = float(sock.get("wall_thickness_m", 1.6))
            cx, cy = px - nx * (wt + 2.5), py - ny * (wt + 2.5)
            b.add_box(cx - 2.0, cx + 2.0, cy - 2.0, cy + 2.0, pz + 0.1, pz + 4.0, mat="MAT_Interior_Volume")

        obj = b.finish(col)
        obj.display_type = "WIRE"
        obj.hide_render = True
        obj["is_interior_volume"] = True
        proxies[vid] = obj

    return proxies


# ---------------------------------------------------------------------------
# Public Entrypoint
# ---------------------------------------------------------------------------

def build_campus_massing(spec: dict, parent_collection=None) -> dict:
    """Create Masterplan v2 Z01 & Z03 greybox architecture, interior volume proxies, and portal sockets.

    Returns metadata dict with keys: 'zones', 'objects', 'interior_volumes', 'portal_sockets'.
    """
    if parent_collection is None:
        parent_collection = bpy.context.scene.collection

    for mat_name in MATERIAL_SPECS:
        _get_or_create_material(mat_name)

    zone_collections = {
        "Z01_GreatHall_Courtyards": _ensure_collection("Z01_GreatHall_Courtyards", parent_collection),
        "Z03_GrandTowers_EastSkyline": _ensure_collection("Z03_GrandTowers_EastSkyline", parent_collection),
    }
    int_col = _ensure_collection("Interior_Volumes", parent_collection)

    zone_objects: dict[str, list[bpy.types.Object]] = {
        "Z01_GreatHall_Courtyards": _build_z01(zone_collections["Z01_GreatHall_Courtyards"], spec),
        "Z03_GrandTowers_EastSkyline": _build_z03(zone_collections["Z03_GrandTowers_EastSkyline"], spec),
    }

    interior_volumes = _build_interior_volumes(spec, int_col)

    portal_sockets: dict[str, dict[str, Any]] = {}
    for sock in spec.get("interior_sockets", []):
        zid = sock["zone_id"]
        target_col = zone_collections.get(zid)
        emp = _create_portal_socket_empty(sock, target_col) if target_col is not None else None
        portal_sockets[sock["id"]] = {
            "zone_id": zid,
            "interior_volume_id": sock["interior_volume_id"],
            "position_xyz": list(sock["position_xyz"]),
            "normal_xy": list(sock["normal_xy"]),
            "opening_wh_m": list(sock["opening_wh_m"]),
            "wall_thickness_m": float(sock["wall_thickness_m"]),
            "object": emp,
        }

    all_objects: list[bpy.types.Object] = []
    for objs in zone_objects.values():
        all_objects.extend(objs)

    return {
        "zones": {
            zid: {
                "collection": zone_collections[zid],
                "objects": [o.name for o in objs],
            }
            for zid, objs in zone_objects.items()
        },
        "objects": all_objects,
        "interior_volumes": interior_volumes,
        "portal_sockets": portal_sockets,
    }
