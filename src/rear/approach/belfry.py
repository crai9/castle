"""Rear-only dressings on the shared clock tower."""

from math import cos, pi, sin, tau

import bmesh
import bpy
try:
    from greybox import promoted_layout as pl
except ImportError:
    from src.greybox import promoted_layout as pl
from study import surfaces
from study.skyline import lead_spire
from study.masonry import Block, Face, DARK, LEAD, TRIM, WALL, SLATE, radial

from ..roofing import build_tiles


def _clock(b):
    # The north face has a bare stone boss. Keep the south dial untouched.
    f = Face(b, 65, 20.9, pi)
    b.add_disk_xz(65, 21.13, 21.22, 103, radius=1.53, segments=48, mat=DARK)
    for i in range(48):
        a = i * tau / 48

        def sector(r0, r1, half, depth, mat):
            f.panel(
                [
                    (r * sin(a + t), 103 + r * cos(a + t))
                    for r, t in ((r0, -half), (r1, -half), (r1, half), (r0, half))
                ],
                0.23,
                depth,
                mat,
            )

        sector(1.46, 1.74, pi / 48, 0.48, TRIM)
        if i % 4 == 0:
            sector(1.06, 1.39, 0.055, 0.38, TRIM)
    for x, h in ((-0.78, 0.45), (0.61, 0.97)):
        f.panel(
            [(-0.09, 102.94), (0.09, 102.94), (x + 0.06, 103 + h), (x - 0.06, 103 + h)],
            0.31,
            0.44,
        )
    f.hood(0, 4.0, 103, 2.21, 0.24, -0.08, 0.54)
    f.box(0, 5.15, 100.66, 100.97, -0.05, 0.52)
    for side in (-1, 1):
        f.box(side * 2.12, 0.24, 100.92, 103.02, -0.08, 0.49)
        f.box(side * 2.12, 0.54, 102.77, 103.1, -0.08, 0.58)


# World metres, shared centre and bearings of STR_ClockBellTower (synced with greybox).
TABLE = pl.BELFRY_TABLE_Z
EAVE = pl.BELFRY_EAVE_Z
TIP = pl.BELFRY_TIP_Z
RADIUS = pl.BELFRY_RADIUS
PIERS = pl.BELFRY_PIERS


def _remove_casting_and_merlons(scene):
    """Retire whole disconnected solids in the rear copy. Keep both clocks,
    the stone arch spandrels, hanging straps, transverse yoke and roof slab.
    """
    for name in ("STR_ClockBellTower", "STUDY_Skyline_ClockAndLanterns"):
        obj = scene.objects[name]
        mesh = obj.data
        bm = bmesh.new()
        bm.from_mesh(mesh)
        unseen = set(bm.verts)
        remove = []
        counts = [0, 0]
        while unseen:
            stack = [unseen.pop()]
            part = []
            while stack:
                v = stack.pop()
                part.append(v)
                for edge in v.link_edges:
                    other = edge.other_vert(v)
                    if other in unseen:
                        unseen.remove(other)
                        stack.append(other)
            xyz = [obj.matrix_world @ v.co for v in part]
            if all(p.z > TABLE - 0.001 for p in xyz):
                counts[0] += 1
            elif all(
                110 < p.z < 115.8 and abs(p.x - 65) < 2 and abs(p.y - 16) < 2
                for p in xyz
            ):
                counts[1] += 1
            else:
                continue
            remove.extend(part)
        assert counts[1] == (2 if name.startswith("STR_") else 9), (name, counts)
        if name.startswith("STR_"):
            assert counts[0] > 0
        bmesh.ops.delete(bm, geom=remove, context="VERTS")
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()


def _casting(b):
    # Revolve a section through the lip, sound bow, waist and inner wall.
    # Leave the mouth open around the suspended clapper.
    profile = (
        (1.62, 112.24),
        (1.82, 112.26),
        (1.85, 112.35),
        (1.81, 112.45),
        (1.64, 112.57),
        (1.54, 112.68),
        (1.60, 112.69),
        (1.55, 112.77),
        (1.49, 112.78),
        (1.39, 113.04),
        (1.18, 113.82),
        (1.04, 114.53),
        (1.09, 114.54),
        (1.08, 114.62),
        (1.03, 114.63),
        (1.02, 114.71),
        (1.06, 114.72),
        (1.04, 114.78),
        (0.99, 114.79),
        (0.94, 114.97),
        (0.79, 115.18),
        (0.46, 115.31),
        (0.23, 115.32),
        (0.23, 115.09),
        (0.66, 114.98),
        (0.79, 114.82),
        (0.95, 113.82),
        (1.19, 112.99),
        (1.37, 112.54),
    )
    rings = []
    for i in range(48):
        a = tau * i / 48
        rings.append(
            [b.bm.verts.new((65 + r * cos(a), 16 + r * sin(a), z)) for r, z in profile]
        )
    for this, prev in zip(rings, rings[-1:] + rings[:-1]):
        for j in range(len(profile)):
            face = b.bm.faces.new((prev[j - 1], prev[j], this[j], this[j - 1]))
            face.material_index = b.mat_index(LEAD)
    # Crown through the stock, raised cast bands and pear-shaped striker.
    for lo, hi, r, t in (
        (115.06, 115.79, 0.31, 0.34),
        (111.46, 115.19, 0.092, 0.15),
        (111.23, 111.55, 0.19, 0.304),
        (111.03, 111.23, 0.105, 0.213),
    ):
        b.add_cylinder(65, 16, lo, hi, r, t, 48, mat=LEAD)


