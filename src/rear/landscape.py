"""Plant an isolated rear study on the existing relief. Coordinates in metres."""

# ruff: noqa: E402
from collections import Counter
import json
from math import cos, sin
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from study.foliage import _Plant, WOODLAND
from src.rear import finish, meadow, mountains, verges
from src.rear.mass import sd, xy
from src.rear.upper.common import MAT_ROCK, MAT_CRAG
from src.rear.foreground import assemble

OUT = ROOT / "build/study/rear_landscape"
GROUP = "Study • Rear planting"
SOURCE = finish.OUT / "rear_finish.blend"
BLEND = OUT / "landscape.blend"

# S, D, half-spans, number of trees and maximum broadleaf radius. Woods
# follow the banks, leaving the rock ribs, stair axis and gate apron open.
GROVES = [
    (-102, 180, 32, 47, 46, 5.4),
    (-83, 148, 22, 24, 19, 3.9),
    (-56, 175, 10, 28, 15, 3.3),
    (-47, 133, 12, 20, 11, 2.8),
    (-20, 138, 15, 13, 10, 2.6),
    (4, 144, 14, 14, 15, 3.4),
    (17, 166, 13, 15, 12, 4.0),
    (35, 129, 22, 17, 14, 3.6),
    (48, 177, 12, 8, 5, 1.8),
    (87, 132, 22, 16, 20, 4.1),
    (-111, 211, 16, 11, 16, 5.2),
    (-33, 158, 11, 6, 7, 3.5),
    (58, 189, 9, 9, 6, 3.1),
    (106, 189, 27, 32, 31, 4.5),
    (83, 213, 14, 22, 14, 3.6),
    (71, 183, 15, 6, 9, 1.7),
    (-122, 226, 22, 20, 32, 5.2),
    (100, 143, 27, 20, 41, 4.2),
]


def geometry(objects):
    return assemble.evaluated_triangles(
        SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get()
    )


def surfaces(scene):
    """Split mixed stair/rock meshes by triangle. Keep paving in the exclusion tree."""
    objects = [
        o
        for o in scene.objects
        if not o.name.startswith(
            (
                "FOL_",
                "STUDY_Foliage_",
                "STUDY_Ground_ValleyCanopy",
                "STUDY_ValleyAir",
                "STUDY_Slate_",
                "STUDY_Ascent_FOL_",
            )
        )
    ]
    data = geometry(objects)
    soil = np.zeros(len(data["f"]), bool)
    for index, name in enumerate(data["names"]):
        # The outer ranges are added during planting. On reopening they
        # support the woodland and must not count as built obstructions.
        if name in ("TER_MainCliffCampus", mountains.RANGES):
            soil[data["ids"] == index] = True
            continue
        if not name.startswith(finish.PREFIX):
            continue
        mesh = scene.objects[name].data
        slots = [
            i for i, m in enumerate(mesh.materials) if m.name in (MAT_ROCK, MAT_CRAG)
        ]
        if slots:
            indices = np.empty(len(mesh.loop_triangles), dtype="i")
            mesh.loop_triangles.foreach_get("material_index", indices)
            soil[data["ids"] == index] = np.isin(indices, slots)

    def tree(mask):
        ids, faces = np.unique(data["f"][mask].ravel(), return_inverse=True)
        return BVHTree.FromPolygons(
            data["v"][ids].tolist(), faces.reshape(-1, 3).tolist(), all_triangles=True
        )

    return tree(soil), tree(~soil)


def _bank_trees(group, ground, mats, roots):
    # Winter foreground trunks near x5400, 5470 and 6020. The crossing
    # remains open under the crowns and between these two small stands.
    for i, (s, d, radius, height, species) in enumerate(
        (
            (69.45, 150, 1.91, 14.7, 0),
            (72.6, 152, 1.75, 14.5, 4),
            (83.1, 147, 2.37, 8.5, 2),
            (94.76, 160, 1.91, 14.35, 0),
            (94.2, 155, 1.08, 6.5, 1),
            (63.2, 136, 2.12, 5.8, 3),
            (98.0, 140, 2.54, 5.2, 1),
            (101.8, 146, 2.66, 6.8, 4),
            (103.0, 133, 2.03, 5.9, 1),
            (74.9, 135, 2.12, 5.8, 0),
            (77.4, 143, 2.18, 5.6, 4),
            (88.5, 147, 2.38, 6.3, 1),
            (81.9, 154, 2.09, 7.2, 2),
            (79.9, 150, 2.81, 8.3, 0),
        )
    ):
        x, y = xy(s, d)
        hit = ground(x, y)
        if not hit or hit[1] < 0.48 or hit[2] < radius * 1.6:
            continue
        z = hit[0]
        tree = _Plant(group, f"RearBank{i}", 9300 + i, mats, [], twigs=True)
        tree.crown(
            (x, y, z),
            (x, y, z + height),
            (radius, radius * 0.85, radius * (2.43 if height > 10 else 1.55)),
            species,
            1250 if height > 10 else 840,
            sparse=True,
            density=0.68,
        )
        tree.finish()
        roots.append((x, y, z, radius))


