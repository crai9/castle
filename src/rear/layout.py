"""Build, reopen and inspect each proposal independently of the production path."""

# ruff: noqa: E402 -- Blender loads the project modules from this checkout.
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from src.rear import fronts, high, shelves, placements
from src.rear.mass import DEST, Masses, xy
from greybox.plate_visibility import evaluated_triangles
from study import check

SOURCE = DEST.parent / "rear/rear.blend"


def write(path, record):
    path.write_text(
        json.dumps(record, indent=2, default=lambda a: np.asarray(a).round(5).tolist())
        + "\n"
    )


def assemble(scene, key, out):
    if key != "A":
        slab = scene.objects["STR_CampusPlateauSlabs"]
        # Select just the four northern vertices belonging to the eastern T5 box.
        # At X=-2 two coincident but independent edges meet.
        wall = [
            p
            for p in slab.data.polygons
            if all(
                abs((slab.matrix_world @ slab.data.vertices[i].co).y - 66) < 0.001
                for i in p.vertices
            )
            and (slab.matrix_world @ p.center).x > 0
        ]
        ids = {i for p in wall for i in p.vertices}
        assert len(ids) == 4
        for i in ids:
            slab.data.vertices[i].co.y -= 14
        slab.data.update()
        # Cut the old 73 m backing and two end-drum feet back into the rock.
        arcade = scene.objects["STUDY_Range_GardenArcade"]
        foot = [v for v in arcade.data.vertices if (arcade.matrix_world @ v.co).z < 0]
        assert len(foot) == 68
        for vertex in foot:
            vertex.co.z += 65
        arcade.data.update()
    if key == "C":
        placements.apply(scene)
    masses = Masses()
    group = bpy.data.collections.new("Rear • Pass 2 • " + key)
    scene.collection.children.link(group)
    for mod in (high, fronts, shelves):
        mod.build(masses, key)
    for name, (v, f) in masses.parts.items():
        mesh = bpy.data.meshes.new("P2_" + name)
        mesh.from_pydata(v.tolist(), [], f)
        mesh.update()
        assert not mesh.validate(), name
        obj = bpy.data.objects.new(mesh.name, mesh)
        group.objects.link(obj)
    write(out / "dimensions.json", masses.dimensions)
    scene["layout_trial"] = key
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    file = out / "layout.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(file), copy=True, compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(file))
    assert bpy.context.scene["layout_trial"] == key


