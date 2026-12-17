"""Shared coordinates, datums, material roles and closed-solid builders for Pass 3.

Every solid built through ShellBuilder is guaranteed closed, manifold and outward-wound
so that both host geometry tests and Blender's Gate 1 mesh hygiene audit pass cleanly.
All coordinates are in metres (Z up, +Y north, +X east).
"""

import math
import numpy as np

from .. import high
from ..mass import A, ANGLE as VIEW_ANGLE, FRAME, ROOT, VIEWS, hit, rect, sd, xy

# Gallery-local frame inherited from Pass 2 Alternative A (aligned to Garden Arcade).
GALLERY_ANGLE = high.ANGLE  # -56.188 deg from +X
U_VEC = high.U
N_VEC = high.N
ORIGIN = high.ORIGIN
APOTHEM8 = high.APOTHEM

DEST = ROOT / "build/study/pass3"
PUBLIC = ROOT / "renders/rear/pass3"

# Material roles mapped to restrained existing greybox/study materials in rear.blend.
MAT_WALL = "MAT_Greybox_Stone_Warm"
MAT_TRIM = "MAT_Greybox_Stone_Trim"
MAT_DARK = "MAT_Greybox_Stone_Dark"
MAT_SLATE = "MAT_Greybox_Roof_Slate"
MAT_ROCK = "MAT_GB_TerrainRock"
MAT_CRAG = "MAT_GB_CragOutcrop"
MAT_PAVING = "MAT_Greybox_Paving"
MAT_RETAINING = "MAT_GB_StoneWall"

# Shared Pass 3 architectural datums (metres, world Z) agreed across all four modules.
DATUMS = {
    "terrace_z": 64.00,
    "foundation_z": 56.00,  # 8 m embedment matching Alt B's arcade foundation strategy
    "arcade_back_n": 6.35,  # existing garden arcade rear face
    "range_back_n": 18.00,  # garden-facing SW wall (preserves 11.65 m clear separation)
    "range_front_n": 28.00,  # rear-facing NE wall (10.0 m main depth)
    "range_ridge_n": 23.00,
    "range_u_right": -26.00,  # clean interface between HighRange and HighBlock
    "range_u_left": 11.90,  # clean interface into HighCone shaft
    "bay_pitch": 2.70,  # measured from 5 winter piers (~62 px at x=4250 -> 2.68 m)
    "lower_arcade_z": 96.80,
    "lower_row_sill": 97.90,
    "lower_row_head": 100.75,
    "mid_band_top": 102.15,
    "upper_row_head": 104.15,
    "eave_z": 104.70,
    "parapet_z": 105.30,
    "ridge_z": 107.00,
    "block_u_end": -51.60,
    "block_back_n": 18.00,
    "lantern_u": -6.00,
    "lantern_n": 32.70,
    "lantern_yaw": -90.0,  # cardinal N-S/E-W orientation matching winter 3:2 face ratio
    "cone_u": 15.00,
    "cone_n": 24.60,
    "far_peak_u": 1.85,
    "far_peak_n": 24.80,
    "needle_u": -47.35,
    "needle_n": 26.20,
}


def point(u, n):
    """Gallery-local (u, n) to world (x, y)."""
    return ORIGIN + u * U_VEC + n * N_VEC


def un(x, y):
    """World (x, y) to gallery-local (u, n)."""
    d = np.array([x, y], dtype=float) - ORIGIN
    return float(d @ U_VEC), float(d @ N_VEC)


def gallery_box_corners(u0, u1, n0, n1):
    """Counter-clockwise 2D corners in world XY for a box in gallery (U, N)."""
    # Note: U x N = +Z because N = (-U_y, U_x).
    return np.array(
        [
            point(u0, n0),
            point(u1, n0),
            point(u1, n1),
            point(u0, n1),
        ],
        dtype=float,
    )


def poly_ring(cx, cy, rx, ry, sides, yaw_deg=0.0, offset_deg=0.0):
    """Counter-clockwise 2D elliptical/polygonal ring in world XY."""
    a = np.arange(sides) * 2.0 * np.pi / sides + np.deg2rad(offset_deg)
    local = np.stack([np.cos(a) * rx, np.sin(a) * ry], axis=1)
    r = np.deg2rad(yaw_deg)
    c, s = np.cos(r), np.sin(r)
    rot = np.array([[c, s], [-s, c]])
    return np.array([cx, cy]) + local @ rot


