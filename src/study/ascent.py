"""Below-plate ascent. Clothe the existing stair, rock slope and ring of scale markers."""

import json
import math
from pathlib import Path
from random import Random

import bmesh
import bpy
from mathutils import Vector
import numpy as np

from greybox.terrain_and_ascent import _arch_profile_pts
from study.hall import lantern_glass
from study.masonry import Block, Face, TRIM, WALL, LEAD, SLATE, radial, corbels

ROOT = Path(__file__).resolve().parents[2]


def finial(b, x, y, z, scale=1.0):
    """Turned finial with a cavetto foot, two astragals and a pointed boss."""
    profile = [
        (0, 0.345),
        (0.071, 0.345),
        (0.153, 0.236),
        (0.163, 0.205),
        (0.204, 0.205),
        (0.236, 0.146),
        (0.259, 0.125),
        (0.307, 0.124),
        (0.333, 0.182),
        (0.371, 0.182),
        (0.398, 0.15),
        (0.451, 0.214),
        (0.534, 0.238),
        (0.584, 0.235),
        (0.64, 0.218),
        (0.697, 0.174),
        (0.754, 0.094),
        (0.865, 0.012),
    ]
    b.loft_chain(
        [
            [
                (x + r * scale * math.cos(a), y + r * scale * math.sin(a), z + h * scale)
                for a in (k * math.pi / 8 for k in range(16))
            ]
            for h, r in profile
        ],
        TRIM,
    )


def coping(b, start, end, width=0.46, spacing=1.13):
    """Separate weathered coping stones with chamfered shoulders and a drip."""
    x, y, z = start
    xx, yy, zz = end
    count = max(1, round(math.dist(start, end) / spacing))
    a = math.atan2(yy - y, xx - x)
    nx, ny = -math.sin(a), math.cos(a)
    w = width / 2
    profile = [
        (-w + 0.027, 0),
        (w - 0.027, 0),
        (w, 0.027),
        (w, 0.082),
        (w - 0.063, 0.146),
        (0.054, 0.17),
        (-0.054, 0.17),
        (-w + 0.063, 0.146),
        (-w, 0.082),
        (-w, 0.027),
    ]
    for k in range(count):
        # Tiny offsets between adjacent weatherings let the joints read
        # in raking light, with solid masonry under the entire run.
        rings = []
        for t in ((k + 0.004) / count, (k + 1 - 0.004) / count):
            rings.append(
                [
                    (x + t * (xx - x) + nx * d, y + t * (yy - y) + ny * d, z + t * (zz - z) + h)
                    for d, h in profile
                ]
            )
        b.loft_chain(rings, TRIM)


def pier(b, x, y, z, scale=0.82):
    b.add_box(x - 0.242, x + 0.242, y - 0.242, y + 0.242, z - 0.36, z + 0.96, WALL)
    for lo, hi, w, ww in (
        (-0.074, 0.134, 0.289, 0.289),
        (0.133, 0.217, 0.289, 0.243),
        (0.839, 0.904, 0.246, 0.278),
        (0.9, 0.963, 0.277, 0.277),
        (0.962, 0.983, 0.302, 0.324),
        (0.982, 1.048, 0.324, 0.324),
        (1.047, 1.126, 0.324, 0.236),
    ):
        b.add_cylinder(
            x, y, z + lo, z + hi, w * math.sqrt(2), ww * math.sqrt(2), 4, math.pi / 4, TRIM
        )
    finial(b, x, y, z + 1.123, scale)


def steps(col, stair):
    """Preserve the sixty risers, both offset landings and the lawn openings."""
    b = Block("STUDY_Ascent_StairDressing")
    params = stair["architectural_features"]
    flights = params["flights"]
    z = stair["base_z"]
    stone = "MAT_Greybox_Paving"
    for i, (count, y0, x0) in enumerate(flights):
        # The first flight goes straight, *then* offsets behind the hedge.
        # Attaching the cap to the following flight left it 900 mm adrift.
        x1 = x0 if not i else flights[i + 1][2] if i + 1 < len(flights) else params["arrival_xy"][0]
        tread = params["upper_tread_m" if i else "tread_depth_m"]
        y1 = y0 + count * tread
        rise = count * stair["eave_z"] / params["riser_count"]
        ext = params["east_extension_by_flight_m"][i]
        # The shallow 8 mm nose keeps at least 312 mm of the first
        # flight exposed and leaves the stair capsule clear.
        for k in range(count):
            x = x0 + (x1 - x0) * k / count
            y = y0 + k * tread
            h = z + rise * (k + 1) / count
            profile = [
                (0.026, -0.086),
                (-0.002, -0.086),
                (-0.008, -0.078),
                (-0.008, -0.012),
                (-0.003, -0.003),
                (0.026, -0.003),
            ]
            b.loft_chain(
                [[(u, y + v, h + w) for v, w in profile] for u in (x - 1.494, x + 1.494 + ext)],
                TRIM,
            )
        for side in (-1, 1):
            dx = side * 1.68 + (ext if side > 0 else 0)
            a = (x0 + dx, y0, z + 0.696)
            c = (x1 + dx, y1, z + rise + 0.696)
            coping(b, a, c)
            if i != 2:
                pier(b, x0 + dx, y0, z, 0.641 if i == 0 else 0.772)
            pier(b, x1 + dx, y1, z + rise)
            if i + 1 < len(flights):
                _, yn, xn = flights[i + 1]
                next_ext = params["east_extension_by_flight_m"][i + 1] if side > 0 else 0
                xn += side * 1.68 + next_ext
                xx = x1 + dx
                # Bridge the offset with a splayed cheek. Its cap stays
                # continuous around each landing, above stone all the way.
                b.loft_chain(
                    [
                        [
                            (x + d, y, z + rise + h)
                            for d, h in (
                                (-0.179, -0.412),
                                (0.179, -0.412),
                                (0.179, 0.71),
                                (-0.179, 0.71),
                            )
                        ]
                        for x, y in ((xx, y1), (xn, yn))
                    ],
                    WALL,
                )
                coping(b, c, (xn, yn, z + rise + 0.696))
        z += rise
    for x, y in [(-14.75, -123.7), (-11.25, -123.7), (-22.8, -160.7), (-26.1, -160.7)]:
        finial(b, x, y, 1.64)
    # At the side stair the existing seven risers end in grass. The short
    # second flight visible at (595,710) continues to the surveyed bank.
    for k in range(14):
        y = -120.16 + 0.32 * k
        h = 1.3 + (k + 1) * 0.18
        b.add_box(-14.4, -11.6, y, y + 0.324, h - 0.811, h, stone)
        b.add_box(-14.381, -11.619, y - 0.012, y + 0.039, h - 0.076, h - 0.003, TRIM)
    for x in (-14.6, -11.4):
        b.loft_chain(
            [
                [
                    (x + d, y, z + h)
                    for d, h in ((-0.195, -0.66), (0.195, -0.66), (0.195, 0.464), (-0.195, 0.464))
                ]
                for y, z in ((-120.24, 1.3), (-115.63, 3.82))
            ],
            WALL,
        )
        coping(b, (x, -123.29, 1.724), (x, -120.22, 1.724))
        coping(b, (x, -120.22, 1.724), (x, -115.63, 4.244))
        finial(b, x, -115.75, 4.303, 0.507)
    # The north picking line v=747 is slightly above the measured
    # retaining wall. Keep the actual lawn datum at zero metres.
    for left, right in ((-22.5, -14.4), (-11.6, 15.4), (18.6, 25.5)):
        coping(b, (left, -123.675, 1.398), (right, -123.675, 1.398), 0.869, 1.26)
        b.add_box(left, right, -124.062, -123.911, 0.093, 0.247, TRIM)
    for x in (-22.825, 25.825):
        coping(b, (x, -163.65, 1.398), (x, -123.35, 1.398), 0.861, 1.26)
    coping(b, (-38, -160.675, 1.398), (-23.15, -160.675, 1.398), 0.861, 1.214)
    b.place(col)


