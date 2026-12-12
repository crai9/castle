"""Z03 study. The lawn plate sets the silhouette, the aerial crop the western lights."""

from math import atan2, cos, pi, sin, tau

import bpy
import bmesh

from study.masonry import Block, Face, WALL, TRIM, LEAD, PANE, SLATE, radial, corbels


def lead_spire(b, x, y, z, eave, r, sides, phase=0):
    """Raised folded hips, a bulb and a slim lightning finial on a slate cone."""
    for f in radial(b, x, y, 0, sides, phase * sides / tau):
        b.loft_chain(
            [
                [
                    f.point(u, radius + d, h)
                    for u, d in ((-0.045, -0.08), (0.045, -0.08), (0.04, 0.042), (-0.04, 0.042))
                ]
                for radius, h in ((r, eave), (r * 0.047, z - (z - eave) * 0.047))
            ],
            LEAD,
        )
    for lo, hi, a, c in (
        (-0.83, -0.17, 0.25, 0.117),
        (-0.18, 0.02, 0.146, 0.205),
        (0, 0.21, 0.203, 0.082),
        (0.2, 1.14, 0.083, 0),
    ):
        b.add_cylinder(x, y, z + lo, z + hi, a, c, 10, mat=LEAD)


def tabernacle(b, x, y, z, r, height):
    """Small gabled projections against the base of the steepest roofs."""
    b.add_cylinder(x, y, z, z + height * 0.45, r, r * 0.94, 8, pi / 8, WALL)
    b.add_cylinder(x, y, z + height * 0.4, z + height * 0.46, r, r * 1.17, 8, pi / 8, TRIM)
    b.add_cylinder(x, y, z + height * 0.46, z + height, r * 1.18, 0.066, 8, pi / 8, SLATE)
    b.add_cylinder(x, y, z + height - 0.18, z + height + 0.56, 0.089, 0, 8, mat=LEAD)
    a = atan2(x - 7.2, 26 - y)
    f = Face(b, x, y, a)
    f.light(0, 0.58 * r, z + 0.09 * height, z + 0.35 * height, trim=0.088, depth=0.944 * r)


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
    for row, z in enumerate((72.0, 79.0, 84.0, 88.5, 92.1, 95.5, 99.2, 102.8, 105.18, 110.1)):
        for j, face in enumerate(radial(b, 7.2, 26.0, 5.05, 13, 0.48 * (row % 2))):
            if 8 <= j <= 10 and row in (1, 3, 6):
                face.light(0.0, 1.09, z, z + 3.5, lights=2, trim=0.111)
                for side in (-1, 1):
                    face.hood(0.266 * side, 0.468, z + 2.41, 0.555, 0.067, 0.017, 0.14)
            elif j != 3 and not (8 <= j <= 10 and row in (4, 7)):
                face.light(0.0, 0.361, z, z + 1.55, trim=0.085)
    # Lower corbel ring on the south drum. Its underside reaches v=98 in below.png.
    # Hollow courses keep the spiral stair clear to Z=109 m.
    b.add_hollow_cylinder_arc(7.2, 26, 4.98, 5.68, 108.36, 108.61, 0, 360, segments=54, mat=TRIM)
    for f in radial(b, 7.2, 26, 5.05, 27, 0.5):
        b.loft_chain(
            [
                [f.point(u, d, z) for u, d in ((-w, -0.14), (w, -0.14), (w, s), (-w, s))]
                for z, w, s in ((106.91, 0.135, 0.125), (107.7, 0.165, 0.48), (108.4, 0.214, 0.61))
            ],
            TRIM,
        )
    for f in radial(b, 7.2, 26, 5.05, 27):
        f.hood(0, 0.851, 107.68, 0.51, 0.127, -0.1, 0.503)
    for z, r in ((77.45, 5.33), (87.45, 5.33), (98.45, 5.33), (113.61, 5.59), (115.45, 5.7)):
        b.add_hollow_cylinder_arc(7.2, 26, 4.98, r, z, z + 0.172, 0, 360, segments=64, mat=TRIM)
    lead_spire(b, 7.2, 26, 141, 115.6, 5.2, 10)
    for x, y, r, eave in [(13.6, 24.5, 1.75, 117.0), (17.6, 28.5, 3.9, 106.0)]:
        for j, face in enumerate(radial(b, x, y, r, int(r * 3.2))):
            for z in range(73, int(eave) - 3, 8):
                if z >= 97 and (r > 2 or j == 1):
                    continue
                face.light(0.0, 0.39, z, z + 1.67, trim=0.081)
        for level in (80.0, 92.0, 101.0, eave - 2.0):
            b.add_cylinder(x, y, level, level + 0.24, r + 0.15, segments=32, mat=TRIM)
        corbels(b, x, y, r, eave - 0.67, int(r * 5.6), 0.57)
        lead_spire(b, x, y, 122.5 if r < 2 else 112, eave + 0.2, r + 0.18, 8)
    # Three prominent gablets at (907,12), (928,16) and (949,21).
    for f in radial(b, 7.2, 26.0, 4.49, 8, 0.16):
        x, y, _ = f.point(0.0, 0.0, 115.6)
        tabernacle(b, x, y, 115.55, 0.684, 7.32)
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
        # Individually cut radial voussoirs with a larger dropped keystone.
        for i in range(33):
            key = i == 16
            phi = [pi * (i + d) / 33 for d in (0.016, 0.984)]
            face.panel(
                [
                    ((8.1 + thickness) * cos(a), 99.5 + (5.3 + thickness) * sin(a))
                    for thickness, a in (
                        (-0.09 if key else 0.035, phi[0]),
                        (-0.09 if key else 0.035, phi[1]),
                        (0.85 if key else 0.47, phi[1]),
                        (0.85 if key else 0.47, phi[0]),
                    )
                ],
                0.09,
                0.353 if key else 0.231,
            )
        for level, depth in ((107.62, 0.16), (108.3, 0.28), (109.44, 0.165)):
            face.box(0, 19.4, level, level + 0.23, -0.2, depth)
        for i in range(31):
            face.box((i - 15) * 0.6, 0.22, 107.81, 108.32, -0.16, 0.22)
        for i in range(9):
            face.box((i - 4) * 19.4 / 9, 1.24, 110.07, 110.26, -0.63, 0.095)
    # Carry the springings down into the tower on each bank. The greybox
    # span has short square ends projecting past the curved masonry.
    for side in (-1, 1):
        b.loft_chain(
            [
                [(u * side, y, z) for u, y in ((8.1, -w), (10.8, -w), (10.8, w), (8.1, w))]
                for z, w in ((95.2, 1.17), (97.5, 2.28), (99.4, 2.28))
            ],
            WALL,
        )
        b.add_oriented_box((9.2 * side, 0, 99.43), (2.53, 5.04, 0.28), rot_z=0, mat=TRIM)
    b.place(col, 24.5, 26.0, 0.08)

    # The two small roofs visible *through* the span sit on the existing
    # curtain at Y=31. Native below.png apex picks (1004,196), (1019,207).
    b = Block("STUDY_Skyline_Curtain")
    front = Face(b, 0, 30)
    for x, eave, peak, radius in [(22.338, 86.72, 92.209, 0.99), (25.014, 86.36, 90.071, 0.61)]:
        b.add_cylinder(x, 31, 83.62, eave, radius, segments=8, phase_rad=pi / 8, mat=WALL)
        b.add_cylinder(
            x, 31, eave - 0.144, eave + 0.058, radius * 1.06, radius * 1.24, 8, pi / 8, TRIM
        )
        b.add_cylinder(x, 31, eave, peak - 0.46, radius * 1.24, 0.05, 8, pi / 8, SLATE)
        b.add_cylinder(x, 31, peak - 0.61, peak, 0.068, 0.0, 8, pi / 8, LEAD)
        for f in radial(b, x, 31, radius * 0.92, 8):
            f.light(0, radius * 0.31, 85.11, eave - 0.22, trim=0.061)
    for low, high, d in [(0, 0.15, 0.22), (-0.32, -0.08, 0.15), (-1.85, -1.52, 0.29)]:
        front.panel(
            [(19, 83.5 + low), (33, 85.5 + low), (33, 85.5 + high), (19, 83.5 + high)], -0.6, d
        )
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
    # South elevation picks at v=100 are u=1050..1143. The piers were
    # 105 px across. Retain the base section and give them a stronger
    # batter towards the upper registers.
    mesh = bpy.data.objects["STR_TallGrandTower"].data
    for v in mesh.vertices:
        x, y, z = v.co
        r = 1.0 - 0.102 * min(1.0, (z - 64) / 74)
        v.co.x = 39.7 + (x - 39.7) * r
        v.co.y = 28 + (y - 28) * r
    mesh.update()
    # Narrow staggered lights are interrupted where the bridge and gallery
    # land. Pair them only under the upper arch of each major register.
    for row, level in enumerate((78, 92, 106, 120, 134)):
        prev = level - 14
        r = cos(pi / 8) * 8.6 * (1 - 0.138 * (prev + 4 - 64) / 74)
        for j, f in enumerate(radial(b, 39.7, 28, r, 8)):
            if (j == 6 and row in (2, 3)) or (j in (0, 1) and row == 0):
                continue
            sill = prev + 2.3
            west = 5 <= j <= 7
            if west or row == 0:
                for offset in (-0.86, 0.86):
                    f.light(offset, 0.845, sill, sill + 3.51, trim=0.138)
                f.hood(0, 3.24, sill + 2.89, 1.63, 0.185, -0.15, 0.245)
                f.box(0, 3.52, sill - 0.25, sill - 0.09, -0.11, 0.31)
            else:
                f.light(0.33 if (j + row) % 2 else -0.33, 0.593, sill, sill + 2.56, trim=0.119)
            if not (j in (0, 1) and row == 1):
                # The taper recedes 80 mm between a lower and upper light.
                f.light(0, 0.538, prev + 9.02, prev + 11.24, depth=-0.069, trim=0.095)
        scale = 1.0 - 0.102 * (level - 64) / 74
        # Retain the existing major stringcourse. Set a thinner sloping drip
        # above it with little tapered blocks under the wider upper courses.
        b.add_cylinder(
            39.7, 28, level + 0.856, level + 1.091, 9.067 * scale, 8.601 * scale, 8, pi / 8, TRIM
        )
        for f in radial(b, 39.7, 28, 8.95 * cos(pi / 8) * scale, 8):
            f.box(0, 5.6 * scale, level + 0.044, level + 0.179, -0.15, 0.091)
            if row in (1, 3, 4):
                for k in range(-4, 5):
                    f.box(k * 0.542 * scale, 0.209, level - 0.44, level + 0.01, -0.69, -0.108)
        for k in range(8):
            a = pi / 8 + k * pi / 4
            x, y = 39.7 + 8.7 * scale * cos(a), 28.0 + 8.7 * scale * sin(a)
            for lo, hi, ra, rb in (
                (-0.48, 0.11, 0.872, 1.04),
                (0.11, 0.29, 1.071, 1.071),
                (0.3, 0.569, 1.055, 0.841),
            ):
                b.add_cylinder(x, y, level + lo, level + hi, ra * scale, rb * scale, 6, mat=TRIM)
    b.place(col)


