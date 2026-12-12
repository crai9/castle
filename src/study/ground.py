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
    sward(collection, route)
    atlas = bpy.data.images.get("STUDY_Foliage_Bough") or _twig_atlas()
    materials = [
        bpy.data.materials.get("STUDY_Foliage_" + name + "_Spray") or _leaf_material(name, rgb, atlas)
        for name, rgb in WOODLAND[:9]
    ]
    # The blocks overlap intentionally in the thickets. Sparse scree below
    # the four blind arches keeps the apexes and lower wall readable.
    patches = [
        (-65, -13, -52, -20, 652, 1.71),
        (-28, 30, -68, -32, 712, 1.74),
        (28, 67, -56, -19, 380, 1.63),
        (-42, -3, -90, -77, 191, 1.15),
        (-3, 13, -95, -84, 76, 0.72),
        (11, 40, -95, -80, 313, 1.15),
        (-50, 33, -110, -92, 403, 1.43),
        (7, 27, -117, -100, 156, 0.92),
        (-34, 13, -115, -108, 119, 1.04),
        (-20, 45, -32, -13, 226, 1.39),
    ]
    sources = [
        bpy.data.objects.get(n)
        for n in ("TER_MainCliffCampus", "TER_CragOutcrops", "STUDY_Ascent_FracturedCrag")
    ]
    along = np.diff(route[:, :2], axis=0)
    length2 = np.maximum(0.01, (along**2).sum(axis=1))

    def terrain(x, y):
        heights = []
        for obj in sources:
            if obj:
                hit, p, _, _ = obj.ray_cast(Vector((x, y, 130.0)), (0.0, 0.0, -1.0))
                if hit:
                    heights.append(p.z)
        return max(heights)

    for j, (west, east, south, north, count, scale) in enumerate(patches):
        shrub = _Plant(collection, f"Scree_{j:02d}", 1025 + j, materials, route, twigs=True)
        rng = shrub.rng
        for x, y in rng.uniform([west, south], [east, north], (count, 2)):
            vec = (x, y) - route[:-1, :2]
            t = np.clip((vec * along).sum(axis=1) / length2, 0.0, 1.0)
            dist = np.linalg.norm(vec - t[:, None] * along, axis=1).min()
            if dist < 2.45 or (-82 < y < -73 and x > 0):
                continue
            # Broad meanders of cover broken by areas of exposed stone.
            thicket = math.sin(0.345 * x + 0.077 * y) + 0.64 * math.cos(0.709 * y + 0.2 * x)
            if thicket < -0.91 and rng.random() < 0.75:
                continue
            z = terrain(x, y)
            if z < 1.7 or z > 60.9:
                continue
            radius = min(dist - 1.93, scale * rng.uniform(0.47, 1.08))
            shade = rng.choice([0, 1, 2, 3, 4], p=[0.31, 0.24, 0.06, 0.14, 0.25])
            # Break the silhouette up into clustered lobes rising from one root.
            for _ in range(4):
                tip = rng.uniform([-0.7, -0.7, 0.16], [0.7, 0.7, 1.02])
                tip /= max(1.0, np.linalg.norm(tip))
                t = rng.random((28, 1))
                pts = (x, y, z) + radius * (t * tip + rng.normal(0.0, 0.194, (len(t), 3)))
                shrub.spray(pts, radius * 0.615, shade, 0.89)
        shrub.finish()


def lamps(col, spec):
    """Turn the existing bronze markers into glazed lanterns with folded metal caps."""
    from study.masonry import Block, LEAD, PANE

    b = Block("STUDY_Ground_GardenLights")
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
        b.add_cylinder(x, y, h - 0.28, h + 0.113, 0.208, 0.255, 8, math.pi / 8, PANE)
        for i in range(8):
            a = i * math.pi / 4 + math.pi / 8
            b.loft_chain(
                [
                    [
                        (x + math.cos(a) * r + u, y + math.sin(a) * r + v, height)
                        for u, v in ((-0.012, -0.012), (0.012, -0.012), (0.012, 0.012), (-0.012, 0.012))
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
    """A broken wooded horizon on the valley mesh, with no camera-facing geometry."""
    import bmesh

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.verts.index_update()
    sphere = np.array([v.co for v in bm.verts])
    indices = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    rng = np.random.default_rng(325)
    trunks, faces = [], []
    mountain = bpy.data.objects["TER_DistantValley"]
    for x, y in rng.uniform([-340.0, 34.0], [-167.0, 308.0], (7600, 2)):
        hit, p, _, _ = mountain.ray_cast((x, y, 200.0), (0, 0, -1))
        if hit and p.z > 16.0:
            scale = rng.uniform(1.13, 3.86)
            crown = sphere * rng.uniform(0.88, 1.24, (len(sphere), 1))
            crown *= [scale, scale, scale * rng.uniform(0.97, 1.54)]
            crown += [x, y, p.z + scale * 0.39]
            faces.append(indices + len(trunks) * len(sphere))
            trunks.append(crown)
    name = "STUDY_Ground_ValleyCanopy"
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.vstack(trunks).tolist(), [], np.vstack(faces).tolist())
    mesh.materials.append(bpy.data.materials["MAT_GB_DistantValley"])
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()
    collection.objects.link(bpy.data.objects.new(name, mesh))


def sward(collection, route):
    """Low, cut grass blades on the two level slabs, rooted just below the sod."""
    materials = [
        _leaf_material("Sward" + str(i), rgb)
        for i, rgb in enumerate(
            [
                (0.182, 0.241, 0.042),
                (0.147, 0.203, 0.058),
                (0.099, 0.136, 0.023),
                (0.082, 0.128, 0.031),
                (0.251, 0.226, 0.065),
            ]
        )
    ]
    lawn = _Plant(collection, "CutGrass", 85142, materials, route)
    rng = lawn.rng
    for x0, x1, y0, y1, count in (
        (-22.47, 25.47, -155.91, -124.03, 23500),
        (-29, 31, -170.4, -157.1, 13300),
    ):
        points = rng.uniform((x0, y0, -0.009), (x1, y1, -0.002), (count, 3))
        root = np.repeat(points, 4, axis=0)
        root[:, :2] += rng.normal(0, 0.022, (len(root), 2))
        angles = rng.uniform(0, math.tau, len(root))
        bend = np.stack((np.cos(angles), np.sin(angles), np.zeros(len(root))), axis=1)
        across = np.stack((-bend[:, 1], bend[:, 0], bend[:, 2]), axis=1)
        across *= rng.uniform(0.004, 0.014, (len(root), 1))
        tip = root + bend * rng.uniform(0.014, 0.051, (len(root), 1))
        tip[:, 2] += rng.uniform(0.035, 0.081, len(root))
        lawn.leaves.append(
            np.stack((root - across, tip - across * 0.1, tip + across * 0.1, root + across), axis=1)
        )
        lawn.tints.append(
            np.repeat(rng.choice([0, 1, 2, 3, 4], count, p=[0.15, 0.30, 0.27, 0.23, 0.05]), 4)
        )
    lawn.finish()