def gatehouse(b):
    """The steep upper gate is entered from the west and left to the north."""
    # At the south wall (Y=-79) the front gable peak at u1246,v353
    # gives Z=35.89. Lower the crest only, lift the spreading eaves, and
    # keep all portal geometry and the reservation below Z=29 untouched.
    for label in ("STR_HillsideGatehouse", "STR_HillsideGatehouse_Roof"):
        mesh = bpy.data.objects[label].data
        for v in mesh.vertices:
            x, y, z = v.co
            if label.endswith("_Roof"):
                v.co.z = 6.18 + (z - 4.95) * 0.63
            elif z >= 4.99 and abs(y) > 2.99 and abs(x) <= 5.51:
                edge = 5 + 8.2 * (1 - abs(x - 1.7) / (7.2 if x < 1.7 else 3.8))
                if y < 0 and z >= edge - 0.05:
                    v.co.z = 6.24 + 0.63 * (z - 5)
                elif y > 0 and z >= max(7.6, edge) - 0.05:
                    # Remove the square north shoulder that protruded
                    # through the new slate slope above the west portal.
                    v.co.z = 6.24 + 0.63 * (edge - 5)
        mesh.update()
    f = Face(b, 35, -79)
    # The north wall only has vertices above its offset portal. Carry
    # the ridge over to the actual apex of the asymmetric roof.
    f.panel([(-1.261, 32.954), (1.7, 35.534), (3.446, 32.954)], -10.024, -8.001, WALL)
    # Return walls seat both pitches. Lead eaves and a lantern slit under
    # the hood break up the large west return without closing its passage.
    for side in (-1, 1):
        x = 35 + side * 4.497
        b.add_box(x - 1.004, x + 1.004, -77.011, -70.988, 28.497, 30.473, WALL)
        side_face = Face(b, 35 + 5.5 * side, -74, side * math.pi / 2)
        side_face.box(0, 9.78, 29.856, 30.211, -0.479, 0.396)
        side_face.box(0, 9.91, 30.197, 30.548, -0.326, 0.471, LEAD)
        for k in range(-7, 8):
            side_face.box(k * 0.621, 0.236, 29.324, 29.967, -0.127, 0.273)
        for y in (-78.216, -69.86):
            b.add_cylinder(35 + side * 5.541, y, 23.658, 30.286, 0.088, segments=10, mat=LEAD)
            b.add_cylinder(35 + side * 5.541, y, 23.561, 23.801, 0.157, 0.104, 10, mat=LEAD)
            for h in (24.93, 27.11, 29.23):
                b.add_cylinder(35 + side * 5.541, y, h, h + 0.08, 0.125, segments=10, mat=LEAD)
            b.add_cylinder(35 + side * 5.541, y, 29.71, 30.11, 0.121, 0.248, 8, mat=LEAD)
    # Carry the eave west over the approach as in the oblique left pitch.
    f.panel(
        [(-6.784, 29.84), (-4.994, 30.623), (-4.994, 30.99), (-6.784, 30.16)], -9.69, 0.22, SLATE
    )
    f.box(-6.727, 0.173, 29.81, 30.166, -9.75, 0.26, LEAD)
    for end in (-5.5, 5.5):
        sign = math.copysign(1, end)
        f.panel([(end, 30.19), (1.7, 35.38), (1.7, 35.925), (end + 0.29 * sign, 30.49)], -0.6, 0.19)
        f.panel(
            [(end, 30.19), (1.7, 35.38), (1.7, 35.925), (end + 0.29 * sign, 30.49)], -10.176, -9.615
        )
    # Dressed returns and a recessed arch soffit on the three approaches.
    f.hood(0.0, 4.2, 27.4, 2.2, 0.399, -0.05, 0.36)
    f.hood(0.0, 4.74, 27.4, 2.47, 0.17, -0.06, 0.51)
    f.hood(0, 4.233, 27.4, 2.243, 0.078, 0.33, 0.469)
    for sign in (-1, 1):
        f.box(2.31 * sign, 0.36, 24, 27.43, -0.015, 0.38)
        f.box(2.31 * sign, 0.51, 27.22, 27.46, -0.045, 0.52)
        f.box(2.337 * sign, 0.44, 24, 24.43, -0.063, 0.516)
        f.box(2.337 * sign, 0.418, 24.41, 24.55, -0.073, 0.478)
        for x in (2.198, 2.415):
            b.add_cylinder(35 + sign * x, -79.37, 24.447, 27.226, 0.099, segments=10, mat=TRIM)
        f.light(3.82 * sign, 0.462, 26, 28.83, trim=0.116)
        f.light(1.417 * sign + 0.679, 0.548, 30.426, 32.27, trim=0.127)
        f.box(5.1 * sign, 0.79, 17, 30.42, -0.13, 0.52)
        f.box(5.105 * sign, 1, 30.35, 30.69, -0.18, 0.64)
        finial(b, 35 + 5.1 * sign, -79.175, 30.666, 0.627)
    f.light(1.68, 0.45, 33.11, 34.29)
    f.box(0.48, 5.68, 32.546, 32.827, -0.13, 0.317)
    for i in range(-4, 6):
        f.box(0.44 + i * 0.502, 0.206, 32.247, 32.65, -0.226, 0.217)
    for face in (Face(b, 33.5, -71), Face(b, 33.5, -69, math.pi)):
        face.hood(0, 4.6, 29, 2.2, 0.283, -0.151, 0.215)
        face.hood(0, 5.12, 29, 2.477, 0.127, -0.138, 0.309)
        for side in (-1, 1):
            face.box(side * 2.47, 0.291, 24.1, 29.1, -0.19, 0.193)
            face.box(side * 2.5, 0.411, 28.796, 29.087, -0.224, 0.308)
    for k in range(13):
        y = -78.81 + k * 0.746
        b.add_box(36.52, 36.88, y, y + 0.741, 35.451, 35.798, SLATE)