def west_connector(col):
    """Fit the three actual arch intrados and tie the low drum into the return."""
    b = Block("STUDY_Skyline_WestConnector")
    f = Face(b, 0, 19)
    for i in range(3):
        u = -2.65 + 2.1 * i
        f.hood(u, 1.65, 77.8, 2.75, 0.161, -0.13, 0.21)
        f.hood(u, 1.94, 77.8, 2.92, 0.085, -0.14, 0.29)
        for s in (-1, 1):
            f.box(u + s * 0.941, 0.147, 66, 77.86, -0.087, 0.214)
            f.box(u + s * 0.948, 0.238, 77.51, 77.83, -0.128, 0.28)
        f.box(u, 2.1, 81.39, 81.65, -0.37, 0.314)
        f.box(u, 2.1, 83.83, 84.12, -0.85, 0.217)
    corbels(b, -1.7, 16.4, 2.097, 75.35, 17, 0.443)
    for f in radial(b, -1.7, 16.4, 2.092, 7):
        f.light(0, 0.348, 70.33, 72.12, trim=0.096)
    b.place(col)


def eastern_galleries(col):
    gallery = bpy.data.objects["STR_ArchedGalleryWing"]
    b = Block("STUDY_Skyline_Gallery")
    f = Face(b)
    # Rake the rear wall with the actual rising eave. The west return
    # previously projected two metres above the back of the roof.
    for v in gallery.data.vertices:
        if abs(v.co.z - 84.7) < 0.001 and v.co.y >= 5.39:
            v.co.z = 82.65 + 2.05 * v.co.x / 21
    gallery.data.update()
    f.box(10.5, 21, 64, 74.183, -1.676, -0.217, WALL)
    f.box(10.5, 21, 68.923, 69.224, -0.44, 0.317)
    for k in range(7):
        x = k * 3.0 + 1.5
        top = 82.65 + 2.05 * k / 7
        f.hood(x, 2.2, top - 2.5, 1.95, 0.192, -0.09, 0.185)
        f.light(x, 2.0, 74.96, top - 0.711, rise=1.789, lights=2, depth=-0.41)
        f.light(x, 1.42, 69.38, 73.57, lights=2, depth=-0.21)
        f.box(x, 3.0, 73.96, 74.45, -1.61, 0.33)
        f.box(x, 3.0, 74.55, 74.87, -1.63, 0.22)
        for u in (-0.508, 0.508):
            f.hood(x + u, 0.919, top - 2.93, 0.943, 0.091, -0.41, -0.192)
        for j in (-1, 1):
            f.box(x + j * 1.32, 0.333, 69.0, top - 2.47, -0.20, 0.25)
            f.box(x + j * 1.32, 0.425, top - 2.62, top - 2.42, -0.2, 0.315)
        for k2 in range(4):
            xx = x + (k2 - 1.5) * 0.67
            f.box(xx, 0.169, 73.71, 74.014, -0.26, 0.282)
    # Close both gable returns. A straight horizontal band used to meet the
    # pitched gallery roof only at the beginning of each 3 m bay.
    for end, h, peak in ((0, 82.65, 86.3), (21, 84.7, 87.5)):
        flank = Face(b, end, 0, -pi / 2 if end == 0 else pi / 2)
        u = -1 if end == 0 else 1
        flank.panel(
            [(u * 1.49, 72.7), (u * 5.73, 72.7), (u * 5.73, h + 0.93), (u * 1.49, h + 0.93)],
            -1.59,
            -0.015,
            WALL,
        )
        flank.panel(
            [(0, h - 0.061), (u * 7, h - 0.061), (u * 3.5, peak + 0.03)], -0.481, 0.085, WALL
        )
        flank.light(u * 3.5, 1.04, 75.32, 81.18, lights=2)
    for x, y, off in ((0, 0, 0), (0, 7, pi)):
        g = Face(b, x, y, off)
        length = 21 if not off else -21
        g.panel([(0, 82.34), (length, 84.39), (length, 84.796), (0, 82.746)], -0.36, 0.31)
        g.panel([(0, 82.63), (length, 84.68), (length, 84.887), (0, 82.837)], -0.33, 0.339, LEAD)
    f.panel([(0, 86.19), (21, 87.39), (21, 87.74), (0, 86.54)], -3.72, -3.28, SLATE)
    b.place(col, *gallery.location[:2], gallery.rotation_euler.z)
    replace_proxy_panels("EastGothicWing", 5)
    wing = bpy.data.objects["STR_EastGothicWing"]
    # At u=1471, the reference eave and ridge are v=168 and v=153.
    # Raising only the oblique east range keeps the cross gable apex
    # at (1426,131) and leaves the original junction footprint intact.
    for v in wing.data.vertices:
        if abs(v.co.z - 84.5) < 0.001:
            v.co.z = 89.56
        elif abs(v.co.z - 92.5) < 0.001:
            v.co.z = 95.04
    wing.data.update()
    b = Block("STUDY_Skyline_EastRange")
    f = Face(b, 0.0, 13.0)
    for i in range(5):
        x = 100.4 + i * 3.8
        f.light(x, 2.23, 83.43, 88.59, lights=2, trim=0.195)
        for side in (-1, 1):
            f.hood(x + side * 0.548, 0.938, 86.44, 0.961, 0.094, 0.024, 0.245)
        f.light(x, 1.63, 76.12, 82.51, lights=2)
        f.box(x - 1.85, 0.45, 66.0, 89.0, -0.12, 0.47)
        f.box(x - 1.85, 0.66, 88.71, 89.28, -0.12, 0.615)
    for z in (75.54, 82.91, 89.26):
        f.box(108.6, 20.8, z, z + 0.32, -0.18, 0.29)
    f.box(108.6, 20.86, 89.46, 89.69, -0.16, 0.418, LEAD)
    f.box(108.6, 20.86, 94.85, 95.21, -7.194, -6.82, SLATE)
    f = Face(b, 94.13, 12.4)
    # Carry stone to the gable peak over the short end of the old roof
    # prism. The projecting lancets above the string must sit on masonry.
    f.box(0, 8.5, 64, 86.362, -0.172, 0.329, WALL)
    f.panel([(-4.25, 86.35), (4.25, 86.35), (0, 97.05)], -0.19, 0.33, WALL)
    for s in (-1, 1):
        f.panel([(s * 4.25, 86.29), (0, 96.94), (0, 97.34), (s * 4.57, 86.35)], -0.312, 0.53)
    for x in (-2.0, 0.0, 2.0):
        f.light(x, 1.39, 80.1, 87.76, lights=2, depth=0.334)
    for x in (-0.869, 0.869):
        f.light(x, 1.013, 88.31, 90.46, depth=0.341)
    f.light(0.0, 0.87, 91.51, 93.61, depth=0.34)
    f.box(0.0, 8.88, 87.86, 88.081, -0.18, 0.624)
    for x in (-4.0, 4.0):
        f.box(x, 0.82, 72.4, 88.32, -0.26, 0.43)
        b.add_cylinder(94.13 + x, 12.4, 88.3, 89.64, 0.632, 0.53, 4, pi / 4, TRIM)
        b.add_cylinder(94.13 + x, 12.4, 89.61, 92.76, 0.68, 0, 4, pi / 4, TRIM)
    # Twin projecting stacks visible at (1439,131) and (1459,138).
    for x, y, top in ((96.18, 18, 97.3), (99.41, 17.17, 95.92)):
        b.add_box(x - 0.45, x + 0.45, y - 0.46, y + 0.46, 90, top, WALL)
        b.add_box(x - 0.54, x + 0.54, y - 0.55, y + 0.55, top - 0.12, top + 0.205, TRIM)
        b.add_cylinder(x, y, top + 0.14, top + 0.85, 0.563, 0.331, 4, pi / 4, TRIM)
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
    # The bell mouth should hang clear of the sill. Lift the original
    # casting on its yoke and form sound bow, moulding rings and clapper.
    tower = bpy.data.objects["STR_ClockBellTower"].data
    bell = {
        i
        for p in tower.polygons
        if tower.materials[p.material_index].name == LEAD
        for i in p.vertices
    }
    for v in tower.vertices:
        if v.index in bell or (114.59 < v.co.z < 115.41 and abs(v.co.y - 16) < 0.4):
            v.co.z = 112.42 + 0.736 * (v.co.z - 110.2)
    tower.update()
    for lo, hi, ra, rb in (
        (-0.19, 0.06, 1.82, 1.84),
        (0.06, 0.29, 1.84, 1.61),
        (0.29, 0.69, 1.61, 1.456),
        (0.74, 0.82, 1.495, 1.478),
        (2.16, 2.28, 1.032, 1.016),
        (2.39, 2.47, 0.961, 0.896),
        (-0.96, -0.14, 0.082, 0.146),
        (-1.19, -0.87, 0.19, 0.304),
        (-1.39, -1.19, 0.105, 0.213),
    ):
        b.add_cylinder(65, 16, 112.42 + lo, 112.42 + hi, ra, rb, 32, mat=LEAD)
    for x in (61.42, 68.58):
        b.add_box(x - 0.203, x + 0.203, 15.69, 16.31, 115.63, 117.26, LEAD)
    for f in radial(b, 65, 16, 4.88, 4):
        for side in (-1, 1):
            f.box(side * 4.33, 0.44, 90.39, 117.31, -0.13, 0.211)
            f.box(side * 4.33, 0.61, 106.44, 107.29, -0.17, 0.418)
            for j in range(9):
                f.box(side * 3.293, 0.161, 107.53 + j * 0.637, 107.92 + j * 0.637, -0.057, 0.325)
        f.hood(0, 6.381, 113.5, 3.799, 0.125, -0.054, 0.481)
    for i in range(60):
        a = i * tau / 60
        clock.panel(
            [
                (r * sin(a + d), 103 + r * cos(a + d))
                for r, d in ((1.393, -0.015), (1.604, -0.015), (1.604, 0.015), (1.393, 0.015))
            ],
            0.012,
            0.066,
            LEAD,
        )
    b.place(col)


