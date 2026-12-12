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
    ("Hornbeam", (0.129, 0.174, 0.061)),
    ("Evergreen", (0.060, 0.096, 0.050)),
    ("Olive", (0.173, 0.200, 0.067)),
    ("Sage", (0.146, 0.183, 0.105)),
    ("Oak", (0.079, 0.138, 0.046)),
    ("Russet", (0.313, 0.184, 0.098)),
    ("Gold", (0.241, 0.183, 0.046)),
    ("Box", (0.055, 0.091, 0.018)),
    ("Ivy", (0.080, 0.148, 0.019)),
    ("Creeper", (0.17, 0.042, 0.019)),
    ("Copper", (0.184, 0.089, 0.038)),
    ("Wisteria", (0.197, 0.111, 0.304)),
    ("Lilac", (0.369, 0.288, 0.584)),
    ("Daisy", (0.67, 0.61, 0.42)),
]


def _twig_atlas():
    """Six packed masks. Each shoot fits its diamond, down to the petiole.

    Top row: ivy, pendulous petals and flower heads. Bottom: oak, birch, yew.
    Red is coverage, green is vein shading and blue is folded leaflet relief.
    """
    n = 512
    rgba = np.zeros((2 * n, 3 * n, 4), dtype="f")
    rgba[:, :, 3] = 1
    rng = np.random.default_rng(1078)
    y, x = ((np.mgrid[:n, :n] + 0.5) / n).astype("f")
    x -= 0.5

    for slot in range(6):
        j, k = divmod(slot, 3)
        a = rgba[j * n : j * n + n, k * n : k * n + n]

        def blade(p, q, w, tint, shape="leaf"):
            dx, dy = q[0] - p[0], q[1] - p[1]
            length2 = dx * dx + dy * dy
            # Evaluate only the bounds of one leaflet. This keeps the
            # atlas cheap to rebuild even for the fine evergreen tips.
            low = np.floor((np.minimum(p, q) + (0.5, 0) - 1.7 * w) * n).astype(int).clip(0, n)
            high = np.ceil((np.maximum(p, q) + (0.5, 0) + 1.7 * w) * n).astype(int).clip(0, n)
            region = np.s_[low[1] : high[1], low[0] : high[0]]
            X, Y = x[region] - p[0], y[region] - p[1]
            t = (X * dx + Y * dy) / length2
            d = (X * dy - Y * dx) / (w * math.sqrt(length2))
            if shape == "stem":
                inside = abs(d) < 1.0 - 0.64 * t
                shade = tint
            else:
                d += rng.uniform(-0.22, 0.22) * np.sin(math.pi * t)
                width = np.maximum(0, np.sin(math.pi * t)) ** 0.72
                if shape == "oak":
                    width *= (0.61 + 0.65 * t) * (0.91 + 0.16 * np.sin(t * 29 + d))
                if shape == "petal":
                    width *= 0.44 + t
                if shape == "ivy":
                    width = np.minimum(np.maximum(0, np.sin(math.pi * t)) ** 0.48, 2.3 * (1 - t))
                    width *= 0.87 + 0.09 * np.sin(13 * t + d)
                inside = abs(d) < width
                shade = tint * (0.84 + 0.095 * np.sin(3.2 * d) + 0.09 * t)
                shade += np.where(abs(d) < 0.036, 0.13, 0.025 * np.cos(32 * t - 12 * abs(d)))
            mask = (t >= 0) & (t < 1) & inside
            a[region][mask, 0] = 1.0
            a[region][mask, 1] = np.minimum(1.0, shade[mask] if shape != "stem" else shade)
            if shape != "stem":
                fold = np.maximum(0, width - abs(d))
                relief = 0.34 + 0.52 * fold + 0.085 * np.cos(6.28 * t)
                a[region][mask, 2] = relief[mask]

        if slot < 3:
            # A forked, tapering shoot. The species differ in number of
            # internodes, margin, length and branching angle as well as colour.
            blade((0, 0), (0.0, 0.91), 0.012, 0.38, "stem")
            forks = (6, 7, 9)[slot]
            for side in (-1, 1):
                for i in range(forks):
                    v = 0.108 + 0.687 * i / forks + rng.uniform(-0.033, 0.033)
                    r = rng.uniform(0.27, 0.398) * min(1, (v + 0.075) * 3.25, (0.86 - v) * 1.96)
                    p = np.array((0, v))
                    q = p + (side * r, rng.uniform(0.092, 0.165))
                    blade(p, q, 0.006, 0.48, "stem")
                    leaves = (3, 4, 5)[slot]
                    for leaf in range(2 * leaves):
                        direction = (-1) ** leaf
                        start = p + (q - p) * (0.07 + 0.86 * leaf / (2 * leaves))
                        angle = math.atan2(q[1] - v, q[0]) + direction * rng.uniform(0.52, 1.39)
                        size = (0.107, 0.092, 0.072)[slot] * rng.uniform(0.74, 1.10)
                        end = start + size * np.array((math.cos(angle), math.sin(angle)))
                        if abs(end[0]) > min(1.13 * end[1], 0.69 * (1 - end[1])):
                            end = 0.57 * end + 0.43 * start
                        blade(
                            start,
                            end,
                            size * (0.29, 0.26, 0.192)[slot],
                            rng.uniform(0.66, 1.07),
                            "oak" if slot == 0 else "leaf",
                        )
            blade((0, 0.835), (0, 0.959), 0.030, 0.92)
        elif slot == 3:
            blade((0, 0), (0, 0.29), 0.013, 0.45, "stem")
            for sign in (-1, 1):
                blade((0, 0.22), (0.41 * sign, 0.397), 0.118, 0.85, "ivy")
                blade((0, 0.23), (0.26 * sign, 0.61), 0.127, 0.87, "ivy")
            blade((0, 0.2), (0, 0.956), 0.221, 0.91, "ivy")
        elif slot == 4:
            for side in (-1, 1):
                blade((0, 0.02), (0.2 * side, 0.576), 0.157, 0.87, "petal")
            blade((0, 0.06), (0, 0.89), 0.189, 0.97, "petal")
        else:
            for theta in np.linspace(0, math.tau, 12, endpoint=False):
                blade(
                    (0, 0.428),
                    (0.29 * math.cos(theta), 0.428 + 0.29 * math.sin(theta)),
                    0.058,
                    rng.uniform(0.81, 1),
                    "petal",
                )
            a[x**2 + (y - 0.428) ** 2 < 0.008, 1] = 0.47
        # Isolate the tiles from each other at mip levels.
        a[abs(x) > np.minimum(1.23 * y, 0.817 * (1 - y)), :2] = 0

    atlas = bpy.data.images.new("STUDY_Foliage_Bough", 3 * n, 2 * n, alpha=False)
    atlas.colorspace_settings.name = "Non-Color"
    atlas.pixels.foreach_set(rgba.ravel())
    atlas.update()
    atlas.pack()
    return atlas