def plant(scene, out=OUT):
    terrain, stone = surfaces(scene)

    def ground(x, y):
        origin = (x, y, 180.0)
        p, n, _, _ = terrain.ray_cast(origin, (0, 0, -1))
        if p is None or p.z < 8 or n.z < 0.14:
            return None
        if stone.ray_cast(origin, (0, 0, -1), 180.01 - p.z)[0] is not None:
            return None
        dist = stone.find_nearest(p, 12)[3]
        return p.z, n.z, 12 if dist is None else dist

    group = bpy.data.collections.new(GROUP)
    scene.collection.children.link(group)
    mats = [
        bpy.data.materials["STUDY_Foliage_" + name + "_Spray"]
        for name, _ in WOODLAND[:9]
    ]
    # Preserve the original grove starts (PCG64 draws from seed 76603).
    # A rejection in the new gully must not reseed the west approach.
    starts = (
        0,
        2644,
        3801,
        4670,
        5289,
        5845,
        6752,
        7482,
        8256,
        8625,
        9791,
        11230,
        11690,
        12082,
        14025,
        14991,
        15597,
        18293,
    )
    stats = Counter()
    roots = []
    # Preserve the original scatter and random streams outside the clearings.
    candidates = []
    for j, (s0, d0, w, h, target, scale) in enumerate(GROVES):
        rng = np.random.default_rng(76603)
        rng.bit_generator.advance(starts[j])
        growth = np.random.default_rng(2100 + j)
        count = 0
        for u, v in rng.uniform(-1, 1, (target * 25, 2)):
            if u * u + v * v > 1:
                continue
            s, d = s0 + w * u, d0 + h * v
            x, y = xy(s, d)
            # Leave the inclined beds open, retaining trees in the cleft.
            if (-75 < s < -49 and d < 145) or (-37 < s < -22 and 135 < d < 161):
                continue
            woodland = s0 == -122
            if woodland and not (99 < x < 140 and 4 < y < 40):
                continue
            # Keep the rocky approach shoulder left of WestCone clearly separated
            # from foreground treetops (W3) without reseeding other groves.
            if j in (0, 10) and -101.5 < s < -93.0 and 214.0 < d < 231.0:
                continue
            hit = ground(x, y)
            if not hit:
                continue
            z, up, gap = hit
            if up < 0.62 or z < 19:
                continue
            color = int(
                rng.choice([0, 1, 2, 3, 4, 6], p=[0.26, 0.23, 0.13, 0.11, 0.24, 0.03])
            )
            r = scale * rng.uniform(0.49, 1) * (0.69 + 0.31 * up)
            if color == 1:
                r *= 0.66
            if gap < r * 1.65 + 0.45:
                continue
            if any(
                (x - a) ** 2 + (y - b) ** 2 < (0.81 * (r + c)) ** 2
                for a, b, _, c in candidates
            ):
                continue
            depth = (
                r * rng.uniform(1.7, 2.25)
                if color == 1
                else r * rng.uniform(0.95, 1.33)
            )
            if woodland:
                depth = r * (2.55 if color == 1 else 2.05)
                # Keep eastern hillside crowns staggered naturally below the
                # below.png east wing roofline (never protruding above the roof).
                max_top = 83.5 + 0.25 * max(0.0, x - 110.0)
                if z + 2.0 * depth > max_top:
                    depth = max(r * 1.15, (max_top - z) * 0.46)
            center = z + depth + r * rng.uniform(0.38, 1.03)
            if stone.find_nearest((x, y, center), r * 1.68 + 0.6)[0] is not None:
                continue
            candidates.append((x, y, z, r))
            # A local origin per tree keeps millimetre branch tips accurate
            # in Blender's single-precision signed volume tests.
            tree = _Plant(
                group, f"RearGrove{j:02}_{count:02}", growth, mats, [], twigs=True
            )
            tree.pale = j in (2, 7)
            tree.crown(
                (x, y, z),
                (x, y, center),
                (r, r * rng.uniform(0.85, 1.13), depth),
                color,
                max(760, int(165 * r * depth)),
                density=0.93,
            )
            # The lower gully widens into meadow. Keep scrub at the toe
            # and the mature wood on either flank, with sparse standards below.
            open_bank = (d < 170 and 55 < s < 109 and s > 0.37 * d - 3) or (
                d < 196 and 100 < s < 117
            )
            if not (meadow.clearing(s, d) or open_bank):
                tree.finish()
                roots.append(candidates[-1])
            count += 1
            if count == target:
                break
    _bank_trees(group, ground, mats, roots)
    meadow.woodland(group, ground, mats, roots)
    stats["trees"] = len(roots)
    print("Canopy", stats, flush=True)
    # Seed islands of low understorey. Outliers cling to ledges where trees
    # cannot establish, avoiding a uniform green coating on steep faces.
    rng = np.random.default_rng(12887)
    for j in range(8):
        shrub = _Plant(group, f"RearScree{j}", 3901 + j, mats, [], twigs=True)
        for s, d in rng.uniform((-123 + j * 32, 107), (-91 + j * 32, 219), (800, 2)):
            x, y = xy(s, d)
            hit = ground(x, y)
            if not hit:
                continue
            z, up, gap = hit
            if gap < 0.47 or z < 14 or up < 0.23:
                continue
            patch = (
                sin(0.28 * s + 0.18 * d)
                + 0.67 * cos(0.46 * d - 0.08 * s)
                + 0.53 * sin(0.79 * s + 0.24 * d)
            )
            if patch < -0.27 and gap > 3.0 and rng.random() < 0.88:
                continue
            shade = int(rng.choice([0, 1, 2, 3, 4]))
            for a, b in rng.normal(0, 1.16, (rng.integers(2, 6), 2)):
                hit = ground(x + a, y + b)
                if not hit:
                    continue
                z, up, gap = hit
                reach = min(0.39 * gap, rng.uniform(0.32, 0.91) * (0.58 + 0.48 * up))
                if reach < 0.14:
                    continue
                n = shrub.rng.integers(13, 23)
                origin = np.tile((x + a, y + b, z - 0.028), (n, 1))
                direction = rng.normal(size=origin.shape)
                direction[:, 2] = rng.uniform(0.14, 1.8, n)
                shrub.spray(origin, reach, shade, 0.73, direction)
                stems = shrub.leaves[-1][rng.integers(n, size=n * 2)]
                tips = stems[:, 0] + (stems[:, 2] - stems[:, 0]) * rng.uniform(
                    0.34, 0.95, (2 * n, 1)
                )
                shrub.spray(
                    tips,
                    reach * 0.62,
                    shade,
                    0.72,
                    rng.normal(size=tips.shape) + (0, 0, 0.45),
                )
                if meadow.clearing(*sd(x + a, y + b)):
                    # Discard both orders together without reseeding neighbouring banks.
                    del shrub.leaves[-2:]
                    del shrub.tints[-2:]
                else:
                    stats["scrub"] += 1
        shrub.finish()
    print("Scrub", stats, flush=True)

    # The blind return overlooks the approach. Follow its plinth, drip
    # moulding and setback in the same S,D section as LeftGable.
    def return_wall(d, z):
        setback = np.interp(z, [72.04, 72.1, 73.1, 73.23], [0.25, 0.42, 0.42, 0.0])
        return (*xy(-79.28 - setback, d), z)

    leaves = {
        i: bpy.data.materials["STUDY_Foliage_" + WOODLAND[i][0]] for i in (0, 2, 8)
    }
    ivy = _Plant(group, "RearIvy", 521, leaves, [])
    for d, z in [
        (219.2, 76.7),
        (220.0, 75.1),
        (220.2, 79.1),
        (221.0, 76.2),
        (228.7, 77.0),
        (229.0, 74.6),
    ]:
        sway = rng.uniform(-0.9, 0.9)
        ivy.vine(
            return_wall,
            [(d, 69.8), (d + 0.2, 72.2), (d - 0.1, 73.5), (d + sway, z)],
            0.66,
            [8, 8, 0, 2],
        )
    ivy.finish()
    meadow.details(group, ground)
    verges.build(group, ground)
    mountains.build(group)
    bpy.context.view_layer.update()
    stats["cards"] = sum(
        len(ob.data.polygons) for ob in group.objects if ob.get("foliage_cards")
    )
    stats["meshes"] = len(group.objects)
    print("Planting", stats, flush=True)
    (out / "roots.json").write_text(json.dumps(roots))
    (out / "planting.json").write_text(json.dumps(stats, indent=2) + "\n")