def bracket_lamp(col, x, y, z, angle):
    """Small hexagonal lamp supported from a forged, curved wall bracket."""
    b = Block("STUDY_Ascent_PassageLamp")
    f = Face(b)
    f.box(0, 0.18, -0.684, -0.106, -0.059, 0.045, LEAD)
    for h in (-0.584, -0.185):
        f.box(0, 0.207, h - 0.029, h + 0.029, -0.031, 0.064, LEAD)
    f.box(0, 0.063, -0.306, -0.252, 0.029, 0.491, LEAD)
    rings = []
    for i in range(11):
        a = i * math.pi / 20
        rings.append(
            [
                f.point(u, 0.451 - r * math.cos(a), -0.644 + r * math.sin(a))
                for u, r in ((-0.025, 0.347), (0.025, 0.347), (0.025, 0.389), (-0.025, 0.389))
            ]
        )
    b.loft_chain(rings, LEAD)
    for low, high, r, r2 in (
        (-0.398, -0.339, 0.017, 0.059),
        (-0.34, -0.269, 0.059, 0.049),
        (-0.278, -0.187, 0.064, 0.163),
        (-0.194, -0.154, 0.168, 0.163),
        (0.152, 0.198, 0.207, 0.209),
        (0.19, 0.314, 0.208, 0.06),
        (0.309, 0.34, 0.068, 0.068),
        (0.334, 0.432, 0.048, 0.012),
    ):
        b.add_cylinder(0, -0.444, low, high, r, r2, 6, math.pi / 6, LEAD)
    b.add_cylinder(0, -0.444, -0.169, 0.169, 0.147, 0.182, 6, math.pi / 6, lantern_glass().name)
    for post in radial(b, 0, -0.444, 0, 6):
        b.loft_chain(
            [
                [
                    post.point(u, r + d, z)
                    for u, d in ((-0.012, -0.011), (0.012, -0.011), (0.012, 0.014), (-0.012, 0.014))
                ]
                for r, z in ((0.148, -0.176), (0.183, 0.172))
            ],
            LEAD,
        )
    b.place(col, x, y, angle).location.z += z
    # One small warm emitter at the centre of the lantern. The wider
    # radius represents the glowing panes and keeps the bracket in shadow.
    bulb = bpy.data.lights.new("Passage lantern", type="POINT")
    bulb.color = (1.0, 0.465, 0.138)
    bulb.energy, bulb.shadow_soft_size = 32, 0.177
    source = bpy.data.objects.new(bulb.name, bulb)
    source.location = (x + 0.444 * math.sin(angle), y - 0.444 * math.cos(angle), z)
    col.objects.link(source)


def arch_blocks(face, width, spring, rise, band, depth, parts=8):
    """Individual projecting wedges following the two-centred entrance."""
    inner = _arch_profile_pts(-width / 2, width / 2, spring, spring + rise, parts)
    outer = _arch_profile_pts(
        -width / 2 - band, width / 2 + band, spring, spring + rise + band, parts
    )
    for i in range(2 * parts):
        points = []
        for a, c in ((inner[i], inner[i + 1]), (outer[i + 1], outer[i])):
            points.extend(
                [(x + (u - x) * 0.018, z + (v - z) * 0.018) for (x, z), (u, v) in ((a, c), (c, a))]
            )
        face.panel(points, depth - 0.144, depth + (0.074 if i in (parts - 1, parts) else 0.028))


def ramp_wall(b, points, width=0.463, drop=2.17):
    """Raked parapet with a stone water table on both sides."""
    for (x, y, z), (u, v, w) in zip(points, points[1:]):
        f = Face(b, x, y, math.atan2(v - y, u - x))
        n = math.hypot(u - x, v - y)
        for lo, hi, d, m in (
            (-drop, 0, width / 2, WALL),
            (-0.238, -0.124, width / 2 + 0.045, TRIM),
        ):
            f.panel(
                [(-0.023, z + lo), (n + 0.023, w + lo), (n + 0.023, w + hi), (-0.023, z + hi)],
                -d,
                d,
                m,
            )
        coping(b, (x, y, z - 0.026), (u, v, w - 0.026), width + 0.124)


def landings(col):
    """Join the blind arcade to its terraces, then dress both ramp edges."""
    b = Block("STUDY_Ascent_TerraceReturns")
    # The west walls formerly ended abruptly in mid air alongside WP04.
    # Return the upper one to the watch drum, leaving WP05 to its south.
    ramp_wall(
        b,
        [(-11.84, -73.4, 32.35), (-9.342, -73.518, 31.821), (-6.41, -73.126, 30.433)],
        1.347,
        10.9,
    )
    ramp_wall(
        b,
        [(-8.823, -79.012, 27.5), (-7.754, -79.239, 26.34), (-5.248, -79.252, 24.02)],
        1.279,
        9.47,
    )
    # Low parapet on the outer edge of the lower hairpin. The broad
    # platform and side of the grand stair share the first newel.
    ramp_wall(
        b,
        [
            (16.52, -94, 12.024),
            (15.203, -94.482, 12.84),
            (2.547, -86.842, 18.416),
            (-4.922, -79.328, 23.861),
            (-5.248, -79.252, 24.02),
        ],
        0.445,
        4.286,
    )
    for x, y, z in (
        (15.203, -94.482, 12.84),
        (2.547, -86.842, 18.416),
        (-5.248, -79.252, 24.02),
        (-8.823, -79.012, 27.5),
        (-9.342, -73.518, 31.821),
    ):
        b.add_box(x - 0.349, x + 0.349, y - 0.349, y + 0.349, z - 4.96, z + 0.146, WALL)
        b.add_box(x - 0.394, x + 0.394, y - 0.394, y + 0.394, z + 0.117, z + 0.284, TRIM)
        b.add_cylinder(x, y, z + 0.273, z + 0.427, 0.548, 0.314, 4, math.pi / 4, TRIM)
    # Inside of the dogleg: an inset kerb against the slope and the pier.
    ramp_wall(
        b,
        [
            (20.49, -94.05, 12.049),
            (20.31, -92.186, 12.116),
            (19.13, -91.767, 11.946),
            (5.296, -83.163, 17.646),
            (3.915, -81.204, 18.404),
        ],
        0.376,
        1.266,
    )
    # Articulate the exposed end of the retaining arcade. The west
    # return stays within the deep face rather than crowding the turn.
    f = Face(b, 1.3, -79.86, -math.pi / 2)
    b.add_box(1.322, 3.972, -81.103, -80.041, 13.18, 20.836, WALL)
    b.add_box(1.301, 4.025, -81.156, -80.524, 20.803, 21.017, TRIM)
    for u in (-0.986, 0.901):
        f.box(u, 0.227, 13.21, 26.22, -0.179, 0.074)
        f.box(u, 0.307, 21.476, 21.678, -0.164, 0.139)
    f.box(0, 2.52, 25.583, 25.811, -0.173, 0.128)
    f.light(0, 0.386, 23.24, 24.817, trim=0.112)
    f = Face(b, 11.7, -78.65, math.pi)
    f.box(5.2, 10.41, 25.63, 26.439, -0.945, 0.001, WALL)
    f.box(5.2, 10.52, 25.609, 25.802, -0.187, 0.12)
    for i in range(5):
        u = i * 2.599
        f.box(u, 0.282, 22, 25.781, -0.214, 0.193)
        f.box(u, 0.342, 25.281, 25.573, -0.173, 0.272)
    b.add_box(1.285, 11.721, -80.326, -79.532, 25.613, 26.517, WALL)
    coping(b, (1.276, -79.424, 26.498), (11.717, -79.424, 26.498), 1.773, 1.25)
    b.add_box(1.219, 1.543, -81.284, -78.487, 25.795, 26.514, TRIM)
    # Low sloping protection on the approach against the south drop.
    ramp_wall(
        b,
        [(11.661, -79.703, 24.468), (19.88, -79.761, 24.49), (29.55, -77.692, 24.947)],
        0.444,
        2.76,
    )
    ramp_wall(
        b,
        [(18.62, -75.568, 23.638), (20.094, -75.671, 23.716), (29.481, -72.58, 24.248)],
        0.411,
        1.992,
    )
    # The last exposed cut above the gate follows the slopes of the
    # surveyed route. Resume the original parapet after the turn.
    for sign in (-1, 1):
        ramp_wall(
            b,
            [
                (33.067 + sign * 2.309, -69.568, 27.442),
                (28.971 + sign * 2.091, -55.334 + sign * 0.647, 35.22),
                (28.601 + sign * 2.81, -54.612, 35.571),
            ],
            0.337,
            5.044,
        )
    for a, c, first, stop in [
        ((28, -52, 36), (4, -24, 48.5), 3.0, 1.0),
        ((4, -24, 48.5), (-6.5, 3.5, 60.6), 1.0, 5.0),
    ]:
        x, y, z = a
        u, v, w = c
        n = math.hypot(u - x, v - y)

        def point(s):
            return (
                x + ((u - x) * s - 2.55 * (v - y)) / n,
                y + ((v - y) * s + 2.55 * (u - x)) / n,
                z + (w - z) * s / n,
            )

        aa, cc = point(first), point(n - stop)
        coping(b, (*aa[:2], aa[2] + 1.012), (*cc[:2], cc[2] + 1.012), 0.811)
        for t in np.linspace(first, n - stop, 5):
            X, Y, Z = point(t)
            b.add_cylinder(
                X, Y, Z - 0.88, Z + 1.214, 0.452, segments=8, phase_rad=math.pi / 8, mat=WALL
            )
            b.add_cylinder(X, Y, Z + 1.197, Z + 1.345, 0.486, 0.422, 8, math.pi / 8, TRIM)
    b.place(col)


