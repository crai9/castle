"""Gothic skyline from the lawn. Retain the original profiles and open bridge span."""

from math import cos, pi, sin, tau

import bpy
import bmesh

from study.masonry import Block, Face, WALL, TRIM, LEAD, PANE, SLATE, radial, corbels


def replace_proxy_panels(name, count):
    """Only remove isolated glass cubes. The walls and silhouettes stay in the study."""
    obj = bpy.data.objects["STR_" + name]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    panes = {f for f in bm.faces if obj.data.materials[f.material_index].name == PANE}
    verts = {v for f in panes for v in f.verts}
    if (
        len(verts) != count * 8
        or len(panes) != count * 6
        or any(f not in panes for v in verts for f in v.link_faces)
    ):
        raise ValueError(f"{name} has changed. Check the proxy windows before replacing them.")
    bmesh.ops.delete(bm, geom=list(verts), context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()


def round_tower(col):
    replace_proxy_panels("RoundGrandTower", 24)
    b = Block("STUDY_Skyline_RoundTower")
    # West lights read as tall paired openings in above.png. The south face of
    # below.png shows offset narrow slits, not uniform bands of black panels.
    for row, z in enumerate((72.0, 79.0, 84.0, 89.0, 94.0, 99.0, 104.0, 110.1)):
        for j, face in enumerate(radial(b, 7.2, 26.0, 5.05, 12, 0.48 * (row % 2))):
            west = 7 <= j <= 10
            if west and row in (1, 3, 5):
                face.light(0.0, 1.09, z, z + 3.5, lights=2, trim=0.111)
            else:
                face.light(0.0, 0.37, z, z + 1.72, trim=0.081)
    corbels(b, 7.2, 26.0, 5.05, 113.98, 31)
    for x, y, r, eave in [(13.6, 24.5, 1.75, 117.0), (17.6, 28.5, 3.9, 106.0)]:
        for face in radial(b, x, y, r, int(r * 3.2)):
            for z in range(73, int(eave) - 3, 8):
                face.light(0.0, 0.39, z, z + 1.67, trim=0.081)
        for level in (80.0, 92.0, 101.0, eave - 2.0):
            b.add_cylinder(x, y, level, level + 0.24, r + 0.15, segments=32, mat=TRIM)
        corbels(b, x, y, r, eave - 0.67, int(r * 5.6), 0.57)
    for f in radial(b, 7.2, 26.0, 4.76, 12):
        x, y, _ = f.point(0.0, 0.0, 115.6)
        b.add_cylinder(x, y, 115.6, 117.11, 0.45, 0.36, 8, mat=TRIM)
        b.add_cylinder(x, y, 117.09, 119.37, 0.41, 0.0, 8, mat=SLATE)
    b.place(col)


def bridge(col):
    b = Block("STUDY_Skyline_Bridge")
    for side in (1, -1):
        face = Face(b, 0.0, -2.2 * side, 0 if side == 1 else pi)
        # Concentric bands on the actual elliptical soffit.
        for width, projection, inset in [(0.48, 0.176, 0.0), (0.18, 0.28, 0.47)]:
            rings = []
            for k in range(29):
                a = k * pi / 28
                rings.append(
                    [
                        face.point((8.1 + offset) * cos(a), d, 99.5 + (5.3 + offset) * sin(a))
                        for offset, d in (
                            (inset, -0.11),
                            (inset, projection),
                            (inset + width, projection),
                            (inset + width, -0.11),
                        )
                    ]
                )
            b.loft_chain(rings, TRIM)
        for level, depth in ((107.62, 0.16), (108.3, 0.28), (109.44, 0.165)):
            face.box(0, 19.4, level, level + 0.23, -0.2, depth)
        for i in range(31):
            face.box((i - 15) * 0.6, 0.22, 107.81, 108.32, -0.16, 0.22)
    b.place(col, 24.5, 26.0, 0.08)

    # The two small roofs visible *through* the span sit on the existing
    # curtain at Y=31. Native below.png apex picks (1004,196), (1019,207).
    b = Block("STUDY_Skyline_Curtain")
    front = Face(b, 0, 30)
    for x, eave, peak, radius in [(22.338, 86.72, 92.209, 0.99), (25.014, 86.36, 90.071, 0.61)]:
        b.add_cylinder(x, 31, 83.62, eave, radius, segments=8, phase_rad=pi / 8, mat=WALL)
        b.add_cylinder(x, 31, eave - 0.144, eave + 0.058, radius * 1.06, radius * 1.24, 8, pi / 8, TRIM)
        b.add_cylinder(x, 31, eave, peak - 0.46, radius * 1.24, 0.05, 8, pi / 8, SLATE)
        b.add_cylinder(x, 31, peak - 0.61, peak, 0.068, 0.0, 8, pi / 8, LEAD)
        for f in radial(b, x, 31, radius * 0.92, 8):
            f.light(0, radius * 0.31, 85.11, eave - 0.22, trim=0.061)
    for low, high, d in [(0, 0.15, 0.22), (-0.32, -0.08, 0.15), (-1.85, -1.52, 0.29)]:
        front.panel([(19, 83.5 + low), (33, 85.5 + low), (33, 85.5 + high), (19, 83.5 + high)], -0.6, d)
    for i in range(14):
        x = 19.5 + i
        z = 83.5 + (x - 19) / 7
        front.box(x, 0.48, z + 0.07, z + 0.62, -0.76, 0.06)
        front.box(x, 0.58, z + 0.58, z + 0.75, -0.81, 0.13)
        if i % 3 == 0:
            front.light(x, 0.32, z - 5.5, z - 3.68, trim=0.11)
    b.place(col)


def tall_tower(col):
    replace_proxy_panels("TallGrandTower", 80)
    b = Block("STUDY_Skyline_ButtressedTower")
    for row, z in enumerate((70.0, 83.0, 96.0, 110.0, 124.0)):
        r = cos(pi / 8) * 8.6 * (1 - 0.04 * (z - 64.0) / 74.0)
        for f in radial(b, 39.7, 28.0, r, 8):
            for offset in (-1.29, 1.29):
                f.light(offset, 1.10, z, z + 5.82, lights=2, trim=0.148)
                # Twin outer arches and a slender detached shaft under the drip.
                f.hood(offset, 1.84, z + 5.03, 1.44, 0.19, -0.19, 0.24)
            f.box(0.0, 0.32, z - 0.29, z + 5.07, -0.22, 0.24)
            f.box(0.0, 0.51, z + 4.91, z + 5.22, -0.22, 0.34)
            for side in (-1, 1):
                f.box(2.33 * side, 0.29, z - 0.28, z + 5.07, -0.22, 0.21)
            f.box(0.0, 5.32, z - 0.36, z - 0.13, -0.09, 0.31)
            if row:
                for k in range(11):
                    f.box((k - 5) * 0.505, 0.253, z - 2.98, z - 2.23, -0.15, 0.428)
                f.box(0.0, 5.69, z - 2.23, z - 2.03, -0.14, 0.508)
    for k in range(8):
        a = pi / 8 + k * pi / 4
        x, y = 39.7 + 8.7 * cos(a), 28.0 + 8.7 * sin(a)
        for level in (78.0, 92.0, 106.0, 120.0, 134.0):
            b.add_cylinder(x, y, level - 0.44, level + 0.22, 1.0, 1.24, 6, mat=TRIM)
            b.add_cylinder(x, y, level + 0.22, level + 0.48, 1.29, 1.29, 6, mat=TRIM)
    b.place(col)


def eastern_galleries(col):
    gallery = bpy.data.objects["STR_ArchedGalleryWing"]
    b = Block("STUDY_Skyline_Gallery")
    f = Face(b)
    for k in range(7):
        x = k * 3.0 + 1.5
        top = 82.65 + 2.05 * k / 7
        f.hood(x, 2.2, top - 2.5, 1.95, 0.192, -0.09, 0.185)
        f.light(x, 2.0, 74.96, top - 0.9, lights=3, depth=-0.41)
        f.light(x, 1.42, 69.38, 73.57, lights=2, depth=-0.21)
        f.box(x, 3.0, 73.96, 74.45, -1.61, 0.33)
        f.box(x, 3.0, 74.55, 74.87, -1.63, 0.22)
        f.box(x, 3.0, top - 0.16, top + 0.09, -0.47, 0.23)
        for j in (-1, 1):
            f.box(x + j * 1.32, 0.333, 69.0, top - 2.47, -0.20, 0.25)
            f.box(x + j * 1.32, 0.425, top - 2.62, top - 2.42, -0.2, 0.315)
    b.place(col, *gallery.location[:2], gallery.rotation_euler.z)
    replace_proxy_panels("EastGothicWing", 5)
    wing = bpy.data.objects["STR_EastGothicWing"]
    b = Block("STUDY_Skyline_EastRange")
    f = Face(b, 0.0, 13.0)
    for i in range(5):
        x = 100.4 + i * 3.8
        f.light(x, 2.23, 76.0, 83.5, lights=3, trim=0.20)
        f.light(x, 1.6, 70.0, 75.0, lights=2)
        f.box(x - 1.85, 0.45, 66.0, 84.0, -0.12, 0.47)
        f.box(x - 1.85, 0.66, 83.7, 84.3, -0.12, 0.615)
    for z in (75.54, 84.1):
        f.box(108.6, 20.8, z, z + 0.32, -0.18, 0.29)
    f = Face(b, 94.13, 12.4)
    for x in (-2.0, 0.0, 2.0):
        f.light(x, 1.39, 76.0, 83.16, lights=2)
        f.light(x, 1.19, 84.23, 86.31)
    f.light(0.0, 1.23, 87.15, 89.34, lights=2)
    f.box(0.0, 8.88, 83.62, 83.98, -0.18, 0.34)
    for x in (-4.0, 4.0):
        f.box(x, 0.82, 72.4, 88.32, -0.26, 0.43)
        b.add_cylinder(94.13 + x, 12.4, 88.3, 90.03, 0.69, 0.0, 4, pi / 4, TRIM)
    b.place(col, *wing.location[:2], wing.rotation_euler.z)


def clock_and_spires(col):
    b = Block("STUDY_Skyline_ClockAndLanterns")
    for f in radial(b, 65.0, 16.0, 4.9, 4):
        # Real, open spandrels carried by the four existing bell chamber piers.
        head = [
            [
                f.point(2.82 * cos(t), d, z)
                for z, d in [
                    (113.5 + 3.48 * sin(t), 0.04),
                    (113.5 + 3.48 * sin(t), -1.62),
                    (117.22, -1.62),
                    (117.22, 0.04),
                ]
            ]
            for t in (i * pi / 24 for i in range(25))
        ]
        b.loft_chain(head, WALL)
        f.hood(0.0, 5.64, 113.5, 3.48, 0.35, -0.01, 0.365)
        for side in (-1.0, 1.0):
            f.box(3.01 * side, 0.39, 107.2, 113.5, -0.12, 0.33)
            f.box(3.01 * side, 0.64, 113.19, 113.54, -0.18, 0.43)
            f.light(2.26 * side, 0.54, 92.13, 96.46)
        for level in (99.67, 106.72, 117.09):
            f.box(0.0, 10.7, level + 0.16, level + 0.4, -0.33, 0.49)
            for j in range(16):
                f.box((j - 7.5) * 0.594, 0.24, level - 0.61, level + 0.05, -0.175, 0.28)
    clock = Face(b, 65.0, 10.78)
    clock.hood(0, 3.67, 103.31, 2.14, 0.176, -0.47, 0.045, segs=12)
    # Stepped stone surround and an oxidised brass chapter ring.
    for radius, width, depth, mat in [(1.71, 0.12, 0.054, TRIM), (1.57, 0.077, 0.073, LEAD)]:
        rings = []
        for k in range(49):
            a = k * tau / 48
            rings.append(
                [
                    clock.point(r * cos(a), d, 103.0 + r * sin(a))
                    for r, d in [
                        (radius, -0.17),
                        (radius, depth),
                        (radius + width, depth),
                        (radius + width, -0.17),
                    ]
                ]
            )
        # Join the last section to the first, with no coincident end caps.
        loops = [[b.bm.verts.new(pt) for pt in section] for section in rings[:-1]]
        for a, c in zip(loops, loops[1:] + loops[:1]):
            for j in range(4):
                b.bm.faces.new((a[j - 1], a[j], c[j], c[j - 1])).material_index = b.mat_index(mat)
    for i in range(12):
        a = i * tau / 12
        clock.panel(
            [
                (r * sin(a + d), 103.0 + r * cos(a + d))
                for r, d in ((1.12, -0.042), (1.58, -0.042), (1.58, 0.042), (1.12, 0.042))
            ],
            -0.14,
            0.045,
            LEAD,
        )
    for angle, length in ((1.18, 1.43), (-0.9, 1.06)):
        clock.panel(
            [(-0.12, 103.0), (0.12, 102.93), (sin(angle) * length, 103.0 + cos(angle) * length)],
            0.006,
            0.115,
            LEAD,
        )
    b.add_disk_xz(65.0, 10.53, 10.76, 103.0, 0.205, segments=20, mat=LEAD)
    b.add_cylinder(65.0, 16.0, 109.97, 110.56, 1.95, 1.48, segments=32, mat=LEAD)
    b.add_cylinder(65.0, 16.0, 109.4, 110.19, 0.257, 0.19, segments=12, mat=LEAD)
    replace_proxy_panels("EastConicalTower", 6)
    replace_proxy_panels("EastSpireTower", 8)
    for x, y, r, z in [(59.3, 10.0, 3.0, 91.0), (88.55, 20.0, 3.96, 96.0), (120.8, 20.0, 4.19, 94.0)]:
        for f in radial(b, x, y, r, 8):
            f.light(0.0, 0.837, z - 7.0, z - 2.54, lights=2)
            f.light(0.0, 0.627, z - 17.0, z - 13.0)
        for level in (z - 10.0, z - 1.12):
            b.add_cylinder(x, y, level, level + 0.387, r + 0.28, segments=32, mat=TRIM)
        corbels(b, x, y, r, z - 0.24, 21, 0.52)
    for f in radial(b, 120.8, 20.0, 3.61, 8):
        f.light(0.0, 1.37, 94.75, 99.43, lights=2)
    b.place(col)


def build(collection):
    for fn in (round_tower, bridge, tall_tower, eastern_galleries, clock_and_spires):
        fn(collection)
