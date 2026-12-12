"""Grounded scrub in the exposed crag pockets of below.png."""

import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from study.foliage import _Plant, WOODLAND, _leaf_material, _twig_atlas

ROOT = Path(__file__).resolve().parents[2]


def build(collection):
    spec = json.loads((ROOT / "specs/masterplan.json").read_text())
    lamps(collection, spec)
    distant_groves(collection)
    route = np.array([w["xyz"] for w in spec["playable_walkthrough_path"]])
    atlas = bpy.data.images.get("STUDY_Foliage_Bough") or _twig_atlas()
    materials = [
        bpy.data.materials.get("STUDY_Foliage_" + name + "_Spray")
        or _leaf_material(name, rgb, atlas)
        for name, rgb in WOODLAND[:9]
    ]
    sources = [
        o
        for o in bpy.context.scene.objects
        if o.name in ("TER_MainCliffCampus", "TER_CragOutcrops", "STUDY_Ascent_FracturedCrag")
        or o.name.startswith("STUDY_Ascent_Scree")
    ]
    # Talus chunks may have their own centred object origins. Restrict
    # casting to objects whose plan bounds actually contain the root.
    panels = []
    for obj in sources:
        corners = np.array([obj.matrix_world @ Vector(p) for p in obj.bound_box])
        panels.append(
            (*corners.min(axis=0)[:2], *corners.max(axis=0)[:2], obj, obj.matrix_world.inverted())
        )

    def terrain(x, y):
        origin = Vector((x, y, 130.0))
        level, up = -15, 0
        for x0, y0, x1, y1, obj, inv in panels:
            if not x0 <= x <= x1 or not y0 <= y <= y1:
                continue
            hit, p, normal, _ = obj.ray_cast(inv @ origin, (0.0, 0.0, -1.0))
            if hit:
                z = (obj.matrix_world @ p).z
                if z > level:
                    level, up = z, normal.z
        return level, up

    along = np.diff(route[:, :2], axis=0)
    length2 = np.maximum(0.01, (along**2).sum(axis=1))

    def clearance(x, y):
        vec = (x, y) - route[:-1, :2]
        t = np.clip((vec * along).sum(axis=1) / length2, 0.0, 1.0)
        return np.linalg.norm(vec - t[:, None] * along, axis=1).min()

    sward(collection, route, terrain, clearance)
    # The blocks overlap intentionally in thickets. Lower scrub and
    # heather on exposed folds leave rock and retaining arches legible.
    patches = [
        (-65, -13, -52, -20, 612, 1.70),
        (-28, 30, -68, -32, 630, 1.68),
        (28, 67, -56, -19, 360, 1.44),
        (-42, -3, -90, -77, 159, 1.09),
        (-3, 13, -95, -84, 72, 0.63),
        (11, 40, -95, -80, 275, 1.12),
        (-50, 33, -110, -92, 361, 1.24),
        (7, 27, -117, -100, 153, 0.85),
        (-34, 13, -115, -108, 122, 0.92),
        (-20, 45, -32, -13, 208, 1.25),
        (-62, -13, -114, -105, 227, 1.15),
        (20, 48, -118, -106, 201, 1.21),
        (-12, 15, -116, -105, 118, 0.59),
        (-22.6, -11, 51.7, 56.3, 43, 0.92),
        # On the uphill side of the WP05–06 verge the bare turf gives
        # way to bracken, leaving clear air along the paved route.
        (0.3, 27.5, -73.8, -69.5, 162, 0.91),
        (-7.5, 8.7, -104.4, -92.1, 101, 0.83),
    ]
    for j, (west, east, south, north, count, scale) in enumerate(patches):
        shrub = _Plant(collection, f"Scree_{j:02d}", 1025 + j, materials, route, twigs=True)
        rng = shrub.rng
        for x, y in rng.uniform([west, south], [east, north], (count, 2)):
            dist = clearance(x, y)
            if dist < 2.48 or (-82 < y < -73.9 and x > 0) or (-15 < x < -11 and y < -113):
                continue
            thicket = math.sin(0.345 * x + 0.077 * y) + 0.64 * math.cos(0.709 * y + 0.2 * x)
            if thicket < -0.82 and rng.random() < 0.78:
                continue
            if y > 0:
                # The understorey behind the connecting wing is planted
                # in the same 64 m soil bed as the trees in foliage.py.
                z, up = 64.0, 1.0
            else:
                z, up = terrain(x, y)
                if z < 1.7 or z > 60.9 or up < 0.27:
                    continue
            radius = min(dist - 1.97, scale * rng.uniform(0.48, 1.18) * (0.45 + 0.56 * up))
            if -112 < y < -84 and (0 < x < 8 or 22 < x < 35):
                radius *= 0.62  # Measured rocky openings G02, G03 and G05.
            shade = rng.choice([0, 1, 2, 3, 4], p=[0.27, 0.15, 0.15, 0.13, 0.30])
            # Every spray grows from the soil or a parent's stem. Smaller
            # side shoots feather the edges of the larger clumps.
            n = rng.integers(17, 26)
            root = np.tile((x, y, z - 0.035), (n, 1))
            direction = rng.normal(size=root.shape)
            direction[:, 2] = rng.uniform(0.18, 1.89, n)
            reach = min(radius * 0.78, 0.39 if dist < 8 else 0.74)
            shrub.spray(root, reach, shade, 0.74, direction)
            primary = shrub.leaves[-1]
            source = rng.integers(n, size=3 * n)
            base = primary[source, 0]
            pts = base + (primary[source, 2] - base) * rng.uniform(0.33, 0.94, (len(base), 1))
            direction = rng.normal(size=pts.shape) + (0, 0, 0.41)
            shrub.spray(pts, reach * 0.64, shade, 0.78, direction)
        shrub.finish()