def gateway_returns(col):
    """Finish both gate thresholds along the path. Side slits are inferred."""
    b = Block("STUDY_Ascent_VaultedPassage")
    # Close the gap between the exposed wall footing and its slope and
    # set the outer arch against a second order of projecting jamb stones.
    b.add_box(29.469, 31.451, -78.98, -76.808, 20.81, 24.043, WALL)
    b.add_box(29.469, 31.451, -72.597, -69.021, 20.81, 24.043, WALL)
    f = Face(b, 29.5, -74.7, -math.pi / 2)
    for left, right in ((-5.782, -2.147), (2.147, 4.371)):
        f.box((left + right) / 2, right - left, 23.427, 24.09, -0.208, 0.159)
        f.box((left + right) / 2, right - left, 24.074, 24.179, -0.191, 0.197)
    arch_blocks(f, 4.255, 27.1, 1.079, 0.189, 0.292, 6)
    f.hood(0, 4.674, 27.1, 1.272, 0.119, -0.213, 0.377)
    for side in (-1, 1):
        f.box(side * 2.517, 0.235, 23.778, 27.213, -0.165, 0.204)
        f.box(side * 2.334, 0.51, 23.701, 24.467, -0.129, 0.28)
        f.box(side * 2.334, 0.53, 24.417, 24.573, -0.129, 0.335)
        x, y, _ = f.point(2.341 * side, 0.19, 0)
        b.add_cylinder(x, y, 24.527, 26.963, 0.123, segments=10, mat=TRIM)
    f.box(-0.71, 9.94, 28.638, 28.814, -0.386, 0.357)
    for i in range(-7, 7):
        f.box(i * 0.612 - 0.27, 0.166, 28.671, 29.071, -0.227, 0.226)
    # A deep bank of three narrow arches lets actual daylight reach
    # the inside face of the west passage. Replace just the east pier
    # box, preserving its full 2 m depth and the existing foundation.
    mesh = bpy.data.objects["STR_HillsideGatehouse"].data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    # One foundation corner shares the same coordinates on a separate
    # shell. Start from the wall head and follow only its own edges.
    top = [
        v
        for v in bm.verts
        if abs(abs(v.co.x - 4.5) - 1) < 0.001
        and abs(abs(v.co.y) - 3) < 0.001
        and abs(v.co.z - 4.5) < 0.001
    ]
    verts = list({u for v in top for e in v.link_edges for u in e.verts})
    if len(verts) != 8 or len({p for v in verts for p in v.link_faces}) != 6:
        raise ValueError("Inspect the hillside gate's east wall before piercing its reveals")
    bmesh.ops.delete(bm, geom=verts, context="VERTS")
    bm.to_mesh(mesh)
    bm.free()
    b.add_box(38.5, 40.5, -77, -71, 14, 25.32, WALL)
    b.arch_screen(
        "west", 38.5, 2, (-77, -71), 25.32, 27.246, 28.013, 28.5, 3, 0.841, None, pointed=True
    )
    for y in (-76, -74, -72):
        for x, angle in ((38.5, -math.pi / 2), (40.5, math.pi / 2)):
            f = Face(b, x, y, angle)
            f.hood(0, 0.841, 27.246, 0.767, 0.141, -0.109, 0.161)
            f.box(0, 1.372, 25.121, 25.357, -0.081, 0.245)
            for side in (-1, 1):
                f.box(0.495 * side, 0.152, 25.32, 27.273, -0.174, 0.131)
        for side in (-1, 1):
            b.add_cylinder(39.68, y + side * 0.168, 25.27, 27.92, 0.026, segments=8, mat=LEAD)
    f = Face(b, 28.6, -55)
    arch_blocks(f, 5.471, 38.6, 2.842, 0.27, 0.275, 6)
    for side in (-1, 1):
        f.box(side * 2.979, 0.528, 29.76, 35.847, -0.144, 0.284)
        f.box(side * 2.979, 0.638, 35.789, 36.031, -0.111, 0.347)
        f.box(side * 2.986, 0.548, 38.214, 38.433, -0.286, 0.331)
        b.add_cylinder(28.6 + side * 2.926, -55.194, 35.973, 38.236, 0.144, segments=12, mat=TRIM)
    # Layered buttress against the east shoulder of the uphill ramp.
    for x in (32.531, 35.94):
        b.add_box(x - 0.407, x + 0.407, -55.543, -54.747, 28.423, 45.962, WALL)
        for z in (38.715, 43.126, 45.842):
            b.add_box(x - 0.53, x + 0.53, -55.691, -54.898, z, z + 0.225, TRIM)
            b.add_cylinder(x, -55.31, z + 0.214, z + 0.48, 0.564, 0.362, 4, math.pi / 4, TRIM)
    f.light(5.591, 0.354, 39.364, 41.661, trim=0.114)
    b.place(col)
    # Looking uphill from WP08, the south face of the existing gateway
    # had a flat-ended, unsupported-looking overhang. A transverse vault
    # springs from its two returns, clear of the west portal reservation.
    b = Block("STUDY_Ascent_SummitVault")
    f = Face(b, -6.89, -3.55)
    profile = _arch_profile_pts(-3.827, 3.827, 64.517, 68.731, 14)
    b.loft_chain(
        [
            [
                f.point(x, d, h)
                for d, h in ((-0.933, z), (0.011, z), (0.011, 69.243), (-0.933, 69.243))
            ]
            for x, z in profile
        ],
        WALL,
    )
    f.hood(0, 7.654, 64.517, 4.214, 0.409, -0.046, 0.218, segs=14)
    f.hood(0, 8.337, 64.517, 4.559, 0.207, -0.056, 0.334, segs=14)
    arch_blocks(f, 7.694, 64.517, 4.238, 0.312, 0.243, 14)
    for side in (-1, 1):
        f.box(side * 4.043, 0.434, 61.081, 64.622, -0.997, 0.203)
        f.box(side * 4.061, 0.67, 64.072, 64.58, -1.164, 0.392)
    f.box(0, 8.369, 69.433, 69.699, -0.147, 0.321)
    for i in range(-3, 4):
        f.light(i * 0.941, 0.341, 70.264, 71.836, trim=0.119)
    b.place(col)
    for y in (-77.667, -71.692):
        bracket_lamp(col, 29.49, y, 26.468, -math.pi / 2)
    for x in (25.637, 31.563):
        bracket_lamp(col, x, -55.259, 37.431, 0)
    bracket_lamp(col, 1.222, -79.79, 22.743, -math.pi / 2)
    bracket_lamp(col, 38.501, -75.047, 26.547, -math.pi / 2)


