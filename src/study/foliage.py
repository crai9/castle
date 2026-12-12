"""Study-only planting. Rebuild the measured crowns as branches with leaf sprays.

The source mesh supplies each crown and trunk position. Additional planting is
anchored to terrain and masonry in metres, independent of the viewing camera.
All leaves are two-sided, upward-wound cards. Branches are solid tapered frusta.
This is a distance study, not a collision mesh or the final foliage atlas.
"""

import math
from pathlib import Path
import json

import bpy
import numpy as np
from mathutils import Vector


# Linear colours, deliberately different on old growth and the outer flush.
WOODLAND = [
    ("Hornbeam", (0.108, 0.161, 0.051)),
    ("Evergreen", (0.050, 0.097, 0.041)),
    ("Olive", (0.165, 0.192, 0.050)),
    ("Sage", (0.127, 0.173, 0.085)),
    ("Oak", (0.079, 0.138, 0.046)),
    ("Russet", (0.256, 0.158, 0.060)),
    ("Gold", (0.241, 0.183, 0.046)),
    ("Box", (0.051, 0.084, 0.010)),
    ("Ivy", (0.080, 0.148, 0.019)),
    ("Creeper", (0.152, 0.051, 0.023)),
    ("Copper", (0.184, 0.089, 0.038)),
    ("Wisteria", (0.197, 0.111, 0.304)),
    ("Lilac", (0.369, 0.288, 0.584)),
    ("Daisy", (0.67, 0.61, 0.42)),
]


def _twig_atlas():
    """A compound-leaf spray. Red stores coverage, green models each leaflet fold."""
    n = 256
    y, x = (np.mgrid[:n, :n] + 0.5) / n
    x -= 0.5
    a = np.zeros((n, n, 4), dtype="f")
    # Curved petiole with successively smaller diameters.
    a[:, :, 0] = (np.abs(x - 0.015 * np.sin(10 * y)) < 0.018 * (1 - y)) & (y < 0.83)
    a[:, :, 1] = 0.36
    a[:, :, 3] = 1
    for u, v, angle, length, width, tint in [
        (-0.006, 0.132, -55, 0.217, 0.069, 0.82),
        (0.009, 0.174, 50, 0.235, 0.072, 0.95),
        (-0.005, 0.259, -67, 0.342, 0.106, 0.91),
        (0.003, 0.301, 68, 0.357, 0.101, 0.76),
        (-0.013, 0.421, -59, 0.346, 0.106, 0.97),
        (-0.012, 0.50, 54, 0.3, 0.094, 0.89),
        (-0.01, 0.57, -40, 0.274, 0.074, 0.76),
        (0, 0.624, 39, 0.244, 0.064, 0.97),
        (0, 0.71, -4, 0.257, 0.077, 0.96),
    ]:
        sn, cs = math.sin(math.radians(angle)), math.cos(math.radians(angle))
        t = ((x - u) * sn + (y - v) * cs) / length
        d = ((x - u) * cs - (y - v) * sn) / width + 0.10 * np.sin(6 * t)
        leaf = (abs(d) < np.maximum(0, np.sin(t * math.pi)) ** 0.76) & (t > 0) & (t < 1)
        a[leaf, 0] = 1
        a[leaf, 1] = tint * np.where(abs(d[leaf]) < 0.052, 1.08, np.where(d[leaf] < 0, 0.76, 1.0))
    atlas = bpy.data.images.new("STUDY_Foliage_Bough", n, n, alpha=False)
    atlas.colorspace_settings.name = "Non-Color"
    atlas.pixels.foreach_set(a.ravel())
    atlas.update()
    atlas.pack()
    return atlas


def _leaf_material(name, rgb, atlas=None):
    if atlas:
        # Each spray includes a dark branch and an average leaflet fold in
        # the packed green channel. Allow for that loss in the canopy tint.
        rgb = tuple(c * boost for c, boost in zip(rgb, (1.32, 1.29, 1.24)))
        name += "_Spray"
    material = bpy.data.materials.new("STUDY_Foliage_" + name)
    material.diffuse_color = (*rgb, 1)
    tree = material.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.63
    bsdf.inputs["Specular IOR Level"].default_value = 0.32 if atlas else 0.18
    # Use a continuous tint on each separate leaf, without a texture dependency.
    geo = tree.nodes.new("ShaderNodeNewGeometry")
    geo.location = (-920, 360)
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-645, 340)
    ramp.color_ramp.elements[0].color = (rgb[0] * 0.42, rgb[1] * 0.52, rgb[2] * 0.59, 1)
    ramp.color_ramp.elements[1].color = (rgb[0] * 1.95, rgb[1] * 1.67, rgb[2] * 1.27, 1)
    tree.links.new(geo.outputs["Random Per Island"], ramp.inputs[0])
    color = ramp.outputs[0]
    if atlas:
        image = tree.nodes.new("ShaderNodeTexImage")
        image.image = atlas
        image.location = (-920, -100)
        split = tree.nodes.new("ShaderNodeSeparateColor")
        split.location = (-610, -100)
        tree.links.new(image.outputs[0], split.inputs[0])
        mod = tree.nodes.new("ShaderNodeMixRGB")
        mod.blend_type = "MULTIPLY"
        mod.location = (-350, 130)
        mod.inputs[0].default_value = 1.0
        tree.links.new(color, mod.inputs[1])
        tree.links.new(split.outputs[1], mod.inputs[2])
        color = mod.outputs[0]
    tree.links.new(color, bsdf.inputs["Base Color"])
    # Thin leaf tissue transmits part of the illumination from the other face.
    trans = tree.nodes.new("ShaderNodeBsdfTranslucent")
    trans.location = (-380, 480)
    tree.links.new(color, trans.inputs["Color"])
    mix = tree.nodes.new("ShaderNodeMixShader")
    mix.location = (245, 365)
    mix.inputs[0].default_value = 0.25
    tree.links.new(bsdf.outputs[0], mix.inputs[1])
    tree.links.new(trans.outputs[0], mix.inputs[2])
    out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    out.location = (735, 335)
    shader = mix.outputs[0]
    if atlas:
        masked = tree.nodes.new("ShaderNodeMixShader")
        masked.location = (470, 325)
        transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
        transparent.location = (220, 140)
        tree.links.new(split.outputs[0], masked.inputs[0])
        tree.links.new(transparent.outputs[0], masked.inputs[1])
        tree.links.new(shader, masked.inputs[2])
        shader = masked.outputs[0]
    tree.links.new(shader, out.inputs["Surface"])
    return material