def lamps(col, spec):
    """Turn the existing bronze markers into glazed lanterns with folded metal caps."""
    from study.masonry import Block, LEAD, PANE

    b = Block("STUDY_Ground_GardenLights")
    glass = "STUDY_LanternGlass" if "STUDY_LanternGlass" in bpy.data.materials else PANE
    garden = next(
        s for zone in spec["zones"] for s in zone["structures"] if s["id"] == "STR_FormalGardens"
    )
    markers = garden["architectural_features"]["scale_markers"]
    for marker in markers["lamp_posts"]:
        if marker.get("bollard"):
            continue
        x, y, z = marker["xyz"]
        h = z + marker.get("h", 3.2)  # Uniform post height on the earlier garden.
        for low, high, r0, r1 in (
            (z, z + 0.124, 0.236, 0.236),
            (z + 0.322, z + 0.49, 0.21, 0.085),
            (z + 0.495, z + 0.54, 0.102, 0.102),
            (h - 0.442, h - 0.307, 0.088, 0.21),
            (h - 0.31, h - 0.278, 0.247, 0.247),
            (h + 0.112, h + 0.154, 0.305, 0.305),
            (h + 0.154, h + 0.322, 0.297, 0.047),
            (h + 0.314, h + 0.44, 0.059, 0.003),
        ):
            b.add_cylinder(x, y, low, high, r0, r1, 8, math.pi / 8, LEAD)
        b.add_cylinder(x, y, h - 0.28, h + 0.113, 0.208, 0.255, 8, math.pi / 8, glass)
        for i in range(8):
            a = i * math.pi / 4 + math.pi / 8
            b.loft_chain(
                [
                    [
                        (x + math.cos(a) * r + u, y + math.sin(a) * r + v, height)
                        for u, v in (
                            (-0.012, -0.012),
                            (0.012, -0.012),
                            (0.012, 0.012),
                            (-0.012, 0.012),
                        )
                    ]
                    for height, r in ((h - 0.283, 0.21), (h + 0.123, 0.26))
                ],
                LEAD,
            )
    if b.bm.verts:
        b.place(col)
    else:
        b.bm.free()


def distant_groves(collection):
    """Pair overlapping crown lobes on the actual west valley hillside."""
    import bmesh
    from study.surfaces import Graph

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    bm.verts.index_update()
    sphere = np.array([v.co for v in bm.verts])
    indices = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    rng = np.random.default_rng(325)
    crowns, faces = [], []
    mountain = bpy.data.objects["TER_DistantValley"]
    for x, y in rng.uniform([-348.0, 34.0], [-165.0, 320.0], (9980, 2)):
        hit, p, up, _ = mountain.ray_cast((x, y, 200.0), (0, 0, -1))
        if not hit or p.z <= 16.0 or up.z < 0.57:
            continue
        # Taller, narrower stands in sheltered gullies and a broken
        # low crown line across the exposed crest (native x0..215).
        band = math.sin(x * 0.19 - y * 0.12) + 0.79 * math.sin(y * 0.22 + x * 0.091)
        if band < -1.3 and rng.random() < 0.61:
            continue
        r = rng.uniform(1.39, 3.66) * (0.84 if p.z > 97 else 1.0)
        h = r * rng.uniform(1.06, 1.52)
        spire = band > 0.62
        if spire:
            h *= 1.35
        for lobe in (0, 1):
            cloud = sphere * rng.uniform(0.82, 1.14, (len(sphere), 1))
            if spire:
                cloud[:, :2] *= 0.82 - 0.29 * cloud[:, 2, None]
            angle = rng.uniform(0, math.tau)
            cloud *= (r, r, h)
            if lobe:
                cloud *= 0.72
                cloud += (r * 0.63 * math.cos(angle), r * 0.63 * math.sin(angle), 0.43 * h)
            cloud += (x, y, p.z + 0.24 * h)
            faces.append(indices + len(crowns) * len(sphere))
            crowns.append(cloud)

    # Distinct island and stand colour variation survives aerial haze.
    material = bpy.data.materials.new("STUDY_Foliage_Valley")
    g = Graph(material)
    geo = g.node("NewGeometry", -4)
    stand = g.noise(geo.outputs["Position"], 0.079, 4)
    tuft = g.noise(geo.outputs["Position"], 1.82, 4)
    colour = g.mix(g.spread(stand, 0.31, 0.68), (0.034, 0.066, 0.041, 1), (0.122, 0.153, 0.079, 1))
    tint = g.mix(geo.outputs["Random Per Island"], (0.69, 0.79, 0.76, 1), (1.19, 1.10, 1.07, 1))
    g.bump(tuft, 0.34)
    g.finish(g.mix(0.83, colour, tint, 1, "MULTIPLY"), 0.92)
    name = "STUDY_Ground_ValleyCanopy"
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.vstack(crowns).tolist(), [], np.vstack(faces).tolist())
    mesh.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()
    collection.objects.link(bpy.data.objects.new(name, mesh))