def walls(col, stair):
    b = Block("STUDY_Ascent_WatchAndGate")
    # The prominent paired slit pick is (1256,241), under the main
    # machicolations at v=196. Leave some of the drum unfenestrated.
    for x, y, r, top, cap in ((42.6, -62.0, 4.8, 55.41, 57.5), (50.5, -59.0, 3.45, 57.77, 60.0)):
        corbels(b, x, y, r + 0.082, top, 28 if r > 4 else 23, 1.13)
        for j, z in enumerate((30.0, 37.1, 41.9, 46.01, 49.98)):
            for i, face in enumerate(radial(b, x, y, r, 10 if r > 4 else 9, (j % 2) * 0.5)):
                if j == 4 and i % 3 == 0:
                    face.light(0, 1.079, z, z + 2.145, lights=2)
                    face.hood(0, 1.518, z + 1.466, 0.914, 0.114, -0.097, 0.297)
                elif not (i + j) % 4 == 1 and (j < 4 or i % 2):
                    face.light(0, 0.321, z, z + 1.497, trim=0.113)
        for face in radial(b, x, y, r - 0.05, 18 if r > 4 else 14):
            face.box(0, 1.48 if r > 4 else 1.29, cap - 0.04, cap + 0.125, -0.56, 0.55)
        for level in (top - 5.82, top + 0.71):
            b.add_cylinder(
                x,
                y,
                level,
                level + 0.201,
                r + 0.321 if level < top else r + 0.761,
                segments=42,
                mat=TRIM,
            )
    # Overhung observation bay at the junction of the two drums.
    x, y = 47.173, -64.081
    for low, high, r, r2 in (
        (47.932, 49.105, 0.373, 1.292),
        (49.09, 49.371, 1.313, 1.447),
        (49.36, 49.512, 1.461, 1.461),
        (52.281, 52.501, 1.391, 1.469),
        (52.49, 52.669, 1.459, 1.541),
        (52.641, 56.87, 1.306, 1.253),
    ):
        b.add_cylinder(x, y, low, high, r, r2, 8, math.pi / 8, TRIM if high < 53 else WALL)
    for face in radial(b, x, y, 1.143, 8):
        face.box(0.487, 0.163, 49.474, 52.354, -0.136, 0.119)
        face.hood(0, 0.801, 51.792, 0.487, 0.137, -0.119, 0.158)
        face.light(0, 0.304, 53.292, 55.624, trim=0.111)
    b.add_cylinder(x, y, 56.785, 57.109, 1.318, 1.401, 8, math.pi / 8, TRIM)
    gatehouse(b)
    # Small arched gallery replacing the bare strip under the lookout roof.
    for face in radial(b, -4.5, -72.0, 2.88, 12):
        face.hood(0, 1.08, 32.966, 0.546, 0.156, -0.273, 0.227)
        face.box(0, 1.532, 33.654, 33.846, -0.413, 0.323)
        b.loft_chain(
            [
                [
                    face.point(u, d + d0, z)
                    for u, d in ((-0.033, -0.027), (0.033, -0.027), (0.033, 0.062), (-0.033, 0.062))
                ]
                for z in (34.066, 35.786)
                for d0 in [3.35 - 3.27 * (z - 34.05) / 1.75 - 2.88]
            ],
            LEAD,
        )
    for face in radial(b, -4.5, -72.0, 2.88, 12, 0.5):
        face.box(0.0, 0.42, 32.4, 33.51, -0.27, 0.21)
        face.box(0.0, 0.563, 33.14, 33.47, -0.35, 0.29)
    for z in (29.6, 32.28, 33.88):
        b.add_cylinder(-4.5, -72.0, z, z + 0.197, 3.19, segments=32, mat=TRIM)
    finial(b, -4.5, -72.0, 36.26, 0.66)
    f = Face(b, 1.3, -81.05)
    for j in range(4):
        f.hood((j + 0.5) * 2.6, 2.05, 24.275, 1.025, 0.21, -0.06, 0.24)
        f.box(j * 2.6, 0.54, 24.04, 24.31, -0.06, 0.36)
        f.box(j * 2.6, 0.31, 13.33, 24.113, -0.23, 0.254)
        f.box(j * 2.6, 0.568, 21.957, 22.23, -0.308, 0.377)
        for i in range(11):
            a0 = math.pi * (i + 0.029) / 11
            a1 = math.pi * (i + 0.971) / 11
            f.panel(
                [
                    ((j + 0.5) * 2.6 + math.cos(a) * r, 24.275 + math.sin(a) * r)
                    for a, r in ((a0, 1.042), (a1, 1.042), (a1, 1.225), (a0, 1.225))
                ],
                0.138,
                0.311 if i == 5 else 0.279,
            )
    f.box(5.2, 10.61, 25.78, 25.99, -0.1, 0.27)
    f.box(5.2, 10.58, 26.5, 26.72, -0.95, 0.345)
    revetments(b)
    b.place(col)

    steps(col, stair)
    landings(col)
    gateway_returns(col)


def revetments(b):
    """The lower diagonal edging below the gate follows the existing bank.

    Its upper use is ambiguous. Keep the measured west-going WP03 switchback
    intact. Picked coping corners in below.png at (1113,600), (1183,562),
    (1227,539), (1274,499). Levels are on the surveyed cliff sections.
    """
    edge = [
        (20.53, -94, 12.127),
        (22.746, -94.03, 12.296),
        (26.39, -94.014, 15.377),
        (30.29, -92.246, 17.474),
        (35.47, -88.472, 21.046),
        (38.212, -85.956, 22.849),
        (39.426, -82.146, 24.316),
        (39.43, -78.81, 24.836),
    ]
    for a, c in zip(edge, edge[1:]):
        x, y, z = a
        u, v, w = c
        face = Face(b, x, y, math.atan2(v - y, u - x))
        n = math.hypot(u - x, v - y)
        face.panel([(0, z - 5.71), (n, w - 5.71), (n, w), (0, z)], -0.26, 0.26, WALL)
        face.panel([(0, z - 0.422), (n, w - 0.422), (n, w - 0.314), (0, z - 0.314)], -0.296, 0.296)
        coping(b, a, c, 0.661, 1.178)
        b.add_box(u - 0.291, u + 0.291, v - 0.291, v + 0.291, w - 2.275, w + 0.281, WALL)
        b.add_box(u - 0.365, u + 0.365, v - 0.365, v + 0.365, w + 0.227, w + 0.412, TRIM)
    # Match the crest of the existing central arcaded road. Sweep down
    # behind the cheek of the gate without crossing its south opening.
    edge = [
        (11.7, -81.32, 26.48),
        (22.902, -81.807, 25.68),
        (27.94, -82.976, 24.96),
        (32.563, -81.672, 24.288),
    ]
    for a, c in zip(edge, edge[1:]):
        x, y, z = a
        u, v, w = c
        n = math.hypot(u - x, v - y)
        f = Face(b, x, y, math.atan2(v - y, u - x))
        f.panel([(0, z - 1.6), (n, w - 1.6), (n, w), (0, z)], -0.497, 0.135, WALL)
        f.panel([(0, z - 0.654), (n, w - 0.654), (n, w - 0.51), (0, z - 0.51)], -0.184, 0.221)
        coping(b, a, c, 0.613, 1.43)
        for i in range(round(n / 3)):
            t = (i + 0.381) / round(n / 3)
            h = z + (w - z) * t
            f.box(n * t, 0.512, h - 3.74, h - 0.179, -0.22, 0.331, WALL)
            f.box(n * t, 0.601, h - 0.691, h - 0.471, -0.221, 0.419)