def verify(scene):
    group = bpy.data.collections[GROUP]
    original = [o for o in scene.objects if o.name not in group.objects]
    assert finish.signature(SimpleNamespace(objects=original)) == scene["rear_geometry"]
    assert scene.camera.name == "CAM_REAR_A"
    stats = json.loads((OUT / "planting.json").read_text())
    roots = json.loads((OUT / "roots.json").read_text())
    assert len(roots) == stats["trees"] and len(group.objects) == stats["meshes"]
    terrain, stone = surfaces(scene)
    for x, y, z, r in roots:
        p = terrain.ray_cast((x, y, 180), (0, 0, -1))[0]
        assert p and abs(p.z - z) < 0.002
    del terrain
    # Reuse the actual circulation strips. Keep the structure probes
    # independent and test the new leaf cards and wood at all three offsets.
    walks = []
    omit = (
        "FOL_",
        "STUDY_Foliage_",
        "STUDY_Ground_ValleyCanopy",
        "STUDY_ValleyAir",
        "STUDY_Slate_",
        "STUDY_Ascent_FOL_",
    )
    data = geometry([o for o in original if not o.name.startswith(omit)])
    report = assemble.probes(data, "revision", lambda p, w: walks.append((p, w)))
    del data
    assemble.p3_asm.write_json(OUT / "probes.json", report)
    assert json.loads((OUT / "probes.json").read_text()) == json.loads(
        (finish.OUT / "probes.json").read_text()
    )
    assert len(walks) == 11
    probes = []
    for path, width in walks:
        tangent = np.gradient(path[:, :2], axis=0)
        normal = tangent[:, ::-1] * [-1, 1] / np.linalg.norm(tangent, axis=1)[:, None]
        for k in (-width, 0, width):
            probes.extend(np.column_stack((path[:, :2] + normal * k, path[:, 2])))
    stats["walk_samples"] = len(probes)
    assert len(probes) >= 2244
    overlaps = {}
    for ob in group.objects:
        data = geometry([ob])
        tree = BVHTree.FromPolygons(
            data["v"].tolist(), data["f"].tolist(), all_triangles=True
        )
        if not ob.name.endswith("RearIvy"):
            count = len(tree.overlap(stone))
            if count:
                overlaps[ob.name] = count
        for x, y, z in probes:
            assert tree.ray_cast((x, y, z - 0.03), (0, 0, 1), 2.33)[0] is None, (
                ob.name,
                x,
                y,
                z,
            )
        del tree, data
    print("Architecture contacts outside intentional ivy", overlaps, flush=True)
    assert not overlaps
    stats["geometry"] = scene["rear_geometry"]
    stats["walks"] = len(walks)
    (OUT / "verification.json").write_text(json.dumps(stats, indent=2) + "\n")
    del stone
    sys.argv.append("--geometry-only")
    assemble.check.main()


def main(args):
    scene = bpy.context.scene
    OUT.mkdir(exist_ok=True)
    if args[0] == "build":
        assert Path(bpy.data.filepath) == SOURCE
        assert finish.signature(scene) == scene["rear_geometry"]
        plant(scene)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
        args = args[1:]
    if args:
        assert Path(bpy.data.filepath) == BLEND
        if args[0] == "verify":
            verify(scene)
        elif args[0] == "review":
            finish.render(scene, ["A", "B"], False, out=OUT, scale=0.5)
            finish.render(
                scene,
                ["road", "descent", "stair", "terraces", "middle", "below", "above"],
                False,
                out=OUT,
            )
        else:
            assert args[0] in ("preview", "render", "plates")
            finish.render(
                scene,
                args[1:],
                args[0] == "preview",
                out=OUT,
                scale=0.5 if args[0] == "plates" else 1,
            )


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :])