def sward(collection, route, terrain, clearance):
    """Short clipped blades on the lawn, coarse tussocks along the forest margin."""
    materials = [
        _leaf_material("Sward" + str(i), rgb)
        for i, rgb in enumerate(
            [
                (0.157, 0.212, 0.052),
                (0.139, 0.177, 0.059),
                (0.104, 0.134, 0.027),
                (0.082, 0.128, 0.031),
                (0.256, 0.211, 0.089),
            ]
        )
    ]

    def blades(plant, anchors, number, height, width, shades):
        rng = plant.rng
        root = np.repeat(anchors, number, axis=0)
        angles = rng.uniform(0, math.tau, len(root))
        bend = np.stack((np.cos(angles), np.sin(angles), np.zeros(len(root))), axis=1)
        across = np.stack((-bend[:, 1], bend[:, 0], bend[:, 2]), axis=1)
        across *= width * rng.uniform(0.45, 1.0, (len(root), 1))
        h = np.repeat(height, number) * rng.uniform(0.62, 1.18, len(root))
        tip = root + bend * (h * rng.uniform(0.24, 1.0, len(root)))[:, None]
        tip[:, 2] += h
        plant.leaves.append(
            np.stack(
                (root - across, tip - across * 0.09, tip + across * 0.09, root + across), axis=1
            )
        )
        plant.tints.append(np.repeat(shades, number))

    lawn = _Plant(collection, "CutGrass", 85142, materials, route, grass=True)
    rng = lawn.rng
    for x0, x1, y0, y1, count in (
        (-22.47, 25.47, -162.91, -124.03, 21900),
        (-29, 31, -167.9, -164.14, 7200),
    ):
        points = rng.uniform((x0, y0, -0.007), (x1, y1, -0.002), (count, 3))
        shade = rng.choice([0, 1, 2, 3, 4], count, p=[0.17, 0.30, 0.27, 0.23, 0.03])
        blades(lawn, points, 3, rng.uniform(0.029, 0.056, count), 0.006, shade)
    lawn.finish()

    meadow = _Plant(collection, "Meadow", 44198, materials, route, grass=True)
    rng = meadow.rng
    patches, lengths, tints = [], [], []
    # Sedge and dry seed heads run from the wood edge up the narrow
    # exposed scree bank and around the toe of the stair.
    for a, b, count in (
        ((-59, -118), (44, -108), 4860),
        ((-15, -112), (14, -92), 3870),
        ((10, -115), (28, -92), 1920),
        ((-5, -97), (25, -82), 1380),
        ((-1, -74.7), (28, -70.1), 2020),
    ):
        for x, y in rng.uniform(a, b, (count, 2)):
            if clearance(x, y) < 2.2 or (-15.1 < x < -11.1 and y < -113):
                continue
            z, up = terrain(x, y)
            if z < 1.60 or up < 0.49:
                continue
            weight = 0.62 + 0.28 * math.sin(0.92 * x + 1.6 * y) + 0.18 * math.cos(3.6 * x + y)
            h = rng.uniform(0.14, 0.43) * weight * (0.38 if y < -115 else 1)
            if h < 0.059:
                continue
            patches.append((x, y, z - 0.02))
            lengths.append(h)
            tints.append(rng.choice([0, 1, 1, 2, 2, 3, 4, 4] if y > -112 else [0, 1, 2, 2, 3]))
    if patches:
        blades(meadow, patches, 8, lengths, 0.011, tints)
    meadow.finish()