def crags(col, route):
    """Outcrops conform to the saved substrate and avoid the walk and architecture."""
    rng = Random(8771)
    ground = bpy.data.objects["TER_MainCliffCampus"]
    outcrops = bpy.data.objects["TER_CragOutcrops"]
    path = np.array([w["xyz"][:2] for w in route])
    start = path[:-1]
    along = np.diff(path, axis=0)
    lengths2 = np.maximum(0.00001, (along**2).sum(axis=1))

    # The inner bank bled through the edge of the first ramp at
    # (13.8, -88.86, 13.68). Bed the full swept width of the kerb.
    # The 1.75 m terrain grid straddles the edge of the paved ribbon.
    a, b = (Vector(stop["xyz"]) for stop in route[2:4])
    direction = (b - a).xy.normalized()
    right = Vector((direction.y, -direction.x))
    length = (b - a).xy.length
    for vertex in ground.data.vertices:
        delta = vertex.co.xy - a.xy
        station, offset = delta.dot(direction), delta.dot(right)
        if 2.2 < station < length - 1.2 and 1.45 < offset < 3.91:
            surface = a.z + station * (b.z - a.z) / length
            vertex.co.z = min(vertex.co.z, surface - 0.235)
    ground.data.update()
    bpy.context.view_layer.update()

    def clear(x, y, r):
        xy = (x, y) - start
        t = np.clip((xy * along).sum(axis=1) / lengths2, 0.0, 1.0)
        gaps = xy - t[:, None] * along
        return (gaps**2).sum(axis=1).min() > (3.1 + r) ** 2

    def sample(x, y):
        coords = Vector((x, y, 120.0))
        best = -100.0
        for ob in (ground, outcrops):
            hit, p, _, _ = ob.ray_cast(coords, (0.0, 0.0, -1.0))
            if hit:
                best = max(best, p.z)
        return best

    # Share a closed triangulation between blocks. Compress its radius
    # against bedding, joints and two oblique cleavages before erosion.
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.verts.index_update()
    sphere = np.array([v.co for v in bm.verts])
    indices = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    noise = np.random.default_rng(1804)
    clusters = {}
    # Voronoi-like cuts in local coordinates keep adjacent faces in
    # broad planes. Steep diagonal joints continue across neighbouring
    # beds, with loose thin fragments collecting below exposed heads.
    planes = np.array(
        [
            (1, 0, 0.07),
            (-1, 0, 0),
            (0.04, 1, 0.05),
            (0.04, -1, 0.02),
            (0.16, 0.03, 1),
            (-0.16, 0, -1),
            (0.76, -0.769, 0.053),
            (-0.903, -0.604, 0.05),
            (0.263, -0.597, 0.671),
            (-0.08, -0.625, -0.719),
        ]
    )
    projs = sphere @ planes.T

    def block(x, y, z, width, depth, height, dip, tilt, yaw):
        scales = noise.uniform(0.839, 1.135, (1, len(planes)))
        # Each ray meets the nearest half-space, with a finer broken
        # arris across the joint and shallow, correlated erosion.
        radius = 1 / np.max(projs / scales, axis=1)
        rock = sphere * (radius * noise.uniform(0.95, 1.04, len(sphere)))[:, None]
        rock *= [width, depth, height]
        rock[:, 0] += tilt * rock[:, 2]
        rock[:, 2] += dip * rock[:, 0]
        rock[:, 1] += 0.18 * rock[:, 2]
        ca, sa = math.cos(yaw), math.sin(yaw)
        rock[:, :2] = rock[:, :2] @ np.array([[ca, sa], [-sa, ca]])
        rock += [x, y, z]
        # Keep the planting surface in world coordinates. Small scree
        # uses local origins to retain precision on thin fracture faces.
        centre = (
            (0, 0, 0)
            if min(width, depth, height) >= 0.45
            else tuple(round(v / 8) * 8 for v in (x, y, z))
        )
        points, faces = clusters.setdefault(centre, ([], []))
        faces.append(indices + len(points) * len(rock))
        points.append(rock - centre)

    # Western bluff at u430..490 and central crown at u774,v305.
    # The cleft behind the gate shoulder is revealed below u1150,v534.
    # All clusters live on measured terrain, independent of the cameras.
    for x, y, n, spacing, drift, depth, relief, tilt in [
        (-60.8, -37.33, 10, 1.713, 0.026, 2.34, 4.51, 0.246),
        (-57.6, -39.53, 9, 1.646, 0.124, 1.871, 3.08, 0.228),
        (-37.5, -44.16, 11, 1.7, 0.147, 1.527, 2.148, 0.226),
        (-17.4, -38.646, 9, 1.721, 0.098, 2.191, 3.36, -0.194),
        (-13.53, -41.061, 8, 1.638, -0.12, 2.092, 2.914, -0.161),
        (8.44, -52.223, 7, 1.621, -0.02, 2.347, 2.713, 0.263),
        (21.51, -90.946, 9, 1.336, 0.168, 1.235, 2.286, 0.247),
        (22.93, -92.072, 7, 1.119, 0.311, 1.013, 1.81, 0.273),
        (30.51, -89.221, 8, 1.187, 0.494, 1.148, 1.689, 0.247),
        (13.61, -89.031, 8, 0.951, -0.097, 1.187, 1.414, 0.321),
        (21.76, -109.146, 14, 0.629, 0.52, 0.582, 0.918, 0.238),
        (9.54, -107.861, 8, 0.718, 0.4, 0.853, 0.723, -0.17),
        (41.5, -52.61, 9, 1.547, 0.163, 1.52, 2.649, 0.233),
        (68.64, -25.21, 25, 1.762, 0.103, 2.241, 3.76, 0.257),
    ]:
        for i in range(n):
            u = x + i * spacing + rng.uniform(-0.222, 0.222)
            v = y + i * drift + rng.uniform(-0.384, 0.384)
            if not clear(u, v, max(spacing, depth) * 1.34):
                continue
            station = sample(u, v)
            if station < 2 or station > 59.1:
                continue
            dip = rng.uniform(-0.21, -0.064)
            yaw = rng.uniform(-0.249, 0.327)
            h = relief * rng.uniform(0.73, 1.113)
            w = spacing * rng.uniform(0.547, 0.904)
            # Interlocking, slightly offset ledges below a split upper block.
            for dz, d, r in (
                (-1.15, -0.496, 0.752),
                (-0.241, -0.178, 0.346),
                (0.374, 0.036, 0.334),
            ):
                block(
                    u + tilt * h * dz,
                    v + d * depth,
                    station + dz * h,
                    w * rng.uniform(0.88, 1.16),
                    depth * rng.uniform(0.846, 1.11),
                    r * h,
                    dip,
                    tilt,
                    yaw,
                )
            for _ in range(13):
                xx = u + rng.uniform(-spacing, spacing)
                yy = v - depth * rng.uniform(0.853, 1.582)
                a = rng.uniform(0.065, 0.294) * w
                zz = sample(xx, yy)
                if zz > 1.617 and clear(xx, yy, a * 1.6):
                    block(xx, yy, zz, a, 0.75 * a, rng.uniform(0.34, 0.851) * a, dip, tilt, yaw)
    for center_x, center_y, spread, count, radius in [
        (-53, -40, 8.0, 89, 2.08),
        (-34, -46, 11.0, 150, 2.8),
        (-15, -38, 8.0, 106, 1.64),
        (8, -56, 9.0, 85, 2.6),
        (29, -39, 14.0, 106, 2.8),
        (29, -91, 7.0, 242, 1.115),
        (15, -88, 5.0, 88, 1.2),
        (-11, -85, 10.0, 148, 1.8),
        (5, -109, 6.0, 182, 0.723),
        (3, -116, 3.4, 250, 0.464),
        (14, -104, 4.0, 64, 1.05),
        (22, -111, 4.0, 69, 0.81),
        (-16, -103, 6.0, 90, 0.87),
    ]:
        for _ in range(count):
            x = rng.gauss(center_x, spread)
            y = rng.gauss(center_y, spread * 0.68)
            r = radius * rng.uniform(0.27, 1.0) ** 1.65
            if not -116 < y < -26 or -81.8 < y < -71.4 or not clear(x, y, r * 1.6):
                continue
            z = sample(x, y)
            if z < 1.7 or z > 59.1:
                continue
            block(
                x,
                y,
                z - 0.127 * r,
                r,
                r * rng.uniform(0.512, 1.14),
                r * rng.uniform(0.31, 0.876),
                rng.uniform(-0.26, 0.097),
                rng.uniform(0.076, 0.367),
                rng.uniform(-0.42, 0.66),
            )
    # The ascending cut above the gate presents vertical faces to the
    # walker. Short exposed bedding planes sit above the following scree,
    # with the same clearance as the rocks around the lower arcade.
    for t in np.linspace(0.047, 0.944, 59):
        off = rng.uniform(3.82, 5.11)
        x = 28 - 24 * t + off * 0.759
        y = -52 + 28 * t + off * 0.651
        z = sample(x, y)
        w = rng.uniform(0.263, 0.939)
        if not clear(x, y, w * 1.31) or z > 60:
            continue
        h = rng.uniform(0.391, 0.971)
        for level, factor in ((-0.69, 0.971), (0.215, 0.572)):
            block(x, y, z + h * level, w * factor, 0.683, h * factor, -0.23, 0.226, 2.23)
    for centre, (points, faces) in clusters.items():
        name = "STUDY_Ascent_FracturedCrag" if centre == (0, 0, 0) else "STUDY_Ascent_Scree"
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(np.vstack(points).tolist(), [], np.vstack(faces).tolist())
        mesh.materials.append(bpy.data.materials["MAT_GB_CragOutcrop"])
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        obj.location = centre

    # Far western wooded shoulder at the left edge of below.png, behind the
    # entire campus. Retain the closed valley slab and its lower boundary.
    valley = bpy.data.objects["TER_DistantValley"].data
    for vert in valley.vertices:
        x, y, z = vert.co
        if x < -165 and z > -25:
            mound = math.exp(-(((x + 305.0) / 75.0) ** 2) - ((y - 205.0) / 140.0) ** 2)
            vert.co.z += mound * (44.2 + 1.38 * math.sin(x * 0.19 + y * 0.12))
    valley.update()