def _leaf_material(name, rgb, atlas=None, twigs=True):
    if atlas:
        # Each spray includes a dark branch and an average leaflet fold in
        # the packed green channel. Allow for that loss in the canopy tint.
        if twigs:
            # Lift the green canopy under diffuse light. Retain the
            # more reflective amber flush of the autumn specimens.
            gain = 1.31 if name in ("Gold", "Russet") else 1.54
            rgb = tuple(c * gain for c in rgb)
            name += "_Spray"
        rgb = tuple(c * boost for c, boost in zip(rgb, (1.28, 1.30, 1.29)))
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
    ramp.color_ramp.elements[0].color = (rgb[0] * 0.67, rgb[1] * 0.71, rgb[2] * 0.76, 1)
    ramp.color_ramp.elements[1].color = (rgb[0] * 1.52, rgb[1] * 1.41, rgb[2] * 1.26, 1)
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
        # Fold each individual leaf independently. A tree-sized spray
        # with one flat highlight reads as a single enormous blade.
        bump = tree.nodes.new("ShaderNodeBump")
        bump.location = (-324, -139)
        bump.inputs["Strength"].default_value = 0.61
        bump.inputs["Distance"].default_value = 0.012 if twigs else 0.004
        tree.links.new(split.outputs[2], bump.inputs["Height"])
        tree.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    tree.links.new(color, bsdf.inputs["Base Color"])
    # Thin leaf tissue transmits part of the illumination from the other face.
    trans = tree.nodes.new("ShaderNodeBsdfTranslucent")
    trans.location = (-380, 480)
    tree.links.new(color, trans.inputs["Color"])
    if atlas:
        tree.links.new(bump.outputs[0], trans.inputs["Normal"])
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

    def __init__(self, collection, name, seed, leaves, route, twigs=False, grass=False):
        self.collection, self.name = collection, name
        self.rng = np.random.default_rng(seed)
        self.materials = leaves
        self.route = route
        self.twigs, self.grass = twigs, grass
        self.pale = False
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

    def spray(self, centers, length, color, width=0.66, direction=None):
        rng, n = self.rng, len(centers)
        if not n:
            return
        # An ovate silhouette with a pointed tip. Vary the petiole and roll
        # independently, so there are no parallel planes along a canopy rim.
        axis = _unit(rng.normal(size=(n, 3))) if direction is None else _unit(direction)
        across = _unit(np.cross(axis, rng.normal(size=(n, 3))))
        across[np.cross(axis, across)[:, 2] < 0] *= -1
        long = np.broadcast_to(length, (n,)) * rng.uniform(0.64, 1.35, n)
        axis *= long[:, None]
        across *= (long * width * rng.uniform(0.35, 0.62, n))[:, None]
        if direction is not None:
            centers = centers + 0.4 * axis
        self.leaves.append(
            np.stack(
                (centers - 0.4 * axis, centers - across, centers + 0.6 * axis, centers + across),
                axis=1,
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
                [bpy.data.materials["STUDY_Foliage_Birch" if self.pale else "MAT_GB_TreeTrunk"]],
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
                (((lo + hi) / 2 - a)[:, :2] * d[:2]).sum(axis=1) / max(np.dot(d[:2], d[:2]), 1e-6),
                0,
                1,
            )
            feet = a + t[:, None] * d
            keep &= np.any(
                (lo > feet + (0.40, 0.40, 2.30)) | (hi < feet - (0.40, 0.40, 0.15)), axis=1
            )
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
        if not self.grass:
            uv = obj.data.uv_layers.new(name="Botanical", do_init=False)
            coord = np.array([(0.5, 0.0), (1.0, 0.40), (0.5, 1.0), (0.0, 0.40)], dtype="f")
            t = tints[keep]
            if self.twigs:
                slot = np.take([1, 2, 1, 1, 0, 1, 0, 1, 0], t)
            else:
                slot = np.where(t == 13, 5, np.where((t == 11) | (t == 12), 4, 3))
            offset = np.stack((slot % 3, slot // 3), axis=1).astype("f")
            uv.data.foreach_set("uv", ((coord + offset[:, None, :]) / (3, 2)).astype("f").ravel())
        obj.data.polygons.foreach_set("material_index", inverse.astype(np.int32))
        obj["foliage_cards"] = True

    def crown(self, root, center, radii, color, count, sparse=False, density=1.0):
        """Grow laterals on a crooked leader, then attach sprays to the branch network.

        Open crowns show another order of woody forks. Yew carries horizontal
        whorls on a dominant leader. Broadleaf scaffold branches turn upwards.
        """
        rng = self.rng
        root, center, radii = [np.asarray(p, dtype=float) for p in (root, center, radii)]
        radius = min(radii[:2])
        small = radius < 0.85
        yew = color == 1
        girth = radius * rng.uniform(0.031, 0.051) * (0.71 if sparse else 1)
        dz = radii[2]
        base = center - (0, 0, 0.81 * dz)
        base[:2] = root[:2] * 0.77 + center[:2] * 0.23
        base[:2] += rng.normal(0, 0.05 * radius, 2)
        base[2] = max(base[2], root[2] + 0.06 * dz)
        root_knee = root * 0.40 + base * 0.60
        root_knee[:2] += rng.normal(0, 0.034 * radius, 2)
        self.branch(root - (0, 0, min(0.95, 0.32 * dz)), root_knee, girth * 1.23, girth * 0.96, 9)
        self.branch(root_knee, base, girth * 1.01, girth * 0.91, 8)
        # Buttress roots break up the cut-off cylindrical trunk/soil junction.
        if radius > 1.2 and base[2] > root[2] + 0.7:
            for theta in np.arange(0, math.tau, 1.17):
                elbow = root * 0.76 + root_knee * 0.24
                foot = root + (math.cos(theta) * 2.4 * girth, math.sin(theta) * 2.4 * girth, -0.12)
                self.branch(elbow, foot, 0.79 * girth, 0.43 * girth)
        spine = [base]
        for i in range(1, 7):
            tip = base + (center + (0, 0, 0.84 * dz) - base) * (i / 6)
            tip[:2] += rng.uniform(-0.036, 0.036, 2) * radius * (0.55 if yew else 1.55)
            self.branch(spine[-1], tip, girth * (0.97 - i * 0.14), girth * (0.84 - i * 0.13), 6)
            spine.append(tip)

        n = 28 if sparse else 5 if small else min(24, max(13, count // 390))
        shoots, parents = [], []
        phase = rng.uniform(0, math.tau)
        lean = rng.normal(0, 0.069, 2)
        for i in range(n):
            t = (i + 0.5) / n
            z = -0.75 + 1.52 * t + rng.normal(0, 0.055)
            theta = phase + 2.39996 * i + rng.uniform(-0.53, 0.53)
            outward = np.array((math.cos(theta), math.sin(theta), 0))
            lateral = np.array((-outward[1], outward[0], 0))
            reach = (1.03 - 0.82 * t) if yew else math.sqrt(max(0.11, 1 - z * z))
            reach *= rng.uniform(0.69, 0.94)
            offset = outward * reach + (0, 0, z)
            offset[:2] += lean * t
            node = center + offset * radii
            # Stagger the branch collars down the trunk. A broadleaf
            # lateral bows up from below its terminal cluster.
            level = 5.82 * t if yew else 4.68 * t - rng.uniform(0.0, 1.12)
            anchor = max(0, int(level))
            branch = spine[anchor] + max(0, level - anchor) * (spine[anchor + 1] - spine[anchor])
            fork = (
                branch + rng.uniform(0.34, 0.60) * (node - branch) + radii * rng.normal(0, 0.078, 3)
            )
            if not yew:
                fork[2] -= dz * (0.048 if sparse else 0.056)
            self.branch(branch, fork, girth * 0.40, girth * 0.24, 5)
            self.branch(fork, node, girth * 0.27, girth * 0.079, 4)
            parents.append(fork)
            shoots.append(node)
            for j in range(2 if small else 7 if sparse else 5):
                start = fork + rng.uniform(0.05, 0.88) * (node - fork)
                side = (-1) ** j * rng.uniform(0.099, 0.38)
                end = start + radii * (outward * rng.uniform(0.08, 0.25) + lateral * side)
                end[2] += dz * (rng.uniform(-0.083, 0.066) if yew else rng.uniform(0.022, 0.29))
                self.branch(start, end, girth * 0.145, girth * 0.048, 3)
                parents.append(start)
                shoots.append(end)
                if sparse:
                    for k in range(5):
                        spur = start + (end - start) * (0.40 + 0.15 * k)
                        twig = spur + radii * rng.uniform((-0.13, -0.13, 0.034), (0.13, 0.13, 0.21))
                        self.branch(spur, twig, girth * 0.079, girth * 0.024, 3)
                        parents.append(spur)
                        shoots.append(twig)
        # Crown size controls both shoot length and density. Use smaller
        # sprays on exposed tips and retain shadows under the canopy.
        size = math.sqrt((128 if self.twigs else 81) * radii[0] * dz / count) * density
        # Specimens on the procession stair and the connecting wing
        # are seen within a metre or two from the walk. Keep a tighter
        # ramification and shorter twig lengths here.
        if self.twigs and radius > 1.0 and not sparse:
            # Shorten the flushes on the large meadow trees. A single
            # broad triangular spray is conspicuous in the lower canopy.
            if root[1] < -32 and size > 0.57:
                size = min(0.764, size * 0.89)
            if 6.0 < root[0] < 32 and -119 < root[1] < -88:
                count = max(count, min(12500, int(2800 + 550 * radius * dz)))
                size = min(0.286, size)
            elif -33 < root[0] < -17 and 49 < root[1] < 62:
                count = max(count, 4900)
                size = min(0.303, size)
            elif -29 < root[0] < -24 and 3 < root[1] < 7:
                # The young olive at the head of the court steps.
                count = max(count, 6450)
                size = min(0.235, size)
            elif -18 < root[0] < 38 and 50 < root[1] < 66:
                # Viewed against the skylight in above.png. Several
                # mature crowns overlap here, so let light between them.
                size = min(0.615, size)

        if sparse:
            size *= 0.33
        index = rng.integers(len(shoots), size=count)
        start, end = np.asarray(parents)[index], np.asarray(shoots)[index]
        roots = start + (end - start) * np.sqrt(rng.random((count, 1)))
        dist = np.linalg.norm((roots - center) / radii, axis=1)
        size = size * np.clip(1.55 - 0.66 * dist, 0.59, 1.20)
        direction = _unit(end - start) * 0.68 + rng.normal(0, 0.75, roots.shape)
        if yew:
            direction[:, 2] *= 0.59
        tint = np.full(count, color)
        if color in (5, 6):
            tint[rng.random(count) < 0.13] = 2
        elif color != 1:
            tint[rng.random(count) < 0.089] = 0
        if self.twigs and not sparse:
            # A second flush grows from an actual first-order shoot,
            # preventing detached cards outside the woody branch envelope.
            pivot = count // 3
            self.spray(roots[:pivot], size[:pivot], tint[:pivot], direction=direction[:pivot])
            primary = self.leaves[-1]
            source = rng.integers(pivot, size=count - pivot)
            basal = primary[source, 0]
            roots[pivot:] = basal + rng.uniform(0.27, 0.89, (len(source), 1)) * (
                primary[source, 2] - basal
            )
            direction[pivot:] += 0.58 * direction[source]
            self.spray(
                roots[pivot:], size[source] * 0.80, tint[pivot:], direction=direction[pivot:]
            )
        else:
            self.spray(roots, size, tint, direction=direction)
        return spine[5]

    def clipped(self, obj, slot, density, length, color):
        """Distribute sprays by actual surface area, including the clipped arch intrados."""
        rng = self.rng
        me = obj.data
        me.calc_loop_triangles()
        p = np.array([obj.matrix_world @ v.co for v in me.vertices])
        f = np.array(
            [
                t.vertices[:]
                for t in me.loop_triangles
                if me.materials[t.material_index].name == slot
            ]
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
        normal = _unit(cross[picks])
        pts -= normal * rng.uniform(0.0, 0.12 * length, (n, 1))
        towards = rng.normal(size=(n, 3))
        towards += normal * (np.abs((towards * normal).sum(axis=1)) + 0.43)[:, None]
        towards[:, 2] += 0.18
        tints = rng.choice(color, size=n)
        self.spray(pts, length, tints, width=0.71, direction=towards)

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
            # Connect the old stems to the face beneath the mouldings.
            # South walls use increasing X and west walls increasing Y.
            # The arcade and drum follow a counter-clockwise perimeter.
            if i % 5 == 0:
                tangent = np.asarray(wall(u + 0.04, z)) - wall(u - 0.04, z)
                inward = _unit(np.array((-tangent[1], tangent[0], 0)))
                if tangent[1] > 0:
                    inward *= -1
                self.branch(c, c + inward * 0.37, 0.012, 0.019, 4)
            last = c
            if rng.random() < 0.12:
                continue
            r = width * scale * rng.uniform(0.45, 1.34)
            side = rng.choice([-1, 1])
            end = np.array(wall(u + side * r, z + r * rng.uniform(-0.62, 0.86)))
            # Each lateral now physically connects its leaves to the
            # main stem. Thin runners alternate along the support.
            self.branch(c, end, 0.010, 0.0035, 3)
            n = int(46 * r + 6)
            pts = c + (end - c) * rng.random((n, 1))
            directions = rng.normal(size=(n, 3))
            directions[:, 2] += rng.uniform(-0.55, 0.22)
            color = palette[
                int(t * len(palette)) if rng.random() < 0.86 else rng.integers(len(palette))
            ]
            if color in (9, 10):
                color = rng.choice([color, color, color, 5, 6, 2], n)
            self.spray(pts, leaf_size * rng.uniform(0.91, 1.30), color, 0.86, directions)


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
    colors = (3, 2, 5, 5, 0, 2, 3, 4, 1, 0, 6, 4, 5, 5, 0, 4, 0, 4, 1, 1, 4, 5, 0, 1)
    crowns = sorted(
        (
            o
            for o in bpy.context.scene.objects
            if o.name.startswith("FOL_") and "Trunk" not in o.name
        ),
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
        leader = None
        for j, (center, radii) in enumerate(lobes):
            new = plant(obj.name[4:] + f"_{j:02d}", 6000 + 100 * i + j, twigs=True)
            x, y = center[:2]
            nearest = min(roots, key=lambda p: math.dist(center[:2], p[:2])) if roots else None
            if nearest is None or math.dist(center[:2], nearest[:2]) > (4 if garden else 2):
                root = (x, y, _ground(x, y))
            else:
                root = nearest
            # T03/04 have visibly open branch networks and T13/14 pale,
            # slender trunks on the narrow strip east of the court.
            sparse = tree in (3, 4, 11)
            new.pale = tree in (1, 3, 4, 7, 11, 13, 14)
            if tree in (4, 13, 14):
                radii *= (1.08, 0.91, 1.02)
            if tree == 10:
                radii[0] *= 0.92
            if tree == 19:
                # Keep the measured canopy at x815..855 on the pavilion.
                # The inferred stem was inside the WP05 walkway. Move
                # the foot into the upslope verge beside the turning.
                root = (-0.81, -73.24, _ground(-0.81, -73.24))
            if tree == 15 and leader is not None:
                # Upper autumn boughs fork from the green veteran, with
                # one common trunk rather than a second stem through soil.
                root = leader
            # Native lower view x1110..1280, y487..603. Keep the rocky
            # shoulders visible above the stair. Retain the woody roots.
            if obj.name == "FOL_Cluster_C05" and j < 3:
                center[2] -= radii[2] * 0.39
                radii *= (0.65, 0.69, 0.48)
            if garden:
                color, count = (0, 2, 8, 0)[j % 4], 3450
            elif tree:
                color = 5 if tree == 15 and j else colors[tree - 1]
                count = min(15400, int(3900 + 320 * radii[0] * radii[2]))
                if sparse:
                    count = 1900
            else:
                color = (0, 1, 4, 0, 3, 4, 1)[(j + 2 * i) % 7]

            density = 0.76 if tree in (13, 14) else 0.83 if tree == 5 else 1.0
            if obj.name.startswith("FOL_Cluster_C01"):
                radii[:2] *= 1.24
            if not tree and not garden:
                count = 5100 if y < -94 else 3000
            leader = new.crown(root, center, radii, color, count, sparse, density)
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
        (-13, -107, 3.4, 4.2, 0.3, 1),
        (-7, -98, 2.4, 2.3, 0.4, 1),
        (-2.5, -105, 2.6, 2.7, 0.4, 0),
        (9, -104, 2.1, 2.5, 0.2, 4),
        (13, -102, 1.6, 3.1, 0.1, 1),
        (24, -116, 3.5, 4.0, 0.6, 4),
        (31.5, -112, 3.2, 4.4, 0.4, 1),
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
        (15, -63, 3.7, 4.6, 0.3, 1),
        (20, -64, 4.7, 5.1, 0.4, 0),
        (29, -45, 3.6, 4.7, 0.3, 4),
        (33, -34, 3.7, 4.6, 0.1, 0),
        # Aerial. Single court specimen and the foliage behind the roof ridge.
        (-26.9, 4.6, 1.85, 1.83, 2.30, 2),
        (-29.8, 59, 2.2, 3.8, 1.5, 0),
        (-22.4, 52.5, 3.6, 4.7, 1.4, 0),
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
        (-14, -110, 2.5, 3.5, 0.2, 4),
        (-6, -108, 1.9, 2.3, 0.4, 1),
        (6, -112, 1.0, 0.95, 0.1, 0),
        (11, -109, 2.3, 3.6, 0.2, 1),
        (26, -112, 2.9, 3.6, 0.2, 0),
        (35, -113, 4.2, 5.3, 0.2, 1),
        (38, -116, 4.4, 5.9, 0.2, 1),
        (42, -111, 5.6, 7.7, 0.2, 0),
        # Clumps on the exposed slopes above the blind arches.
        (-40, -39, 3.1, 4.7, 0.2, 4),
        (-21, -39, 3.4, 4.3, 0.1, 0),
        (-9, -43, 3.5, 4.1, 0.4, 4),
        (8, -53, 3.1, 4.6, 0.3, 4),
        (16, -56, 2.3, 2.8, 0.1, 0),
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
        (-31, -111, 1.8, 1.3, 0.0, 0),
        (-27, -111, 1.9, 2.0, 0.0, 4),
        (-8, -114, 1.1, 1.1, 0.0, 0),
        (-1, -111, 1.0, 1.2, 0.0, 4),
        (12.7, -110, 1.3, 2.5, 0.1, 4),
        (24, -109, 2.9, 2.25, 0.4, 1),
        (34, -115, 4.6, 8.6, 0.6, 4),
        (37, -110, 6.4, 11.6, 2.2, 0),
        (-52, -44, 4.6, 5.8, 0.05, 4),
        (-56, -52, 3.9, 4.4, 0.1, 0),
        (-39, -46, 4.4, 5.3, 0.5, 4),
        (-32, -44, 3.9, 4.5, 0.2, 1),
        (-15, -50, 3.2, 3.7, 0.7, 4),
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
        # Lower view x1390–1550, y300–380: the wooded fold under the
        # east range lies well behind the foreground meadow trees.
        (61, -56, 5.5, 8.6, 0.6, 4),
        (66, -53, 4.3, 9.5, 0.6, 0),
        (71, -17, 6.9, 10.2, 0.7, 4),
        (78, -12, 6.3, 8.3, 0.7, 0),
        (82, -10, 5.4, 8.8, 1.1, 1),
        (87, -8, 4.9, 7.1, 1.2, 4),
        (92, -10, 5.7, 10.1, 0.9, 0),
        (95, -4, 5.0, 7.8, 0.5, 4),
        (103, -6, 6.3, 6.2, 0.6, 1),
        # Western edge grove inferred from the garden shadow in the
        # enhanced crop. Roots on the measured 60 m shelf, away from paths.
        (-77.2, 43.7, 6.6, 7.5, 3.4, 4),
        # Lower, spreading crowns reach 72–75 m here. The low sun
        # clears them at the eastern end of the 65.4 m terrace.
        (-73.4, 49.0, 5.6, 4.95, 3.70, 0),
        (-69, 52.7, 4.3, 4.23, 3.50, 4),
        (-74, 57.2, 4.2, 5.6, 2.21, 0),
        (-68.4, 61.2, 4.9, 5.55, 3.47, 4),
        (-65.8, 64.2, 4.7, 6.9, 4.07, 0),
        # Scrubby understorey at the wing's SE end, Z=64 m. Keep the
        # path through the garden mouth and the buttress returns open.
        (-22.4, 54.8, 1.95, 1.6, 0.1, 4),
        (-20.1, 54.5, 2.25, 2.3, 0.2, 0),
        (-19.7, 52.1, 1.34, 1.48, 0.2, 8),
        (-16.2, 54.5, 2.9, 3.9, 0.1, 0),
        (-15.4, 51.4, 1.8, 2.2, 0.0, 4),
        (-18.4, 55.0, 2.1, 5.5, 0.95, 4),
        (-14.6, 55.2, 2.8, 5.1, 0.2, 0),
        # The wooded skirts touch the low meadow at x0..620 and again
        # right of the stairs at x1150..1683. The small isolated T05
        # remains in front of the woodland.
        (-58.8, -111.2, 3.5, 6.8, 0.2, 4),
        (-61.1, -107.8, 4.6, 8.1, 0.3, 0),
        (-42.8, -106, 3.9, 6.7, 0.1, 4),
        (-23, -105.3, 4.7, 6.5, 0.6, 2),
        (-17.3, -111.1, 2.5, 3.4, 0.1, 4),
        (21.4, -113.4, 2.6, 3.7, 0.2, 4),
        (28.6, -115.3, 3.6, 4.8, 0.1, 4),
        (36, -112.4, 4.8, 7.1, 0.3, 1),
        (45.1, -116.5, 5.1, 7.3, 0.1, 4),
        (51.2, -118.2, 5.5, 7.1, 0.1, 0),
        # Small groups along the scree margins, stepped down into the
        # central opening. Leave the ledges at x878–912 completely clear.
        (-13.1, -110.5, 1.2, 1.3, 0.2, 0),
        (-8.5, -107.2, 1.4, 1.6, 0.1, 3),
        (-3.3, -110.4, 1.65, 1.8, 0.1, 4),
        (-0.6, -106.5, 1.9, 2.0, 0.2, 0),
        (7.1, -108.4, 2.1, 2.3, 0.0, 3),
        (12.5, -115.3, 1.45, 1.6, 0.1, 4),
        (14.1, -98.6, 1.8, 2.3, 0.1, 4),
        (21.8, -98.1, 1.95, 2.27, 0.1, 4),
        (23.7, -106.4, 1.6, 2.1, 0.2, 0),
        (28.6, -110.7, 1.45, 2.1, 0.2, 0),
        # The return behind the east turret meets the trees at the
        # gallery base. Aerial x4100–4280, y580–980 and lower T23.
        (34.2, 2.8, 3.6, 4.3, 0.27, 4),
        (38.8, 3.0, 4.0, 5.1, 0.52, 0),
        (43.1, 2.1, 3.1, 2.8, 0.28, 1),
        (74.3, 6.2, 4.7, 6.3, 0.32, 4),
    ]
    for i, (x, y, r, h, clear, color) in enumerate(planting):
        z = _ground(x, y)
        new = plant(f"Canopy_{i:02d}", 9500 + i, twigs=True)
        # Keep similar leaflet sizes on secondary trees and specimens.
        if y < -6:
            count = min(8200, int(1280 + 154 * r * h))
        else:
            count = min(6600, int(2300 + 157 * r * h))
        new.crown((x, y, z), (x, y, z + h + clear), (r, r * 0.93, h), color, count)
        new.finish()


def _climbers(plant):
    # Westwork ivy above the south lean-to. The two oculi remain visible.
    west = plant("Westwork", 8400)

    def turret(y, z):
        return (-57.88 + 0.76 * np.clip((y - 11.80) / 0.12, 0, 1), y, z)

    west.vine(
        turret, [(10.95, 69.8), (11.43, 72.5), (11.15, 74), (11.62, 75.6)], 0.65, [8, 6, 10, 9]
    )
    west.vine(turret, [(11.35, 70), (11.08, 72), (10.46, 74.7)], 0.51, [0, 8, 10])
    west.vine(turret, [(11.2, 71.2), (11.93, 73.1), (12.57, 74.3), (12.33, 76.2)], 0.56, [2, 10, 9])
    west.vine(
        turret, [(11.52, 70.7), (12.37, 72.3), (13.5, 73.58), (13.34, 74.86)], 0.63, [0, 2, 10, 9]
    )
    west.vine(turret, [(12.02, 72.9), (13.87, 74.4), (14.4, 75.4)], 0.44, [5, 10, 9])
    west.vine(
        turret, [(11.52, 71.8), (11.8, 73.6), (10.91, 75.04), (11.3, 76.16)], 0.65, [8, 10, 9]
    )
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
            return (x + u, y - 0.035, z)

        def flank(u, z):
            w = 0.62 if z < 66 else 0.56 if z < 71.4 else 0.46 if z < 75.7 else 0.36
            return (x - w - 0.029, 8.72 + u, z)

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
            pier.vine(
                flank, [(0.5, 65), (0.19, 69.6), (-0.25, 72.4), (0.2, 75.5)], 0.58, [0, 8, 10, 8]
            )
            pier.vine(
                front,
                [(0.22, 66.6), (0.63, 69.1), (0.42, 72.7), (0.09, 75.0), (-0.38, 77.1)],
                0.76,
                [2, 8, 8, 5],
            )
            pier.vine(
                flank,
                [(0.08, 66.4), (0.22, 69.7), (-0.21, 73.4), (0.03, 77.8)],
                0.75,
                [8, 0, 2, 10],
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
    gate.vine(
        lambda u, z: (-12.59, u, z),
        [(2.56, 61.4), (2.76, 65.5), (2.3, 68.1), (0.64, 69.93), (-1.5, 69.85)],
        0.51,
        [7, 8, 2, 8],
    )
    for y in gate.rng.uniform(-2.77, 2.6, 112):
        z = 69.87 - 0.148 * y * y + gate.rng.uniform(-0.12, 0.14)
        depth = gate.rng.uniform(0.24, 1.3) * (0.68 if abs(y) < 1 else 1.0)
        x = gate.rng.uniform(-12.91, -12.66)
        n = int(68 * depth)
        # Racemes hang from the supporting vine. Each flower emerges
        # from the central stalk, smaller and paler towards its tip.
        base = np.array((-12.59, y, 69.8 - 0.138 * y * y))
        stalk = np.array((x, y, z))
        tip = stalk + (-0.059, gate.rng.uniform(-0.077, 0.077), -depth)
        gate.branch(base, stalk, 0.013, 0.007, 4)
        gate.branch(stalk, tip, 0.008, 0.003, 3)
        t = np.linspace(0.0, 1, n)
        angle = np.arange(n) * 2.4
        pts = stalk + (tip - stalk) * t[:, None]
        direction = np.stack((np.cos(angle), np.sin(angle), -0.61 - 0.74 * t), axis=1)
        tint = np.where(t > gate.rng.uniform(0.24, 1.3, n), 12, 11)
        gate.spray(pts, 0.135 * (1.14 - 0.59 * t), tint, 0.86, direction)
    gate.finish()


def _lawn_hedges(plant):
    """Clip the garden ends and keep a person-sized opening on the south edge."""
    obj = bpy.data.objects["STR_SunkenLawn_Hedges"]
    # Native lower plate. At Y=-122.8, the tree-side topiary and the
    # stair posts reach y=712/707/709 (Z=3.92/4.26/4.15 m). The paving
    # and stone beneath the hedge stay in the original study positions.
    for v in obj.data.vertices:
        x, y, z = v.co
        if -123.7 < y < -121.9 and z > 3.0:
            v.co.z = 3.90 if x < 0 else 4.10
        elif y < -162.9 and z <= 1.0:
            # At y=-163.55 the clipped ends are near x322..350. Give
            # the break extra clearance to accommodate the projecting shoots.
            if abs(x + 13.75) < 0.005:
                v.co.x = -13.42
            elif abs(x + 12.80) < 0.005:
                v.co.x = -11.72
            if z > 0:
                v.co.z = 1.13
    obj.data.update()
    lawn = plant("Boxwood", 7301, twigs=True)
    lawn.clipped(obj, "MAT_GB_BoxwoodHedge", 156, 0.146, [7, 7, 7, 7, 4])
    lawn.finish()


def _herbaceous_border(plant, features):
    """The garden reference shows white and blue heads above deep green foliage."""
    obj = bpy.data.objects["STR_FormalGardens"]
    flowers = plant("Flowering", 7302)
    rng = flowers.rng
    flowers.clipped(obj, "MAT_Greybox_Flower_Border", 540, 0.109, [4, 7, 8, 8, 8])
    # The underlying greybox clumps now represent leaves shaded by the
    # flowers. Replace the pale solid colour only on the copied garden.
    for polygon in obj.data.polygons:
        if obj.data.materials[polygon.material_index].name == "MAT_Greybox_Flower_Border":
            polygon.material_index = obj.data.materials.find("MAT_Greybox_Foliage_Hedge")
    for bed in features["scale_markers"]["flower_borders"]:
        a, b = map(np.array, (bed["a_xy"], bed["b_xy"]))
        side = _unit(np.array((a[1] - b[1], b[0] - a[0])))
        for station, offset, r, h, role in bed["plantings"]:
            if role != "MAT_Greybox_Flower_Border":
                continue
            xy = a + station * (b - a) + side * offset
            z = bed["z"] + 0.12 + h * 0.45
            for _ in range(round(137 * r)):
                angle = rng.uniform(0, math.tau)
                d = math.sqrt(rng.uniform(0.0, 0.93))
                x, y = xy + d * r * np.array((math.cos(angle), 0.88 * math.sin(angle)))
                base = np.array((x, y, z + 0.52 * h * math.sqrt(1 - d * d) - 0.045))
                tip = base + rng.uniform((-0.052, -0.052, 0.096), (0.052, 0.052, 0.235))
                flowers.branch(base, tip, 0.004, 0.002, 3)
                # Three leaves form a collar below each head.
                roots = base + (tip - base) * np.array([[0.29], [0.44], [0.62]])
                directions = rng.normal(0, 1, (3, 3))
                directions[:, 2] = rng.uniform(0.1, 0.76, 3)
                flowers.spray(roots, rng.uniform(0.064, 0.12), 8, 0.72, directions)
                tint = rng.choice([13, 13, 13, 12, 6])
                if tint == 13:
                    flowers.spray(tip[None, :], rng.uniform(0.089, 0.145), 13, 1.02)
                else:
                    roots = np.repeat(tip[None, :], 6, axis=0)
                    flowers.spray(roots, 0.055, tint, 0.86, rng.normal(size=(6, 3)))
    flowers.finish()


def _garden(plant, spec):
    """Reinforce the planted strips at the L return and along the arcade."""
    features = next(
        s["architectural_features"]
        for zone in spec["zones"]
        for s in zone["structures"]
        if s["id"] == "STR_FormalGardens"
    )
    _herbaceous_border(plant, features)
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
    rear = plant("RearGarden", 9642, twigs=True)
    for x, y, z, w, h in [
        (-33, 83, 64.5, 2.6, 2.7),
        (-34, 84, 64.5, 2.8, 3.4),
        (-31, 80.6, 64.5, 3.0, 3.5),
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
            u -= 2.77  # New spring line datum on the rear arcade.
            return (
                -17.25 + u * math.cos(angle) + 0.31 * math.sin(angle),
                106.73 + u * math.sin(angle) - 0.31 * math.cos(angle),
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
    materials = [_leaf_material(name, rgb, atlas, twigs=False) for name, rgb in WOODLAND]
    canopies = [_leaf_material(name, rgb, atlas) for name, rgb in WOODLAND[:9]]

    def plant(name, seed, twigs=False):
        return _Plant(collection, name, seed, canopies if twigs else materials, route, twigs)

    from study.surfaces import Graph

    bark = bpy.data.materials.new("STUDY_Foliage_Birch")
    g = Graph(bark)
    grain = g.noise(g.node("NewGeometry", -4).outputs["Position"], 7.6, 4)
    g.bump(grain, 0.017)
    g.finish(
        g.mix(g.spread(grain, 0.32, 0.55), (0.108, 0.084, 0.05, 1), (0.33, 0.28, 0.20, 1)), 0.86
    )
    _woodland(plant)
    # In the enhanced study the rear gate crown remains visible above
    # topiary T2 at native x388–459, y1127–1177. Clip the upper shoots
    # and backing together, preserving the root line and every walkway.
    formal = bpy.data.objects["STR_FormalGardens"]
    mesh = formal.data
    slot = mesh.materials.find("MAT_Greybox_Foliage_Hedge")
    for i in {i for f in mesh.polygons if f.material_index == slot for i in f.vertices}:
        v = mesh.vertices[i]
        x, y, z = v.co
        if -40.0 < x < -34.4 and 71.1 < y < 75.81 and z > 65.45:
            v.co.z = 65.45 + (z - 65.45) * 0.58
    mesh.update()
    garden = plant("Topiary", 7300, twigs=True)
    garden.clipped(
        bpy.data.objects["STR_FormalGardens"],
        "MAT_Greybox_Foliage_Hedge",
        239,
        0.123,
        [7, 7, 7, 8, 2],
    )
    garden.finish()
    _lawn_hedges(plant)
    _climbers(plant)
    _garden(plant, spec)