def east_lanterns(col):
    """Stack a distinct glazed lantern below each short slate cap."""
    b = Block("STUDY_Skyline_EastLanterns")
    replace_proxy_panels("EastConicalTower", 6)
    replace_proxy_panels("EastSpireTower", 8)
    # On the Y=20 plane the cone eave is Z=100.3 (u1392,v122) and the
    # spire eave is Z=107.3 (u1577,v80). Narrow the crowns above the
    # original foundations. Ring radii include the vertical projection
    # of their octagonal faces, so glazed openings meet the actual shaft.
    for name, x, y, radius, old, new, apex, sides, taper in (
        ("BellTowerTurret", 59.3, 10, 3, 91.2, 91.2, 99.1, 20, 0.98),
        ("EastConicalTower", 88.55, 20, 4, 96.2, 100.0, 107.5, 24, 0.783),
        ("EastSpireTower", 120.8, 20, 4.6, 100.4, 107.07, 115, 8, 0.749),
    ):
        mesh = bpy.data.objects["STR_" + name]
        cx = x - mesh.location.x
        # Taper over the shaft height, measured from its own foot. Using
        # absolute elevation here buries the lanterns in the upper courses.
        is_spire = sides == 8
        foot = 58 if sides == 20 else 64
        shoulder = old - (6.4 if is_spire else 0.2)
        for v in mesh.data.vertices:
            if v.co.z <= foot or v.co.z >= apex - 0.01:
                continue
            k = 1 + (taper - 1) * min(1, (v.co.z - foot) / (shoulder - foot))
            v.co.x = cx + k * (v.co.x - cx)
            v.co.y = y + k * (v.co.y - y)
            v.co.z += new - old
        mesh.data.update()
        shaft_eave = new - 6 if is_spire else new
        # Register each sill to its own section of the tapered shaft.
        # A single eave radius buried the lower two rows inside the stone.
        top = shaft_eave - (0.4 if is_spire else 0.2)
        crown = {8: 4.4, 20: 2.9, 24: 3.85}[sides] * taper
        slope = (radius - crown) / (top - foot)
        r = crown * (cos(pi / 8) if is_spire else 1)
        for lo, hi, width, trim, count in (
            (4.83, 1.47, 0.791, 0.138, 8),
            (10.63, 8.03, 0.493, 0.106, 8),
            (16.73, 13.97, 0.464, 0.129, 4),
        ):
            sill = shaft_eave - lo
            rise = shaft_eave - hi
            for j, f in enumerate(radial(b, x, y, 0, count)):
                apothem = (
                    cos(pi / 8)
                    if is_spire
                    else cos(pi / 20)
                    if sides == 20 and count == 8 and j % 2
                    else 1
                )
                depth = (crown + slope * (top - (sill + rise) / 2)) * apothem + 0.014
                f.light(0, width, sill, rise, trim=trim, depth=depth)
        for level in (shaft_eave - 6.116, shaft_eave - 1.11):
            b.add_cylinder(
                x,
                y,
                level,
                level + 0.217,
                crown + slope * (top - level) + 0.163,
                segments=sides,
                phase_rad=pi / 8 if is_spire else 0,
                mat=TRIM,
            )
        corbels(b, x, y, r, shaft_eave - 0.28, 23, 0.427)
        if is_spire:
            for f in radial(b, x, y, 3.58 * taper, 8):
                f.light(0, 0.893, 101.38, 105.79, trim=0.151)
                f.hood(0, 1.438, 105.18, 2.588, 0.161, -0.128, 0.299)
                f.box(1.01, 0.183, 101.21, 106.82, -0.153, 0.278)
                xx, yy, _ = f.point(1.024, 0.163, 0)
                b.add_cylinder(xx, yy, 106.69, 108.217, 0.244, 0.029, 6, mat=TRIM)
        elif sides == 24:
            for f in radial(b, x, y, r, 8, 0.5):
                f.box(0, 0.269, 94.02, 99.12, -0.238, 0.298)
                f.box(0, 0.381, 98.44, 99.18, -0.243, 0.341)
        base_radius = {8: 4.15, 20: 3.2, 24: 4.2}[sides] * taper
        lead_spire(
            b,
            x,
            y,
            apex,
            new - 0.2,
            base_radius,
            sides if sides == 8 else sides // 2,
            pi / 8 if is_spire else 0,
        )
    b.place(col)


def build(collection):
    for fn in (
        round_tower,
        bridge,
        tall_tower,
        west_connector,
        eastern_galleries,
        clock_and_spires,
        east_lanterns,
    ):
        fn(collection)
