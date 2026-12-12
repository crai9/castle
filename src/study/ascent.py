"""Below-plate ascent. Clothe the existing stair, rock slope and ring of scale markers."""

import json
import math
from pathlib import Path
from random import Random

import bmesh
import bpy
from mathutils import Vector
import numpy as np

from study.masonry import Block, Face, TRIM, WALL, radial, corbels

ROOT = Path(__file__).resolve().parents[2]


def finial(b, x, y, z, scale=1.0):
    h = scale
    for low, high, a, c in (
        (0, 0.15, 0.34, 0.34),
        (0.15, 0.27, 0.25, 0.145),
        (0.27, 0.39, 0.17, 0.25),
        (0.39, 0.57, 0.25, 0.175),
        (0.57, 0.81, 0.18, 0.018),
    ):
        b.add_cylinder(x, y, z + low * h, z + high * h, a * h, c * h, 8, math.pi / 8, TRIM)


def walls(col, stair):
    b = Block("STUDY_Ascent_WatchAndGate")
    for x, y, r, top, cap in ((42.6, -62.0, 4.8, 54.36, 57.5), (50.5, -59.0, 3.45, 57.0, 60.0)):
        corbels(b, x, y, r + 0.13, top, 28 if r > 4 else 23, 1.17)
        for j, z in enumerate((29.0, 34.0, 39.0, 46.0, 50.0)):
            for face in radial(b, x, y, r, 11 if r > 4 else 9, (j % 2) * 0.5):
                if z == 46.0:
                    face.light(0.0, 1.07, z, z + 2.54, lights=2)
                else:
                    face.light(0.0, 0.32, z, z + 1.43, trim=0.112)
        for face in radial(b, x, y, r - 0.05, 18 if r > 4 else 14):
            face.box(0.0, 1.48 if r > 4 else 1.29, cap - 0.04, cap + 0.125, -0.56, 0.55)
    f = Face(b, 35.0, -79.0)
    f.hood(0.0, 4.2, 27.4, 2.2, 0.399, -0.05, 0.36)
    f.hood(0.0, 4.74, 27.4, 2.47, 0.17, -0.06, 0.51)
    for sign in (-1, 1):
        # Stay off the socket jamb and lintel probes.
        f.box(2.31 * sign, 0.36, 24.0, 27.43, -0.015, 0.38)
        f.box(2.31 * sign, 0.51, 27.22, 27.46, -0.045, 0.52)
        f.light(3.80 * sign, 0.47, 26.0, 28.06)
        f.light(1.46 * sign + 0.83, 0.64, 30.29, 32.05, lights=2)
    f.light(1.68, 0.45, 33.57, 34.91)
    for end in (-5.5, 5.5):
        sign = math.copysign(1, end)
        f.panel([(end, 29.0), (1.7, 37.18), (1.7, 37.7), (end + 0.29 * sign, 29.23)], -0.6, 0.19)
    for x in (-5.1, 5.1):
        f.box(x, 0.79, 17.0, 29.41, -0.13, 0.52)
        f.box(x, 1.0, 29.35, 29.69, -0.18, 0.64)
    # Small arched gallery replacing the bare strip under the lookout roof.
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
    f.box(5.2, 10.61, 25.78, 25.99, -0.1, 0.27)
    f.box(5.2, 10.58, 26.5, 26.72, -0.95, 0.345)
    b.place(col)

    b = Block("STUDY_Ascent_StoneRail")
    params = stair["architectural_features"]
    flights = params["flights"]
    z = 0.0
    for i, (count, y0, x0) in enumerate(flights):
        x1 = flights[i + 1][2] if i < 2 else params["arrival_xy"][0]
        y1 = y0 + count * params["tread_depth_m" if i == 0 else "upper_tread_m"]
        rise = count * stair["eave_z"] / params["riser_count"]
        for s in (-1, 1):
            dx = s * 1.68 + (params["east_extension_by_flight_m"][i] if s > 0 else 0.0)
            rings = []
            for x, y, h in [(x0, y0, z), (x1, y1, z + rise)]:
                rings.append(
                    [
                        (x + dx + d, y, h + e)
                        for d, e in [
                            (-0.228, 0.688),
                            (0.228, 0.688),
                            (0.228, 0.78),
                            (0.154, 0.86),
                            (-0.154, 0.86),
                            (-0.228, 0.78),
                        ]
                    ]
                )
                if i and y == y0 and i == 2:
                    continue
                b.add_box(x + dx - 0.245, x + dx + 0.245, y - 0.24, y + 0.24, h - 0.36, h + 1.02, WALL)
                finial(b, x + dx, y, h + 1.02, 0.82)
            b.loft_chain(rings, TRIM)
        z += rise
    for x, y in [(-14.75, -123.7), (-11.25, -123.7), (-22.8, -160.7), (-26.1, -160.7)]:
        finial(b, x, y, 1.65)
    b.place(col)


def crags(col, route):
    """Outcrops conform to the saved substrate and avoid the walk and architecture."""
    rng = Random(8771)
    ground = bpy.data.objects["TER_MainCliffCampus"]
    outcrops = bpy.data.objects["TER_CragOutcrops"]
    path = np.array([w["xyz"][:2] for w in route])
    start = path[:-1]
    along = np.diff(path, axis=0)
    lengths2 = np.maximum(0.00001, (along**2).sum(axis=1))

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

    # Broken clusters of simple convex facets and finer scree. Use a single
    # topology, changing every vertex in the direction of the local fracture.
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.verts.index_update()
    sphere = np.array([v.co for v in bm.verts])
    indices = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    noise = np.random.default_rng(1804)
    points, faces = [], []
    for center_x, center_y, spread, count, radius in [
        (-53, -40, 8.0, 70, 3.8),
        (-34, -46, 11.0, 150, 2.8),
        (-15, -38, 8.0, 68, 3.9),
        (8, -56, 9.0, 85, 2.6),
        (29, -39, 14.0, 106, 2.8),
        (29, -91, 7.0, 139, 2.1),
        (15, -88, 5.0, 88, 1.2),
        (-11, -85, 10.0, 148, 1.8),
        (5, -109, 6.0, 123, 1.25),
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
            rock = np.sign(sphere) * np.abs(sphere) ** 0.69
            rock *= noise.uniform(0.80, 1.14, (len(rock), 1))
            rock[:, 0] += 0.24 * rock[:, 2]
            rock[:, 1] -= 0.12 * rock[:, 2]
            rock *= [r, r * rng.uniform(0.58, 1.15), r * rng.uniform(0.7, 1.64)]
            rock += [x, y, z - r * 0.22]
            faces.append(indices + len(points) * len(rock))
            points.append(rock)
    name = "STUDY_Ascent_FracturedCrag"
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.vstack(points).tolist(), [], np.vstack(faces).tolist())
    mesh.materials.append(bpy.data.materials["MAT_GB_CragOutcrop"])
    mesh.update()
    col.objects.link(bpy.data.objects.new(name, mesh))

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
                    (scale * (dx + rx * wave * math.cos(a)) + lean * z, dy + ry * wave * math.sin(a), z)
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
    stair = next(s for z in spec["zones"] for s in z["structures"] if s["id"] == "STR_GrandStaircase")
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