def rect_ring(cx, cy, w, d, yaw_deg=0.0):
    """Counter-clockwise 2D rectangle ring in world XY."""
    return rect(cx, cy, w, d, yaw_deg)


def chamfer_rect_ring(cx, cy, w, d, chamfer, yaw_deg=0.0):
    """Counter-clockwise 8-vertex chamfered rectangle in world XY."""
    hw, hd, ch = w / 2.0, d / 2.0, chamfer
    pts = np.array(
        [
            [-hw + ch, -hd],
            [hw - ch, -hd],
            [hw, -hd + ch],
            [hw, hd - ch],
            [hw - ch, hd],
            [-hw + ch, hd],
            [-hw, hd - ch],
            [-hw, -hd + ch],
        ],
        dtype=float,
    )
    r = np.deg2rad(yaw_deg)
    c, s = np.cos(r), np.sin(r)
    return np.array([cx, cy]) + pts @ np.array([[c, s], [-s, c]])


def _signed_volume(v, faces):
    tri = v[[(a, b, c) for a, *rest in faces for b, c in zip(rest, rest[1:])]]
    return float(np.linalg.det(tri).sum()) / 6.0


class ShellBuilder:
    """Deterministic closed-solid builder with per-part material role and metadata."""

    def __init__(self, prefix="P3_"):
        self.prefix = prefix
        self.parts = {}  # name -> (vertices_ndarray, list_of_face_tuples)
        self.materials = {}  # name -> material_name
        self.groups = {}  # name -> collection/module tag
        self.dimensions = {}

    def solid(self, name, vertices, faces, mat=MAT_WALL, group="General", meta=None):
        if name in self.parts:
            raise ValueError(f"Duplicate solid name: {name}")
        v = np.asarray(vertices, dtype=float)
        f = [tuple(int(i) for i in face) for face in faces]
        if _signed_volume(v, f) < 0:
            f = [tuple(reversed(face)) for face in f]
        self.parts[name] = (v, f)
        self.materials[name] = mat
        self.groups[name] = group
        info = dict(
            min_xyz=v.min(0),
            max_xyz=v.max(0),
            material=mat,
            group=group,
        )
        if meta:
            info.update(meta)
        self.dimensions[name] = info
        return name

    def loft_chain(self, name, rings, mat=MAT_WALL, group="General", meta=None):
        """Build a closed outward solid from 2+ concentric 3D rings of equal length."""
        assert len(rings) >= 2
        n = len(rings[0])
        assert n >= 3 and all(len(r) == n for r in rings)
        verts = [pt for ring in rings for pt in ring]
        m = len(rings)
        faces = [tuple(reversed(range(n))), tuple(range((m - 1) * n, m * n))]
        for k in range(m - 1):
            base_a = k * n
            base_b = (k + 1) * n
            for i in range(n):
                j = (i + 1) % n
                faces.append((base_a + i, base_a + j, base_b + j, base_b + i))
        return self.solid(name, verts, faces, mat=mat, group=group, meta=meta)

    def loft(self, name, lower, upper, mat=MAT_WALL, group="General", meta=None):
        return self.loft_chain(name, [lower, upper], mat=mat, group=group, meta=meta)

    def box(self, name, cx, cy, w, d, z0, z1, angle=0.0, mat=MAT_WALL, group="General"):
        p = rect_ring(cx, cy, w, d, angle)
        return self.loft(
            name,
            [(a, b, z0) for a, b in p],
            [(a, b, z1) for a, b in p],
            mat=mat,
            group=group,
            meta=dict(centre=[cx, cy], width=w, depth=d, yaw=angle),
        )

    def gbox(self, name, u0, u1, n0, n1, z0, z1, mat=MAT_WALL, group="General"):
        """Axis-aligned box in gallery-local (U, N, Z)."""
        assert u1 > u0 and n1 > n0 and z1 > z0, (name, u0, u1, n0, n1, z0, z1)
        p = gallery_box_corners(u0, u1, n0, n1)
        cx, cy = point((u0 + u1) / 2.0, (n0 + n1) / 2.0)
        return self.loft(
            name,
            [(a, b, z0) for a, b in p],
            [(a, b, z1) for a, b in p],
            mat=mat,
            group=group,
            meta=dict(
                centre=[cx, cy],
                u_span=[u0, u1],
                n_span=[n0, n1],
                z_span=[z0, z1],
                width=u1 - u0,
                depth=n1 - n0,
                yaw=GALLERY_ANGLE,
            ),
        )

    def gable(
        self,
        name,
        cx,
        cy,
        w,
        d,
        eave,
        ridge,
        angle=0.0,
        mat=MAT_SLATE,
        group="General",
    ):
        p = rect_ring(cx, cy, w, d, angle)
        v = [(*a, eave) for a in p] + [
            (*(p[i] + p[3 - i]) * 0.5, ridge) for i in (0, 1)
        ]
        faces = [
            (3, 2, 1, 0),
            (0, 1, 5, 4),
            (1, 2, 5),
            (2, 3, 4, 5),
            (3, 0, 4),
        ]
        return self.solid(
            name,
            v,
            faces,
            mat=mat,
            group=group,
            meta=dict(centre=[cx, cy], width=w, depth=d, yaw=angle, ridge=v[4:]),
        )

    def ggable(
        self, name, u0, u1, n0, n1, eave, ridge, mat=MAT_SLATE, group="General"
    ):
        """Gable roof running along gallery U between u0 and u1."""
        cx, cy = point((u0 + u1) / 2.0, (n0 + n1) / 2.0)
        return self.gable(
            name, cx, cy, u1 - u0, n1 - n0, eave, ridge, GALLERY_ANGLE, mat=mat, group=group
        )

    def hip_roof(
        self,
        name,
        cx,
        cy,
        w,
        d,
        eave,
        ridge,
        inset_u=None,
        inset_n=None,
        angle=0.0,
        mat=MAT_SLATE,
        group="General",
    ):
        """Closed hipped roof (flat or narrow ridge cap at top)."""
        iu = min(w * 0.45, inset_u if inset_u is not None else d * 0.45)
        in_ = min(d * 0.45, inset_n if inset_n is not None else d * 0.45)
        low = rect_ring(cx, cy, w, d, angle)
        high_r = rect_ring(cx, cy, max(0.08, w - 2 * iu), max(0.08, d - 2 * in_), angle)
        return self.loft(
            name,
            [(a, b, eave) for a, b in low],
            [(a, b, ridge) for a, b in high_r],
            mat=mat,
            group=group,
            meta=dict(centre=[cx, cy], width=w, depth=d, yaw=angle),
        )

    def pyramid(
        self,
        name,
        cx,
        cy,
        rx,
        ry,
        z0,
        z_tip,
        sides=8,
        yaw_deg=0.0,
        offset_deg=0.0,
        mat=MAT_SLATE,
        group="General",
    ):
        ring = poly_ring(cx, cy, rx, ry, sides, yaw_deg=yaw_deg, offset_deg=offset_deg)
        verts = [(a, b, z0) for a, b in ring] + [(cx, cy, z_tip)]
        faces = [tuple(reversed(range(sides)))] + [
            (i, (i + 1) % sides, sides) for i in range(sides)
        ]
        return self.solid(
            name,
            verts,
            faces,
            mat=mat,
            group=group,
            meta=dict(centre=[cx, cy], rx=rx, ry=ry, z0=z0, z_tip=z_tip),
        )

    def profile_tower(
        self,
        name,
        cx,
        cy,
        stages,
        sides=16,
        yaw_deg=0.0,
        offset_deg=0.0,
        mat=MAT_WALL,
        group="General",
    ):
        """Multi-stage stepped/tapered polygonal tower shaft from (z, rx, ry) stages."""
        rings = [
            [(a, b, z) for a, b in poly_ring(cx, cy, rx, ry, sides, yaw_deg, offset_deg)]
            for z, rx, ry in stages
        ]
        return self.loft_chain(
            name,
            rings,
            mat=mat,
            group=group,
            meta=dict(centre=[cx, cy], stages=stages),
        )

    def rect_profile_tower(
        self,
        name,
        cx,
        cy,
        stages,
        yaw_deg=0.0,
        chamfer=0.0,
        mat=MAT_WALL,
        group="General",
    ):
        """Multi-stage stepped/tapered rectangular (or chamfered) tower from (z, w, d) stages."""
        rings = []
        for z, w, d in stages:
            if chamfer > 0:
                p = chamfer_rect_ring(cx, cy, w, d, chamfer, yaw_deg)
            else:
                p = rect_ring(cx, cy, w, d, yaw_deg)
            rings.append([(a, b, z) for a, b in p])
        return self.loft_chain(
            name,
            rings,
            mat=mat,
            group=group,
            meta=dict(centre=[cx, cy], yaw=yaw_deg, stages=stages),
        )

    def pointed_arch_spandrel(
        self,
        name,
        u0,
        u1,
        n0,
        n1,
        z_spring,
        z_head,
        z_top,
        open_width,
        segs=6,
        mat=MAT_WALL,
        group="General",
    ):
        """Closed wall spandrel above a pointed arch opening spanning u0..u1.

        Builds the left and right spandrel halves cleanly as two closed prisms
        meeting at the arch crown so the mesh is strictly manifold with zero holes.
        """
        um = (u0 + u1) / 2.0
        half_w = min(open_width / 2.0, (u1 - u0) / 2.0 - 0.08)
        rise = z_head - z_spring
        assert rise > 0.05 and z_top > z_head + 0.04
        # Pointed Gothic arch curve from spring (um - half_w, z_spring) to crown (um, z_head)
        ts = np.linspace(0.0, 1.0, segs + 1)
        # Circular-like pointed Gothic curve: x = half_w*(1-t)^p, z = z_spring + rise*sin(t*pi/2)
        left_curve = [
            (um - half_w * math.cos(t * math.pi / 2.0) ** 1.15, z_spring + rise * math.sin(t * math.pi / 2.0))
            for t in ts
        ]
        right_curve = [
            (um + half_w * math.cos(t * math.pi / 2.0) ** 1.15, z_spring + rise * math.sin(t * math.pi / 2.0))
            for t in ts
        ]
        # Left spandrel polygon in (u, z): (u0, z_spring) -> curve -> (um, z_top) -> (u0, z_top)
        poly_l = [(u0, z_spring)] + left_curve + [(um, z_top), (u0, z_top)]
        # Deduplicate consecutive close vertices
        def clean(poly):
            out = [poly[0]]
            for pt in poly[1:]:
                if math.hypot(pt[0] - out[-1][0], pt[1] - out[-1][1]) > 1e-4:
                    out.append(pt)
            return out

        poly_l = clean(poly_l)
        poly_r = clean([(um, z_top)] + list(reversed(right_curve)) + [(u1, z_spring), (u1, z_top)])

        def extrude_uz(part_name, poly):
            # In gallery coords, n0 -> n1
            r0 = [(*point(u, n0), z) for u, z in poly]
            r1 = [(*point(u, n1), z) for u, z in poly]
            self.loft(part_name, r0, r1, mat=mat, group=group)

        extrude_uz(name + "_L", poly_l)
        extrude_uz(name + "_R", poly_r)

    def grid_solid(self, name, rows, base_z=-9.0, mat=MAT_ROCK, group="Terrain"):
        """Closed faceted terrain mesh from rows of (x, y, z) world coordinates."""
        w, h = len(rows[0]), len(rows)
        top = [(float(x), float(y), float(z)) for row in rows for x, y, z in row]
        n = len(top)
        faces = []
        for j in range(h - 1):
            for i in range(w - 1):
                k = w * j + i
                for a, b, c in [(k, k + 1, k + w + 1), (k, k + w + 1, k + w)]:
                    faces.extend([(a, b, c), (c + n, b + n, a + n)])
        ring = [
            *range(w),
            *range(2 * w - 1, n, w),
            *range(n - 2, n - w - 1, -1),
            *range(n - 2 * w, 0, -w),
        ]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            faces.append((b, a, a + n, b + n))
        bottom = [(x, y, float(base_z)) for x, y, _ in top]
        return self.solid(name, top + bottom, faces, mat=mat, group=group)