def figures(col):
    """Drape the twenty-four existing 1.75 m scale figures at their original roots."""
    for label, rgb in [
        ("Face", (0.28, 0.151, 0.084)),
        ("Hair", (0.036, 0.022, 0.013)),
        ("Wool", (0.022, 0.026, 0.033)),
        ("Ochre", (0.324, 0.204, 0.056)),
        ("WoolFold", (0.012, 0.014, 0.016)),
        ("WoolTrim", (0.052, 0.045, 0.036)),
    ]:
        m = bpy.data.materials.new("Study_" + label)
        m.diffuse_color = (*rgb, 1)
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = m.diffuse_color
        bsdf.inputs["Roughness"].default_value = 0.82
    rng = Random(2411)
    for obj in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if not obj.name.startswith("FIG_Human_"):
            continue
        x, y, _ = obj.location
        angle = math.atan2(x + 1.7, -141.8 - y) + rng.uniform(-0.23, 0.23)
        b = Block("STUDY_Ascent_" + obj.name)
        mat = "Study_Ochre" if "Center" in obj.name else "Study_Wool"
        phase = rng.uniform(0.0, math.tau)
        lean = 0.033 * math.sin(phase)
        scale = 1.0 + 0.084 * math.cos(2 * phase)

        def cloth(z, rx, ry, dx=0.0, dy=0.0, fold=0.0):
            pts = []
            for k in range(36):
                a = math.tau * k / 36
                wave = 1 + fold * math.sin(8 * a + phase + z * 0.7)
                pts.append(
                    (
                        scale * (dx + rx * wave * math.cos(a)) + lean * z,
                        dy + ry * wave * math.sin(a),
                        z,
                    )
                )
            return pts

        b.loft_chain(
            [
                cloth(z, r, d, 0.0, shift, f)
                for z, r, d, shift, f in [
                    (0.061, 0.308, 0.25, -0.059, 0.13),
                    (0.44, 0.25, 0.192, -0.033, 0.125),
                    (1.0, 0.183, 0.143, 0.0, 0.072),
                    (1.37, 0.23, 0.148, 0.0, 0.036),
                    (1.456, 0.194, 0.12, 0.0, 0.021),
                    (1.50, 0.084, 0.102, 0.01, 0.02),
                ]
            ],
            mat,
        )
        # Folded cowl and a separate piped upper edge above the shoulders.
        collar = "Study_WoolFold" if mat == "Study_Wool" else mat
        b.loft_chain(
            [
                cloth(1.174, 0.087, 0.103, 0, -0.124, 0.076),
                cloth(1.336, 0.158, 0.137, 0, -0.094, 0.063),
                cloth(1.431, 0.232, 0.175, 0, -0.033, 0.080),
                cloth(1.482, 0.194, 0.163, 0, -0.026, 0.046),
                cloth(1.525, 0.104, 0.106, 0, 0, 0.015),
            ],
            collar,
        )
        b.loft_chain([cloth(1.483, 0.155, 0.148), cloth(1.512, 0.143, 0.129)], "Study_WoolTrim")
        for side in (-1, 1):
            b.add_box(
                0.104 * side - 0.063, 0.104 * side + 0.063, -0.067, 0.184, 0.0, 0.091, "Study_Hair"
            )
            b.loft_chain(
                [
                    cloth(z, r, r, side * dx, d, 0.071)
                    for z, r, dx, d in [
                        (0.83, 0.109, 0.221, 0.099),
                        (1.1, 0.08, 0.239, 0.0),
                        (1.358, 0.085, 0.213, 0.0),
                        (1.438, 0.054, 0.182, 0.0),
                    ]
                ],
                mat,
            )
            b.add_cylinder(
                side * scale * 0.198 + lean * 0.81,
                0.115,
                0.76,
                0.863,
                0.043,
                0.047,
                9,
                mat="Study_Face",
            )
        b.loft_chain(
            [
                cloth(1.46, 0.072, 0.072),
                cloth(1.543, 0.069, 0.079, 0.0, 0.029),
                cloth(1.614, 0.091, 0.104, 0.0, 0.018),
                cloth(1.713, 0.087, 0.09),
            ],
            "Study_Face",
        )
        b.loft_chain(
            [
                cloth(1.548, 0.085, 0.071, 0.0, -0.033),
                cloth(1.677, 0.104, 0.112),
                cloth(1.731, 0.08, 0.089),
                cloth(1.75, 0.05, 0.049),
            ],
            "Study_Hair",
        )
        b.place(col, x, y, angle)
        obj.hide_render = obj.hide_viewport = True