def _chamber(b):
    # The original layer already supplies two orders of moulding around
    # each arch. Keep the centre clear. Carry the stock on two side beams
    # spanning between the solid corner piers, with recessed knee braces.
    for f in radial(b, 65, 16, 3.57, 4):
        if abs(f.x - 65) < 1:
            continue
        f.box(0, 7.05, 115.24, 115.69, -0.32, 0.32, DARK)
        for side in (-1, 1):
            f.panel(
                [
                    (side * x, z)
                    for x, z in (
                        (3.02, 113.51),
                        (3.02, 114.02),
                        (1.54, 115.36),
                        (1.00, 115.36),
                    )
                ],
                -0.18,
                0.18,
                DARK,
            )
    for f in radial(b, 65, 16, 4.9, 4):
        # Retain the reviewed drip lines and return the sill over its corbels.
        for z in (99.5, 106.6, 117.0):
            f.box(0, 10.12, z + 0.35, z + 0.46, -0.12, 0.50)
        f.box(0, 9.80, 106.34, 106.62, -0.12, 0.26)


def _crown(b):
    # Square, low parapet with discrete corner dies. The four stone piers
    # bear on the entablature directly over the open chamber's jambs.
    for f in radial(b, 65, 16, 4.39, 4):
        f.box(0, 9.38, TABLE - 0.05, 119.46, -0.32, 0.31, WALL)
        f.box(0, 9.48, 119.43, 119.61, -0.39, 0.38, TRIM)
    for x, y in PIERS:
        for w, lo, hi, mat in (
            (1.98, TABLE - 0.06, 119.78, TRIM),
            (1.86, 119.75, 120.63, WALL),
            (2.02, 120.58, 120.79, TRIM),
            (2.21, 120.77, 120.96, TRIM),
            (1.09, 120.94, 121.33, TRIM),
        ):
            b.add_box(x - w / 2, x + w / 2, y - w / 2, y + w / 2, lo, hi, mat)
        b.loft_chain(
            [
                [
                    (x + r * cos(k * pi / 4), y + r * sin(k * pi / 4), z)
                    for k in range(8)
                ]
                for z, r in (
                    (121.30, 0.41),
                    (121.62, 0.57),
                    (121.78, 0.33),
                    (122.09, 0.48),
                    (122.24, 0.49),
                    (123.82, 0.045),
                    (124.02, 0.012),
                )
            ],
            LEAD,
        )
    # Octagonal curb, weathered out to a modest drip under the slate.
    b.add_cylinder(65, 16, TABLE - 0.08, EAVE - 0.21, 3.01, segments=8)
    b.add_cylinder(65, 16, EAVE - 0.25, EAVE, 3.04, RADIUS, 8, mat=TRIM)
    apex = TIP - 1.14
    b.add_cylinder(65, 16, EAVE, apex, RADIUS, 0, 8, mat=SLATE)
    lead_spire(b, 65, 16, apex, EAVE, RADIUS, 8)


def build(scene):
    _remove_casting_and_merlons(scene)
    # Remove any study slates generated on the promoted greybox belfry crown so
    # Rear_BelfryCrown slates never duplicate them.
    for obj in list(scene.objects):
        if obj.name.startswith("STUDY_Slate_STR_ClockBellTower"):
            bpy.data.objects.remove(obj, do_unlink=True)
    collection = bpy.data.collections.new("Rear • Clock tower")
    scene.collection.children.link(collection)
    b = Block("Rear_BelfryDressings")
    _clock(b)
    _chamber(b)
    bell = Block("Rear_Bell")
    _casting(bell)
    roof = Block("Rear_BelfryCrown")
    _crown(roof)
    objects = [part.place(collection) for part in (b, bell, roof)]
    bpy.context.view_layer.update()
    for obj in objects:
        surfaces.project(obj)
    build_tiles([objects[-1]])


def verify(scene):
    """Check the rebuilt crown and the hollow bell in a reopened rear scene."""
    from mathutils.bvhtree import BVHTree

    from ..mass import A
    from ..roofing import check_beds

    crowns = [o for o in scene.objects if o.name.startswith("Rear_BelfryCrown")]
    assert len(crowns) == 1 and not any(
        o.name.startswith("P2Ctx_BellPeak") for o in scene.objects
    )
    roof = crowns[0]
    check_beds(crowns, scene.objects)
    tip = max((roof.matrix_world @ v.co for v in roof.data.vertices), key=lambda p: p.z)
    x, y = A.project(tip)
    assert abs(x - 1555) < 2 and abs(y - 210) < 2, (x, y)

    def tree(obj):
        return BVHTree.FromPolygons(
            [obj.matrix_world @ v.co for v in obj.data.vertices],
            [p.vertices[:] for p in obj.data.polygons],
        )

    # The curb and four corner piers must each meet the original table.
    crown = tree(roof)
    for x, y in ((65, 16), *PIERS):
        bed = crown.ray_cast((x, y, TABLE - 0.2), (0, 0, 1), 0.201)[0]
        assert bed is not None and bed.z <= TABLE, (x, y, bed)

    # Clear through the mouth to the shoulder, with a hanging clapper on axis.
    bell = tree(scene.objects["Rear_Bell"])
    for dx, dy in ((0.7, 0), (-0.7, 0), (0, 0.7), (0, -0.7), (0, 0)):
        hit = bell.ray_cast((65 + dx, 16 + dy, 108), (0, 0, 1), 8)[0]
        low, high = (114, 115.3) if dx or dy else (110.9, 111.2)
        assert hit is not None and low < hit.z < high, (dx, dy, hit)