def _unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-10)


def _bounds(obj):
    """World bounds of each separate solid, including the smaller shoulder lobes."""
    vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
    adjacent = [set() for _ in vertices]
    for e in obj.data.edges:
        i, j = e.vertices
        adjacent[i].add(j)
        adjacent[j].add(i)
    seen = set()
    for i in range(len(vertices)):
        if i in seen:
            continue
        stack, pts = [i], []
        while stack:
            j = stack.pop()
            if j not in seen:
                seen.add(j)
                stack.extend(adjacent[j])
                pts.append(vertices[j])
        p = np.asarray(pts)
        yield (p.max(axis=0) + p.min(axis=0)) / 2, np.ptp(p, axis=0) / 2, len(pts)


def _mesh(collection, kind, name, center, verts, faces, materials):
    label = f"STUDY_Foliage_{kind}_{name}"
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata((verts - center).tolist(), [], faces)
    for m in materials:
        mesh.materials.append(m)
    mesh.update()
    obj = bpy.data.objects.new(label, mesh)
    obj.location = center
    collection.objects.link(obj)
    return obj


class _Plant:
    """Accumulate a whole crown or a wall planting before creating Blender data."""

    def __init__(self, collection, name, seed, leaves, route, twigs=False):
        self.collection, self.name = collection, name
        self.rng = np.random.default_rng(seed)
        self.materials = leaves
        self.route = route
        self.twigs = twigs
        self.leaves, self.tints = [], []
        self.bark, self.faces = [], []

    def branch(self, start, end, r0, r1, sides=5):
        # Slightly overlap joints to prevent daylight between tapered segments.
        a, b = Vector(start), Vector(end)
        r0, r1 = float(r0), float(r1)
        d = (b - a).normalized()
        if d.length < 0.5:
            return
        u = d.orthogonal().normalized()
        v = d.cross(u)
        idx = len(self.bark)
        for p, r in [(a - 0.30 * r0 * d, r0), (b + 0.30 * r1 * d, r1)]:
            for k in range(sides):
                phi = math.tau * k / sides
                self.bark.append(p + u * (r * math.cos(phi)) + v * (r * math.sin(phi)))
        self.faces.append(tuple(reversed(range(idx, idx + sides))))
        self.faces.append(tuple(range(idx + sides, idx + 2 * sides)))
        for k in range(sides):
            i, j = idx + k, idx + (k + 1) % sides
            self.faces.append((i, j, j + sides, i + sides))

    def spray(self, centers, length, color, width=0.66):
        rng, n = self.rng, len(centers)
        if not n:
            return
        # An ovate silhouette with a pointed tip. Vary the petiole and roll
        # independently, so there are no parallel planes along a canopy rim.
        axis = _unit(rng.normal(size=(n, 3)))
        across = _unit(np.cross(axis, rng.normal(size=(n, 3))))
        across[np.cross(axis, across)[:, 2] < 0] *= -1
        long = np.broadcast_to(length, (n,)) * rng.uniform(0.64, 1.35, n)
        axis *= long[:, None]
        across *= (long * width * rng.uniform(0.35, 0.62, n))[:, None]
        self.leaves.append(
            np.stack(
                (centers - 0.4 * axis, centers - across, centers + 0.6 * axis, centers + across), axis=1
            )
        )
        self.tints.append(np.broadcast_to(color, (n,)))

    def finish(self):
        if self.bark:
            pts = np.asarray(self.bark)
            _mesh(
                self.collection,
                "Wood",
                self.name,
                pts.mean(axis=0),
                pts,
                self.faces,
                [bpy.data.materials["MAT_GB_TreeTrunk"]],
            )
        if not self.leaves:
            return
        cards = np.concatenate(self.leaves)
        tints = np.concatenate(self.tints)
        # Keep all leaves outside the swept capsule, including the hedge arch.
        lo, hi = cards.min(axis=1), cards.max(axis=1)
        keep = np.ones(len(cards), dtype=bool)
        for a, b in zip(self.route[:-1], self.route[1:]):
            if np.any(hi.max(axis=0) < np.minimum(a, b) - (0.40, 0.40, 0.15)) or np.any(
                lo.min(axis=0) > np.maximum(a, b) + (0.40, 0.40, 2.30)
            ):
                continue
            d = b - a
            t = np.clip(
                (((lo + hi) / 2 - a)[:, :2] * d[:2]).sum(axis=1) / max(np.dot(d[:2], d[:2]), 1e-6), 0, 1
            )
            feet = a + t[:, None] * d
            keep &= np.any((lo > feet + (0.40, 0.40, 2.30)) | (hi < feet - (0.40, 0.40, 0.15)), axis=1)
        if not keep.any():
            return
        pts = cards[keep].reshape(-1, 3)
        faces = np.arange(len(pts)).reshape(-1, 4).tolist()
        indices, inverse = np.unique(tints[keep], return_inverse=True)
        obj = _mesh(
            self.collection,
            "Leaves",
            self.name,
            pts.mean(axis=0),
            pts,
            faces,
            [self.materials[i] for i in indices],
        )
        if self.twigs:
            uv = obj.data.uv_layers.new(name="Twig", do_init=False)
            coord = np.array([(0.5, 0.0), (1.0, 0.40), (0.5, 1.0), (0.0, 0.40)], dtype="f")
            uv.data.foreach_set("uv", np.tile(coord.ravel(), len(faces)))
        obj.data.polygons.foreach_set("material_index", inverse.astype(np.int32))
        obj["foliage_cards"] = True

    def crown(self, root, center, radii, color, count, sparse=False, density=1.0):
        """Fork boughs around a central leader. Break the contour into small sprays."""
        rng = self.rng
        root, center, radii = map(np.asarray, (root, center, radii))
        radius = min(radii[:2])
        girth = radius * 0.055
        a = root - (0, 0, 0.95)
        b = center - (0, 0, 0.72 * radii[2])
        b[:2] = root[:2] * 0.68 + center[:2] * 0.32
        self.branch(a, b, girth * 1.22, girth * 0.88, 8)
        spine = [b]
        for i in range(1, 6):
            tip = b + (center + (0, 0, 0.77 * radii[2]) - b) * (i / 5)
            tip[:2] += rng.uniform(-0.055, 0.055, 2) * radius
            self.branch(spine[-1], tip, girth * (1 - i * 0.17), girth * (0.85 - i * 0.16), 7)
            spine.append(tip)
        n = 32 if sparse else min(26, max(10, count // 330))
        shoots = []
        phase = rng.uniform(0, math.tau)
        for i in range(n):
            z = 1.65 * (i + 0.5) / n - 0.77
            theta = phase + 2.39996 * i + rng.uniform(-0.28, 0.28)
            reach = math.sqrt(1 - z * z) * rng.uniform(0.54, 0.94)
            offset = np.array((math.cos(theta) * reach, math.sin(theta) * reach, z))
            twig = center + radii * offset
            base = spine[min(4, int(i / n * 5))]
            fork = base + 0.54 * (twig - base) + radii * rng.normal(0, 0.05, 3)
            fork[2] -= 0.055 * radii[2]
            self.branch(base, fork, girth * 0.39, girth * 0.21)
            self.branch(fork, twig, girth * 0.23, girth * 0.078)
            for j in range(6 if sparse else 4):
                off = 0.72 * offset + 0.30 * _unit(rng.normal(size=3))
                node = center + off * radii
                self.branch(fork, node, girth * 0.13, girth * 0.04, 4)
                shoots.append(node)
                if sparse:
                    for k in range(4):
                        small = node + radii * rng.uniform((-0.18, -0.18, 0.02), (0.18, 0.18, 0.28))
                        self.branch(node, small, girth * 0.062, girth * 0.018, 3)
                        shoots.append(small)
            shoots.append(twig)
        # Large inner sprays ensure that crowns have real shadowed depth.
        # Tips resolve as finer broken edges in both locked views.
        size = math.sqrt((96 if self.twigs else 51) * radii[0] * radii[2] / max(count, 1)) * density
        if sparse:
            size *= 0.19
        tips = np.asarray(shoots)[rng.integers(len(shoots), size=count // 12)]
        tips += rng.normal(size=tips.shape) * radii * 0.145
        leaves = np.repeat(tips, 12, axis=0)
        leaves += rng.normal(size=leaves.shape) * radii * 0.082
        dist = np.linalg.norm((leaves - center) / radii, axis=1)
        mask = dist < rng.uniform(0.93, 1.15, len(dist))
        tint = np.full(len(leaves), color)
        if color in [5, 6]:
            tint[rng.random(len(tint)) < 0.22] = 2
        elif color != 1:
            tint[rng.random(len(tint)) < 0.14] = 0
        self.spray(leaves[mask], size * np.clip(1.90 - 1.25 * dist[mask], 0.49, 1.38), tint[mask])

    def clipped(self, obj, slot, density, length, color):
        """Distribute sprays by actual surface area, including the clipped arch intrados."""
        rng = self.rng
        me = obj.data
        me.calc_loop_triangles()
        p = np.array([obj.matrix_world @ v.co for v in me.vertices])
        f = np.array(
            [t.vertices[:] for t in me.loop_triangles if me.materials[t.material_index].name == slot]
        )
        tris = p[f]
        cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        area = np.linalg.norm(cross, axis=1) * 0.5
        # Keep the underside of the garden arch fringed. Ignore soil contacts.
        area[(_unit(cross)[:, 2] < -0.5) & (tris[:, :, 2].mean(axis=1) < 67)] = 0
        n = int(area.sum() * density)
        picks = rng.choice(len(f), n, p=area / area.sum())
        w = rng.exponential(size=(n, 3))
        w /= w.sum(axis=1)[:, None]
        pts = (tris[picks] * w[:, :, None]).sum(axis=1)
        pts += _unit(cross[picks]) * rng.uniform(0.0, length * 0.38, (n, 1))
        tints = rng.choice(color, size=n)
        self.spray(pts, length, tints, width=0.78)

    def vine(self, wall, path, width, palette, leaf_size=0.116):
        """Woody stem with irregular lateral sprays, following a named wall in 3D."""
        rng = self.rng
        samples = []
        for p, q in zip(path[:-1], path[1:]):
            length = math.dist(p, q)
            samples.extend(np.linspace(p, q, math.ceil(length / 0.12), endpoint=False))
        samples.append(path[-1])
        last = None
        for i, (u, z) in enumerate(samples):
            t = i / len(samples)
            scale = (1 - 0.55 * t**3) * (0.87 + 0.28 * math.sin(13 * t))
            u += 0.095 * math.sin(31 * t) + 0.041 * math.cos(56 * t)
            c = np.array(wall(u + rng.uniform(-0.04, 0.04), z))
            if last is not None:
                self.branch(last, c, 0.025 * scale, 0.02 * scale, 4)
            last = c
            if rng.random() < 0.12:
                continue
            r = width * scale * rng.uniform(0.45, 1.34)
            side = rng.choice([-1, 1])
            end = np.array(wall(u + side * r, z + r * rng.uniform(-0.62, 0.86)))
            if i % 3 == 0:
                self.branch(c, end, 0.012, 0.004, 3)
            n = int(35 * r + 5)
            pts = c + (end - c) * rng.random((n, 1))
            pts += rng.normal(0, (0.082, 0.082, 0.132), (n, 3))
            color = palette[
                int(t * len(palette)) if rng.random() < 0.86 else rng.integers(len(palette))
            ]
            if color in (9, 10):
                color = rng.choice([color, color, color, 5, 6, 2], n)
            self.spray(pts, leaf_size * rng.uniform(0.80, 1.23), color, width=0.86)


def _ground(x, y):
    # Query the saved surface directly, never a fitted image-space plane.
    z = []
    for name in ("TER_MainCliffCampus", "TER_CragOutcrops", "STR_CampusPlateauSlabs"):
        obj = bpy.data.objects[name]
        hit, p, _, _ = obj.ray_cast(obj.matrix_world.inverted() @ Vector((x, y, 175)), (0, 0, -1))
        if hit:
            z.append((obj.matrix_world @ p).z)
    return max(z)


def _woodland(plant):
    # Indices follow the native T01…T24 inventory in specs/phase1/below_trees.
    colors = (3, 0, 5, 5, 0, 2, 3, 1, 1, 0, 6, 1, 5, 5, 0, 4, 1, 4, 1, 4, 4, 5, 0, 1)
    crowns = sorted(
        (o for o in bpy.context.scene.objects if o.name.startswith("FOL_") and "Trunk" not in o.name),
        key=lambda o: o.name,
    )
    for i, obj in enumerate(crowns):
        if obj.name == "FOL_Backdrop_North":
            # The old northern proxy at (-16,68) actually pierces the NW roof.
            # The other northern proxies are below terrain or outside both views.
            # Keep the originals hidden in this copy, fit the visible belt below.
            obj.hide_render = obj.hide_viewport = True
            stems = bpy.data.objects[obj.name + "_Trunks"]
            stems.hide_render = stems.hide_viewport = True
            continue
        tree = int(obj.name[-2:]) if obj.name.startswith("FOL_Tree_T") else 0
        garden = obj.name == "FOL_Garden_Canopy"
        stems = bpy.data.objects.get(obj.name + ("_Trunk" if tree else "_Trunks"))
        # The measured canopy mesh has one 42-vertex principal ellipsoid per
        # lobe and two small internal 12-vertex shoulders. Keep principal lobes.
        lobes = [(c, r) for c, r, n in _bounds(obj) if n == 42]
        if not lobes:
            raise ValueError(f"No crown envelopes in {obj.name}")
        roots = []
        if stems:
            for c, r, _ in _bounds(stems):
                c[2] += (1.50 if garden else 1.80 if tree else 2.0) - r[2]
                roots.append(c)
        for j, (center, radii) in enumerate(lobes):
            new = plant(obj.name[4:] + f"_{j:02d}", 6000 + 100 * i + j, twigs=True)
            x, y = center[:2]
            nearest = min(roots, key=lambda p: math.dist(center[:2], p[:2])) if roots else None
            if nearest is None or math.dist(center[:2], nearest[:2]) > (4 if garden else 2):
                root = (x, y, _ground(x, y))
            else:
                root = nearest
            sparse = tree in (3, 4)
            if garden:
                color, count = (0, 2, 8, 0)[j % 4], 3450
            elif tree:
                color = colors[tree - 1] if tree != 15 or j == 0 else 5
                count = min(15400, int(3900 + 320 * radii[0] * radii[2]))
                if sparse:
                    count = 2500
            else:
                color = (0, 1, 4, 0, 3, 4, 1)[(j + 2 * i) % 7]
                count = 7400 if y < -94 else 3450
            density = 0.58 if tree in (13, 14) else 0.82 if tree == 15 else 1.0
            new.crown(root, center, radii, color, count, sparse, density)
            new.finish()
        obj.hide_render = obj.hide_viewport = True
        if stems:
            stems.hide_render = stems.hide_viewport = True

    # Supplement the sparse proxies only inside painted woodland masses.
    # X,Y, crown radius, crown half height, height to first leaf, palette.
    # Keep the stair, cliff shelves and the gaps around the skybridge clear.
    planting = [
        (-39, -108, 4.1, 4.4, 0.3, 4),
        (-32, -108, 3.8, 4.3, 0.4, 1),
        (-26, -107, 4.2, 5.0, 0.3, 2),
        (-18, -107, 4.1, 4.6, 0.2, 0),
        (-11, -107, 4.4, 4.5, 0.3, 1),
        (-5, -99, 3.6, 4.6, 0.4, 1),
        (-2, -107, 3.2, 3.6, 0.4, 0),
        (7, -106, 3.8, 3.7, 0.2, 4),
        (13, -102, 2.7, 4.4, 0.1, 1),
        (24, -116, 3.5, 5.8, 0.6, 4),
        (29, -112, 4.1, 6.3, 0.4, 1),
        (37, -104, 5.3, 7.2, 0.3, 1),
        (41, -100, 6.8, 10.7, 0.4, 0),
        (46, -108, 6.8, 12.2, 0.2, 4),
        (45, -93, 5.2, 8.2, 0.2, 0),
        (41, -86, 4.4, 7.6, 0.2, 4),
        (-48, -37, 3.1, 3.5, 0.2, 4),
        (-33, -35, 3.3, 4.0, 0.2, 0),
        (-25, -32, 4.1, 4.9, 0.4, 1),
        (-21, -27, 4.3, 4.0, 0.4, 0),
        (-18, -31, 3.9, 3.6, 0.3, 4),
        (-2, -35, 4.1, 5.5, 0.4, 1),
        (4, -45, 4.4, 5.4, 0.3, 4),
        (10, -57, 4.5, 6.4, 0.1, 1),
        (15, -63, 4.0, 5.1, 0.3, 1),
        (20, -64, 4.7, 5.1, 0.4, 0),
        (29, -45, 3.6, 4.7, 0.3, 4),
        (33, -34, 3.7, 4.6, 0.1, 0),
        # Aerial. Single court specimen and the foliage behind the roof ridge.
        (-26.9, 4.6, 1.85, 1.83, 2.30, 2),
        (-29.8, 59, 2.2, 3.8, 1.5, 0),
        (-23, 52, 4, 5, 2, 8),
        (-12, 52, 5, 9.1, 5.0, 0),
        (-7, 55, 5.6, 9.6, 7.2, 4),
        (1, 56, 6.2, 10.3, 7.2, 2),
        (6, 53, 6.1, 11.6, 7.4, 4),
        (13, 51, 6.8, 10.8, 7.5, 0),
        (21, 54, 5.7, 10.5, 6.4, 4),
        (15, -3, 5.4, 6.6, 1.6, 0),
        (19, -6, 5.5, 6.2, 1.3, 4),
        # SE side of the gate, clear of the approach on its west side.
        (1, -3, 2.5, 4.2, 1.8, 0),
        (6, -4, 3.3, 6.0, 2.0, 8),
        (12, -2, 3.5, 6.9, 1.4, 0),
        (9, -3, 3.5, 6.8, 2.3, 8),
        # Crown breaks behind the skylight.
        (12, 57, 6, 12.4, 7.1, 0),
        (22, 57, 5.8, 11.7, 7.1, 4),
        (28, 56, 5.4, 12.3, 6.9, 0),
        # Low woodland along the meadow. Keep the central rocky gap.
        (-47, -114, 3, 3.8, 0.2, 0),
        (-42, -110, 3.7, 3.9, 0.1, 0),
        (-39.4, -110, 2.7, 3.4, 0.1, 4),
        (-28, -112, 3.5, 4.2, 0.2, 0),
        (-22, -111, 3.7, 4.9, 0.2, 3),
        (-18, -112, 3.4, 4.1, 0.2, 0),
        (-12, -113, 3.4, 4.5, 0.2, 4),
        (-7, -110, 3.1, 3.9, 0.4, 1),
        (5, -112, 3, 4.3, 0.1, 0),
        (12, -111, 3.2, 4.6, 0.2, 1),
        (26, -112, 3.4, 4.2, 0.2, 0),
        (35, -113, 4.2, 5.3, 0.2, 1),
        (38, -116, 4.4, 5.9, 0.2, 1),
        (42, -111, 5.6, 7.7, 0.2, 0),
        # Clumps on the exposed slopes above the blind arches.
        (-40, -39, 3.1, 4.7, 0.2, 4),
        (-21, -39, 3.4, 4.3, 0.1, 0),
        (-9, -43, 3.5, 4.1, 0.4, 4),
        (8, -53, 3.1, 4.6, 0.3, 4),
        (16, -56, 3.7, 4.4, 0.1, 0),
        (22, -54, 3.4, 4.5, 0.2, 0),
        (35, -49, 3.1, 5.2, 0.1, 4),
        (46, -84, 4.7, 6, 0.3, 0),
        # Deep belt behind the skylight and the two lateral frame edges.
        (-7, 60, 5.2, 11.3, 8.1, 4),
        (-2, 60, 6.0, 12.1, 7.5, 0),
        (1, 62, 5.4, 11.5, 9.4, 8),
        (7, 62, 5.7, 11.4, 8.8, 4),
        (-36, 87, 3.6, 7.3, 2, 0),
        (-40, 89, 3.8, 8.0, 1.8, 8),
        (130, 17.5, 5.8, 11.6, 4.1, 4),
        (132, 22, 5.6, 11.9, 4.8, 8),
        # Mid-height growth at the meadow edge and below the left shoulder.
        # The dispersal of the lower trunks is visible from the sunken lawn.
        (-44, -104, 4.9, 7.0, 0.6, 4),
        (-39, -116, 3.5, 4.7, 0.1, 3),
        (-30, -117, 2.6, 2.2, 0.0, 0),
        (-25, -115, 2.9, 2.8, 0.0, 4),
        (-9, -115, 2.6, 2.7, 0.0, 0),
        (2, -115, 2.9, 3.2, 0.0, 4),
        (14, -110, 2.3, 3.6, 0.1, 4),
        (23, -109, 3.4, 5.8, 0.4, 1),
        (34, -115, 4.6, 8.6, 0.6, 4),
        (37, -110, 6.4, 11.6, 2.2, 0),
        (-52, -44, 4.6, 5.8, 0.05, 4),
        (-56, -52, 3.9, 4.4, 0.1, 0),
        (-39, -46, 4.4, 5.3, 0.5, 4),
        (-32, -44, 3.9, 4.5, 0.2, 1),
        (-15, -50, 4.9, 4.3, 0.7, 5),
        # Clumps below the rising gallery and either side of the switchback.
        # Preserve the stair sightline and the crown of the arch at Y=-55.
        (23.5, -56.4, 3.41, 4.73, 0.37, 1),
        (20.1, -52.2, 2.93, 4.52, 0.22, 0),
        (27.3, -42.6, 3.04, 3.53, 0.48, 1),
        (33.0, -29.6, 3.82, 5.1, 0.24, 0),
        (38.5, -20.8, 4.16, 5.62, 0.32, 4),
        (43.4, -18.1, 3.4, 6.3, 0.37, 1),
        (48.0, -15.0, 3.8, 5.4, 0.26, 0),
        (52.3, -12.6, 3.9, 5.1, 0.18, 4),
        (34.7, -12.6, 2.46, 4.63, 0.51, 4),
        (35.8, -15.6, 2.6, 3.82, 0.21, 1),
        (-60.0, -92.4, 5.4, 11, 1.12, 1),
        (-49.2, -83.4, 4.1, 8.1, 0.4, 3),
    ]
    for i, (x, y, r, h, clear, color) in enumerate(planting):
        z = _ground(x, y)
        new = plant(f"Canopy_{i:02d}", 9500 + i, twigs=True)
        count = 11700 if y > 0 or (x > 0 and y >= -4) else 2100 if h < 3 else 3500
        new.crown((x, y, z), (x, y, z + h + clear), (r, r * 0.93, h), color, count)
        new.finish()


def _climbers(plant):
    # Westwork ivy above the south lean-to. The two oculi remain visible.
    west = plant("Westwork", 8400)

    def turret(y, z):
        return (-57.88 + 0.76 * np.clip((y - 11.80) / 0.12, 0, 1), y, z)

    west.vine(turret, [(10.95, 69.8), (11.43, 72.5), (11.15, 74), (11.62, 75.6)], 0.65, [8, 6, 10, 9])
    west.vine(turret, [(11.35, 70), (11.08, 72), (10.46, 74.7)], 0.51, [0, 8, 10])
    west.vine(turret, [(11.2, 71.2), (11.93, 73.1), (12.57, 74.3), (12.33, 76.2)], 0.56, [2, 10, 9])
    west.vine(
        turret, [(11.52, 70.7), (12.37, 72.3), (13.5, 73.58), (13.34, 74.86)], 0.63, [0, 2, 10, 9]
    )
    west.vine(turret, [(12.02, 72.9), (13.87, 74.4), (14.4, 75.4)], 0.44, [5, 10, 9])
    west.vine(turret, [(11.52, 71.8), (11.8, 73.6), (10.91, 75.04), (11.3, 76.16)], 0.65, [8, 10, 9])
    west.vine(
        lambda x, z: (x, 10.48, z),
        [(-57.54, 69.8), (-57.14, 72.6), (-57.43, 74.2), (-56.87, 75.5)],
        0.61,
        [8, 0, 2, 10],
    )
    west.finish()

    # Step in at the south pier weatherings. Vines on the front face start
    # above walking headroom wherever a narrow plinth adjoins the route.
    for j, (x, height, colors) in enumerate(
        [
            (-51.8, 74.5, [7, 8, 9]),
            (-47.0, 73.3, [8, 10, 9]),
            (-42.2, 79.3, [0, 8, 8, 9]),
            (-37.4, 72.0, [8, 2, 10]),
        ]
    ):
        pier = plant(f"Aisle_{j}", 8500 + j)

        def front(u, z):
            y = 8.36 if z < 71.4 else 8.48 if z < 75.7 else 8.60
            return (x + u, y - 0.10, z)

        def flank(u, z):
            w = 0.62 if z < 66 else 0.56 if z < 71.4 else 0.46 if z < 75.7 else 0.36
            return (x - w - 0.08, 8.72 + u, z)

        pier.vine(front, [(0.24, 66.2), (-0.29, 68.2), (0.18, 71.3), (-0.16, height)], 0.48, colors)
        pier.vine(
            flank, [(0.28, 64.1), (-0.16, 67.8), (0.19, 71.5), (0.04, height - 0.54)], 0.54, colors
        )
        if j == 2:
            pier.vine(
                front,
                [(-0.4, 67), (-0.51, 70), (-0.26, 73), (0.22, 75.8), (0.31, 77.5)],
                0.71,
                [8, 9, 10],
            )
            pier.vine(flank, [(0.5, 65), (0.19, 69.6), (-0.25, 72.4), (0.2, 75.5)], 0.58, [0, 8, 10, 8])
            pier.vine(
                front,
                [(0.22, 66.6), (0.63, 69.1), (0.42, 72.7), (0.09, 75.0), (-0.38, 77.1)],
                0.76,
                [2, 8, 8, 5],
            )
            pier.vine(
                flank, [(0.08, 66.4), (0.22, 69.7), (-0.21, 73.4), (0.03, 77.8)], 0.75, [8, 0, 2, 10]
            )
        pier.finish()

    # Above grid x=3140–3720. Autumn colour spreads across the wing and
    # green ivy turns the octagonal turret corner beside it.
    ivy = plant("IvyCourt", 8600)

    def wing(y, z):
        return (-25.46, y, z)

    ivy.vine(
        wing,
        [(3.75, 64), (4.45, 67), (3.3, 71), (4.16, 74), (3.76, 77.2), (4.6, 80.6)],
        0.82,
        [8, 8, 6, 10, 9],
    )
    ivy.vine(
        wing, [(4.4, 66.5), (5.1, 70), (4.2, 72.8), (5.6, 75.1), (6.87, 76.1)], 0.78, [0, 6, 9, 10]
    )
    ivy.vine(wing, [(4.15, 69), (3.5, 73.2), (3.4, 77.5), (3.09, 80.35)], 0.78, [6, 9, 10])
    ivy.vine(wing, [(3.66, 76.8), (4.54, 79.36), (6.54, 80.05), (8.89, 80.4)], 0.61, [10, 9, 10])
    ivy.vine(wing, [(4.1, 70.5), (4.9, 73.3), (4.6, 76.6), (5.3, 78.4)], 0.98, [8, 9, 10, 9])
    ivy.vine(wing, [(3.8, 73.5), (5.2, 74.8), (7.9, 75.38), (8.6, 77.4)], 0.89, [10, 9, 9])
    ivy.vine(wing, [(4.2, 77.5), (5.2, 79.1), (5.3, 79.85), (7.7, 80.19)], 0.76, [9, 6, 9])
    ivy.vine(wing, [(4.1, 70.5), (4.6, 72.8), (6.9, 73.8), (8.36, 75.15)], 0.94, [9, 5, 9, 10])
    ivy.vine(wing, [(4.5, 73.6), (5.6, 76.2), (7.42, 77.8), (7.06, 80.24)], 0.83, [5, 9, 9, 10])
    ivy.vine(wing, [(3.2, 65.4), (3.44, 69.8), (3.67, 72.7), (3.21, 75.8)], 0.85, [0, 8, 8, 5])
    ivy.vine(wing, [(4.0, 72.2), (5.66, 74.9), (7.5, 74.6), (8.40, 76.2)], 0.49, [9, 9, 10])

    def octagon(u, z):
        # u is travel along the circumference, starting on the west face.
        theta = math.pi + u / 2.45
        r = 2.26 / math.cos(math.remainder(theta, math.pi / 4)) + 0.18
        return (-20.8 + r * math.cos(theta), 2.1 + r * math.sin(theta), z)

    for i, path in enumerate(
        [
            [(-0.84, 63.2), (-0.71, 68.3), (0.12, 71.9), (-0.41, 74.6), (0.26, 78.6), (-0.68, 81)],
            [(-0.4, 65.5), (-0.14, 70.3), (-0.80, 75), (-1.2, 77.5)],
            [(0.02, 69.6), (0.75, 72.3), (0.64, 75), (1.23, 77.9), (2.1, 78.6)],
            [(-0.24, 74.4), (-0.03, 77.6), (0.69, 80.3), (1.13, 82.4)],
        ]
    ):
        ivy.vine(octagon, path, 0.54 if i else 0.83, [0, 8, 8, 2])
    ivy.finish()

    keep = plant("Keep", 8610)
    for x in (-9.1, -8.6, -7.3):
        keep.vine(
            lambda u, z: (x + u, 12.49, z),
            [(0.0, 79.4), (-0.32, 83.53), (0.5, 86.8), (-0.4, keep.rng.uniform(88, 91))],
            0.67,
            [0, 8, 2, 10],
            0.15,
        )
    keep.finish()

    # Painted pendulous wisteria sprays on the portal, following its spring.
    gate = plant("Wisteria", 8731)
    gate.vine(
        lambda u, z: (-12.59, u, z),
        [
            (-2.40, 61.4),
            (-2.32, 65.5),
            (-2.82, 67.8),
            (-1.63, 69.4),
            (-0.42, 69.9),
            (0.4, 69.65),
            (2.35, 69.3),
            (2.86, 70.37),
        ],
        0.64,
        [7, 8, 0, 8],
    )
    for y in gate.rng.uniform(-2.77, 2.6, 96):
        z = 69.87 - 0.148 * y * y + gate.rng.uniform(-0.12, 0.14)
        depth = gate.rng.uniform(0.24, 1.3) * (0.68 if abs(y) < 1 else 1.0)
        x = gate.rng.uniform(-12.91, -12.66)
        n = int(50 * depth)
        t = gate.rng.random(n)
        pts = np.stack((x - 0.10 * t, y + 0.056 * np.sin(6 * t), z - t * depth), axis=1)
        pts += gate.rng.normal(size=pts.shape) * 0.064 * (1.2 - t[:, None])
        gate.spray(pts, 0.11 * (1.14 - 0.59 * t), gate.rng.choice([11, 11, 12], size=n), 0.86)
    gate.finish()


def _garden(plant, spec):
    """Reinforce the planted strips at the L return and along the arcade."""
    features = next(
        s["architectural_features"]
        for zone in spec["zones"]
        for s in zone["structures"]
        if s["id"] == "STR_FormalGardens"
    )
    bed = plant("LReturn", 9641)
    for row in features.get("l_return_beds", ()):
        a, b, c, d = np.asarray(row["poly_xy"])
        z = row["z"] + row["raise_m"]
        # Inset from the coping, with flowering patches near the sunlit side.
        for u in (0.22, 0.52, 0.77):
            left, right = a + (b - a) * u, d + (c - d) * u
            for t in np.linspace(0.10, 0.90, int(math.dist(left, right) * 1.4)):
                x, y = left + (right - left) * t
                h = bed.rng.uniform(0.31, 0.66)
                if row["id"] == "near_l_return_bed":
                    h += 0.28
                bed.crown((x, y, z), (x, y, z + h), (0.51, 0.48, h), 8 if u < 0.5 else 7, 365)
                if bed.rng.random() < 0.43:
                    pts = bed.rng.normal((x, y, z + 1.6 * h), (0.17, 0.16, 0.14), (41, 3))
                    bed.spray(pts, 0.064, bed.rng.choice([6, 12, 13, 13], 41))
    bed.finish()
    # Additional growth in the deep band between rear wall and NW arcade.
    rear = plant("RearGarden", 9642)
    for x, y, z, w, h in [
        (-33, 83, 64.5, 2.6, 2.7),
        (-31, 79, 64.5, 2.2, 2.45),
        (-29.9, 76.2, 64.5, 2.2, 2.3),
        (-29.2, 73.2, 64.5, 1.48, 1.85),
        (-27.6, 66.3, 65.4, 1.18, 1.65),
        (-29.5, 63.7, 65.4, 1.5, 2.2),
    ]:
        rear.crown((x, y, z), (x, y, z + h), (w, w * 0.84, h), 8, 3200)
    rear.finish()

    # Low planting at the top stair and the sparse edge below the gate.
    trim = plant("CourtBorders", 9650)
    for a, b, z in [
        ((-31.1, 8.77), (-25.82, 8.39), 64.0),
        ((-27.98, 4.36), (-25.45, 4.19), 64.0),
        ((-19.4, -5.98), (-12.61, -8.49), 60.6),
        ((-35.62, 5.3), (-40.5, 5.25), 60.6),
    ]:
        for t in np.arange(0.0, 1.0, 0.102):
            x, y = np.array(a) + (np.array(b) - a) * t
            h = trim.rng.uniform(0.28, 0.71)
            trim.crown((x, y, z), (x, y, z + h), (0.52, 0.45, h), 8, 385)
            points = trim.rng.normal((x, y - 0.43, z + 0.34), (0.19, 0.12, 0.09), (95, 3))
            trim.spray(points, 0.085, trim.rng.choice([8, 8, 2, 12, 13], 95))
    trim.finish()
    # Small plants rooted between the two westwork spires. The painted
    # strip follows the upper ledge without hiding its front drip moulding.
    ledge = plant("ParapetWeeds", 9655)
    for y in (17.48, 18.27, 18.82, 19.28, 20.11, 20.37, 21.06, 21.38, 22.19, 23.01):
        cluster = ledge.rng.normal((-55.31, y, 86.397), (0.144, 0.31, 0.097), (198, 3))
        cluster[:, 2] = np.maximum(cluster[:, 2], 86.356)
        ledge.spray(cluster, 0.118, ledge.rng.choice([0, 4, 7, 7, 8, 8, 2, 6], len(cluster)))
    ledge.finish()

    # Coordinates in range.py before mesh recentering. No floating vines
    # when the optional distant garden elevation is disabled.
    if bpy.data.objects.get("STUDY_Range_GardenArcade"):
        angle = math.radians(-56.188)

        def arcade(u, z):
            return (
                -17.25 + u * math.cos(angle) + 0.25 * math.sin(angle),
                106.73 + u * math.sin(angle) - 0.25 * math.cos(angle),
                z,
            )

        # Centre each vine independently. A single origin for 40 m of
        # elevation loses precision for the four-millimetre branch tips.
        tendrils = [
            [(7.33, 73.5), (6.96, 76.7), (5.21, 78.91), (2.29, 79.2), (0.44, 78.4)],
            [(7.14, 76.1), (7.54, 79.8), (6.4, 83.77), (6.87, 87.46), (8.8, 88.01)],
            [(7.13, 78.7), (9.5, 79.07), (13.65, 79.3), (14.4, 77.93)],
            [(7.4, 65), (7.1, 72), (7.35, 77), (6.46, 78.9), (5.6, 80.5), (6.08, 84.0)],
            [(7.4, 71.6), (7.5, 76.8), (8.6, 78.0), (11.5, 78.8), (11.98, 81.3)],
            [(7.3, 74.4), (7.1, 77.25), (5.3, 78.3), (3.55, 78.8), (2.94, 83.2), (2.2, 86.7)],
            [(7.1, 77.6), (8.7, 78.8), (9.36, 81.5), (8.96, 84.4), (10.2, 87.03)],
            [(21.9, 72.2), (22.4, 77.3), (23.0, 79.8), (23.5, 83.2), (22.0, 86.5)],
            [(21.6, 76.8), (19.0, 78.3), (18.1, 80.1), (17.8, 84.5)],
            [(29.4, 78.6), (29.6, 81.3), (30.1, 84.7), (33.8, 85.4), (35.1, 87.8)],
            [(35.6, 83.2), (35.8, 85.0), (37.1, 88.72), (40.0, 89.22)],
        ]
        for i, path in enumerate(tendrils):
            arcade_vines = plant(f"Arcade_{i}", 9643 + i)
            arcade_vines.vine(arcade, path, 0.91, [0, 8, 2], 0.161)
            arcade_vines.finish()


def build(collection):
    spec = json.loads((Path(__file__).resolve().parents[2] / "specs/masterplan.json").read_text())
    route = np.array([w["xyz"] for w in spec["playable_walkthrough_path"]])
    atlas = _twig_atlas()
    materials = [_leaf_material(name, rgb) for name, rgb in WOODLAND]
    canopies = [_leaf_material(name, rgb, atlas) for name, rgb in WOODLAND[:9]]

    def plant(name, seed, twigs=False):
        return _Plant(collection, name, seed, canopies if twigs else materials, route, twigs)

    _woodland(plant)
    garden = plant("Topiary", 7300, twigs=True)
    garden.clipped(
        bpy.data.objects["STR_FormalGardens"], "MAT_Greybox_Foliage_Hedge", 214, 0.179, [7, 7, 7, 8, 2]
    )
    garden.finish()
    flowers = plant("Flowering", 7302)
    flowers.clipped(
        bpy.data.objects["STR_FormalGardens"],
        "MAT_Greybox_Flower_Border",
        270,
        0.09,
        [8, 7, 13, 13, 13, 6, 12],
    )
    flowers.finish()
    lawn = plant("Boxwood", 7301, twigs=True)
    lawn.clipped(
        bpy.data.objects["STR_SunkenLawn_Hedges"], "MAT_GB_BoxwoodHedge", 201, 0.178, [7, 7, 7, 0, 1]
    )
    lawn.finish()
    _climbers(plant)
    _garden(plant, spec)