def build(collection):
    spec = json.loads((ROOT / "specs/masterplan.json").read_text())
    stair = next(
        s for z in spec["zones"] for s in z["structures"] if s["id"] == "STR_GrandStaircase"
    )
    meadow()
    outer_trim(collection)
    walls(collection, stair)
    shelf(collection)
    crags(collection, spec["playable_walkthrough_path"])
    figures(collection)


def shelf(col):
    """The short crenellated shelf at x=510..630, y=280..335 on below.png.

    Its foot is buried in the T4 shoulder. No changes to the stepped walkway.
    """
    b = Block("STUDY_Ascent_WestShelf")
    points = [(-54.7, -11.0), (-43.1, -18.46), (-35.2, -18.85)]
    # The inside of the visible retaining face meets the cliff's flat terrace.
    b.add_prism(points + [(-35.2, -11.0), (-50.0, -9.5)], 49.6, 60.61, mat="MAT_Greybox_Paving")
    for i, ((x, y), (xx, yy)) in enumerate(zip(points, points[1:])):
        span = math.hypot(xx - x, yy - y)
        face = Face(b, x, y, math.atan2(yy - y, xx - x))
        face.box(span / 2, span + 0.05, 49.0, 61.44, -1.62, 0.0, WALL)
        face.box(span / 2, span + 0.13, 61.28, 61.5, -1.67, 0.114)
        face.box(span / 2, span + 0.17, 60.18, 60.41, -0.09, 0.162)
        count = 8 if not i else 5
        for j in range(count):
            u = (j + 0.5) * span / count
            face.box(u, 0.89, 61.5, 62.11, -1.14, 0.01)
            face.box(u, 0.97, 62.11, 62.21, -1.20, 0.065)
            if j % 2 == 0:
                face.light(u, 0.41, 57.42, 59.22, trim=0.114)
        for j in (0.0, span * 0.5, span):
            face.box(j, 0.73, 47.0, 59.45, -0.22, 0.38, WALL)
            face.box(j, 0.87, 59.37, 59.66, -0.26, 0.49)
    b.place(col)


def meadow():
    """Match the western strip without moving the court rim or T04..T07.

    At Y=-112 the two root picks (100,678) and (195,682) back-project to
    Z=5.891 and 5.621. The crown bounds project to 6.57..16.0 and 5.89..14.57.
    Fit a continuous bank at those points, easing to the original terrain
    outside the area covered by the two trees and their west backdrop.
    """
    terrain = bpy.data.objects["TER_MainCliffCampus"]

    def fade(t):
        t = min(1.0, max(0.0, t))
        return t * t * (3 - 2 * t)

    for v in terrain.data.vertices:
        x, y, z = v.co
        if z < -10 or not (-98 < x < -29.5 and -136 < y < -96):
            continue
        taper = fade((x + 98) / 32) * fade((-29.5 - x) / 7.1)
        taper *= fade((y + 136) / 22) * fade((-96 - y) / 12)
        level = 5.892 - 0.271 * (x + 51.634) / 6.733
        v.co.z += taper * max(0.0, level - z)
    terrain.data.update()
    bpy.context.view_layer.update()
    for key, station, lo, hi in (("T01", -51.634, 6.57, 16.0), ("T02", -44.901, 5.89, 14.57)):
        crown = bpy.data.objects["FOL_Tree_" + key]
        stem = bpy.data.objects[crown.name + "_Trunk"]
        x, y, _ = [sum(axis) / len(axis) for axis in zip(*(v.co for v in stem.data.vertices))]
        # The change in elevation also shifts X by 5–6 px in perspective.
        # Translate both linked parts to the inverse-projected ground pick.
        for obj in (stem, crown):
            for vertex in obj.data.vertices:
                vertex.co.x += station - x
        hit, pt, _, _ = terrain.ray_cast((station, y, 80), (0, 0, -1))
        if not hit:
            raise ValueError("Missing meadow beneath " + key)
        for obj, lower, upper in ((crown, lo, hi), (stem, pt.z - 1.8, lo + 2.1)):
            coords = [v.co.z for v in obj.data.vertices]
            bottom, top = min(coords), max(coords)
            for v, z in zip(obj.data.vertices, coords):
                v.co.z = lower + (upper - lower) * (z - bottom) / (top - bottom)
            obj.data.update()
    # Continue the approach grass beyond the lower frame edge. The near
    # vertical face at Y=-168 previously showed as a bar under the hedge.
    apron = bpy.data.objects["STR_SunkenLawn"].data
    for v in apron.vertices:
        if abs(v.co.y + 168) < 0.01:
            v.co.y -= 5
    apron.update()


def outer_trim(col):
    """Raking coping over the two wall ribbons and the arches flanking the path."""
    b = Block("STUDY_Ascent_Parapets")
    for edge, half in [
        ([(-34.0, -80, 25.6), (-21.3, -80, 26.6), (-8.8, -79, 27.5)], 0.95),
        ([(-35.5, -74, 29.9), (-24, -73, 30.75), (-11.8, -73.4, 32.35)], 0.70),
    ]:
        for (x, y, z), (u, v, w) in zip(edge, edge[1:]):
            run = math.hypot(u - x, v - y)
            f = Face(b, x, y, math.atan2(v - y, u - x))
            for start, end, d in ((-0.164, 0.088, 0.11), (-0.42, -0.22, 0.056)):
                f.panel(
                    [(0, z + start), (run, w + start), (run, w + end), (0, z + end)],
                    -half - d,
                    half + d,
                )
            count = round(run / 4.5)
            for j in range(count):
                t = (j + 0.5) / count
                top = z + (w - z) * t
                f.box(run * t, 0.675, top - 4.6, top - 0.41, half - 0.15, half + 0.25, WALL)
                f.box(run * t, 0.84, top - 0.71, top - 0.42, half - 0.24, half + 0.35)
    # Pointed reveal over the upper switchback, outside player headroom.
    f = Face(b, 28.6, -55.0)
    f.hood(0, 5.4, 38.6, 2.8, 0.36, -0.12, 0.22, segs=6)
    f.hood(0, 6.10, 38.6, 3.14, 0.15, -0.07, 0.314, segs=6)
    for side in (-1, 1):
        f.box(2.94 * side, 0.45, 30, 38.6, -0.08, 0.21)
        f.box(2.95 * side, 0.57, 38.34, 38.70, -0.25, 0.29)
    f.panel([(-3.60, 46.08), (8.4, 48.08), (8.4, 48.37), (-3.6, 46.37)], -2.12, 0.183)
    for i in range(7):
        u = -3 + i * 1.8
        level = 47.5 + (u + 3.6) / 6
        f.box(u, 1.23, level - 0.045, level + 0.145, -2.06, 0.101)
    # West arch of the lower hillside gate as seen from WP05.
    f = Face(b, 29.5, -74.7, -math.pi / 2)
    f.hood(0, 4.2, 27.1, 1.05, 0.225, -0.09, 0.28, segs=6)
    for side in (-1, 1):
        f.box(side * 2.23, 0.26, 23.5, 27.1, -0.084, 0.215)
        f.box(side * 2.24, 0.38, 26.92, 27.16, -0.14, 0.31)
    f.box(-0.7, 9.19, 28.39, 28.66, -0.52, 0.16)
    b.place(col)
