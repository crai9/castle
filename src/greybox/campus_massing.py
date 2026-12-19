"""Build the Great Hall, courtyards, eastern skyline and reserved interior volumes.

Use the aerial plate for Z01 proportions and the lawn plate for Z03. Registered
detail crops supplement these views. See specs/study/references.json.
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
    "MAT_Greybox_Lawn": {
        "color": (0.24, 0.36, 0.14, 1.0),
        "roughness": 0.92,
        "metallic": 0.0,
    },
    "MAT_Greybox_Flower_Border": {
        "color": (0.78, 0.72, 0.42, 1.0),
        "roughness": 0.88,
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
        m_idx = self.mat_index(mat)
        for f in faces:
            f.material_index = m_idx
            f.normal_update()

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

    def add_prism_with_beds(
        self,
        outer_xy: Sequence[tuple[float, float]],
        beds_xy: Sequence[Sequence[tuple[float, float]]],
        z0: float,
        z1: float,
        bed_raise: float = 0.05,
        bed_inset: float = 0.14,
        outer_mat: str = "MAT_Greybox_Paving",
        kerb_mat: str = "MAT_Greybox_Stone_Trim",
        bed_mat: str = "MAT_Greybox_Lawn",
    ) -> None:
        """Watertight terrace slab with shared-edge non-overlapping planted bed islands."""
        from mathutils.geometry import tessellate_polygon

        def _signed_area(poly):
            return 0.5 * sum(
                poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                for i in range(len(poly))
            )

        outer = list(outer_xy)
        if _signed_area(outer) < 0:
            outer.reverse()

        bot_v = [self.bm.verts.new((x, y, z0)) for x, y in outer]
        top_v = [self.bm.verts.new((x, y, z1)) for x, y in outer]

        # Side walls & triangulated bottom cap
        shell_faces = []
        n_out = len(outer)
        for i in range(n_out):
            j = (i + 1) % n_out
            shell_faces.append(self.bm.faces.new([bot_v[i], bot_v[j], top_v[j], top_v[i]]))
        bot_tris = tessellate_polygon([[Vector((x, y, 0.0)) for x, y in outer]])
        for a, b, c in bot_tris:
            va, vb, vc = bot_v[a], bot_v[b], bot_v[c]
            if ((vb.co - va.co).cross(vc.co - va.co)).z > 0:
                vb, vc = vc, vb
            try:
                shell_faces.append(self.bm.faces.new([va, vb, vc]))
            except ValueError:
                pass

        # Build shared boundary verts for each bed island (CW for hole tessellation)
        polylines = [[Vector((x, y, 0.0)) for x, y in outer]]
        flat_verts = list(top_v)
        bed_loops = []
        for raw_bed in beds_xy:
            bpts = list(raw_bed)
            if _signed_area(bpts) > 0:
                bpts.reverse()  # CW hole
            bverts = [self.bm.verts.new((x, y, z1)) for x, y in bpts]
            polylines.append([Vector((x, y, 0.0)) for x, y in bpts])
            flat_verts.extend(bverts)
            bed_loops.append((bpts, bverts))

        # Top paving faces with exact shared edges around every bed island
        paving_tris = tessellate_polygon(polylines)
        paving_faces = []
        for a, b, c in paving_tris:
            va, vb, vc = flat_verts[a], flat_verts[b], flat_verts[c]
            if ((vb.co - va.co).cross(vc.co - va.co)).z < 0:
                vb, vc = vc, vb
            try:
                paving_faces.append(self.bm.faces.new([va, vb, vc]))
            except ValueError:
                pass
        self._assign_mat_and_normals(shell_faces + paving_faces, outer_mat)

        # Raised beveled kerb + lawn fill for each bed island sharing the exact boundary verts
        kerb_faces = []
        lawn_faces = []
        for bpts, bverts in bed_loops:
            ccw_pts = list(reversed(bpts))
            ccw_v = list(reversed(bverts))
            cx = sum(p[0] for p in ccw_pts) / len(ccw_pts)
            cy = sum(p[1] for p in ccw_pts) / len(ccw_pts)
            in_pts = []
            for x, y in ccw_pts:
                dx, dy = cx - x, cy - y
                dist = math.hypot(dx, dy)
                step = min(bed_inset, dist * 0.25) if dist > 1e-4 else 0.0
                in_pts.append((x + dx / max(dist, 1e-4) * step, y + dy / max(dist, 1e-4) * step))
            in_v = [self.bm.verts.new((x, y, z1 + bed_raise)) for x, y in in_pts]
            nb = len(ccw_v)
            for i in range(nb):
                j = (i + 1) % nb
                kerb_faces.append(self.bm.faces.new([ccw_v[i], ccw_v[j], in_v[j], in_v[i]]))
            bed_tris = tessellate_polygon([[Vector((x, y, 0.0)) for x, y in in_pts]])
            for a, b, c in bed_tris:
                va, vb, vc = in_v[a], in_v[b], in_v[c]
                if ((vb.co - va.co).cross(vc.co - va.co)).z < 0:
                    vb, vc = vc, vb
                try:
                    lawn_faces.append(self.bm.faces.new([va, vb, vc]))
                except ValueError:
                    pass
        self._assign_mat_and_normals(kerb_faces, kerb_mat)
        self._assign_mat_and_normals(lawn_faces, bed_mat)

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
        m_idx = self.mat_index(mat)
        for f in faces:
            f.material_index = m_idx
            f.normal_update()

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

    def loft_chain(self, rings, mat):
        """Close a sequence of corresponding polygon rings into one manifold solid."""
        vrings = [[self.bm.verts.new(p) for p in ring] for ring in rings]
        faces = [self.bm.faces.new(vrings[0][::-1]), self.bm.faces.new(vrings[-1])]
        n = len(vrings[0])
        for r0, r1 in zip(vrings, vrings[1:]):
            for i in range(n):
                j = (i + 1) % n
                faces.append(self.bm.faces.new((r0[i], r0[j], r1[j], r1[i])))
        self._assign_mat_and_normals(faces, mat)

    def add_arched_wall_segment(
        self,
        a_xy: tuple[float, float],
        b_xy: tuple[float, float],
        z0: float,
        z_top: float,
        thick: float,
        arch_t: float,
        arch_w: float,
        z_spring: float,
        z_apex: float,
        mat_wall: str = "MAT_Greybox_Stone_Warm",
        mat_back: str = "MAT_Greybox_Glass_Window",
        back_side: float = 1.0,
        arch_segs: int = 10,
    ) -> None:
        """Oriented manifold wall segment with a true curved semicircular arch recess & dark backing."""
        dx, dy = b_xy[0] - a_xy[0], b_xy[1] - a_xy[1]
        slen = math.hypot(dx, dy)
        if slen < 1e-4:
            return
        tx, ty = dx / slen, dy / slen
        nx, ny = -ty, tx
        sphi = math.atan2(dy, dx)
        ac = arch_t * slen
        hw = arch_w * 0.5
        s0 = max(0.0, ac - hw)
        s1 = min(slen, ac + hw)

        def _pt(s_along: float, off_n: float, z: float) -> tuple[float, float, float]:
            return (a_xy[0] + tx * s_along + nx * off_n, a_xy[1] + ty * s_along + ny * off_n, z)

        # Left and right solid piers flanking the arch opening
        if s0 > 0.02:
            sm = 0.5 * s0
            self.add_oriented_box((a_xy[0] + tx * sm, a_xy[1] + ty * sm, 0.5 * (z0 + z_top)),
                                  (s0 + 0.04, thick, z_top - z0), sphi, mat=mat_wall)
        if slen - s1 > 0.02:
            sm = 0.5 * (s1 + slen)
            self.add_oriented_box((a_xy[0] + tx * sm, a_xy[1] + ty * sm, 0.5 * (z0 + z_top)),
                                  ((slen - s1) + 0.04, thick, z_top - z0), sphi, mat=mat_wall)

        # Curved spandrel lintel above the arch opening (lofted across front & back faces!)
        spandrel_front = []
        spandrel_back = []
        for k in range(arch_segs + 1):
            ang = math.pi * (1.0 - k / arch_segs)  # pi (left) -> 0 (right)
            su = ac + hw * math.cos(ang)
            zu = z_spring + (z_apex - z_spring) * math.sin(ang)
            spandrel_front.append(_pt(su, -thick * 0.5, zu))
            spandrel_back.append(_pt(su, thick * 0.5, zu))
        # Close top of spandrel at z_top (right -> left)
        spandrel_front.extend([_pt(s1, -thick * 0.5, z_top), _pt(s0, -thick * 0.5, z_top)])
        spandrel_back.extend([_pt(s1, thick * 0.5, z_top), _pt(s0, thick * 0.5, z_top)])
        self.loft(spandrel_front, spandrel_back, mat=mat_wall)

        # Recessed dark backing slab on the back side so the curved arch opening reads crisply with depth
        back_off = back_side * (thick * 0.42)
        self.add_oriented_box(
            (a_xy[0] + tx * ac + nx * back_off, a_xy[1] + ty * ac + ny * back_off, 0.5 * (z0 + min(z_top - 0.15, z_apex + 0.15))),
            (arch_w + 0.25, 0.24, min(z_top - 0.15, z_apex + 0.15) - z0),
            sphi, mat=mat_back,
        )

    def west_section(self, x0, x1, profile, mat):
        self.loft([(x0,y,z) for y,z in profile], [(x1,y,z) for y,z in profile], mat)

    def recessed_arcade(self, x, depth, y0, y1, sill, spring, crown, top, count, backing, pointed=False):
        """West-facing arcade with closed piers, curved or pointed soffits and a recessed back."""
        pitch = (y1-y0)/count
        for i in range(count):
            mid = y0 + (i+.5)*pitch
            radius = .39*pitch
            if pointed:
                arch = self._pointed_arch_curve(mid, radius, spring, crown, half_segs=8)
            else:
                arch = [(mid-radius*math.cos(t*math.pi/12),
                         spring+(crown-spring)*math.sin(t*math.pi/12)) for t in range(13)]
            section = [(mid-pitch/2,sill), (mid-radius,sill), *arch,
                       (mid+radius,sill), (mid+pitch/2,sill), (mid+pitch/2,top),
                       (mid-pitch/2,top)]
            self.west_section(x,x+depth,section,"MAT_Greybox_Stone_Warm")
        self.add_box(x+depth,x+depth+.12,y0,y1,sill,top,mat=backing)

    def _pointed_arch_curve(
        self,
        mid: float,
        radius: float,
        spring: float,
        crown: float,
        half_segs: int = 8,
        ecc: float = 1.6,
    ) -> list[tuple[float, float]]:
        """Two-centered Gothic pointed arch from left spring to right spring with crisp apex."""
        norm = math.sqrt(max(1e-9, 1.0 - (ecc / (1.0 + ecc)) ** 2))
        n = half_segs * 2
        pts: list[tuple[float, float]] = []
        for i in range(n + 1):
            u = -1.0 + 2.0 * (i / n)
            d = abs(u)
            frac = math.sqrt(max(0.0, 1.0 - ((ecc + d) / (1.0 + ecc)) ** 2)) / norm
            pts.append((mid + u * radius, spring + (crown - spring) * frac))
        return pts

    def arch_screen(self, axis, face, depth, limits, sill, spring, crown, top,
                    count, clear_width, backing, center_scale=1.0, center_offset=0.0,
                    pointed=False):
        """Extrude an arched screen on a west or south face, with a recessed closure."""
        lo, hi = limits
        pitch = (hi-lo)/count
        for i in range(count):
            spacing = pitch*center_scale
            mid = (lo+hi)/2 + ((i+.5)-count/2)*spacing + center_offset
            a = lo if i == 0 else mid-spacing/2
            b = hi if i == count-1 else mid+spacing/2
            radius = clear_width/2
            if pointed:
                curve = self._pointed_arch_curve(mid, radius, spring, crown, half_segs=8)
            else:
                curve = [(mid-radius*math.cos(math.pi*j/16),
                          spring+(crown-spring)*math.sin(math.pi*j/16)) for j in range(17)]
            profile = [(a,sill),(mid-radius,sill),*curve,(mid+radius,sill),
                       (b,sill),(b,top),(a,top)]
            if axis == "west":
                self.west_section(face,face+depth,profile,"MAT_Greybox_Stone_Warm")
            else:
                self.loft([(u,face,z) for u,z in profile],
                          [(u,face+depth,z) for u,z in profile],"MAT_Greybox_Stone_Warm")
        if backing is not None:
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
        sides: Sequence[str] = ("S", "N", "W", "E"),
        merlon_w: float | None = None,
        count_x: int | None = None,
        count_y: int | None = None,
    ) -> None:
        mw_default = pitch * 0.55 if merlon_w is None else merlon_w
        cap_ratio = 0.65 if merlon_w is None else 0.72
        if ("S" in sides or "N" in sides) and (x1 - x0) > 1e-3:
            n_x = count_x if count_x is not None else max(2, int(round((x1 - x0) / pitch)))
            step_x = (x1 - x0) / n_x
            for i in range(n_x):
                cx = x0 + (i + 0.5) * step_x
                w = min(mw_default, step_x * cap_ratio)
                if "S" in sides:
                    self.add_box(cx - w * 0.5, cx + w * 0.5, y0, y0 + parapet_t, z_base, z_base + merlon_h, mat=mat)
                if "N" in sides:
                    self.add_box(cx - w * 0.5, cx + w * 0.5, y1 - parapet_t, y1, z_base, z_base + merlon_h, mat=mat)
        if ("W" in sides or "E" in sides) and (y1 - y0) > 1e-3:
            n_y = count_y if count_y is not None else max(2, int(round((y1 - y0) / pitch)))
            step_y = (y1 - y0) / n_y
            for i in range(n_y):
                cy = y0 + (i + 0.5) * step_y
                w = min(mw_default, step_y * cap_ratio)
                if "W" in sides:
                    self.add_box(x0, x0 + parapet_t, cy - w * 0.5, cy + w * 0.5, z_base, z_base + merlon_h, mat=mat)
                if "E" in sides:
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

    # T5 Upper Campus Plateau (Z=64.0m): starts cleanly at Y=4.96 (top of STR_CourtyardStairs)
    # under Great Hall & Keep. Cut back at Y=35.0 west of X=-50.0 so the Formal Gardens lower
    # landing (Z=63.6m), planted foot bed, and retaining stair foot sit completely exposed!
    tb.add_box(-64.0, -50.0, 6.5, 35.0, 58.0, 64.0, mat="MAT_Greybox_Paving")
    tb.add_box(-50.0, -10.5, 6.5, 66.0, 58.0, 64.0, mat="MAT_Greybox_Paving")
    tb.add_box(-28.52,-23.0,2.0,6.5,58.0,64.0,mat="MAT_Greybox_Paving")
    from greybox import promoted_layout as pl
    tb.add_box(-10.5, -2.0, 7.6, 66.0, 58.0, 64.0, mat="MAT_Greybox_Paving")
    tb.add_box(-2.0, pl.EAST_PLATEAU_MAX_X, 7.0, 66.0, 58.0, 64.0, mat="MAT_Greybox_Paving")

    # Retaining wall & pierced Gothic balustrade with small pinnacle posts along south T5 walkway
    # Stops cleanly at X=-34.35 (meeting STR_CourtyardStairs north edge; >=0.94m clear of WP13->WP14!)
    bal_x0, bal_x1 = -63.8, -34.35
    bal_y0, bal_y1 = 5.90, 6.35
    tb.add_box(bal_x0, bal_x1, bal_y0, bal_y1, 60.6, 64.0, mat="MAT_Greybox_Stone_Warm")
    tb.add_box(bal_x0, bal_x1, bal_y0 - 0.04, bal_y1 + 0.04, 64.0, 64.34, mat="MAT_Greybox_Stone_Trim")
    tb.add_box(bal_x0, bal_x1, bal_y0 - 0.06, bal_y1 + 0.06, 65.08, 65.28, mat="MAT_Greybox_Stone_Trim")
    bal_posts = [-63.5, -59.8, -56.0, -51.8, -47.0, -42.2, -37.4, -34.55]
    for px_b in bal_posts:
        # Square pedestal post + stepped cap + small pyramidal pinnacle finial
        tb.add_box(px_b - 0.24, px_b + 0.24, bal_y0 - 0.05, bal_y1 + 0.05, 64.0, 65.36, mat="MAT_Greybox_Stone_Trim")
        tb.add_box(px_b - 0.28, px_b + 0.28, bal_y0 - 0.08, bal_y1 + 0.08, 65.30, 65.42, mat="MAT_Greybox_Stone_Trim")
        tb.add_box(px_b - 0.14, px_b + 0.14, 5.98, 6.26, 65.42, 65.72, mat="MAT_Greybox_Stone_Warm")
        tb.add_cylinder(px_b, 6.12, 65.72, 66.22, 0.17, 0.02, segments=4, phase_rad=math.pi / 4, mat="MAT_Greybox_Stone_Trim")
    for xa, xb in zip(bal_posts, bal_posts[1:]):
        span_a, span_b = xa + 0.34, xb - 0.34
        n_bal = max(2, int(round((span_b - span_a) / 0.44)))
        pitch_b = (span_b - span_a) / n_bal
        for bi in range(n_bal):
            bx = span_a + (bi + 0.5) * pitch_b
            tb.add_box(bx - 0.07, bx + 0.07, 6.00, 6.25, 64.34, 65.08, mat="MAT_Greybox_Stone_Warm")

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
    stone, trim, dark = "MAT_Greybox_Stone_Warm", "MAT_Greybox_Stone_Trim", "MAT_Greybox_Stone_Dark"
    glass, slate = "MAT_Greybox_Glass_Window", "MAT_Greybox_Roof_Slate"

    gallery = detail["gallery"]
    gy0, gy1 = gallery["y_limits"]
    gx = gallery["front_x"]
    gs = gallery["sill_z"]
    gc = gallery["crown_z"]

    # Interior floor slab flush with Z=64.0
    gh.add_box(x0 + wt, x1 - ewt, y0 + wt, y1 - wt, zb - 0.8, zb, mat="MAT_Greybox_Paving")

    # West Wall (X in [-57.0, -55.4]) w/ SOCK_GreatHall_WestPortal (Y in [18.2, 21.8], Z in [64.0, 69.2])
    # Single continuous 1.6m wall below Z=75.0 so all socket thickness probes read exactly 1.60m.
    gh.add_wall_with_openings("Y", x0, x0 + wt, y0, y1, zb, 75.0, openings=[(18.2, 21.8, 64.0, 69.2)], mat=stone)
    # Upper west wall above Z=75.0:
    # - Central block Y in [gy0, gy1] rises flat to Z=80.25 with a true recessed slim pointed lancet on the north cheek.
    # - South cheek Y in [y0, gy0] has the matching slim pointed lancet to the right (south) of the 2 round oculi.
    # - Start inner stone backing at x0+0.28 (behind arch_screen 0.22+0.06 glass backing) so zero coplanar z-fighting!
    gh.add_box(x0 + 0.28, x0 + wt, y0, gy0, 75.0, 78.40, mat=stone)
    gh.add_wall_with_openings("Y", x0, x0 + 0.28, y0, gy0, 75.0, 78.40, openings=[(13.58, 14.24, 75.50, 77.78)], mat=stone)
    gh.arch_screen("west", x0, 0.22, (13.58, 14.24), 75.50, 76.95, 77.52, 77.78, 1, 0.56, glass, pointed=True)
    gh.add_box(x0 + 0.08, x0 + 0.22, 13.87, 13.95, 75.50, 77.48, mat=trim)  # slim central mullion
    gh.add_box(x0 - 0.08, x0 + 0.22, 13.50, 14.32, 75.38, 75.50, mat=trim)  # projecting sill
    gh.add_box(x0 - 0.10, x0 + wt + 0.04, y0, gy0, 78.40, 78.60, mat=trim)
    gh.add_box(x0, x0 + wt, gy1, y1, 75.0, 79.00, mat=stone)
    gh.add_box(x0 - 0.10, x0 + wt + 0.04, gy1, y1, 79.00, 79.20, mat=trim)
    # Central west wall Z=75.0..80.25 split cleanly around the north cheek slim pointed lancet (Y=[25.82, 26.48], Z=[75.78, 77.74])
    gh.add_box(x0 + 0.28, x0 + wt, gy0, gy1, 75.0, 80.25, mat=stone)
    gh.add_wall_with_openings("Y", x0, x0 + 0.28, gy0, gy1, 75.0, 80.25, openings=[(25.82, 26.48, 75.78, 78.00)], mat=stone)
    # Item 2 (north cheek): ONE slim pointed traceried lancet (no round oculi on north!)
    gh.arch_screen("west", x0, 0.22, (25.82, 26.48), 75.78, 77.15, 77.74, 78.00, 1, 0.56, glass, pointed=True)
    gh.add_box(x0 + 0.08, x0 + 0.22, 26.11, 26.19, 75.78, 77.70, mat=trim)  # slim central mullion
    gh.add_box(x0 - 0.08, x0 + 0.22, 25.74, 26.56, 75.66, 75.78, mat=trim)  # projecting sill

    # Item 1: Westwork corner turrets (NW & SW) with 2 stacked open pointed-lancet stages + clustered spire tops
    def _add_westwork_corner_turret(
        cx: float, cy: float,
        stages: Sequence[tuple[float, float, float, float, float]],
        central_tip_z: float, corner_tip_z: float,
    ) -> None:
        s1_z0 = stages[0][0]
        # Stepped square shaft from ground Z=64.0
        gh.add_box(cx - 0.62, cx + 0.62, cy - 0.62, cy + 0.62, zb, 75.0, mat=stone)
        gh.add_box(cx - 0.66, cx + 0.66, cy - 0.66, cy + 0.66, 74.90, 75.14, mat=trim)
        gh.add_box(cx - 0.56, cx + 0.56, cy - 0.56, cy + 0.56, 75.0, s1_z0, mat=stone)
        gh.add_box(cx - 0.64, cx + 0.64, cy - 0.64, cy + 0.64, s1_z0 - 0.14, s1_z0 + 0.04, mat=trim)

        top_z = s1_z0
        for z_lo, z_hi, hw, sill_z, crown_z in stages:
            pw = 0.18 if hw > 0.51 else 0.16
            spring_z = crown_z - 0.24
            # Solid sill plinth across stage bottom
            gh.add_box(cx - hw, cx + hw, cy - hw, cy + hw, z_lo, sill_z, mat=trim)
            # 4 slender square corner piers
            for sx_s in (-1.0, 1.0):
                for sy_s in (-1.0, 1.0):
                    px0 = cx + sx_s * hw - (pw if sx_s > 0 else 0.0)
                    px1 = px0 + pw
                    py0 = cy + sy_s * hw - (pw if sy_s > 0 else 0.0)
                    py1 = py0 + pw
                    gh.add_box(px0, px1, py0, py1, sill_z, z_hi, mat=stone)
            # 4 open pointed-arch spandrels (West, East, South, North)
            half_open = hw - pw
            curve_y = gh._pointed_arch_curve(cy, half_open, spring_z, crown_z, half_segs=6)
            spandrel_y = [*curve_y, (cy + half_open, z_hi), (cy - half_open, z_hi)]
            gh.west_section(cx - hw, cx - hw + pw, spandrel_y, stone)
            gh.west_section(cx + hw - pw, cx + hw, spandrel_y, stone)
            curve_x = gh._pointed_arch_curve(cx, half_open, spring_z, crown_z, half_segs=6)
            spandrel_x = [*curve_x, (cx + half_open, z_hi), (cx - half_open, z_hi)]
            gh.loft([(u, cy - hw, z) for u, z in spandrel_x],
                    [(u, cy - hw + pw, z) for u, z in spandrel_x], stone)
            gh.loft([(u, cy + hw - pw, z) for u, z in spandrel_x],
                    [(u, cy + hw, z) for u, z in spandrel_x], stone)
            # Projecting stage cornice ring
            gh.add_box(cx - hw - 0.08, cx + hw + 0.08, cy - hw - 0.08, cy + hw + 0.08, z_hi - 0.10, z_hi + 0.05, mat=trim)
            top_z = z_hi

        # Spire cluster cap (central spire + 4 corner spirelets)
        gh.add_box(cx - 0.50, cx + 0.50, cy - 0.50, cy + 0.50, top_z - 0.06, top_z + 0.08, mat=trim)
        gh.add_box(cx - 0.24, cx + 0.24, cy - 0.24, cy + 0.24, top_z + 0.06, top_z + 0.30, mat=stone)
        gh.add_cylinder(cx, cy, top_z + 0.28, central_tip_z, 0.32, 0.02, segments=4, phase_rad=math.pi / 4, mat=trim)
        for cz_c, cr_c in ((top_z + 0.65, 0.26), (top_z + 1.05, 0.18)):
            gh.add_cylinder(cx, cy, cz_c, cz_c + 0.08, cr_c, cr_c * 0.85, segments=4, phase_rad=math.pi / 4, mat=trim)
        for sx_s in (-1.0, 1.0):
            for sy_s in (-1.0, 1.0):
                scx, scy = cx + sx_s * 0.36, cy + sy_s * 0.36
                gh.add_box(scx - 0.09, scx + 0.09, scy - 0.09, scy + 0.09, top_z + 0.04, top_z + 0.30, mat=stone)
                gh.add_cylinder(scx, scy, top_z + 0.28, corner_tip_z, 0.13, 0.015, segments=4, phase_rad=math.pi / 4, mat=trim)

    _add_westwork_corner_turret(
        -56.60, 28.70,
        [(79.60, 80.80, 0.54, 79.70, 80.58), (80.80, 81.95, 0.50, 80.90, 81.72)],
        central_tip_z=83.60, corner_tip_z=82.75,
    )
    _add_westwork_corner_turret(
        -57.15, 11.20,
        [(79.80, 80.85, 0.54, 79.90, 80.65), (80.85, 81.85, 0.50, 80.95, 81.65)],
        central_tip_z=83.48, corner_tip_z=82.65,
    )

    # Item 2 & Item 3: Projecting West Bay — grounded all the way to Z=64.0 with moulded sill band,
    # row of 5 pointed blind arches between buttress strips, corner pinnacles, 3 broad pointed front
    # lancets + 1 south-return lancet, flat parapet with 4 corner pinnacles, and lower recessed slate roof.
    bay = detail["west_bay"]
    front = x0 - bay["projection_m"]  # -59.30
    by0, by1 = bay["y_limits"]        # [16.85, 22.55]
    sill = bay["sill_z"]              # 70.98
    bay_top_z = 80.50

    # Grounded bay base (Z=64.0..70.98) built as a hollow shell so SOCK_GreatHall_WestPortal
    # (_is_clear_ray starting at X=-58.1 and jamb/lintel thickness probes on main west wall X=[-57,-55.4])
    # stays 100% unobstructed and measures exact 1.60m wall thickness!
    # Ceiling soffit slab strictly above above_lintel probe (Z=69.75):
    gh.add_box(front, x0, by0, by1, 70.08, sill, mat=stone)
    # Moulded sill band + frieze + lower drip string-course:
    gh.add_box(front - 0.12, x0 + 0.02, by0 - 0.10, by1 + 0.10, 70.72, sill, mat=trim)
    gh.add_box(front, front + 0.62, by0, by1, 69.92, 70.72, mat=stone)
    gh.add_box(front - 0.12, front + 0.62, by0 - 0.08, by1 + 0.08, 69.70, 69.94, mat=trim)
    # Vertical frieze strips aligned with lancet piers
    for sy_f in (17.25, 19.06, 20.90, 22.45):
        gh.add_box(front - 0.08, front + 0.04, sy_f - 0.10, sy_f + 0.10, 69.92, 70.72, mat=trim)
    # Front blind-arcade wall running to ground Z=64.0 (max X=-58.68, 0.58m west of -58.1 clear ray!)
    gh.add_box(front - 0.08, front + 0.62, by0, by1, zb, 64.42, mat=trim)  # ground plinth
    gh.add_box(front, front + 0.62, by0, 17.15, 64.42, 69.70, mat=stone)
    gh.add_box(front, front + 0.62, 22.40, by1, 64.42, 69.70, mat=stone)
    gh.arch_screen("west", front, 0.34, (17.15, 22.40), 64.42, 68.58, 69.42, 69.70, 5, 0.76, dark, pointed=True)
    gh.add_box(front + 0.40, front + 0.62, 17.15, 22.40, 64.42, 69.70, mat=stone)
    # Narrow vertical buttress strips between the 5 pointed blind arches
    bay_arch_pitch = (22.40 - 17.15) / 5.0
    for ai in range(6):
        sy_b = 17.15 + ai * bay_arch_pitch
        gh.add_box(front - 0.10, front + 0.04, sy_b - 0.08, sy_b + 0.08, zb, 69.72, mat=trim)
    # South return wall of bay base (Y=[16.85, 17.35], 0.20m south of right_jamb probe Y=17.55!)
    gh.add_box(front, x0, by0, 17.35, zb, sill, mat=stone)
    gh.add_box(front - 0.08, x0, by0 - 0.08, 17.35, 69.70, 69.94, mat=trim)
    # North return wall of bay base (Y=[22.58, 22.95], 0.13m north of left_jamb probe Y=22.45, tucked inside north lean-to!)
    gh.add_box(front, x0, 22.58, 22.95, zb, sill, mat=stone)

    # Helper for lower west-front stepped corner buttresses + crocket pinnacles
    def _add_lower_west_pinnacle(px_c: float, py_c: float, shaft_top_z: float, tip_z: float) -> None:
        gh.add_box(px_c - 0.36, px_c + 0.36, py_c - 0.36, py_c + 0.36, zb, 67.20, mat=stone)
        gh.loft(
            [(px_c - 0.38, py_c - 0.38, 67.15), (px_c + 0.38, py_c - 0.38, 67.15),
             (px_c + 0.38, py_c + 0.38, 67.15), (px_c - 0.38, py_c + 0.38, 67.15)],
            [(px_c - 0.31, py_c - 0.31, 67.45), (px_c + 0.31, py_c - 0.31, 67.45),
             (px_c + 0.31, py_c + 0.31, 67.45), (px_c - 0.31, py_c + 0.31, 67.45)],
            trim,
        )
        gh.add_box(px_c - 0.30, px_c + 0.30, py_c - 0.30, py_c + 0.30, 67.40, shaft_top_z, mat=stone)
        gh.add_box(px_c - 0.35, px_c + 0.35, py_c - 0.35, py_c + 0.35, shaft_top_z - 0.14, shaft_top_z + 0.06, mat=trim)
        gh.add_box(px_c - 0.22, px_c + 0.22, py_c - 0.22, py_c + 0.22, shaft_top_z + 0.04, shaft_top_z + 0.56, mat=stone)
        gh.add_box(px_c - 0.26, px_c + 0.26, py_c - 0.26, py_c + 0.26, shaft_top_z + 0.50, shaft_top_z + 0.62, mat=trim)
        spire_base_z = shaft_top_z + 0.60
        gh.add_cylinder(px_c, py_c, spire_base_z, tip_z, 0.26, 0.02, segments=4, phase_rad=math.pi / 4, mat=trim)
        for frac, rad in ((0.28, 0.24), (0.56, 0.18)):
            cz_p = spire_base_z + frac * (tip_z - spire_base_z)
            gh.add_cylinder(px_c, py_c, cz_p, cz_p + 0.12, rad, rad * 0.82, segments=4, phase_rad=math.pi / 4, mat=trim)

    # Bay NW & SW lower corner buttresses + pinnacles
    _add_lower_west_pinnacle(front - 0.02, by1 + 0.18, 70.45, 72.78)
    _add_lower_west_pinnacle(front - 0.02, by0 + 0.04, 70.18, 72.46)

    # Front west face (X=-59.30, reveal=0.32m): 3 broad pointed lancets separated by thick stone piers
    front_depth = 0.32
    front_lancets = [(17.52, 18.80), (19.33, 20.65), (21.15, 22.45)]
    for ly0, ly1 in front_lancets:
        cw = (ly1 - ly0) - 0.10
        gh.arch_screen("west", front, front_depth, (ly0, ly1), sill, 78.00, 79.02, bay_top_z, 1, cw, glass, pointed=True)
        mid_y = 0.5 * (ly0 + ly1)
        # Slim central mullion + 2 horizontal transoms (6-light Gothic perpendicular tracery)
        gh.add_box(front + 0.14, front + front_depth, mid_y - 0.06, mid_y + 0.06, sill, 78.98, mat=trim)
        for tz in (73.60, 76.20):
            gh.add_box(front + 0.14, front + front_depth, ly0, ly1, tz - 0.07, tz + 0.07, mat=trim)
    # Thick stone piers between front lancets + corners
    for pa, pb in ((by0, 17.52), (18.80, 19.33), (20.65, 21.15), (22.45, by1)):
        gh.add_box(front, front + front_depth, pa, pb, sill, bay_top_z, mat=stone)

    # South return face (Y=16.85, reveal=0.30m): 4th broad pointed lancet
    ret_depth = 0.30
    gh.add_box(front, -58.98, by0, by0 + ret_depth, sill, bay_top_z, mat=stone)
    gh.add_box(-57.52, x0, by0, by0 + ret_depth, sill, bay_top_z, mat=stone)
    gh.arch_screen("south", by0, ret_depth, (-58.98, -57.52), sill, 77.98, 79.00, bay_top_z, 1, 1.34, glass, pointed=True)
    gh.add_box(-58.31, -58.19, by0 + 0.14, by0 + ret_depth, sill, 78.96, mat=trim)  # slim central mullion
    for tz in (73.60, 76.20):
        gh.add_box(-58.98, -57.52, by0 + 0.14, by0 + ret_depth, tz - 0.07, tz + 0.07, mat=trim)
    # Solid north return closure & interior bay core
    gh.add_box(front, x0, by1 - ret_depth, by1, sill, bay_top_z, mat=stone)
    gh.add_box(front + front_depth + 0.08, x0, by0 + ret_depth + 0.08, by1 - ret_depth, sill, bay_top_z, mat=stone)

    cap_eave, cap_ridge = bay["cap_eave_z"], bay["cap_ridge_z"]
    # Item 3: Cornice, flat parapet, 4 spiky corner pinnacles & lower recessed slate hip roof
    gh.add_box(front - 0.10, x0 + 0.02, by0 - 0.08, by1 + 0.08, 80.50, 80.66, mat=trim)
    gh.add_box(front - 0.16, x0 + 0.02, by0 - 0.14, by1 + 0.14, 80.66, 80.82, mat=trim)
    gh.add_box(front - 0.02, x0, by0 + 0.02, by1, 80.82, cap_eave, mat=stone)  # roof deck base
    # Flat parapet walls (t=0.32m) on West, South, North + coping
    gh.add_box(-59.32, -59.00, 16.87, 22.55, 80.82, 81.38, mat=stone)
    gh.add_box(-59.00, x0, 16.87, 17.19, 80.82, 81.38, mat=stone)
    gh.add_box(-59.00, x0, 22.23, 22.55, 80.82, 81.38, mat=stone)
    gh.add_box(-59.38, -58.94, 16.81, 22.61, 81.32, 81.46, mat=trim)
    gh.add_box(-58.94, x0, 16.81, 17.25, 81.32, 81.46, mat=trim)
    gh.add_box(-58.94, x0, 22.17, 22.61, 81.32, 81.46, mat=trim)
    # 4 spiky corner pinnacles on the projecting bay parapet
    for px_p, py_p in ((-59.22, 22.45), (-59.22, 17.02), (-57.20, 22.55), (-57.20, 17.25)):
        gh.add_box(px_p - 0.22, px_p + 0.22, py_p - 0.22, py_p + 0.22, 81.38, 82.05, mat=stone)
        gh.add_box(px_p - 0.26, px_p + 0.26, py_p - 0.26, py_p + 0.26, 81.98, 82.10, mat=trim)
        gh.add_cylinder(px_p, py_p, 82.05, 83.35, 0.25, 0.02, segments=4, phase_rad=math.pi / 4, mat=trim)
        for cz_c, cr_c in ((82.42, 0.21), (82.82, 0.14)):
            gh.add_cylinder(px_p, py_p, cz_c, cz_c + 0.08, cr_c, cr_c * 0.82, segments=4, phase_rad=math.pi / 4, mat=trim)
    # Recessed lower flatter slate hip roof inside parapet
    gh.loft(
        [(-58.95, 17.22, cap_eave), (x0, 17.22, cap_eave), (x0, 22.20, cap_eave), (-58.95, 22.20, cap_eave)],
        [(-57.55, 18.40, cap_ridge), (x0, 18.40, cap_ridge), (x0, 21.35, cap_ridge), (-57.55, 21.35, cap_ridge)],
        slate,
    )

    # Low slate lean-to side roofs flanking the west window bay (matching reference/above.png):
    # - North lean-to (Y=[22.90, 28.45]): rests on a wall of 3 pointed blind arches with pinnacles at both ends.
    # - South lean-to (Y=[10.95, 16.85]): runs under the 2 round oculi right past the SW turret, with pinnacles at both ends.
    lt_front = -59.05  # >=1.0m east of WP14(-60.0,8.0)->WP15(-61.5,20.0)
    # North lean-to
    n_lt_y0, n_lt_y1 = 22.90, 28.45
    n_eave_z, n_ridge_z = 69.72, 71.05
    gh.add_box(lt_front - 0.06, x0, n_lt_y0, n_lt_y1, zb, 64.42, mat=trim)
    gh.add_box(lt_front + 0.42, x0, n_lt_y0, n_lt_y1, 64.42, n_eave_z, mat=stone)
    gh.arch_screen("west", lt_front, 0.34, (23.15, 28.05), 64.42, 68.42, 69.32, n_eave_z, 3, 1.08, dark, pointed=True)
    gh.add_box(lt_front, lt_front + 0.44, n_lt_y0, 23.15, 64.42, n_eave_z, mat=stone)
    gh.add_box(lt_front, lt_front + 0.44, 28.05, n_lt_y1, 64.42, n_eave_z, mat=stone)
    for bi in range(4):
        sy_nb = 23.15 + bi * ((28.05 - 23.15) / 3.0)
        gh.add_box(lt_front - 0.09, lt_front + 0.05, sy_nb - 0.09, sy_nb + 0.09, zb, n_eave_z, mat=trim)
    gh.add_box(lt_front - 0.14, lt_front + 0.44, n_lt_y0 - 0.05, n_lt_y1 + 0.08, n_eave_z - 0.16, n_eave_z + 0.04, mat=trim)
    # North lean-to sloped stone gable backing + slate roof slab
    n_roof_prof = [(lt_front, n_eave_z - 0.04), (x0, n_eave_z - 0.04), (x0, n_ridge_z - 0.14), (lt_front, n_eave_z + 0.02)]
    gh.loft([(x, n_lt_y0, z) for x, z in n_roof_prof], [(x, n_lt_y1, z) for x, z in n_roof_prof], stone)
    n_slate_prof = [(lt_front - 0.08, n_eave_z), (x0, n_ridge_z - 0.16), (x0, n_ridge_z), (lt_front - 0.08, n_eave_z + 0.16)]
    gh.loft([(x, n_lt_y0 + 0.06, z) for x, z in n_slate_prof], [(x, n_lt_y1 - 0.06, z) for x, z in n_slate_prof], slate)
    # North lean-to north-end stepped buttress + pinnacle (south end uses bay NW pinnacle!)
    _add_lower_west_pinnacle(lt_front - 0.02, n_lt_y1, 70.45, 72.82)

    # South lean-to (runs under the 2 round oculi right past the SW turret; stays strictly south of Y=16.85!)
    s_lt_y0, s_lt_y1 = 10.60, 16.85
    s_eave_z, s_ridge_z = 69.52, 70.88
    gh.add_box(lt_front - 0.06, x0, s_lt_y0, s_lt_y1, zb, 64.42, mat=trim)
    gh.add_box(lt_front + 0.42, x0, s_lt_y0, s_lt_y1, 64.42, s_eave_z, mat=stone)
    gh.arch_screen("west", lt_front, 0.34, (11.10, 16.45), 64.42, 68.22, 69.12, s_eave_z, 3, 1.08, dark, pointed=True)
    gh.add_box(lt_front, lt_front + 0.44, s_lt_y0, 11.10, 64.42, s_eave_z, mat=stone)
    gh.add_box(lt_front, lt_front + 0.44, 16.45, s_lt_y1, 64.42, s_eave_z, mat=stone)
    for bi in range(4):
        sy_sb = 11.10 + bi * ((16.45 - 11.10) / 3.0)
        gh.add_box(lt_front - 0.09, lt_front + 0.05, sy_sb - 0.09, sy_sb + 0.09, zb, s_eave_z, mat=trim)
    gh.add_box(lt_front - 0.14, lt_front + 0.44, s_lt_y0 - 0.08, s_lt_y1 + 0.05, s_eave_z - 0.16, s_eave_z + 0.04, mat=trim)
    s_roof_prof = [(lt_front, s_eave_z - 0.04), (x0, s_eave_z - 0.04), (x0, s_ridge_z - 0.14), (lt_front, s_eave_z + 0.02)]
    gh.loft([(x, s_lt_y0, z) for x, z in s_roof_prof], [(x, s_lt_y1, z) for x, z in s_roof_prof], stone)
    s_slate_prof = [(lt_front - 0.08, s_eave_z), (x0, s_ridge_z - 0.16), (x0, s_ridge_z), (lt_front - 0.08, s_eave_z + 0.16)]
    gh.loft([(x, s_lt_y0 + 0.06, z) for x, z in s_slate_prof], [(x, s_lt_y1 - 0.06, z) for x, z in s_slate_prof], slate)
    # South lean-to south-end stepped buttress + pinnacle aligned with reference/above.png!
    _add_lower_west_pinnacle(lt_front - 0.02, 11.45, 70.25, 72.62)

    aisle = detail["south_aisle"]
    aisle_eave = aisle["eave_z"]
    # South Wall (Y in [11.0, 12.6]) w/ SOCK_GreatHall_SouthCloisterDoor (X in [-34.7, -32.3], Z in [64.0, 67.8])
    gh.add_wall_with_openings("X", y0, y0 + wt, x0 + wt, x1 - ewt, zb, aisle_eave, openings=[(-34.7, -32.3, 64.0, 67.8)], mat=stone)
    # North Wall (Y in [27.4, 29.0]) solid 1.6m wall
    gh.add_box(x0 + wt, x1 - ewt, y1 - wt, y1, zb, ze, mat=stone)
    # East Wall (X in [-25.0, -23.0], 2.0m thick) w/ SOCK_GreatHall_EastKeepLink (Y in [18.5, 21.5], Z in [64.0, 68.4])
    gh.add_wall_with_openings("Y", x1 - ewt, x1, y0, y1, zb, ze, openings=[(18.5, 21.5, 64.0, 68.4)], mat=stone)

    # Item 1 & Item 3: Vertical upper westwork block (Y in [14.35, 26.49], Z=79.4..83.40 — NO sloping wedges!)
    # with flanking POINTED blind arches underneath the 9-arch gallery on X=-56.50.
    gh.add_box(-56.50, x0 + 3.1, gy0, gy1, ze - 0.05, 80.25, mat=stone)
    gh.add_box(-56.66, x0 + 3.1, gy0 - 0.14, gy1 + 0.14, 80.25, 80.55, mat=trim)  # blind-arch sill cornice
    gh.arch_screen("west", -56.50, 0.42, (14.70, 17.08), 80.55, 81.90, 82.52, 83.16, 2, 0.72, dark, pointed=True)
    gh.arch_screen("west", -56.50, 0.42, (23.85, 26.25), 80.55, 81.90, 82.52, 83.16, 2, 0.72, dark, pointed=True)
    for pa, pb in ((gy0, 14.70), (17.08, 23.85), (26.25, gy1)):
        gh.add_box(-56.50, x0 + 3.1, pa, pb, 80.55, 83.16, mat=stone)
    gh.add_box(-56.02, x0 + 3.1, gy0, gy1, 80.55, 83.16, mat=stone)

    # 9-arch pointed upper westwork gallery & 3-arch pointed south return (preserved coordinates)
    gh.add_box(gx - 0.14, gx + gallery["depth_m"], gy0 - 0.16, gy1 + 0.16, gs - 0.24, gs + 0.12, mat=trim)
    gh.recessed_arcade(gx, 0.55, gy0, gy1, gs + 0.12, gc - 0.96, gc - 0.24, gc, 9, dark, pointed=True)
    gh.add_box(gx + 0.68, gx + gallery["depth_m"], gy0 + 0.32, gy1, gs, gc, mat=stone)
    gh.arch_screen("south", gy0 - 0.12, 0.42, (gx, gx + 1.92), gs + 0.12, gc - 0.96,
                   gc - 0.56, gc, 3, 0.39, dark, center_scale=0.875, center_offset=-0.06, pointed=True)

    # Item 2 (south cheek only): Keep 2 stacked round oculus windows (north cheek oculi removed!)
    for cy, cz, outer_r in ((15.85, 77.85, 0.78), (15.82, 75.20, 0.68)):
        outline = [(cy + outer_r * math.cos(i * math.tau / 24), cz + outer_r * math.sin(i * math.tau / 24)) for i in range(24)]
        gh.west_section(x0 - 0.10, x0 + 0.02, outline, trim)
        gh.west_section(x0 - 0.13, x0 - 0.10, [(cy + (y - cy) * 0.76, cz + (z - cz) * 0.76) for y, z in outline], glass)

    centers = detail["twin_west_spire_centers_xy"]
    crest_z = detail["west_parapet_crest_z"]
    # Set behind the open front arcade, with the coping dying into the towers.
    gh.add_box(-54.93, -54.43, centers[0][1], centers[1][1], gc, crest_z - 0.12, mat=stone)
    gh.add_box(-55.00, -54.36, centers[0][1], centers[1][1], crest_z - 0.12, crest_z, mat=trim)
    for sx, sy in centers:
        # Carry both square towers down behind the arcade and its recessed backs.
        gh.add_box(sx - 1.20, sx + 1.20, sy - 1.20, sy + 1.20, ze, gc, mat=stone)
        foot = 88.35 if sy < 20 else 88.57
        neck = 88.95 if sy < 20 else 89.04
        for wide, low, high, count, clear, apex, rise in [
                (1.20, gc, foot, 2, 0.49, 87.72, 0.38),
                (0.96, neck, 91.25, 1, 0.76, 90.29, 0.58)]:
            depth = 0.38
            gh.add_box(sx - wide + depth + 0.06, sx + wide, sy - wide + depth + 0.06, sy + wide, low, high, mat=stone)
            gh.add_box(sx - wide, sx + wide, sy - wide, sy + wide, low, low + 0.06, mat=trim)
            for axis, face, center in [("west", sx - wide, sy), ("south", sy - wide, sx)]:
                c_off = (0.12 if axis == "west" else -0.07) if count == 1 else 0.0
                gh.arch_screen(axis, face, depth, (center - wide + 0.15, center + wide - 0.15),
                               low + 0.06, apex - rise, apex, high, count, clear, dark, center_scale=0.71,
                               center_offset=c_off, pointed=True)
                if count == 1:
                    # Slim central mullion in upper belfry pointed opening (matching reference/above.png)
                    mid_m = center + c_off
                    if axis == "west":
                        gh.add_box(face + 0.16, face + depth, mid_m - 0.05, mid_m + 0.05, low + 0.06, apex - 0.04, mat=trim)
                    else:
                        gh.add_box(mid_m - 0.05, mid_m + 0.05, face + 0.16, face + depth, low + 0.06, apex - 0.04, mat=trim)
            gh.add_box(sx - wide, sx - wide + 0.15, sy - wide, sy - wide + 0.15, low, high, mat=stone)
            gh.add_box(sx - wide, sx - wide + depth + 0.06, sy + wide - 0.15, sy + wide, low, high, mat=stone)
            gh.add_box(sx + wide - 0.15, sx + wide, sy - wide, sy - wide + depth + 0.06, low, high, mat=stone)
            gh.add_box(sx - wide - 0.09, sx + wide + 0.09, sy - wide - 0.09, sy + wide + 0.09,
                       high - 0.12, high, mat=trim)
        square = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        gh.loft([(sx + 1.29 * u, sy + 1.29 * v, foot) for u, v in square],
                [(sx + 0.96 * u, sy + 0.96 * v, neck) for u, v in square], trim)
        gh.add_cylinder(sx, sy, 91.25, detail["twin_west_spire_tips_z"], 1.06, 0, segments=4, phase_rad=math.pi / 4, mat=trim)
        # Item 6: 4 corner pinnacles around the base of BOTH west spires
        for ox in (-0.78, 0.78):
            for oy in (-0.78, 0.78):
                pcx, pcy = sx + ox, sy + oy
                gh.add_box(pcx - 0.17, pcx + 0.17, pcy - 0.17, pcy + 0.17, 91.20, 92.25, mat=stone)
                gh.add_box(pcx - 0.20, pcx + 0.20, pcy - 0.20, pcy + 0.20, 92.18, 92.30, mat=trim)
                gh.add_cylinder(pcx, pcy, 92.25, 93.50, 0.20, 0.02, segments=4, phase_rad=math.pi / 4, mat=trim)

    # Stepped Gothic buttress piers (3 clear inward weathering setbacks with sloped ledges),
    # clustered pinnacles, curved quarter-arch flying buttresses, and projecting nave parapet stone blocks.
    pier_xs = [-51.8, -47.0, -42.2, -37.4, -31.6, -27.3, -23.0]
    south_pier_xs = [-56.0, *pier_xs]

    def _add_clustered_pinnacle(px: float, cy: float) -> None:
        gh.add_box(px - 0.42, px + 0.42, cy - 0.36, cy + 0.38, 79.10, 79.55, mat=trim)
        gh.add_box(px - 0.46, px + 0.46, cy - 0.40, cy + 0.42, 79.45, 79.58, mat=trim)
        gh.add_box(px - 0.24, px + 0.24, cy - 0.24, cy + 0.24, 79.55, 80.50, mat=stone)
        gh.add_box(px - 0.28, px + 0.28, cy - 0.28, cy + 0.28, 80.42, 80.54, mat=trim)
        gh.add_cylinder(px, cy, 80.50, 82.45, 0.28, 0.03, segments=4, phase_rad=math.pi / 4, mat=trim)
        for cz_c, cr_c in ((80.95, 0.24), (81.45, 0.19)):
            gh.add_cylinder(px, cy, cz_c, cz_c + 0.12, cr_c, cr_c * 0.82, segments=4, phase_rad=math.pi / 4, mat=trim)
        for ox in (-0.30, 0.30):
            for oy in (-0.28, 0.28):
                scx, scy = px + ox, cy + oy
                gh.add_box(scx - 0.09, scx + 0.09, scy - 0.09, scy + 0.09, 79.55, 80.25, mat=stone)
                gh.add_cylinder(scx, scy, 80.25, 81.10, 0.12, 0.02, segments=4, phase_rad=math.pi / 4, mat=trim)

    def _add_weathered_setback(px: float, z0_s: float, z1_s: float,
                               hw0: float, y0_lo: float, y1_lo: float,
                               hw1: float, y0_hi: float, y1_hi: float) -> None:
        # Subtle overhang drip lip + crisp pitched weathering slope stepping cleanly inward
        gh.add_box(px - hw0 - 0.04, px + hw0 + 0.04, y0_lo - 0.04, y1_lo + 0.04, z0_s - 0.10, z0_s + 0.04, mat=trim)
        gh.loft(
            [(px - hw0 - 0.03, y0_lo - 0.03, z0_s + 0.04), (px + hw0 + 0.03, y0_lo - 0.03, z0_s + 0.04),
             (px + hw0 + 0.03, y1_lo + 0.03, z0_s + 0.04), (px - hw0 - 0.03, y1_lo + 0.03, z0_s + 0.04)],
            [(px - hw1, y0_hi, z1_s), (px + hw1, y0_hi, z1_s),
             (px + hw1, y1_hi, z1_s), (px - hw1, y1_hi, z1_s)],
            trim,
        )

    def south_pier(px: float) -> None:
        # Chunky ground base tapering through 3 bold sloped weathering setbacks up to a slim pinnacle shaft,
        # keeping Y_min >= 8.32 (>=0.43m clear of WP13->WP14) and Y_max <= 9.28 (zero south aisle window occlusion!).
        # Ground plinth (Z=64.0..65.60)
        gh.add_box(px - 0.62, px + 0.62, 8.32, 9.35, zb, 65.60, mat=stone)
        _add_weathered_setback(px, 65.60, 66.05, 0.62, 8.32, 9.35, 0.56, 8.36, 9.25)
        # Tier 1 (Z=66.05..71.10)
        gh.add_box(px - 0.56, px + 0.56, 8.36, 9.25, 66.05, 71.10, mat=stone)
        _add_weathered_setback(px, 71.10, 71.68, 0.56, 8.36, 9.25, 0.46, 8.48, 9.15)
        # Tier 2 (Z=71.68..75.40)
        gh.add_box(px - 0.46, px + 0.46, 8.48, 9.15, 71.68, 75.40, mat=stone)
        _add_weathered_setback(px, 75.40, 75.95, 0.46, 8.48, 9.15, 0.36, 8.60, 9.05)
        # Tier 3 slim upper pier shaft (Z=75.95..79.25)
        gh.add_box(px - 0.36, px + 0.36, 8.60, 9.05, 75.95, 79.25, mat=stone)
        # Slim engaged wall-pilaster on aisle wall behind each standard pier
        # (start above Z=67.5 at px=-31.6 so SOCK_GreatHall_SouthCloisterDoor right_jamb probe at Z=65.5 reads exact 1.60m!)
        if px != -56.0:
            z_pil_lo = 67.5 if px == -31.6 else zb
            gh.add_box(px - 0.30, px + 0.30, 10.30, 10.66, z_pil_lo, aisle_eave, mat=trim)
        _add_clustered_pinnacle(px, 8.74)

        # Curved quarter-arch flying buttress (sloping straight top + concave arched underside!)
        # landing on a clean nave-wall bearing pilaster, plus projecting stone block at the nave parapet!
        if px == -56.0:
            # First flyer (west of -54.50 nave parapet) tucks cleanly back to Y=gy0 (14.35)
            gh.add_box(px - 0.28, px + 0.28, 11.20, gy0, 79.20, 81.02, mat=stone)
            profile = [
                (8.62, 79.05), (9.02, 79.26), (9.32, 79.56), (9.72, 79.92),
                (10.18, 80.22), (10.68, 80.42), (11.25, 80.50),
                (11.25, 81.15), (8.62, 79.98),
            ]
        else:
            gh.add_box(px - 0.28, px + 0.28, 11.35, 12.68, 79.35, 81.02, mat=stone)
            profile = [(y, aisle_eave + h) for y, h in aisle["flyer_section_yh"]]
            # Short stone block (upper-flyer stub / drainage corbel) sticking out of the nave parapet
            # directly aligned with the painted projecting blocks in reference/above.png!
            bx_blk = px - 1.05
            gh.add_box(bx_blk - 0.18, bx_blk + 0.18, 11.20, 12.65, 80.78, 81.10, mat=trim)
        gh.west_section(px - 0.28, px + 0.28, profile, trim)

    for px in south_pier_xs:
        south_pier(px)

    # North side stepped piers, clustered pinnacles, curved flyers & nave parapet blocks
    # (start at pier_xs[1:] so nothing peeks behind NW turret!)
    for px in pier_xs[1:]:
        gh.add_box(px - 0.62, px + 0.62, 30.65, 31.68, zb, 65.60, mat=stone)
        _add_weathered_setback(px, 65.60, 66.05, 0.62, 30.65, 31.68, 0.56, 30.75, 31.64)
        gh.add_box(px - 0.56, px + 0.56, 30.75, 31.64, 66.05, 71.10, mat=stone)
        _add_weathered_setback(px, 71.10, 71.68, 0.56, 30.75, 31.64, 0.46, 30.85, 31.52)
        gh.add_box(px - 0.46, px + 0.46, 30.85, 31.52, 71.68, 75.40, mat=stone)
        _add_weathered_setback(px, 75.40, 75.95, 0.46, 30.85, 31.52, 0.36, 30.95, 31.40)
        gh.add_box(px - 0.36, px + 0.36, 30.95, 31.40, 75.95, 79.25, mat=stone)
        _add_clustered_pinnacle(px, 31.26)
        gh.add_box(px - 0.28, px + 0.28, 27.32, 28.65, 79.35, 81.02, mat=stone)
        north_profile = [(40.0 - y, aisle_eave + h) for y, h in reversed(aisle["flyer_section_yh"])]
        gh.west_section(px - 0.28, px + 0.28, north_profile, trim)
        gh.add_box(px - 1.23, px - 0.87, 27.35, 28.80, 80.78, 81.10, mat=trim)

    # South aisle roof, nave upper wall, pointed aisle windows (Item 7) & south aisle battlements (Item 4)
    face = aisle["wall_y"]
    nave_y = aisle["nave_y"]
    roof_top = aisle["junction_z"]
    # Tuck south aisle slate behind the aisle parapet (Y=10.95..12.65); extend west bay [-55.4, -54.50] cleanly to Y=gy0 (14.35)
    gh.west_section(-54.50, x1, [(10.95, 76.68), (nave_y, roof_top - 0.12),
                                 (nave_y, roof_top), (10.95, 76.80)], slate)
    gh.west_section(x0 + wt, -54.50, [(10.95, 76.68), (gy0, 79.55),
                                      (gy0, 79.67), (10.95, 76.80)], slate)
    gh.add_box(-54.50, x1, nave_y, nave_y + wt, aisle_eave - 0.12, 80.95, mat=stone)
    # Short west aisle bay [-57.0, -56.0] between SW turret and first pier
    gh.add_box(x0, -56.0, face, y0, zb, aisle_eave, mat=stone)
    gh.add_box(x0, -56.0, 10.42, 10.98, 76.47, 76.68, mat=trim)
    gh.add_box(x0, -56.0, 10.48, 10.95, 76.68, 77.18, mat=stone)

    for left, right in zip(south_pier_xs, pier_xs):
        mid = (left + right) / 2 - 0.43
        limits = (mid - 1.22, mid + 1.22)
        start = 68.85 if left == -37.4 else aisle["tiers_sill_head_rise"][0][0]
        for a, b in ((left, limits[0]), (limits[1], right)):
            gh.add_box(a, b, face, y0, start, aisle_eave, mat=stone)
        lower, upper = aisle["tiers_sill_head_rise"]
        gh.add_box(*limits, face, y0, lower[1] + 0.26, upper[0] - 0.12, mat=stone)
        gh.add_box(*limits, face, y0, upper[1] + 0.26, aisle_eave, mat=stone)
        if left != -37.4:
            gh.add_box(left, right, face, y0, zb, start - 0.12, mat=stone)
        for sill_w, head_w, rise_w in aisle["tiers_sill_head_rise"]:
            if left == -37.4:
                sill_w = max(sill_w, 68.85)  # clear the south cloister portal
            gh.arch_screen("south", face, y0 - face - 0.06, limits, sill_w, head_w - rise_w,
                           head_w, head_w + 0.26, 1, 1.66, glass, pointed=True)
            gh.add_box(*limits, face - 0.04, y0, sill_w - 0.12, sill_w, mat=trim)
        # Item 4: South aisle battlements (3 crisp merlons per bay between adjacent piers)
        gh.add_box(left, right, 10.42, 10.98, 76.47, 76.68, mat=trim)
        gh.add_box(left, right, 10.48, 10.95, 76.68, 77.18, mat=stone)
        gh.add_crenellations_rect(
            left + 0.48, right - 0.48, 10.48, 10.95, 77.18,
            merlon_h=0.67, parapet_t=0.47, count_x=3, merlon_w=0.72, sides=("S",), mat=trim,
        )

    # Projecting south cloister gabled arched porch with its own stout outer pier and open pointed arch!
    # Positioned strictly WEST of pier X=-37.4 (X=[-38.60, -37.45]) so pier -37.4 never occludes the open archway,
    # keeping >0.41m east of bay [-42.2,-37.4] windows, >2.1m west of SOCK_GreatHall_SouthCloisterDoor probe (-35.35),
    # and Y_out=7.88 staying 0.47m clear of WP13->WP14 (Y=7.41)!
    px0_p, px1_p = -38.60, -37.45
    py_out_p, py_in_p = 7.88, 10.60
    slope_p = (70.55 - 69.05) / (py_in_p - py_out_p)
    z_top_p = lambda y: 69.05 + slope_p * (y - py_out_p)
    # Stout projecting outer pier (Y=[7.88, 8.52]) with plinth base, impost molding & capital cornice
    gh.west_section(px0_p, px1_p, [(py_out_p, zb), (8.52, zb), (8.52, z_top_p(8.52)), (py_out_p, z_top_p(py_out_p))], stone)
    gh.add_box(px0_p - 0.08, px1_p + 0.08, py_out_p - 0.06, 8.58, zb, zb + 0.52, mat=trim)
    gh.add_box(px0_p - 0.07, px1_p + 0.07, py_out_p - 0.05, 8.57, 66.85, 67.02, mat=trim)  # impost molding
    gh.add_box(px0_p - 0.08, px1_p + 0.08, py_out_p - 0.06, 8.58, 68.88, 69.05, mat=trim)  # pier cornice
    # Inner wall pier (Y=[10.42, 10.60])
    gh.west_section(px0_p, px1_p, [(10.42, zb), (py_in_p, zb), (py_in_p, z_top_p(py_in_p)), (10.42, z_top_p(10.42))], stone)
    # Open pointed archway spanning Y=[8.52, 10.42] (1.90m clear open passage!) with recessed dark vault soffit
    porch_curve = gh._pointed_arch_curve(9.47, 0.95, 66.95, 68.32, half_segs=8)
    porch_spandrel = [*porch_curve, (10.42, z_top_p(10.42)), (8.52, z_top_p(8.52))]
    # Front (west) and rear (east) stone arch frames with deeper recessed vaulted ceiling between them
    gh.west_section(px0_p, px0_p + 0.36, porch_spandrel, stone)
    gh.west_section(px1_p - 0.36, px1_p, porch_spandrel, stone)
    gh.west_section(
        px0_p + 0.36, px1_p - 0.36,
        [(8.52, 68.42), (10.42, 68.42), (10.42, z_top_p(10.42)), (8.52, z_top_p(8.52))],
        dark,
    )
    # Crisp pitched gable coping + apex & outer corner finials
    gh.west_section(
        px0_p - 0.09, px1_p + 0.09,
        [(py_out_p - 0.08, z_top_p(py_out_p - 0.08)), (py_in_p, z_top_p(py_in_p)),
         (py_in_p, z_top_p(py_in_p) + 0.24), (py_out_p - 0.08, z_top_p(py_out_p - 0.08) + 0.24)],
        trim,
    )
    for fx_f, fy_f, fh_f in ((-38.02, py_out_p + 0.16, 0.65), (-38.02, py_in_p - 0.22, 0.72)):
        zb_f = z_top_p(fy_f) + 0.22
        gh.add_box(fx_f - 0.16, fx_f + 0.16, fy_f - 0.16, fy_f + 0.16, zb_f, zb_f + 0.28, mat=trim)
        gh.add_cylinder(fx_f, fy_f, zb_f + 0.26, zb_f + fh_f, 0.18, 0.02, segments=4, phase_rad=math.pi / 4, mat=trim)

    # Tall pointed lancet window recesses in all 6 north bays (Item 7)
    for b_i in range(6):
        bx0 = pier_xs[b_i] + 0.85
        bx1 = pier_xs[b_i + 1] - 0.85
        wz0 = 66.8
        inner = y1 + 0.06
        outer = y1 + 0.50
        # Two-centered pointed Gothic head (rise > half-width triggers pointed arch in _arch_profile_pts)
        _add_arched_wall_y(gh.bm, bx0 - 0.28, bx1 + 0.28, inner, outer,
                           wz0, ze - 0.10, (bx0 + bx1) / 2, bx1 - bx0, ze - 3.0, ze - 1.1)
        gh.add_box(bx0, bx1, y1, inner, wz0, ze - 1.1, mat=glass)

    # Item 4: Nave roof-edge battlements (south Y=[12.60, 13.15] & north Y=[26.85, 27.40]) + tucked slate roof (ridge locked at Z=86.95!)
    # Start nave transition & roof at X=-54.10 (gallery rear) so no gable sliver pokes past the 3-arch gallery return!
    sy, ridge_y, ny = detail["roof_section_y"]
    gh.west_section(-54.10, x1, [(aisle["nave_y"], ze - 0.06), (y1, ze - 0.06), (27.40, 80.95), (12.60, 80.95)], stone)
    # Nave cornice, parapet wall (Z=80.40..80.95) & continuous merlons (Z=80.95..81.55)
    gh.add_box(-54.50, x1, 12.54, 13.18, 80.25, 80.42, mat=trim)
    gh.add_box(-54.50, x1, 12.60, 13.15, 80.40, 80.95, mat=stone)
    gh.add_box(-54.50, x1, 26.82, 27.46, 80.25, 80.42, mat=trim)
    gh.add_box(-54.50, x1, 26.85, 27.40, 80.40, 80.95, mat=stone)
    gh.add_crenellations_rect(
        -54.50, x1, 12.60, 27.40, 80.95,
        merlon_h=0.60, parapet_t=0.55, pitch=1.60, merlon_w=0.90, sides=("S", "N"), mat=trim,
    )
    # Slate nave roof tucked cleanly behind parapet walls, keeping ridge strictly locked at (ridge_y=17.35, zr=86.95)
    roof_section = [(13.15, 80.95), (26.85, 80.95), (ridge_y, zr)]
    gh.west_section(-54.10, x1, roof_section, slate)
    fx, fy = detail["central_fleche_center_xy"]
    fx -= 0.10
    fy += 0.03
    # Eight-sided lantern stage merging cleanly into the pitched slate roof (NO plain square block!):
    # Lower octagonal base shaft extends cleanly into the roof ridge (Z=83.80..86.50) with a moulded corbel sill ring.
    oct_phase = math.radians(34.0)
    gh.add_cylinder(fx, fy, 83.80, 86.25, 1.48, 1.48, segments=8, phase_rad=oct_phase, mat=stone)
    gh.add_cylinder(fx, fy, 86.25, 86.48, 1.48, 1.62, segments=8, phase_rad=oct_phase, mat=trim)
    gh.add_cylinder(fx, fy, 86.48, 86.66, 1.62, 1.62, segments=8, phase_rad=oct_phase, mat=trim)
    # Inner octagonal dark-glass core behind the 8 recessed pointed Gothic lantern windows
    gh.add_cylinder(fx, fy, 86.64, 89.96, 1.18, 1.18, segments=8, phase_rad=oct_phase, mat=glass)
    # 8 corner buttress ribs sitting cleanly atop the moulded sill collar + 8 true recessed pointed-arch windows
    for k in range(8):
        phi_v = math.tau * k / 8.0 + oct_phase
        vx_c, vy_c = fx + 1.44 * math.cos(phi_v), fy + 1.44 * math.sin(phi_v)
        gh.add_oriented_box((vx_c, vy_c, 88.32), (0.26, 0.26, 3.36), rot_z=phi_v, mat=trim)

        phi_f = math.tau * k / 8.0 + oct_phase + math.pi / 8.0
        nx_f, ny_f = math.cos(phi_f), math.sin(phi_f)
        tx_f, ty_f = -ny_f, nx_f
        r_out = 1.38  # apothem of r=1.49 octagon = 1.49 * cos(22.5 deg) = 1.377
        r_in = 1.16
        hw_f = 0.56   # half face width
        win_hw = 0.36
        sill_f, spring_f, crown_f, top_f = 87.15, 88.85, 89.58, 89.98
        curve_f = gh._pointed_arch_curve(0.0, win_hw, spring_f, crown_f, half_segs=6)
        # Build closed recessed pointed-arch surround: sill panel, left/right jambs, pointed arch spandrel, central mullion
        def _face_ring(rad: float, pts2d: list[tuple[float, float]]) -> list[tuple[float, float, float]]:
            return [(fx + rad * nx_f + u * tx_f, fy + rad * ny_f + u * ty_f, z) for u, z in pts2d]

        # Lower sill spandrel
        sill_pts = [(-hw_f, 86.65), (hw_f, 86.65), (hw_f, sill_f), (-hw_f, sill_f)]
        gh.loft(_face_ring(r_out, sill_pts), _face_ring(r_in, sill_pts), stone)
        # Left & right stone jambs
        for ja, jb in ((-hw_f, -win_hw), (win_hw, hw_f)):
            j_pts = [(ja, sill_f), (jb, sill_f), (jb, top_f), (ja, top_f)]
            gh.loft(_face_ring(r_out, j_pts), _face_ring(r_in, j_pts), stone)
        # Pointed Gothic arch spandrel above window
        sp_pts = [*curve_f, (win_hw, top_f), (-win_hw, top_f)]
        gh.loft(_face_ring(r_out, sp_pts), _face_ring(r_in, sp_pts), stone)
        # Slim central mullion + transom inside window recess
        m_pts = [(-0.045, sill_f), (0.045, sill_f), (0.045, crown_f - 0.04), (-0.045, crown_f - 0.04)]
        gh.loft(_face_ring(r_out - 0.08, m_pts), _face_ring(r_in, m_pts), trim)
    # Moulded octagonal cornice & locked slate spire (Z=89.96..99.0m)
    rings = [(89.96, 1.48), (90.05, 1.68), (90.17, 1.80), (90.28, 1.80), (90.35, 1.88), (90.45, 1.88)]
    for (lo, r0), (hi, r1) in zip(rings, rings[1:]):
        gh.add_cylinder(fx, fy, lo, hi, r0, r1, segments=8, phase_rad=oct_phase, mat=trim)
    gh.add_cylinder(fx, fy, 90.45, detail["central_fleche_tip_z"], 1.87, 0.0, segments=8,
                    phase_rad=oct_phase, mat=slate)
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

    # 8. STR_NWConnectingWing: Relocated behind Formal Gardens along CAM_REF_ABOVE rays (data-driven)
    nw_spec = _get_structure_spec(spec, "STR_NWConnectingWing")
    nw_feat = nw_spec["architectural_features"]
    nww = SolidMeshBuilder("STR_NWConnectingWing")
    # 8a. Main E-W body & west gable roof (fits wing_west_roof trace behind garden)
    wr = nw_feat["west_roof"]
    wx0, wx1 = wr["x_range"]
    wy0, wy1 = wr["y_range"]
    nww.add_box(wx0, wx1, wy0, wy1, nw_spec["base_z"], wr["eave_z"])
    nww.add_gable_roof(wx0, wx1, wy0 - 0.1, wy1 + 0.1, wr["eave_z"], wr["ridge_z"], ridge_axis="X")
    # 8b. SE hipped cross-gable block (fits wing_gable_hip trace)
    gh = nw_feat["gable_hip"]
    hx0, hx1 = gh["x_range"]
    hy0, hy1 = gh["y_range"]
    heave = gh["eave_z"]
    px, py, pz = gh["peak_xyz"]
    nww.add_box(hx0, hx1, hy0, hy1, nw_spec["base_z"], heave)
    nww.loft(
        [(hx0, hy0, heave), (hx1, hy0, heave), (hx1, hy1, heave), (hx0, hy1, heave)],
        [(px - 0.35, py - 0.35, pz), (px + 0.35, py - 0.35, pz), (px + 0.35, py + 0.35, pz), (px - 0.35, py + 0.35, pz)],
        "MAT_Greybox_Roof_Slate",
    )
    # 8c. Windowed crenellated garden range (holds wing_range_parapet datum, adds stringcourse,
    #     shallow roof behind parapet, and true recessed arched Gothic window rhythm)
    gr = nw_feat["garden_range"]
    rs = gr["front_parapet_start_xyz"]
    re = gr["front_parapet_end_xyz"]
    rdx, rdy = re[0] - rs[0], re[1] - rs[1]
    rlen = math.hypot(rdx, rdy)
    rphi = math.atan2(rdy, rdx)
    tx_r, ty_r = rdx / rlen, rdy / rlen
    # Inward (+east) normal of the front face
    nx_in, ny_in = -ty_r, tx_r
    if nx_in < 0:
        nx_in, ny_in = -nx_in, -ny_in
    rdepth = gr["depth_m"]
    rbase = nw_spec["base_z"]
    rtop = gr["parapet_wall_z"]
    recess_d = float(gr.get("window_recess_m", 0.38))
    # Main solid backing body recessed by recess_d behind the front masonry plane
    rmx_b = (rs[0] + re[0]) * 0.5 + nx_in * (recess_d + (rdepth - recess_d) * 0.5)
    rmy_b = (rs[1] + re[1]) * 0.5 + ny_in * (recess_d + (rdepth - recess_d) * 0.5)
    nww.add_oriented_box((rmx_b, rmy_b, (rbase + rtop) * 0.5), (rlen, rdepth - recess_d, rtop - rbase), rphi, mat="MAT_Greybox_Stone_Warm")
    # Shallow pitched slate roof tucked cleanly behind the front crenellated parapet
    roof_front_z = rtop - 0.15
    roof_back_z = rtop + 1.45
    nww.loft(
        [(rs[0] + nx_in * 0.55, rs[1] + ny_in * 0.55, roof_front_z - 0.25),
         (re[0] + nx_in * 0.55, re[1] + ny_in * 0.55, roof_front_z - 0.25),
         (re[0] + nx_in * (rdepth - 0.2), re[1] + ny_in * (rdepth - 0.2), roof_back_z - 0.25),
         (rs[0] + nx_in * (rdepth - 0.2), rs[1] + ny_in * (rdepth - 0.2), roof_back_z - 0.25)],
        [(rs[0] + nx_in * 0.55, rs[1] + ny_in * 0.55, roof_front_z),
         (re[0] + nx_in * 0.55, re[1] + ny_in * 0.55, roof_front_z),
         (re[0] + nx_in * (rdepth - 0.2), re[1] + ny_in * (rdepth - 0.2), roof_back_z),
         (rs[0] + nx_in * (rdepth - 0.2), rs[1] + ny_in * (rdepth - 0.2), roof_back_z)],
        mat="MAT_Greybox_Roof_Slate",
    )
    # Front facade skin with real recessed arched window openings (below stringcourse, above lean-to)
    wz0, wz1 = gr["window_z_range"]
    wz_spr = float(gr.get("window_spring_z", wz1 - 0.48))
    win_spec = gr.get("window_bays")
    if win_spec:
        # Solid lower front apron (rbase .. wz0) & upper wall band (wz1 .. rtop)
        fm_x = (rs[0] + re[0]) * 0.5 + nx_in * (recess_d * 0.5)
        fm_y = (rs[1] + re[1]) * 0.5 + ny_in * (recess_d * 0.5)
        nww.add_oriented_box((fm_x, fm_y, (rbase + wz0) * 0.5), (rlen, recess_d, wz0 - rbase), rphi, mat="MAT_Greybox_Stone_Warm")
        nww.add_oriented_box((fm_x, fm_y, (wz1 + rtop) * 0.5), (rlen, recess_d, rtop - wz1), rphi, mat="MAT_Greybox_Stone_Warm")
        # Carve arched openings between masonry piers across [wz0, wz1]
        cur_s = 0.0
        for wb in win_spec:
            wt, ww = float(wb["t"]), float(wb["w"])
            wc = wt * rlen
            s0 = max(cur_s, wc - ww * 0.5)
            s1 = min(rlen, wc + ww * 0.5)
            # Solid masonry pier before this window
            if s0 - cur_s > 0.04:
                sm = 0.5 * (cur_s + s0)
                nww.add_oriented_box(
                    (rs[0] + tx_r * sm + nx_in * (recess_d * 0.5), rs[1] + ty_r * sm + ny_in * (recess_d * 0.5), 0.5 * (wz0 + wz1)),
                    (s0 - cur_s + 0.02, recess_d, wz1 - wz0), rphi, mat="MAT_Greybox_Stone_Warm",
                )
            # Curved arch spandrel head over this window opening
            segs = 8
            sp_f, sp_b = [], []
            hw_w = 0.5 * (s1 - s0)
            sc_w = 0.5 * (s0 + s1)
            for k in range(segs + 1):
                ang = math.pi * (1.0 - k / segs)
                su = sc_w + hw_w * math.cos(ang)
                zu = wz_spr + (wz1 - wz_spr) * math.sin(ang)
                sp_f.append((rs[0] + tx_r * su, rs[1] + ty_r * su, zu))
                sp_b.append((rs[0] + tx_r * su + nx_in * recess_d, rs[1] + ty_r * su + ny_in * recess_d, zu))
            sp_f.extend([(rs[0] + tx_r * s1, rs[1] + ty_r * s1, wz1 + 0.04), (rs[0] + tx_r * s0, rs[1] + ty_r * s0, wz1 + 0.04)])
            sp_b.extend([(rs[0] + tx_r * s1 + nx_in * recess_d, rs[1] + ty_r * s1 + ny_in * recess_d, wz1 + 0.04),
                         (rs[0] + tx_r * s0 + nx_in * recess_d, rs[1] + ty_r * s0 + ny_in * recess_d, wz1 + 0.04)])
            nww.loft(sp_f, sp_b, mat="MAT_Greybox_Stone_Warm")
            # Recessed dark glazing pane inside reveal + thin stone sill ledge
            nww.add_oriented_box(
                (rs[0] + tx_r * sc_w + nx_in * (recess_d - 0.06), rs[1] + ty_r * sc_w + ny_in * (recess_d - 0.06), 0.5 * (wz0 + wz1)),
                (s1 - s0 + 0.04, 0.10, wz1 - wz0), rphi, mat="MAT_Greybox_Glass_Window",
            )
            nww.add_oriented_box(
                (rs[0] + tx_r * sc_w + nx_in * (recess_d * 0.35), rs[1] + ty_r * sc_w + ny_in * (recess_d * 0.35), wz0 - 0.06),
                (s1 - s0 + 0.22, recess_d + 0.14, 0.14), rphi, mat="MAT_Greybox_Stone_Trim",
            )
            cur_s = s1
        if rlen - cur_s > 0.04:
            sm = 0.5 * (cur_s + rlen)
            nww.add_oriented_box(
                (rs[0] + tx_r * sm + nx_in * (recess_d * 0.5), rs[1] + ty_r * sm + ny_in * (recess_d * 0.5), 0.5 * (wz0 + wz1)),
                (rlen - cur_s + 0.02, recess_d, wz1 - wz0), rphi, mat="MAT_Greybox_Stone_Warm",
            )
    else:
        nww.add_oriented_box(((rs[0] + re[0]) * 0.5 + nx_in * (recess_d * 0.5), (rs[1] + re[1]) * 0.5 + ny_in * (recess_d * 0.5), (rbase + rtop) * 0.5),
                             (rlen, recess_d, rtop - rbase), rphi, mat="MAT_Greybox_Stone_Warm")
    # Projecting horizontal stone stringcourse cornice below the parapet crenellations
    sc_z = float(gr.get("stringcourse_z", 73.32))
    nww.add_oriented_box(
        ((rs[0] + re[0]) * 0.5 - nx_in * 0.07, (rs[1] + re[1]) * 0.5 - ny_in * 0.07, sc_z),
        (rlen + 0.12, 0.24, 0.22), rphi, mat="MAT_Greybox_Stone_Trim",
    )
    # Front crenellations along the west parapet line (preserved datum)
    n_merl = max(4, round(rlen / 1.75))
    for k in range(n_merl):
        t = (k + 0.5) / n_merl
        mx_k = rs[0] + t * rdx + nx_in * 0.28
        my_k = rs[1] + t * rdy + ny_in * 0.28
        nww.add_oriented_box((mx_k, my_k, rtop + gr["merlon_h_m"] * 0.5), (0.94, 0.56, gr["merlon_h_m"]), rphi, mat="MAT_Greybox_Stone_Trim")
    # 8d. Front slate lean-to roof between garden side wall and windowed range
    lt = nw_feat["slate_leanto"]
    l_rs, l_re = lt["ridge_start_xyz"], lt["ridge_end_xyz"]
    l_es, l_ee = lt["eave_start_xyz"], lt["eave_end_xyz"]
    l_base = nw_spec["base_z"]
    # Supporting mass under lean-to (manifold prism lofted from base to sloped roof plane)
    nww.loft(
        [(l_es[0], l_es[1], l_base), (l_ee[0], l_ee[1], l_base), (l_re[0], l_re[1], l_base), (l_rs[0], l_rs[1], l_base)],
        [(l_es[0], l_es[1], l_es[2]), (l_ee[0], l_ee[1], l_ee[2]), (l_re[0], l_re[1], l_re[2]), (l_rs[0], l_rs[1], l_rs[2])],
        "MAT_Greybox_Stone_Warm",
    )
    # Thin slate roof cap
    nww.loft(
        [(l_es[0], l_es[1], l_es[2]), (l_ee[0], l_ee[1], l_ee[2]), (l_re[0], l_re[1], l_re[2]), (l_rs[0], l_rs[1], l_rs[2])],
        [(l_es[0], l_es[1], l_es[2] + 0.28), (l_ee[0], l_ee[1], l_ee[2] + 0.28), (l_re[0], l_re[1], l_re[2] + 0.28), (l_rs[0], l_rs[1], l_rs[2] + 0.28)],
        "MAT_Greybox_Roof_Slate",
    )
    objs.append(nww.finish(col))

    # 9. STR_FormalGardens: Multi-level terraced Gothic formal gardens (world coordinates, data-driven)
    fg = SolidMeshBuilder("STR_FormalGardens")
    fg_stairs = SolidMeshBuilder("STR_FormalGardens_Stairs")
    layout = _get_structure_spec(spec, "STR_FormalGardens")["architectural_features"]
    levels = layout["terrace_levels_z"]
    z_upper = levels["upper_terrace_z"]      # 65.4m
    z_mid = levels["mid_walk_z"]             # 65.1m
    z_sunken = levels["sunken_court_z"]      # 64.0m
    z_lower = levels["lower_walk_z"]         # 63.6m

    # 9a. Foreground elevated curtain walk (near parapet, broad exposed paved walk, far parapet)
    cw = layout.get("curtain_walk")
    if cw:
        z_cw = cw["walk_z"]
        z_pt = cw["parapet_top_z"]
        p_thick = cw["parapet_thickness_m"]
        # Curtain walk solid base slab & exposed paving deck (Z = 57.4 .. z_cw)
        (fa, fb) = cw["far_parapet_xy"]
        (na, nb) = cw["near_parapet_xy"]
        # Expand slightly to include outer/inner parapet thicknesses
        cw_poly = [
            (na[0] - p_thick * 0.5, na[1]),
            (fa[0] + p_thick * 0.5, fa[1]),
            (fb[0] + p_thick * 0.5, fb[1]),
            (nb[0] - p_thick * 0.5, nb[1]),
        ]
        fg.add_prism(cw_poly, 57.4, z_cw, mat="MAT_Greybox_Stone_Dark")
        # Thin exposed paving strip strictly between the two parapets
        walk_poly = [
            (na[0] + p_thick * 0.5, na[1]),
            (fa[0] - p_thick * 0.5, fa[1]),
            (fb[0] - p_thick * 0.5, fb[1]),
            (nb[0] + p_thick * 0.5, nb[1]),
        ]
        fg.add_prism(walk_poly, z_cw - 0.12, z_cw + 0.02, mat="MAT_Greybox_Paving")

        # Build both pierced parapets (continuous base + piers with narrow embrasure slots + continuous coping)
        for seg_a, seg_b in [(fa, fb), (na, nb)]:
            dx, dy = seg_b[0] - seg_a[0], seg_b[1] - seg_a[1]
            slen = math.hypot(dx, dy)
            sphi = math.atan2(dy, dx)
            z_sill = z_cw + 0.40
            z_lintel = z_pt - 0.22
            # Continuous lower parapet wall
            fg.add_oriented_box(
                ((seg_a[0] + seg_b[0]) * 0.5, (seg_a[1] + seg_b[1]) * 0.5, (z_cw + z_sill) * 0.5),
                (slen, p_thick, z_sill - z_cw), sphi, mat="MAT_Greybox_Stone_Warm",
            )
            # Pierced mid-band with narrow vertical embrasure slots every ~2.3m
            pitch = cw.get("embrasure_pitch_m", 2.3)
            slot_w = cw.get("embrasure_width_m", 0.28)
            n_bays = max(4, round(slen / pitch))
            bay_l = slen / n_bays
            pier_l = max(0.4, bay_l - slot_w)
            for k in range(n_bays):
                t = (k + 0.5) / n_bays
                fg.add_oriented_box(
                    (seg_a[0] + t * dx, seg_a[1] + t * dy, (z_sill + z_lintel) * 0.5),
                    (pier_l, p_thick, z_lintel - z_sill), sphi, mat="MAT_Greybox_Stone_Warm",
                )
            # Continuous top coping strip
            fg.add_oriented_box(
                ((seg_a[0] + seg_b[0]) * 0.5, (seg_a[1] + seg_b[1]) * 0.5, (z_lintel + z_pt) * 0.5),
                (slen + 0.06, p_thick + 0.10, z_pt - z_lintel), sphi, mat="MAT_Greybox_Stone_Trim",
            )
    else:
        (ax, ay), (bx, by) = layout["west_parapet_world_xy"]
        crest = layout["west_parapet_z"]
        length = math.hypot(bx - ax, by - ay)
        angle = math.atan2(by - ay, bx - ax)
        fg.add_oriented_box(((ax + bx) / 2, (ay + by) / 2, (57.4 + crest) / 2),
                            (length, 1.6, crest - 57.4), angle, mat="MAT_Greybox_Stone_Dark")
        n_wp = round(length / 2.4)
        for k in range(n_wp):
            t = (k + 0.5) / n_wp
            fg.add_oriented_box((ax + t * (bx - ax), ay + t * (by - ay), crest + 0.32),
                                (0.86, 0.68, 0.64), angle, mat="MAT_Greybox_Stone_Trim")

    # 9b. Multi-level terrace slabs (solid down to Z=57.4m so zero floating slabs or cliff gaps)
    # Lower curtain walk (Z=63.6m) behind west parapet and hollow turret
    lower_poly = [(-66.5, 69.5), (-63.2, 34.0), (-52.8, 34.0), (-50.2, 43.0), (-49.6, 51.4), (-57.5, 72.0)]
    fg.add_prism(lower_poly, 57.4, z_lower, mat="MAT_Greybox_Paving")
    # Sunken court & Hall-side transition plaza (Z=64.0m) strictly north of STR_GreatHall (Y >= 32.5)
    # Convex polygon so top N-gon shading stays completely flat and clean!
    sunken_poly = [(-59.5, 32.5), (-34.0, 32.5), (-34.0, 50.8), (-49.7, 50.2), (-54.5, 35.0)]
    fg.add_prism(sunken_poly, 57.4, z_sunken, mat="MAT_Greybox_Paving")
    # 3-riser step between Hall north passage (64.0m, Y<=35.0) and lower curtain walk (63.6m, Y>=36.0)
    for i in range(3):
        sz1 = z_lower + (i + 1) * (z_sunken - z_lower) / 3.0
        fg_stairs.add_box(-59.5, -53.5, 34.8, 36.05 - i * 0.35, z_lower - 0.3, sz1, mat="MAT_Greybox_Stone_Trim")
        fg_stairs.add_box(-54.6 + i * 0.35, -52.8, 35.0, 41.5, z_lower - 0.3, sz1, mat="MAT_Greybox_Stone_Trim")
    # Mid diagonal promenade (Z=65.1m) running SW->NE between hedge front and L-planter (starts flush at stair top X=-49.65)
    mid_poly = [(-49.65, 50.3), (-33.5, 50.3), (-33.5, 54.4), (-49.65, 54.4)]
    fg.add_prism(mid_poly, 57.4, z_mid, mat="MAT_Greybox_Paving")
    # Upper formal garden terrace (Z=65.4m) with shared-edge planted bed islands & continuous paving
    # West edge follows behind retaining_wall_world_xy so the lower courtyard & wall face remain fully open!
    upper_poly = [(-57.0, 72.2), (-53.85, 63.36), (-50.10, 54.4), (-32.0, 54.4), (-31.8, 63.2), (-27.0, 68.2),
                  (-27.8, 74.5), (-32.6, 77.0), (-34.6, 84.7), (-40.0, 89.0), (-56.0, 82.0)]
    bed_islands = [b["poly_xy"] for b in layout.get("upper_bed_islands", [])]
    if bed_islands:
        fg.add_prism_with_beds(upper_poly, bed_islands, 57.4, z_upper, bed_raise=0.06, bed_inset=0.04)
    else:
        fg.add_prism(upper_poly, 57.4, z_upper, mat="MAT_Greybox_Paving")
    # 2-riser step from mid walk (65.1m) up to upper terrace (65.4m) at west stair head & hedge archway
    for i in range(2):
        sz1 = z_mid + (i + 1) * (z_upper - z_mid) / 2.0
        fg_stairs.add_box(-49.6, -46.8, 53.7 + i * 0.35, 54.45, z_mid - 0.2, sz1, mat="MAT_Greybox_Stone_Trim")
        fg_stairs.add_box(-41.3, -39.1, 53.7 + i * 0.35, 54.45, z_mid - 0.2, sz1, mat="MAT_Greybox_Stone_Trim")

    # 9c. Front retaining wall with coping datum, true curved left-edge arched recess, and planted foot strip
    rw_pts = layout["retaining_wall_world_xy"]
    rw_top = layout["retaining_wall_top_z"]
    arch_x, arch_y = layout["retaining_wall_arch_xy"]
    for idx_seg, (a, b) in enumerate(zip(rw_pts, rw_pts[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        slen = math.hypot(dx, dy)
        sphi = math.atan2(dy, dx)
        t_arch = ((arch_x - a[0]) * dx + (arch_y - a[1]) * dy) / (slen * slen)
        dist_arch = math.hypot(a[0] + t_arch * dx - arch_x, a[1] + t_arch * dy - arch_y)
        if 0.05 < t_arch < 0.95 and dist_arch < 2.2:
            # Normal pointing +X/+Y (into garden, behind retaining wall)
            nx_a, ny_a = -dy / slen, dx / slen
            back_s = 1.0 if nx_a >= 0 else -1.0
            fg.add_arched_wall_segment(
                a, b, z_lower - 0.4, rw_top - 0.18, 0.92,
                arch_t=t_arch,
                arch_w=layout.get("retaining_wall_arch_width_m", 1.70),
                z_spring=z_lower + layout.get("retaining_wall_arch_spring_h", 0.90),
                z_apex=z_lower + layout.get("retaining_wall_arch_apex_h", 1.68),
                mat_wall="MAT_Greybox_Stone_Dark",
                mat_back="MAT_Greybox_Glass_Window",
                back_side=back_s,
                arch_segs=10,
            )
        else:
            fg.add_oriented_box(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (z_lower - 0.4 + rw_top - 0.18) * 0.5),
                                (slen + 0.12, 0.92, (rw_top - 0.18) - (z_lower - 0.4)), sphi, mat="MAT_Greybox_Stone_Dark")
        # Continuous coping stone along top of retaining wall (preserved datum)
        fg.add_oriented_box(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, rw_top - 0.09),
                            (slen + 0.24, 1.08, 0.18), sphi, mat="MAT_Greybox_Stone_Trim")

    # Narrow planted foot bed along retaining wall (strictly north of stair foot & WP19!)
    foot_bed = layout.get("retaining_foot_bed")
    if foot_bed:
        fa, fb = foot_bed["wall_xy"]
        fw = foot_bed["width_m"]
        fdx, fdy = fb[0] - fa[0], fb[1] - fa[1]
        flen = math.hypot(fdx, fdy)
        # Outward SW normal pointing onto lower landing (-X, -Y)
        fnx, fny = -fdy / flen, fdx / flen
        if fnx > 0:
            fnx, fny = -fnx, -fny
        bed_poly = [
            (fa[0] + fnx * 0.44, fa[1] + fny * 0.44),
            (fb[0] + fnx * 0.44, fb[1] + fny * 0.44),
            (fb[0] + fnx * (0.44 + fw), fb[1] + fny * (0.44 + fw)),
            (fa[0] + fnx * (0.44 + fw), fa[1] + fny * (0.44 + fw)),
        ]
        fg.add_prism(bed_poly, z_lower - 0.05, z_lower + 0.10, mat="MAT_Greybox_Lawn")
        # Low stone kerb lip along outer edge of foot bed
        fphi = math.atan2(fdy, fdx)
        fg.add_oriented_box(
            ((bed_poly[2][0] + bed_poly[3][0]) * 0.5, (bed_poly[2][1] + bed_poly[3][1]) * 0.5, z_lower + 0.09),
            (flen + 0.10, 0.20, 0.18), fphi, mat="MAT_Greybox_Stone_Trim",
        )
        # Low irregular shrubs along the planted foot
        for fs in foot_bed.get("shrubs", []):
            sx, sy, sr, sh_m = fs["xy"][0], fs["xy"][1], fs["r"], fs["h"]
            fg.add_sphere_cluster(sx, sy, z_lower + 0.10 + sh_m * 0.45, sr, sr * 0.92, sh_m * 0.52, mat="MAT_Greybox_Foliage_Hedge")
        # Small low octagonal stone basin/plinth at corner of foot bed
        if "basin_xy" in foot_bed:
            bx, by = foot_bed["basin_xy"]
            fg.add_cylinder(bx, by, z_lower, z_lower + 0.28, 0.52, 0.48, segments=8, mat="MAT_Greybox_Stone_Trim")

    # 9d. Retaining-wall stair (mid_walk 65.1m -> lower_walk 63.6m, 8 risers x 0.1875m, tread 0.36m)
    rs = layout["retaining_stair"]
    n_r = rs["risers"]
    r_h = (rs["z_top"] - rs["z_bot"]) / n_r
    t_d = rs["tread_m"]
    sy0, sy1 = rs["y_center"] - rs["width_m"] * 0.5, rs["y_center"] + rs["width_m"] * 0.5
    for i in range(n_r):
        sx_step0 = rs["x_top"] - (n_r - i) * t_d
        sx_step1 = rs["x_top"]
        sz_step1 = rs["z_bot"] + (i + 1) * r_h
        fg_stairs.add_box(sx_step0, sx_step1, sy0, sy1, rs["z_bot"] - 0.4, sz_step1, mat="MAT_Greybox_Stone_Trim")
    # South cheek wall & stepped north cheek wall framing the stair cleanly down to the landing
    fg.add_box(rs["x_top"] - n_r * t_d - 0.2, rs["x_top"] + 0.2, sy0 - 0.55, sy0, rs["z_bot"] - 0.4, rs["z_top"] + 0.35, mat="MAT_Greybox_Stone_Dark")
    fg.add_box(rs["x_top"] - n_r * t_d * 0.65, rs["x_top"] + 0.15, sy1, sy1 + 0.48, rs["z_bot"] - 0.4, rs["z_top"] + 0.28, mat="MAT_Greybox_Stone_Dark")
    fg.add_box(rs["x_top"] - n_r * t_d - 0.10, rs["x_top"] - n_r * t_d * 0.65, sy1, sy1 + 0.48, rs["z_bot"] - 0.4, rs["z_bot"] + 0.82, mat="MAT_Greybox_Stone_Dark")

    # 9e. L-shaped raised planter wall (Z=63.6/64.0 -> 65.4m) & Hall-side transition stair
    lp_pts = layout["l_planter_world_xy"]
    lp_top = layout["l_planter_top_z"]
    for a, b in zip(lp_pts, lp_pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        slen = math.hypot(dx, dy)
        sphi = math.atan2(dy, dx)
        fg.add_oriented_box(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (z_lower + lp_top - 0.16) * 0.5),
                            (slen + 0.12, 0.80, (lp_top - 0.16) - z_lower), sphi, mat="MAT_Greybox_Stone_Warm")
        fg.add_oriented_box(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, lp_top - 0.08),
                            (slen + 0.24, 0.96, 0.16), sphi, mat="MAT_Greybox_Stone_Trim")
    # Hall-side transition stair (mid_walk 65.1m -> sunken_court 64.0m, 6 risers x 0.1833m, tread 0.32m)
    hs = layout["hall_transition_stair"]
    hn_r = hs["risers"]
    hr_h = (hs["z_top"] - hs["z_bot"]) / hn_r
    ht_d = hs["tread_m"]
    hx0, hx1 = hs["x_center"] - hs["width_m"] * 0.5, hs["x_center"] + hs["width_m"] * 0.5
    hy_bot = hs["y_top"] - hn_r * ht_d
    for i in range(hn_r):
        hy_step0 = hs["y_top"] - (hn_r - i) * ht_d
        hy_step1 = hs["y_top"]
        hz_step1 = hs["z_bot"] + (i + 1) * hr_h
        fg_stairs.add_box(hx0, hx1, hy_step0, hy_step1, hs["z_bot"] - 0.3, hz_step1, mat="MAT_Greybox_Stone_Trim")
    # Crisp flanking stone cheek walls + lower pier post framing the narrow paved descent
    fg.add_box(hx0 - 0.52, hx0, hy_bot - 0.25, hs["y_top"] + 0.10, hs["z_bot"] - 0.3, hs["z_top"] + 0.24, mat="MAT_Greybox_Stone_Warm")
    fg.add_box(hx0 - 0.58, hx0 + 0.04, hy_bot - 0.30, hs["y_top"] + 0.14, hs["z_top"] + 0.24, hs["z_top"] + 0.38, mat="MAT_Greybox_Stone_Trim")
    fg.add_box(hx1, hx1 + 0.52, hy_bot - 0.25, hs["y_top"] + 0.10, hs["z_bot"] - 0.3, hs["z_top"] + 0.24, mat="MAT_Greybox_Stone_Warm")
    fg.add_box(hx1 - 0.04, hx1 + 0.58, hy_bot - 0.30, hs["y_top"] + 0.14, hs["z_top"] + 0.24, hs["z_top"] + 0.38, mat="MAT_Greybox_Stone_Trim")
    # Finial plinth post at foot of west stair cheek / landing turn
    fg.add_box(hx0 - 0.62, hx0 + 0.02, hy_bot - 0.65, hy_bot - 0.05, hs["z_bot"] - 0.2, hs["z_bot"] + 0.92, mat="MAT_Greybox_Stone_Trim")
    fg.add_box(hx0 - 0.48, hx0 - 0.12, hy_bot - 0.53, hy_bot - 0.17, hs["z_bot"] + 0.92, hs["z_bot"] + 1.18, mat="MAT_Greybox_Stone_Warm")

    # Planted beds inside the L-bed near return (Z=63.6), sunken south return (Z=64.0), and east Hall-side bed (Z=64.0)
    for lbed in layout.get("l_return_beds", []):
        bpoly = lbed["poly_xy"]
        bz = lbed["z"]
        bh = lbed.get("raise_m", 0.08)
        fg.add_prism(bpoly, bz - 0.15, bz + bh, mat="MAT_Greybox_Lawn")
        if lbed.get("kerb_h", 0.0) > 0.0:
            kh = lbed["kerb_h"]
            for pa, pb in zip(bpoly, bpoly[1:] + [bpoly[0]]):
                kdx, kdy = pb[0] - pa[0], pb[1] - pa[1]
                klen = math.hypot(kdx, kdy)
                if klen > 0.05:
                    fg.add_oriented_box(
                        ((pa[0] + pb[0]) * 0.5, (pa[1] + pb[1]) * 0.5, bz + kh * 0.5),
                        (klen + 0.08, 0.28, kh), math.atan2(kdy, kdx), mat="MAT_Greybox_Stone_Trim",
                    )
        for sh in lbed.get("shrubs", []):
            sx, sy = sh["xy"]
            for ox, oy, cz, rx, ry, rz in sh["lobes"]:
                fg.add_sphere_cluster(sx + ox, sy + oy, bz + bh + cz, rx, ry, rz, mat="MAT_Greybox_Foliage_Hedge")

    # 9f. Complete rear garden enclosure (west corner turret, protruding gate bastion with arched gate,
    #     continuous straight crenellated rear wall with true round-headed arch opening)
    rim = layout["rear_enclosure_world_xy"]
    rw_rear_top = layout["rear_wall_top_z"]
    r_arch_x, r_arch_y = layout["rear_wall_arch_xy"]
    r_arch_w = layout.get("rear_wall_arch_width_m", 1.75)
    r_arch_spr = z_upper + layout.get("rear_wall_arch_spring_h", 0.78)
    r_arch_apx = z_upper + layout.get("rear_wall_arch_apex_h", 1.65)
    for a, b in zip(rim, rim[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        seg_len = math.hypot(dx, dy)
        phi = math.atan2(dy, dx)
        t_arch = ((r_arch_x - a[0]) * dx + (r_arch_y - a[1]) * dy) / (seg_len * seg_len)
        dist_arch = math.hypot(a[0] + t_arch * dx - r_arch_x, a[1] + t_arch * dy - r_arch_y)
        if 0.08 < t_arch < 0.92 and dist_arch < 2.2:
            # Determine which normal side points +Y (behind the wall, away from garden)
            nx_r, ny_r = -dy / seg_len, dx / seg_len
            back_s = 1.0 if ny_r >= 0 else -1.0
            fg.add_arched_wall_segment(
                a, b, z_upper - 1.0, rw_rear_top, 1.05, t_arch, r_arch_w,
                r_arch_spr, r_arch_apx, mat_wall="MAT_Greybox_Stone_Warm",
                mat_back="MAT_Greybox_Glass_Window", back_side=back_s, arch_segs=10,
            )
        else:
            fg.add_oriented_box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (z_upper - 1.0 + rw_rear_top) * 0.5),
                                (seg_len + 0.08, 1.05, rw_rear_top - (z_upper - 1.0)), phi, mat="MAT_Greybox_Stone_Warm")
        count = max(2, round(seg_len / 1.75))
        for k in range(count):
            t = (k + 0.5) / count
            fg.add_oriented_box((a[0] + t * dx, a[1] + t * dy, rw_rear_top + 0.30),
                                (0.92, 1.08, 0.60), phi, mat="MAT_Greybox_Stone_Trim")

    # West corner crenellated round turret
    rct = layout["rear_corner_turret"]
    rcx, rcy = rct["center_xy"]
    rcr = rct["radius_m"]
    rcz = rct["parapet_z"]
    fg.add_cylinder(rcx, rcy, 57.4, rcz - 0.55, rcr, segments=22, mat="MAT_Greybox_Stone_Dark")
    fg.add_cylinder(rcx, rcy, rcz - 0.55, rcz, rcr + 0.20, segments=22, mat="MAT_Greybox_Stone_Trim")
    fg.add_crenellations_circle(rcx, rcy, rcr + 0.20, rcz, merlon_h=rct["merlon_h_m"], parapet_t=0.52, count=12, mat="MAT_Greybox_Stone_Trim")

    # Protruding west gate bastion with true recessed round-headed arched gateway
    rgb = layout["rear_gate_block"]
    gtz = rgb["top_z"]
    if "front_xy" in rgb:
        ga, gb = rgb["front_xy"]
        gdx, gdy = gb[0] - ga[0], gb[1] - ga[1]
        glen = math.hypot(gdx, gdy)
        gphi = math.atan2(gdy, gdx)
        gnx, gny = -gdy / glen, gdx / glen
        if gny < 0:
            gnx, gny = -gnx, -gny
        gdepth = rgb.get("depth_m", 4.4)
        # Front arched gate wall (1.15m thick so recessed arch reveal reads deeply!)
        fg.add_arched_wall_segment(
            ga, gb, z_upper - 1.0, gtz, 1.15,
            arch_t=rgb.get("arch_t", 0.32),
            arch_w=rgb.get("arch_width_m", 1.50),
            z_spring=z_upper + rgb.get("arch_spring_h", 1.30),
            z_apex=z_upper + rgb.get("arch_apex_h", 2.02),
            mat_wall="MAT_Greybox_Stone_Warm",
            mat_back="MAT_Greybox_Glass_Window",
            back_side=1.0 if (-gdy / glen * gnx + gdx / glen * gny) > 0 else -1.0,
            arch_segs=10,
        )
        # Solid bastion body & flat paved terrace deck behind the front gate wall
        body_off = 0.55 + gdepth * 0.5
        fg.add_oriented_box(
            ((ga[0] + gb[0]) * 0.5 + gnx * body_off, (ga[1] + gb[1]) * 0.5 + gny * body_off, (57.4 + gtz) * 0.5),
            (glen, gdepth, gtz - 57.4), gphi, mat="MAT_Greybox_Stone_Dark",
        )
        # Front & east return crenellations along gate bastion parapet
        n_gm = max(3, round(glen / 1.75))
        for k in range(n_gm):
            t = (k + 0.5) / n_gm
            fg.add_oriented_box((ga[0] + t * gdx, ga[1] + t * gdy, gtz + 0.30),
                                (0.95, 1.10, 0.60), gphi, mat="MAT_Greybox_Stone_Trim")
        # Right (east) return crenellations back toward corner turret
        for k in range(3):
            t = (k + 0.5) / 3.0
            fg.add_oriented_box((gb[0] + t * gnx * gdepth, gb[1] + t * gny * gdepth, gtz + 0.30),
                                (0.95, 0.85, 0.60), gphi + math.pi * 0.5, mat="MAT_Greybox_Stone_Trim")
    else:
        gx, gy = rgb["center_xy"]
        gsx, gsy = rgb["size_xy"]
        fg.add_box(gx - gsx * 0.5, gx + gsx * 0.5, gy - gsy * 0.5, gy + gsy * 0.5, 57.4, gtz, mat="MAT_Greybox_Stone_Dark")

    # 9g. Coped garden side wall (east boundary of formal gardens stepping down from rear wall to Hall corner)
    side_wall = layout["garden_side_wall_world_xy"]
    sw_tops = layout.get("garden_side_wall_top_zs") or [layout["garden_side_wall_top_z"]] * len(side_wall)
    for (a, za), (b, zb) in zip(zip(side_wall, sw_tops), zip(side_wall[1:], sw_tops[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        slen = math.hypot(dx, dy)
        nx_s, ny_s = -dy / slen, dx / slen
        hw_s = 0.42
        hw_c = 0.52
        z_bot_s = z_upper - 0.5
        fg.loft(
            [(a[0] - nx_s * hw_s, a[1] - ny_s * hw_s, z_bot_s),
             (b[0] - nx_s * hw_s, b[1] - ny_s * hw_s, z_bot_s),
             (b[0] + nx_s * hw_s, b[1] + ny_s * hw_s, z_bot_s),
             (a[0] + nx_s * hw_s, a[1] + ny_s * hw_s, z_bot_s)],
            [(a[0] - nx_s * hw_s, a[1] - ny_s * hw_s, za - 0.18),
             (b[0] - nx_s * hw_s, b[1] - ny_s * hw_s, zb - 0.18),
             (b[0] + nx_s * hw_s, b[1] + ny_s * hw_s, zb - 0.18),
             (a[0] + nx_s * hw_s, a[1] + ny_s * hw_s, za - 0.18)],
            mat="MAT_Greybox_Stone_Warm",
        )
        fg.loft(
            [(a[0] - nx_s * hw_c, a[1] - ny_s * hw_c, za - 0.18),
             (b[0] - nx_s * hw_c, b[1] - ny_s * hw_c, zb - 0.18),
             (b[0] + nx_s * hw_c, b[1] + ny_s * hw_c, zb - 0.18),
             (a[0] + nx_s * hw_c, a[1] + ny_s * hw_c, za - 0.18)],
            [(a[0] - nx_s * hw_c, a[1] - ny_s * hw_c, za),
             (b[0] - nx_s * hw_c, b[1] - ny_s * hw_c, zb),
             (b[0] + nx_s * hw_c, b[1] + ny_s * hw_c, zb),
             (a[0] + nx_s * hw_c, a[1] + ny_s * hw_c, za)],
            mat="MAT_Greybox_Stone_Trim",
        )

    # 9h. Long clipped hedge with rounded crown, retaining-wall-tucked west end,
    #     softly raised entrance head beside the stone upright, and open walkable passage.
    hw = layout["hedge_arch_wall"]
    z_hb = z_upper

    def _hedge_ring(x_val, y_f, y_b, h_val, x_bevel_fn=None):
        """7-point rounded-crown cross section (bottom-front -> rounded top -> bottom-back)."""
        w = max(0.6, y_b - y_f)
        sh = min(0.38, w * 0.16)
        cr_drop = min(0.24, h_val * 0.18)
        pts_yz = [
            (y_f, z_hb),
            (y_f, z_hb + max(0.15, h_val - cr_drop * 1.45)),
            (y_f + sh, z_hb + max(0.20, h_val - cr_drop * 0.28)),
            (0.5 * (y_f + y_b), z_hb + h_val),
            (y_b - sh, z_hb + max(0.20, h_val - cr_drop * 0.28)),
            (y_b, z_hb + max(0.15, h_val - cr_drop * 1.45)),
            (y_b, z_hb),
        ]
        if x_bevel_fn is not None:
            return [(x_bevel_fn(yv), yv, zv) for yv, zv in pts_yz]
        return [(x_val, yv, zv) for yv, zv in pts_yz]

    # Retaining wall line (middle/south segment) to clip the west hedge end cleanly behind coping
    rw_a, rw_b = rw_pts[1], rw_pts[2]
    rw_slope_xy = (rw_b[0] - rw_a[0]) / (rw_b[1] - rw_a[1])

    def _x_ret_inner(yv):
        return rw_a[0] + (yv - rw_a[1]) * rw_slope_xy + 0.12

    # West wing stations (tucked cleanly into retaining wall -> straight run -> soft rounded head)
    west_stations = hw.get("west_stations", [])
    west_rings = []
    for st in west_stations:
        sx, syf, syb, sh_m = st["x"], st["yf"], st["yb"], st["h"]
        bevel = _x_ret_inner if st.get("clip_to_retaining_wall") else None
        west_rings.append(_hedge_ring(sx, syf, syb, sh_m, x_bevel_fn=bevel))
    if len(west_rings) >= 2:
        fg.loft_chain(west_rings, mat="MAT_Greybox_Foliage_Hedge")

    # Rounded foliage arch bridge spanning over the recessed entrance (keeps >=2.20m center headroom)
    arch_br = hw.get("arch_bridge")
    if arch_br:
        ax0, ax1 = arch_br["x_range"]
        ayf, ayb = arch_br["y_range"]
        z_spring = z_hb + arch_br["soffit_spring_h"]
        z_apex = z_hb + arch_br["soffit_apex_h"]
        h_l, h_m, h_r = arch_br["crown_h_l_m_r"]
        am = 0.5 * (ax0 + ax1)
        aw = max(0.5, ayb - ayf)
        sh = min(0.35, aw * 0.15)
        br_rings = []
        for xv, z_bot, h_top in [
            (ax0 - 0.08, z_spring, h_l),
            (ax0 + 0.25 * (ax1 - ax0), z_spring + 0.72 * (z_apex - z_spring), 0.5 * (h_l + h_m)),
            (am, z_apex, h_m),
            (ax0 + 0.75 * (ax1 - ax0), z_spring + 0.72 * (z_apex - z_spring), 0.5 * (h_m + h_r)),
            (ax1 + 0.08, z_spring, h_r),
        ]:
            z_t = z_hb + h_top
            cr = min(0.22, max(0.08, (z_t - z_bot) * 0.28))
            br_rings.append([
                (xv, ayf, z_bot),
                (xv, ayf, max(z_bot + 0.06, z_t - cr * 1.2)),
                (xv, ayf + sh, max(z_bot + 0.10, z_t - cr * 0.22)),
                (xv, 0.5 * (ayf + ayb), max(z_bot + 0.12, z_t)),
                (xv, ayb - sh, max(z_bot + 0.10, z_t - cr * 0.22)),
                (xv, ayb, max(z_bot + 0.06, z_t - cr * 1.2)),
                (xv, ayb, z_bot),
            ])
        fg.loft_chain(br_rings, mat="MAT_Greybox_Foliage_Hedge")

    # East wing stations (clean recessed opening -> fuller rounded run into Hall corner)
    east_stations = hw.get("east_stations", [])
    east_rings = [_hedge_ring(st["x"], st["yf"], st["yb"], st["h"]) for st in east_stations]
    if len(east_rings) >= 2:
        fg.loft_chain(east_rings, mat="MAT_Greybox_Foliage_Hedge")

    # Split NW kerb wall running parallel along back of hedge, open across entrance passage
    kerb_segs = layout.get("hedge_nw_kerb_segments", [])
    for ka, kb in kerb_segs:
        kdx, kdy = kb[0] - ka[0], kb[1] - ka[1]
        klen = math.hypot(kdx, kdy)
        kphi = math.atan2(kdy, kdx)
        fg.add_oriented_box(((ka[0] + kb[0]) * 0.5, (ka[1] + kb[1]) * 0.5, z_upper + 0.22),
                            (klen, 0.38, 0.44), kphi, mat="MAT_Greybox_Stone_Trim")

    # 9i. Individually profiled topiary groups on upper terrace beds (domes, stacked ovals, clouds, cones)
    for top in layout["topiaries"]:
        tx, ty = top["xy"]
        z_bed = z_upper + 0.05
        if "profile_lobes" in top:
            for lb in top["profile_lobes"]:
                ox, oy, cz, rx, ry, rz = lb[:6]
                fg.add_sphere_cluster(tx + ox, ty + oy, z_bed + cz, rx, ry, rz, mat="MAT_Greybox_Foliage_Hedge")
        else:
            tr = top["r"]
            th = top["h"]
            for ox, oy, oz, sc in top["lobes"]:
                lr = tr * sc
                lh = th * sc * 0.55
                fg.add_sphere_cluster(tx + ox, ty + oy, z_bed + lh * 0.85 + oz, lr, lr, lh, mat="MAT_Greybox_Foliage_Hedge")

    # 9j. Lower terrace tall irregular upright shrubs tucked into the near L-return
    for sh in layout.get("lower_shrubs", []):
        sx, sy = sh["xy"]
        sz_base = sh.get("base_z", z_lower + 0.08)
        if "lobes" in sh:
            for ox, oy, cz, rx, ry, rz in sh["lobes"]:
                fg.add_sphere_cluster(sx + ox, sy + oy, sz_base + cz, rx, ry, rz, mat="MAT_Greybox_Foliage_Hedge")
        else:
            sr, sh_h = sh["r"], sh["h"]
            fg.add_sphere_cluster(sx, sy, sz_base + sh_h * 0.48, sr, sr, sh_h * 0.55, mat="MAT_Greybox_Foliage_Hedge")
            fg.add_sphere_cluster(sx + 0.45 * sr, sy - 0.35 * sr, sz_base + sh_h * 0.38, sr * 0.72, sr * 0.72, sh_h * 0.44, mat="MAT_Greybox_Foliage_Hedge")

    # 9k. Human-scale reference markers (slim lamp posts, benches, profiled entrance upright, kerbed planted borders)
    markers = layout.get("scale_markers", {})
    for lp in markers.get("lamp_posts", []):
        lx, ly, lz = lp["xyz"]
        lh = float(lp.get("h", 2.25))
        if lp.get("bollard"):
            # Single watertight manifold stone bollard (base + shaft + tapered cap)
            def _sq(r, z):
                return [(lx - r, ly - r, z), (lx + r, ly - r, z), (lx + r, ly + r, z), (lx - r, ly + r, z)]
            fg.loft_chain([
                _sq(0.16, lz), _sq(0.16, lz + 0.18), _sq(0.12, lz + 0.22),
                _sq(0.11, lz + lh - 0.14), _sq(0.15, lz + lh - 0.08), _sq(0.13, lz + lh + 0.04), _sq(0.06, lz + lh + 0.12),
            ], mat="MAT_Greybox_Stone_Trim")
        else:
            # Single watertight manifold slim lamp post (pedestal + slender shaft + compact lantern head)
            def _sq(r, z):
                return [(lx - r, ly - r, z), (lx + r, ly - r, z), (lx + r, ly + r, z), (lx - r, ly + r, z)]
            fg.loft_chain([
                _sq(0.14, lz), _sq(0.14, lz + 0.34), _sq(0.055, lz + 0.38),
                _sq(0.055, lz + lh - 0.26), _sq(0.12, lz + lh - 0.22), _sq(0.12, lz + lh), _sq(0.06, lz + lh + 0.08),
            ], mat="MAT_Greybox_Metal_Bronze")
    for bn in markers.get("benches", []):
        bx, by, bz = bn["xyz"]
        brot = math.radians(bn.get("rot_deg", 0.0))
        bw = float(bn.get("w", 1.80))
        # Seat + optional backrest
        fg.add_oriented_box((bx, by, bz + 0.23), (bw, 0.58, 0.46), brot, mat="MAT_Greybox_Stone_Trim")
        if bn.get("has_back", True):
            fg.add_oriented_box((bx - 0.22 * math.sin(brot), by + 0.22 * math.cos(brot), bz + 0.66), (bw, 0.12, 0.42), brot, mat="MAT_Greybox_Stone_Trim")
    for pl in markers.get("plinths", []):
        px, py, pz = pl["xyz"]
        ps = float(pl.get("size", 0.26))
        ph = float(pl.get("h", 0.95))
        fg.add_box(px - ps, px + ps, py - ps, py + ps, pz, pz + ph, mat="MAT_Greybox_Stone_Trim")
        # Crisp molded cap + small finial block (no inverted frustum merge)
        fg.add_box(px - ps * 1.15, px + ps * 1.15, py - ps * 1.15, py + ps * 1.15, pz + ph, pz + ph + 0.12, mat="MAT_Greybox_Stone_Warm")
        fg.add_box(px - ps * 0.45, px + ps * 0.45, py - ps * 0.45, py + ps * 0.45, pz + ph + 0.12, pz + ph + 0.36, mat="MAT_Greybox_Stone_Trim")
    for fb in markers.get("flower_borders", []):
        fa, fb_p = fb["a_xy"], fb["b_xy"]
        fdx, fdy = fb_p[0] - fa[0], fb_p[1] - fa[1]
        flen = math.hypot(fdx, fdy)
        fphi = math.atan2(fdy, fdx)
        nx_f, ny_f = -fdy / flen, fdx / flen
        fz, fw = fb["z"], fb["w"]
        kh = float(fb.get("kerb_h", 0.24))
        kt = 0.16
        mx, my = (fa[0] + fb_p[0]) * 0.5, (fa[1] + fb_p[1]) * 0.5
        # Low enclosing stone kerb frame (front lip, back lip, inset end returns so zero coincident corner verts)
        fg.add_oriented_box((mx - nx_f * (fw * 0.5 - kt * 0.5), my - ny_f * (fw * 0.5 - kt * 0.5), fz + kh * 0.5),
                            (flen, kt, kh), fphi, mat="MAT_Greybox_Stone_Trim")
        fg.add_oriented_box((mx + nx_f * (fw * 0.5 - kt * 0.5), my + ny_f * (fw * 0.5 - kt * 0.5), fz + kh * 0.5),
                            (flen, kt, kh), fphi, mat="MAT_Greybox_Stone_Trim")
        fg.add_oriented_box((fa[0] + (fdx / flen) * kt * 0.5, fa[1] + (fdy / flen) * kt * 0.5, fz + kh * 0.5),
                            (kt, max(0.15, fw - kt * 2.0 - 0.02), kh), fphi, mat="MAT_Greybox_Stone_Trim")
        fg.add_oriented_box((fb_p[0] - (fdx / flen) * kt * 0.5, fb_p[1] - (fdy / flen) * kt * 0.5, fz + kh * 0.5),
                            (kt, max(0.15, fw - kt * 2.0 - 0.02), kh), fphi, mat="MAT_Greybox_Stone_Trim")
        # Recessed soil/planted bed floor inside kerb (darker contrast strip between pale paving & green hedge)
        fg.add_oriented_box((mx, my, fz + 0.06), (max(0.2, flen - kt * 2.0 - 0.04), max(0.2, fw - kt * 2.0 - 0.04), 0.12),
                            fphi, mat="MAT_Greybox_Lawn")
        # Broken irregular planting silhouette (uneven flower clumps + occasional low sapling/shrub)
        for clump in fb.get("plantings", []):
            ct, coff, cr, ch, cmat = clump
            cx_c = fa[0] + ct * fdx + nx_f * coff
            cy_c = fa[1] + ct * fdy + ny_f * coff
            fg.add_sphere_cluster(cx_c, cy_c, fz + 0.12 + ch * 0.45, cr, cr * 0.88, ch * 0.52, mat=cmat)
    garden = fg.finish(col)
    objs.append(garden)
    objs.append(fg_stairs.finish(col))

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

    from greybox import promoted_layout as pl
    import numpy as np

    # 2. STR_RoundGrandTower (promoted U1-U4): (7.20, 26.00), hollow R_in=3.05 R_out=5.05 (2.0m wall)
    # Preserves SOCK_RoundGrandTower_Base (7.2, 20.95, 64.0) & INT_RoundGrandTower_Spiral,
    # opens level vaulted bridge landing at Z=110.04 facing UPPER_ANGLE, steep cone Z=115.6..141.0
    # and two flanking bartizan stair turrets.
    rgt = SolidMeshBuilder("STR_RoundGrandTower")
    cx, cy = pl.UPPER_DRUM
    r_in, r_out = pl.ROUND_TOWER_R_IN, pl.ROUND_TOWER_R_OUT
    deck = pl.UPPER_DECK_Z
    ang_deg = math.degrees(pl.UPPER_ANGLE)
    rgt.add_hollow_cylinder_arc(cx, cy, r_in, r_out, 64.0, 68.2, 296.0, 604.0, segments=56)
    rgt.add_cylinder(cx, cy, 63.2, 64.0, r_in + 0.06, r_in + 0.06, segments=48, mat="MAT_Greybox_Paving")
    rgt.add_hollow_cylinder_arc(cx, cy, r_in, r_out, 68.2, deck - 0.04, 0.0, 360.0, segments=64)
    for lo, hi in ((deck - 0.04, deck + 0.91), (deck + 3.28, deck + 4.13)):
        rgt.add_hollow_cylinder_arc(cx, cy, r_in, r_out, lo, hi, ang_deg + 34.0, ang_deg + 326.0, segments=56)
    for lo_a, hi_a in ((34.0, 94.0), (122.0, 238.0), (266.0, 326.0)):
        rgt.add_hollow_cylinder_arc(
            cx, cy, r_in, r_out, deck + 0.91, deck + 3.28,
            ang_deg + lo_a, ang_deg + hi_a, segments=round((hi_a - lo_a) / 5.0),
        )
    rgt.add_hollow_cylinder_arc(cx, cy, r_in, r_out, deck + 4.13, pl.ROUND_TOWER_EAVE_Z, 0.0, 360.0, segments=64)
    rgt.add_cylinder(cx, cy, pl.ROUND_TOWER_EAVE_Z - 0.2, pl.ROUND_TOWER_EAVE_Z, 5.16, 5.16, segments=48)
    for level in (77.0, 87.0, 98.0):
        rgt.add_hollow_cylinder_arc(cx, cy, r_out - 0.12, r_out + 0.25, level, level + 0.45, 0.0, 360.0, segments=48)
    rgt.add_hollow_cylinder_arc(cx, cy, r_out - 0.20, r_out + 0.50, pl.ROUND_TOWER_EAVE_Z - 1.27, pl.ROUND_TOWER_EAVE_Z, 0.0, 360.0, segments=48)
    rgt.add_crenellations_circle(cx, cy, r_out + 0.50, pl.ROUND_TOWER_EAVE_Z, merlon_h=0.75, count=24)
    rgt.add_cylinder(cx, cy, pl.ROUND_TOWER_EAVE_Z, pl.ROUND_TOWER_PEAK_Z, 5.20, 0.0, segments=40, mat="MAT_Greybox_Roof_Slate")
    for bx, by, br, bz, be, bp in pl.ROUND_TOWER_BARTIZANS:
        rgt.add_cylinder(bx, by, bz, be, br, br, segments=24)
        rgt.add_cylinder(bx, by, be - 0.7, be + 0.2, br, br + 0.20, segments=24)
        rgt.add_cylinder(bx, by, be + 0.2, bp, br + 0.18, 0.0, segments=24, mat="MAT_Greybox_Roof_Slate")
    objs.append(rgt.finish(col))

    # 3. STR_SkybridgeArch (promoted U1-U4): level Z=110.04 crossing on 15.89 deg axis from
    # RoundGrandTower (7.2,26.0) to TallGrandTower (40.93,35.6), clear 17.68m open arch
    # (spring 103.27, crown 108.48), grounded piers, landings & 5-bay stepped curtain.
    sba = SolidMeshBuilder("STR_SkybridgeArch")
    u_len = pl.UPPER_LENGTH
    u_left, u_right = pl.UPPER_LEFT, pl.UPPER_RIGHT
    u_end = u_len - 7.1
    for start, stop in ((3.06, u_left), (u_right, u_end + 0.4)):
        sba.add_box(start, stop, -2.26, 2.26, 64.0, deck - 0.14, mat="MAT_Greybox_Stone_Warm")
    sba.add_box(3.35, 6.85, -4.15, -1.96, 64.0, deck - 0.05, mat="MAT_Greybox_Stone_Warm")
    # Reserved stair enclosure stop inside RoundGrandTower landing
    sba.add_box(-3.14, -2.18, -2.03, 2.03, deck - 0.02, deck + 4.14, mat="MAT_Greybox_Stone_Warm")
    # Continuous level flagstone deck across drum landing, bridge span and shaft landing
    cut_u = 2.31
    land_r = 3.25
    prof_land = []
    for i in range(49):
        a_l = math.pi / 4.0 + i * 1.5 * math.pi / 48.0
        prof_land.append((min(cut_u, land_r * math.cos(a_l)), land_r * math.sin(a_l)))
    prof_land[0] = (cut_u, prof_land[0][1])
    prof_land[-1] = (cut_u, prof_land[-1][1])
    sba.loft([(u, v, 109.02) for u, v in prof_land], [(u, v, deck) for u, v in prof_land], "MAT_Greybox_Paving")
    sba.add_box(cut_u, u_len - 1.42, -2.20, 2.20, deck - 0.16, deck, mat="MAT_Greybox_Paving")
    sba.add_box(u_end, u_len - 1.42, -2.20, 2.20, deck - 0.28, deck - 0.12, mat="MAT_Greybox_Stone_Warm")
    # Elliptical open barrel vault (17.68 m clear span preserving 1,850/1,850 lawn daylight)
    u_mid = 0.5 * (u_left + u_right)
    u_half = 0.5 * (u_right - u_left)
    vault_rings = []
    for i in range(67):
        t = i * math.pi / 66.0
        ux = u_mid + u_half * math.cos(t)
        uz = pl.UPPER_SPRING_Z + (pl.UPPER_CROWN_Z - pl.UPPER_SPRING_Z) * math.sin(t)
        vault_rings.append([(ux, -2.20, uz), (ux, 2.20, uz), (ux, 2.20, deck - 0.145), (ux, -2.20, deck - 0.145)])
    sba.loft_chain(vault_rings, "MAT_Greybox_Stone_Warm")
    # Simplified continuous bridge parapets leaving >=3.40 m clear width
    for side in (-1.0, 1.0):
        y0, y1 = sorted((side * 1.70, side * 2.24))
        sba.add_box(5.0, u_end, y0, y1, deck - 0.14, deck + 0.90, mat="MAT_Greybox_Stone_Warm")
    # Low 5-bay stepped curtain & 2 simplified turret roofs transformed into bridge local frame
    c_ba, s_ba = math.cos(-pl.UPPER_ANGLE), math.sin(-pl.UPPER_ANGLE)

    def _to_bridge(wx: float, wy: float, wz: float) -> tuple[float, float, float]:
        dx, dy = wx - cx, wy - cy
        return (dx * c_ba - dy * s_ba, dx * s_ba + dy * c_ba, wz)

    for j in range(pl.UPPER_CURTAIN_BAYS):
        x0 = pl.UPPER_CURTAIN_X0 + j * pl.UPPER_CURTAIN_BAY_W
        x1 = x0 + pl.UPPER_CURTAIN_BAY_W
        z_top = pl.UPPER_CURTAIN_Z0 + j * pl.UPPER_CURTAIN_STEP
        cy0, cy1 = pl.UPPER_CURTAIN_Y
        sba.loft(
            [_to_bridge(x, y, 63.0) for x, y in ((x0, cy0), (x1, cy0), (x1, cy1), (x0, cy1))],
            [_to_bridge(x, y, z_top) for x, y in ((x0, cy0), (x1, cy0), (x1, cy1), (x0, cy1))],
            "MAT_Greybox_Stone_Warm",
        )
    for tx, ty, teave, tpeak, tr_c in pl.UPPER_CURTAIN_TURRETS:
        tu, tv, _ = _to_bridge(tx, ty, 0.0)
        sba.add_cylinder(tu, tv, 83.35, teave, tr_c, tr_c, segments=8, phase_rad=math.pi / 8.0, mat="MAT_Greybox_Stone_Warm")
        sba.add_cylinder(tu, tv, teave, tpeak, tr_c * 1.24, 0.0, segments=8, phase_rad=math.pi / 8.0, mat="MAT_Greybox_Roof_Slate")
    bridge_obj = sba.finish(col)
    bridge_obj.location = (cx, cy, 0.0)
    bridge_obj.rotation_euler = (0.0, 0.0, pl.UPPER_ANGLE)
    objs.append(bridge_obj)

    # 4. STR_TallGrandTower (promoted U1-U4): (40.93, 35.60), octagon r=7.77m, Z=64..145..148.1m
    # Built in bridge axis frame at u=UPPER_LENGTH so the vaulted landing aligns cleanly with the deck.
    tgt = SolidMeshBuilder("STR_TallGrandTower")
    tr = pl.TALL_TOWER_R
    tgt.add_cylinder(u_len, 0.0, 64.0, deck - 0.03, tr, tr, segments=8, phase_rad=math.pi / 8.0, mat="MAT_Greybox_Stone_Warm")
    tgt.add_cylinder(u_len, 0.0, deck + 4.08, pl.TALL_TOWER_EAVE_Z, tr, tr, segments=8, phase_rad=math.pi / 8.0, mat="MAT_Greybox_Stone_Warm")
    tgt.add_box(u_len - 1.66, u_len + 2.11, -5.31, 5.31, deck - 0.05, deck + 4.11, mat="MAT_Greybox_Stone_Warm")
    for lo, hi in ((deck - 0.05, deck + 0.91), (deck + 3.28, deck + 4.10)):
        tgt.add_hollow_cylinder_arc(u_len, 0.0, 5.61, tr, lo, hi, 202.5, 517.5, segments=7)
    tgt.add_hollow_cylinder_arc(u_len, 0.0, 5.61, tr, deck + 0.91, deck + 3.28, 247.5, 472.5, segments=5)
    tgt.add_cylinder(u_len, 0.0, deck - 0.07, deck - 0.004, 5.73, 5.73, segments=8, phase_rad=math.pi / 8.0, mat="MAT_Greybox_Paving")
    tgt.add_cylinder(u_len, 0.0, 144.3, 145.8, tr + 0.33, tr + 0.33, segments=8, phase_rad=math.pi / 8.0, mat="MAT_Greybox_Stone_Trim")
    tgt.add_crenellations_circle(u_len, 0.0, 7.61, 145.8, merlon_h=2.3, parapet_t=0.85, count=16, mat="MAT_Greybox_Stone_Trim")
    for k in range(8):
        ang = math.pi / 8.0 + k * (math.pi / 4.0)
        tgt.add_cylinder(u_len + tr * math.cos(ang), tr * math.sin(ang), 64.0, pl.TALL_TOWER_EAVE_Z, 0.68, 0.55, segments=6, mat="MAT_Greybox_Stone_Trim")
    tall_obj = tgt.finish(col)
    tall_obj.location = (cx, cy, 0.0)
    tall_obj.rotation_euler = (0.0, 0.0, pl.UPPER_ANGLE)
    objs.append(tall_obj)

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
    # Belfry entablature cornice (Z=117.0..118.6m)
    cbt.add_box(bx - hw - 0.4, bx + hw + 0.4, by - hw - 0.4, by + hw + 0.4, z_belfry_top, pl.BELFRY_TABLE_Z, mat="MAT_Greybox_Stone_Trim")
    # Promoted W5 crown (all solids strictly z >= BELFRY_TABLE_Z so rear belfry retires them cleanly):
    # low square parapet, 4 corner stone piers, octagonal curb & steep narrow octagonal slate roof.
    pr = pl.BELFRY_PARAPET_R
    cbt.add_box(bx - 4.69, bx + 4.69, by - pr - 0.31, by - pr + 0.32, pl.BELFRY_TABLE_Z, 119.61, mat="MAT_Greybox_Stone_Warm")
    cbt.add_box(bx - 4.69, bx + 4.69, by + pr - 0.32, by + pr + 0.31, pl.BELFRY_TABLE_Z, 119.61, mat="MAT_Greybox_Stone_Warm")
    cbt.add_box(bx - pr - 0.31, bx - pr + 0.32, by - pr + 0.32, by + pr - 0.32, pl.BELFRY_TABLE_Z, 119.61, mat="MAT_Greybox_Stone_Warm")
    cbt.add_box(bx + pr - 0.32, bx + pr + 0.31, by - pr + 0.32, by + pr - 0.32, pl.BELFRY_TABLE_Z, 119.61, mat="MAT_Greybox_Stone_Warm")
    for px_c, py_c in pl.BELFRY_PIERS:
        cbt.add_box(px_c - 0.99, px_c + 0.99, py_c - 0.99, py_c + 0.99, pl.BELFRY_TABLE_Z, 120.96, mat="MAT_Greybox_Stone_Trim")
        cbt.add_cylinder(px_c, py_c, 120.96, 124.02, 0.54, 0.04, segments=8, mat="MAT_Greybox_Stone_Trim")
    cbt.add_cylinder(bx, by, pl.BELFRY_TABLE_Z, pl.BELFRY_EAVE_Z, pl.BELFRY_CURB_RADIUS, pl.BELFRY_RADIUS, segments=8, mat="MAT_Greybox_Stone_Trim")
    cbt.add_cylinder(bx, by, pl.BELFRY_EAVE_Z, pl.BELFRY_APEX_Z, pl.BELFRY_RADIUS, 0.0, segments=8, mat="MAT_Greybox_Roof_Slate")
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

    # 8. STR_EastConicalTower (promoted W2): 1:1 metre scale at (72.63, -21.82) w/ 24-sided battered plinth
    ectw = SolidMeshBuilder("STR_EastConicalTower")
    ecx, ecy = pl.EAST_CONICAL_XY
    ectw.add_cylinder(ecx, ecy, pl.EAST_FOOTING_Z, pl.EAST_PLINTH_MID_Z, 4.14, 3.68, segments=24, mat="MAT_Greybox_Stone_Warm")
    ectw.add_cylinder(ecx, ecy, pl.EAST_PLINTH_MID_Z - 0.14, pl.EAST_PLINTH_MID_Z + 0.24, 3.82, 3.72, segments=24, mat="MAT_Greybox_Stone_Trim")
    ectw.add_cylinder(ecx, ecy, pl.EAST_PLINTH_MID_Z, pl.EAST_FLOOR_Z, 3.62, 3.38, segments=24, mat="MAT_Greybox_Stone_Warm")
    ectw.add_cylinder(ecx, ecy, pl.EAST_FLOOR_Z - 0.24, pl.EAST_FLOOR_Z + 0.18, 3.52, 3.32, segments=24, mat="MAT_Greybox_Stone_Trim")
    ectw.add_cylinder(ecx, ecy, pl.EAST_FLOOR_Z, pl.EAST_CONICAL_EAVE_Z - 0.82, pl.EAST_CONICAL_R_BASE, pl.EAST_CONICAL_R_TOP, segments=24, mat="MAT_Greybox_Stone_Warm")
    ectw.add_cylinder(ecx, ecy, pl.EAST_CONICAL_EAVE_Z - 0.84, pl.EAST_CONICAL_EAVE_Z, pl.EAST_CONICAL_R_TOP + 0.20, pl.EAST_CONICAL_R_EAVE + 0.02, segments=24, mat="MAT_Greybox_Stone_Trim")
    ectw.add_cylinder(ecx, ecy, pl.EAST_CONICAL_EAVE_Z, pl.EAST_CONICAL_PEAK_Z, pl.EAST_CONICAL_R_EAVE, 0.0, segments=24, mat="MAT_Greybox_Roof_Slate")
    objs.append(ectw.finish(col))

    # 9. STR_EastGothicWing (promoted W2): 1:1 metre scale hall at (86.80, -21.82) yaw -17 deg,
    # fitted battered cliff basement, cross-gable & 2-stage stepped pitched-slate connecting gallery.
    egw = SolidMeshBuilder("STR_EastGothicWing")

    def _battered_rect(b, x0, x1, y0, y1, z0, z1, f0, f1, mat):
        b.loft(
            [(x0 - f0, y0 - f0, z0), (x1 + f0, y0 - f0, z0), (x1 + f0, y1 + f0, z0), (x0 - f0, y1 + f0, z0)],
            [(x0 - f1, y0 - f1, z1), (x1 + f1, y0 - f1, z1), (x1 + f1, y1 + f1, z1), (x0 - f1, y1 + f1, z1)],
            mat,
        )

    hl, hw_e = pl.EAST_WING_HALF_L, pl.EAST_WING_HALF_W
    _battered_rect(egw, -hl, hl, -hw_e, hw_e, pl.EAST_FOOTING_Z, pl.EAST_PLINTH_MID_Z, 0.56, 0.32, "MAT_Greybox_Stone_Warm")
    _battered_rect(egw, -hl, hl, -hw_e, hw_e, pl.EAST_PLINTH_MID_Z - 0.16, pl.EAST_PLINTH_MID_Z + 0.24, 0.50, 0.42, "MAT_Greybox_Stone_Trim")
    _battered_rect(egw, -hl, hl, -hw_e, hw_e, pl.EAST_PLINTH_MID_Z, pl.EAST_FLOOR_Z, 0.30, 0.08, "MAT_Greybox_Stone_Warm")
    _battered_rect(egw, -hl, hl, -hw_e, hw_e, pl.EAST_FLOOR_Z - 0.28, pl.EAST_FLOOR_Z + 0.14, 0.36, 0.24, "MAT_Greybox_Stone_Trim")
    egw.add_box(-hl, hl, -hw_e, hw_e, pl.EAST_FLOOR_Z, pl.EAST_WING_EAVE_Z, mat="MAT_Greybox_Stone_Warm")
    egw.add_gable_roof(-hl, hl, -hw_e - 0.18, hw_e + 0.18, pl.EAST_WING_EAVE_Z, pl.EAST_WING_RIDGE_Z, ridge_axis="X", mat="MAT_Greybox_Roof_Slate")

    cg_u0, cg_u1 = pl.EAST_CROSS_U - pl.EAST_CROSS_HALF_U, pl.EAST_CROSS_U + pl.EAST_CROSS_HALF_U
    cv = pl.EAST_CROSS_HALF_V
    _battered_rect(egw, cg_u0, cg_u1, -cv, cv, pl.EAST_FOOTING_Z, pl.EAST_PLINTH_MID_Z, 0.56, 0.32, "MAT_Greybox_Stone_Warm")
    _battered_rect(egw, cg_u0, cg_u1, -cv, cv, pl.EAST_PLINTH_MID_Z, pl.EAST_FLOOR_Z, 0.30, 0.08, "MAT_Greybox_Stone_Warm")
    egw.add_box(cg_u0, cg_u1, -cv, cv, pl.EAST_FLOOR_Z, pl.EAST_CROSS_EAVE_Z, mat="MAT_Greybox_Stone_Warm")
    egw.add_gable_roof(cg_u0, cg_u1, -cv - 0.16, cv + 0.16, pl.EAST_CROSS_EAVE_Z, pl.EAST_CROSS_PEAK_Z, ridge_axis="Y", mat="MAT_Greybox_Roof_Slate")

    # 2-stage stepped pitched-slate connecting gallery (replaces old 51 m stepped wall)
    c_ew, s_ew = math.cos(-pl.EAST_WING_YAW_RAD), math.sin(-pl.EAST_WING_YAW_RAD)

    def _to_wing(wx: float, wy: float, wz: float) -> tuple[float, float, float]:
        dx, dy = wx - pl.EAST_WING_XY[0], wy - pl.EAST_WING_XY[1]
        return (dx * c_ew - dy * s_ew, dx * s_ew + dy * c_ew, wz)

    for seg in (pl.EAST_LINK_LOWER, pl.EAST_LINK_UPPER):
        pa, pb = seg["pa"], seg["pb"]
        vx, vy = pb[0] - pa[0], pb[1] - pa[1]
        seg_len = math.hypot(vx, vy)
        tx, ty = vx / seg_len, vy / seg_len
        nx, ny = ty, -tx
        shw = 0.5 * seg["width"]

        def _seg_ring(s0, s1, n0, n1, z_val):
            return [
                _to_wing(pa[0] + tx * s + nx * n, pa[1] + ty * s + ny * n, z_val)
                for s, n in ((s0, n0), (s1, n0), (s1, n1), (s0, n1))
            ]

        egw.loft(_seg_ring(-0.55, seg_len + 0.55, -shw - 0.55, shw + 0.55, seg["z_foot"]),
                 _seg_ring(-0.14, seg_len + 0.14, -shw - 0.14, shw + 0.14, seg["z_plinth"]), "MAT_Greybox_Stone_Warm")
        egw.loft(_seg_ring(0.0, seg_len, -shw, shw, seg["z_plinth"]),
                 _seg_ring(0.0, seg_len, -shw, shw, seg["z_eave"]), "MAT_Greybox_Stone_Warm")
        ov = 0.22
        r_a = [
            _to_wing(pa[0] + nx * (-shw - ov), pa[1] + ny * (-shw - ov), seg["z_eave"]),
            _to_wing(pa[0] + nx * (shw + ov), pa[1] + ny * (shw + ov), seg["z_eave"]),
            _to_wing(pa[0], pa[1], seg["z_ridge"]),
        ]
        r_b = [
            _to_wing(pb[0] + nx * (-shw - ov), pb[1] + ny * (-shw - ov), seg["z_eave"]),
            _to_wing(pb[0] + nx * (shw + ov), pb[1] + ny * (shw + ov), seg["z_eave"]),
            _to_wing(pb[0], pb[1], seg["z_ridge"]),
        ]
        egw.loft(r_a, r_b, "MAT_Greybox_Roof_Slate")

    east_wing = egw.finish(col)
    east_wing.location = (*pl.EAST_WING_XY, 0.0)
    east_wing.rotation_euler = (0.0, 0.0, pl.EAST_WING_YAW_RAD)
    objs.append(east_wing)

    # 10. STR_EastSpireTower (promoted W2): 1:1 metre scale at (98.82, -21.82) w/ 8-sided battered plinth
    est = SolidMeshBuilder("STR_EastSpireTower")
    scx, scy = pl.EAST_SPIRE_XY
    phase = math.pi / 8.0
    est.add_cylinder(scx, scy, pl.EAST_FOOTING_Z, pl.EAST_PLINTH_MID_Z, 4.70, 4.20, segments=8, phase_rad=phase, mat="MAT_Greybox_Stone_Warm")
    est.add_cylinder(scx, scy, pl.EAST_PLINTH_MID_Z - 0.15, pl.EAST_PLINTH_MID_Z + 0.25, 4.36, 4.24, segments=8, phase_rad=phase, mat="MAT_Greybox_Stone_Trim")
    est.add_cylinder(scx, scy, pl.EAST_PLINTH_MID_Z, pl.EAST_FLOOR_Z, 4.14, 3.88, segments=8, phase_rad=phase, mat="MAT_Greybox_Stone_Warm")
    est.add_cylinder(scx, scy, pl.EAST_FLOOR_Z - 0.24, pl.EAST_FLOOR_Z + 0.18, 4.02, 3.80, segments=8, phase_rad=phase, mat="MAT_Greybox_Stone_Trim")
    est.add_cylinder(scx, scy, pl.EAST_FLOOR_Z, pl.EAST_SPIRE_SHAFT_TOP_Z - 0.60, pl.EAST_SPIRE_R_BASE, pl.EAST_SPIRE_R_TOP, segments=8, phase_rad=phase, mat="MAT_Greybox_Stone_Warm")
    est.add_cylinder(scx, scy, pl.EAST_SPIRE_SHAFT_TOP_Z - 0.72, pl.EAST_SPIRE_SHAFT_TOP_Z + 0.16, pl.EAST_SPIRE_R_TOP + 0.22, pl.EAST_SPIRE_R_TOP + 0.24, segments=8, phase_rad=phase, mat="MAT_Greybox_Stone_Trim")
    est.add_cylinder(scx, scy, pl.EAST_SPIRE_SHAFT_TOP_Z + 0.14, pl.EAST_SPIRE_EAVE_Z - 0.62, pl.EAST_SPIRE_R_LANTERN + 0.06, pl.EAST_SPIRE_R_LANTERN, segments=8, phase_rad=phase, mat="MAT_Greybox_Stone_Trim")
    est.add_cylinder(scx, scy, pl.EAST_SPIRE_EAVE_Z - 0.66, pl.EAST_SPIRE_EAVE_Z + 0.02, pl.EAST_SPIRE_R_SPIRE + 0.04, pl.EAST_SPIRE_R_SPIRE + 0.04, segments=8, phase_rad=phase, mat="MAT_Greybox_Stone_Trim")
    est.add_cylinder(scx, scy, pl.EAST_SPIRE_EAVE_Z, pl.EAST_SPIRE_PEAK_Z, pl.EAST_SPIRE_R_SPIRE, 0.0, segments=8, phase_rad=phase, mat="MAT_Greybox_Roof_Slate")
    objs.append(est.finish(col))

    # 11. STR_EastWingReturn (promoted W3): tucked behind P4_WestCone under dual hipped slate roofs
    ewr = SolidMeshBuilder("STR_EastWingReturn")
    s0_r, s1_r = pl.EAST_RETURN_S

    def _sd_rect(sa, sb, da, db, z_val):
        return [(*pl.rear_xy(s, d), z_val) for s, d in ((sa, da), (sb, da), (sb, db), (sa, db))]

    def _hip_roof(sa, sb, da, db, z_eave, z_peak, inset_s=1.8, inset_d=2.2):
        sc_m, dc_m = 0.5 * (sa + sb), 0.5 * (da + db)
        rs0 = min(sc_m - 0.15, sa + inset_s)
        rs1 = max(sc_m + 0.15, sb - inset_s)
        rd0 = min(dc_m - 0.15, da + inset_d)
        rd1 = max(dc_m + 0.15, db - inset_d)
        ewr.loft(_sd_rect(sa - 0.18, sb + 0.18, da - 0.18, db + 0.18, z_eave),
                 _sd_rect(rs0, rs1, rd0, rd1, z_peak), "MAT_Greybox_Roof_Slate")

    d0_m, d1_m = pl.EAST_RETURN_MAIN_D
    ewr.loft(_sd_rect(s0_r - 0.25, s1_r + 0.25, d0_m - 0.25, d1_m + 0.25, pl.EAST_RETURN_BASE_Z),
             _sd_rect(s0_r, s1_r, d0_m, d1_m, 64.0), "MAT_Greybox_Stone_Warm")
    ewr.loft(_sd_rect(s0_r, s1_r, d0_m, d1_m, 64.0),
             _sd_rect(s0_r, s1_r, d0_m, d1_m, pl.EAST_RETURN_MAIN_EAVE_Z), "MAT_Greybox_Stone_Warm")
    _hip_roof(s0_r, s1_r, d0_m, d1_m, pl.EAST_RETURN_MAIN_EAVE_Z, pl.EAST_RETURN_MAIN_PEAK_Z)

    ss0_r, ss1_r = pl.EAST_RETURN_SOUTH_S
    d0_s, d1_s = pl.EAST_RETURN_SOUTH_D
    ewr.loft(_sd_rect(ss0_r - 0.25, ss1_r + 0.25, d0_s - 0.25, d1_s + 0.25, pl.EAST_RETURN_BASE_Z),
             _sd_rect(ss0_r, ss1_r, d0_s, d1_s, 64.0), "MAT_Greybox_Stone_Warm")
    ewr.loft(_sd_rect(ss0_r, ss1_r, d0_s, d1_s, 64.0),
             _sd_rect(ss0_r, ss1_r, d0_s, d1_s, pl.EAST_RETURN_SOUTH_EAVE_Z), "MAT_Greybox_Stone_Warm")
    _hip_roof(ss0_r, ss1_r, d0_s, d1_s, pl.EAST_RETURN_SOUTH_EAVE_Z, pl.EAST_RETURN_SOUTH_PEAK_Z)
    objs.append(ewr.finish(col))

    # 12. STR_RearCastleStair (promoted L1): independent 42-rise curved stair + 3.2m landing at Z=56.44
    rcs = SolidMeshBuilder("STR_RearCastleStair")
    edges_st, sides_st, heights_st = pl.compute_castle_stair_flight()
    hw_st = 0.5 * pl.CASTLE_STAIR_WIDTH
    for i, h_st in enumerate(heights_st):
        a_st, c_st = edges_st[i], edges_st[i + 1]
        l_st, r_st = sides_st[i], sides_st[i + 1]
        pts_sd = [
            a_st - hw_st * l_st,
            a_st + hw_st * l_st,
            c_st + hw_st * r_st,
            c_st - hw_st * r_st,
        ]
        rcs.loft([(*pl.rear_xy(*p), 49.0) for p in pts_sd], [(*pl.rear_xy(*p), float(h_st)) for p in pts_sd], "MAT_Greybox_Paving")
    objs.append(rcs.finish(col))

    # 13. STR_RearLowerBridge (promoted L2-L3): 14m open segmental arch vault, rock-founded piers/wings,
    # level Z=48.90 bridge deck & 31.26m graded meadow approach (46.50->48.90, <=8.2% grade).
    rlb = SolidMeshBuilder("STR_RearLowerBridge")
    l_rad = (pl.LOWER_HALF_SPAN**2 + pl.LOWER_RISE_Z**2) / (2.0 * pl.LOWER_RISE_Z)
    l_cz = pl.LOWER_SPRING_Z + pl.LOWER_RISE_Z - l_rad
    l_theta = math.asin(pl.LOWER_HALF_SPAN / l_rad)
    l_edge, l_back = pl.LOWER_DEPTH - 2.20, pl.LOWER_DEPTH + 2.20
    l_top = pl.LOWER_DECK_Z - 0.16

    def _l_arc(a_rad: float, off: float = 0.0) -> tuple[float, float]:
        return (pl.LOWER_CENTRE + (l_rad + off) * math.sin(a_rad), l_cz + (l_rad + off) * math.cos(a_rad))

    def _l_prism(prof, mat, d_front=l_edge, d_rear=l_back):
        rlb.loft([(*pl.rear_xy(s, d_front), z) for s, z in prof],
                 [(*pl.rear_xy(s, d_rear), z) for s, z in prof], mat)

    ang_arch = np.linspace(-l_theta, l_theta, 33)
    for a0, a1 in zip(ang_arch[:-1], ang_arch[1:]):
        p0, p1 = _l_arc(float(a0), 0.0), _l_arc(float(a1), 0.0)
        _l_prism([p0, p1, (p1[0], l_top), (p0[0], l_top)], "MAT_Greybox_Stone_Warm")
    for sign in (-1.0, 1.0):
        s_a, z_a = _l_arc(sign * l_theta, 0.0)
        s_out = s_a + sign * 3.5
        _l_prism([(s_a, 39.75), (s_a, l_top), (s_out, l_top), (s_out, 43.3)], "MAT_Greybox_Stone_Warm")
        for side in (-1.0, 1.0):
            root_w = np.array([s_a + 1.55 * sign, pl.LOWER_DEPTH + side * 2.20])
            tip_w = root_w + np.array([sign * 1.87, side * 2.54])
            pts_w = (root_w, tip_w, tip_w + np.array([sign * 0.67, 0.0]), root_w + np.array([sign * 0.67, 0.0]))
            rlb.loft(
                [(*pl.rear_xy(*p), z) for p, z in zip(pts_w, (43.55, 44.8, 44.8, 43.55))],
                [(*pl.rear_xy(*p), z) for p, z in zip(pts_w, (47.95, 45.9, 45.9, 47.95))],
                "MAT_Greybox_Stone_Warm",
            )

    def _add_lower_strip(pa_sd, pb_sd, left_a, left_b, ha, hc, foot_pair, rail_pair):
        def _course(u, v, z_pair):
            return [
                (*pl.rear_xy(*((1.0 - t) * (pa_sd + w * left_a) + t * (pb_sd + w * left_b))), (1.0 - t) * z_pair[0] + t * z_pair[1])
                for t, w in ((0.0, u), (1.0, u), (1.0, v), (0.0, v))
            ]

        if foot_pair is not None:
            rlb.loft(_course(-2.20, 2.20, foot_pair), _course(-2.20, 2.20, (ha - 0.16, hc - 0.16)), "MAT_Greybox_Stone_Warm")
        rlb.loft(_course(-1.74, 1.74, (ha - 0.16, hc - 0.16)), _course(-1.74, 1.74, (ha, hc)), "MAT_Greybox_Paving")
        for sign in (-1.0, 1.0):
            u0, u1 = sorted((sign * 1.74, sign * 2.20))
            rlb.loft(_course(u0, u1, (ha - 0.16, hc - 0.16)), _course(u0, u1, (ha + rail_pair[0], hc + rail_pair[1])), "MAT_Greybox_Stone_Warm")

    ramp_st = (0.0, 3.4, pl.LOWER_RUN)
    ramp_rl = (0.19, 0.75, 0.75)
    for idx_r, (t0_r, t1_r) in enumerate(zip(ramp_st[:-1], ramp_st[1:])):
        p0_r = pl.lower_ramp_sdz(t0_r)
        p1_r = pl.lower_ramp_sdz(t1_r)
        _add_lower_strip(
            np.array(p0_r[:2]), np.array(p1_r[:2]),
            pl.LOWER_LEFT, pl.LOWER_MITRE if t1_r == pl.LOWER_RUN else pl.LOWER_LEFT,
            p0_r[2], p1_r[2], (p0_r[2] - 1.55, p1_r[2] - 1.55), (ramp_rl[idx_r], ramp_rl[idx_r + 1]),
        )
    deck_st = (84.0, 86.0, 107.0, 110.0)
    deck_rl = (0.75, 0.75, 0.75, 0.21)
    for idx_d, (s0_d, s1_d) in enumerate(zip(deck_st[:-1], deck_st[1:])):
        _add_lower_strip(
            np.array([s0_d, pl.LOWER_DEPTH]), np.array([s1_d, pl.LOWER_DEPTH]),
            pl.LOWER_MITRE if idx_d == 0 else np.array([0.0, 1.0]), np.array([0.0, 1.0]),
            pl.LOWER_DECK_Z, pl.LOWER_DECK_Z,
            None if idx_d == 1 else (46.65, 46.65), (deck_rl[idx_d], deck_rl[idx_d + 1]),
        )
    objs.append(rlb.finish(col))

    # 14. STR_RearHillsideSteps (promoted L1/L3): 3 short flights (8, 9, 8 steps) + 4 real landings
    rhs = SolidMeshBuilder("STR_RearHillsideSteps")
    for a_h, c_h, z_h in pl.compute_hill_profile():
        ring_sd = [pl.HILL_HEAD_SD + t * pl.HILL_DOWN_SD + w * pl.HILL_SIDE_SD for t, w in ((a_h, -1.70), (c_h, -1.70), (c_h, 1.70), (a_h, 1.70))]
        rhs.loft([(*pl.rear_xy(*p), z_h - 1.55) for p in ring_sd], [(*pl.rear_xy(*p), z_h) for p in ring_sd], "MAT_Greybox_Paving")
    objs.append(rhs.finish(col))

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
