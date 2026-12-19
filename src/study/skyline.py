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
    """Dress the promoted U1-U4 STR_RoundGrandTower shell without duplicating masonry."""
    from rear.geometry import skyline as rear_sky

    tmp = Block("_tmp_drum_shell")
    b = Block("STUDY_Skyline_RoundTower")
    rear_sky._drum(tmp, b)
    tmp.bm.free()
    b.place(col)


def bridge(col):
    """Dress the promoted U1-U4 STR_SkybridgeArch and stepped curtain without duplicating shells."""
    from greybox import promoted_layout as pl
    from rear.geometry import skyline as rear_sky

    tmp = Block("_tmp_bridge_shell")
    b = Block("STUDY_Skyline_Bridge")
    rear_sky._bridge(tmp, b)
    tmp.bm.free()
    b.place(col, *pl.UPPER_DRUM, pl.UPPER_ANGLE)

    # Dressings only on the promoted 5-bay stepped curtain & turret pair (shells live in STR_SkybridgeArch).
    c = Block("STUDY_Skyline_Curtain")
    for j in range(pl.UPPER_CURTAIN_BAYS):
        x = pl.UPPER_CURTAIN_X0 + j * pl.UPPER_CURTAIN_BAY_W
        z = pl.UPPER_CURTAIN_Z0 + j * pl.UPPER_CURTAIN_STEP
        for y in pl.UPPER_CURTAIN_Y:
            c.add_box(x, x + pl.UPPER_CURTAIN_BAY_W, y - 0.14, y + 0.14, z - 0.41, z - 0.18, TRIM)
            c.add_box(x, x + pl.UPPER_CURTAIN_BAY_W, y - 0.22, y + 0.22, z - 0.18, z + 0.06, TRIM)
            for k in range(3):
                u = x + (k + 0.5) * pl.UPPER_CURTAIN_BAY_W / 3
                c.add_box(u - 0.28, u + 0.28, y - 0.09, y + 0.09, z + 0.05, z + 0.59, WALL)
                c.add_box(u - 0.33, u + 0.33, y - 0.14, y + 0.14, z + 0.58, z + 0.73, TRIM)
        Face(c, 0, pl.UPPER_CURTAIN_Y[0]).light(x + 1.7, 0.32, z - 5.5, z - 3.68, trim=0.11)
    for tx, ty, eave, peak, radius in pl.UPPER_CURTAIN_TURRETS:
        c.add_cylinder(tx, ty, eave - 0.144, eave + 0.058, radius * 1.06, radius * 1.24, 8, pi / 8, TRIM)
        c.add_cylinder(tx, ty, peak - 0.61, peak, 0.068, 0.0, 8, pi / 8, LEAD)
        for f in radial(c, tx, ty, radius * 0.92, 8):
            f.light(0, radius * 0.31, 85.11, eave - 0.22, trim=0.061)
    c.place(col)


def tall_tower(col):
    """Dress the promoted U1-U4 STR_TallGrandTower shell without re-tapering or duplicating."""
    from greybox import promoted_layout as pl
    from rear.geometry import skyline as rear_sky

    tmp = Block("_tmp_shaft_shell")
    b = Block("STUDY_Skyline_ButtressedTower")
    rear_sky._shaft(tmp, b)
    tmp.bm.free()
    b.place(col, *pl.UPPER_DRUM, pl.UPPER_ANGLE)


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
    # Dress the promoted W2 1:1 STR_EastGothicWing shell (main hall + stepped connecting gallery).
    from greybox import promoted_layout as pl
    from rear.approach import wing as rear_wing

    tmp_wing = Block("_tmp_east_wing_shell")
    eb = Block("STUDY_Skyline_EastRange")
    rear_wing._build_wing_and_connecting_gallery(tmp_wing, eb)
    tmp_wing.bm.free()
    eb.place(col, *pl.EAST_WING_XY, pl.EAST_WING_YAW_RAD)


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
    """Dress BellTowerTurret and the promoted W2 1:1 EastConicalTower & EastSpireTower shells."""
    from rear.approach import wing as rear_wing

    b = Block("STUDY_Skyline_EastLanterns")
    # 1. BellTowerTurret (unchanged)
    name, x, y, radius, old, new, apex, sides, taper = (
        "BellTowerTurret", 59.3, 10, 3, 91.2, 91.2, 99.1, 20, 0.98
    )
    mesh = bpy.data.objects["STR_" + name]
    cx = x - mesh.location.x
    foot = 58
    shoulder = old - 0.2
    for v in mesh.data.vertices:
        if v.co.z <= foot or v.co.z >= apex - 0.01:
            continue
        k = 1 + (taper - 1) * min(1, (v.co.z - foot) / (shoulder - foot))
        v.co.x = cx + k * (v.co.x - cx)
        v.co.y = y + k * (v.co.y - y)
        v.co.z += new - old
    mesh.data.update()
    shaft_eave = new
    top = shaft_eave - 0.2
    crown = 2.9 * taper
    slope = (radius - crown) / (top - foot)
    for lo, hi, width, trim, count in (
        (4.83, 1.47, 0.791, 0.138, 8),
        (10.63, 8.03, 0.493, 0.106, 8),
        (16.73, 13.97, 0.464, 0.129, 4),
    ):
        sill = shaft_eave - lo
        rise = shaft_eave - hi
        for j, f in enumerate(radial(b, x, y, 0, count)):
            apothem = cos(pi / 20) if count == 8 and j % 2 else 1
            depth = (crown + slope * (top - (sill + rise) / 2)) * apothem + 0.014
            f.light(0, width, sill, rise, trim=trim, depth=depth)
    for level in (shaft_eave - 6.116, shaft_eave - 1.11):
        b.add_cylinder(
            x, y, level, level + 0.217, crown + slope * (top - level) + 0.163,
            segments=sides, phase_rad=0, mat=TRIM,
        )
    corbels(b, x, y, crown, shaft_eave - 0.28, 23, 0.427)
    lead_spire(b, x, y, apex, new - 0.2, 3.2 * taper, sides // 2, 0)

    # 2. Promoted W2 1:1 EastConicalTower & EastSpireTower dressings (shells live in greybox)
    tmp_con = Block("_tmp_east_con")
    rear_wing._build_conical_tower(tmp_con, b)
    tmp_con.bm.free()
    tmp_spi = Block("_tmp_east_spi")
    rear_wing._build_spire_tower(tmp_spi, b)
    tmp_spi.bm.free()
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