def probes(data):
    # Vertical intersections at bottom centres, corners and edge midpoints against
    # terrain only. Sample just inside corners to avoid roundoff at shared edges.
    names = data["names"]
    ground = np.array(
        [
            s.startswith(("TER_", "P2_Rock")) or s == "STR_CampusPlateauSlabs"
            for s in names
        ]
    )

    def tree(include):
        return BVHTree.FromPolygons(
            data["v"].tolist(), data["f"][include].tolist(), all_triangles=True
        )

    bed = tree(ground[data["ids"]])
    whole = tree(np.ones(len(data["ids"]), bool))

    def level(x, y):
        hit = bed.ray_cast((x, y, 155), (0, 0, -1), 200)[0]
        return hit.z if hit else -100

    report = {}
    for o in bpy.context.scene.objects:
        if not o.name.startswith("P2_") or o.name.startswith("P2_Rock"):
            continue
        v = np.array([p.co[:] for p in o.data.vertices])
        z = v[:, 2].min()
        if z > 64:
            continue
        pts = v[v[:, 2] == z, :2]
        centre = pts.mean(0)
        if o.name == "P2_ApproachRoad":
            # Follow both sides of the bent strip. A chord across its open ends
            # is neither an edge nor a point on the road.
            a, b = pts[::2], pts[1::2]
            sites = [
                *a,
                *b,
                *((a + b) / 2),
                *((a[:-1] + a[1:]) / 2),
                *((b[:-1] + b[1:]) / 2),
            ]
        else:
            sites = [centre, *pts, *((pts + np.roll(pts, 1, axis=0)) / 2)]
        dz = np.array([level(*(p * 0.999 + centre * 0.001)) - z for p in sites])
        report[o.name] = dict(
            count=len(sites), max_air=max(0.0, -dz.min()), max_embed=max(0.0, dz.max())
        )

    def strip(points, spread):
        samples = []
        for i, p in enumerate(points):
            vec = points[min(i + 1, len(points) - 1), :2] - points[max(0, i - 1), :2]
            normal = np.array([-vec[1], vec[0]]) / np.linalg.norm(vec)
            for u in (-spread, 0, spread):
                x, y = p[:2] + normal * u
                hit, _, idx, _ = whole.ray_cast((x, y, p[2] + 2.6), (0, 0, -1), 10)
                if hit is None:
                    samples.append((i, u, -10, "missing"))
                else:
                    samples.append((i, u, hit.z - p[2], str(names[data["ids"][idx]])))
        obstacles = set()
        for p, q in zip(points, points[1:]):
            for h in [0.35, 1.2, 1.8]:
                a = Vector(p) + Vector((0, 0, h))
                v = Vector(q - p)
                _, _, index, _ = whole.ray_cast(a, v.normalized(), v.length)
                if index is not None:
                    obstacles.add(str(names[data["ids"][index]]))
        return dict(
            centre_obstacles=sorted(obstacles),
            samples=len(samples),
            max_abs_dz=max(abs(s[2]) for s in samples),
            misses=[s for s in samples if abs(s[2]) > 0.19],
        )

    def world(path):
        return np.array([[*xy(s, d), z] for s, d, z in path])

    road = np.vstack(
        [
            np.linspace(p, q, 21, endpoint=False)
            for p, q in zip(shelves.ROAD, shelves.ROAD[1:])
        ]
        + [shelves.ROAD[-1:]]
    )
    # The road has open ends. Inset 10 cm to avoid casting down a vertical end cap.
    for i, j in [(0, 1), (-1, -2)]:
        v = road[j] - road[i]
        road[i] += v * 0.1 / np.linalg.norm(v[:2])
    arc = np.array([[*high.point(15.795, t), 64] for t in np.linspace(-9.3, 4, 55)])
    # Extra 3 m approaches include blockers beyond the original 1.1 m probe.
    doors = {}
    for s in check.SPEC["interior_sockets"]:
        origin = Vector(s["position_xyz"])
        n = Vector((*s["normal_xy"], 0)).normalized()
        blocked = set()
        for side in [-0.34, 0, 0.34]:
            for z in [0.35, 1, 1.8]:
                pt = origin + Vector((-n.y, n.x, 0)) * side + Vector((0, 0, z))
                _, _, index, _ = whole.ray_cast(pt + n * 3, -n, 3.5)
                if index is not None:
                    blocked.add(str(names[data["ids"][index]]))
        doors[s["id"]] = sorted(blocked)
    plinth = [
        o for o in bpy.context.scene.objects if o.name == "STUDY_Range_GardenArcade"
    ][0]
    feet = [
        plinth.matrix_world @ v.co
        for v in plinth.data.vertices
        if (plinth.matrix_world @ v.co).z < 60
    ]
    return dict(
        arcade_min_embed=min(level(p.x, p.y) - p.z for p in feet),
        foundations=report,
        road=strip(world(road), 1.35),
        stairs=strip(world(shelves.FLIGHT), 1.35),
        lower=strip(world(shelves.LOWER), 1.35),
        third_arch=strip(arc, 1.35),
        door_blockers=doors,
        slab_ground_z={
            str(y): level(39.7, y) for y in [51.99, 52.01, 65.99, 66.01, 75]
        },
    )


def run(key, preview):
    if Path(bpy.data.filepath) != SOURCE:
        raise ValueError("Start in rear.blend")
    src = bpy.context.scene
    locked = {
        o.name: (np.array(o.matrix_world), o.data.lens)
        for o in src.objects
        if o.type == "CAMERA"
    }
    out = DEST / key
    out.mkdir(parents=True, exist_ok=True)
    if key != "base":
        assemble(src, key, out)
    scene = bpy.context.scene
    for name, (pose, lens) in locked.items():
        obj = scene.objects[name]
        np.testing.assert_allclose(pose, obj.matrix_world, atol=1e-5)
        assert lens == obj.data.lens
    omit = (
        "FOL_",
        "STUDY_Foliage_",
        "STUDY_Ground_ValleyCanopy",
        "STUDY_ValleyAir",
        "STUDY_Slate_",
        "STUDY_Ascent_FOL_",
    )
    objects = [o for o in scene.objects if not o.name.startswith(omit)]
    data = evaluated_triangles(
        SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get()
    )
    np.savez(out / "scene", **data)
    if key == "base":
        with np.load(SOURCE.parent / "study.npz") as control:
            for k in data:
                np.testing.assert_array_equal(data[k], control[k])
    write(out / "probes.json", probes(data))
    if key != "base" and not preview:
        sys.argv.append("--geometry-only")
        check.main()


if __name__ == "__main__":
    run(sys.argv[sys.argv.index("--") + 1], "--preview" in sys.argv)
