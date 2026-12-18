"""Winter foreground picks projected onto RockHill in Rear A's S,D plane."""

import bpy
import numpy as np

from study.foliage import _Plant
from study.masonry import Block
from study import surfaces
from .mass import A, FRAME, xy
from .upper.common import MAT_CRAG, MAT_ROCK, MAT_RETAINING

# Visible strips (2490,3250)..(2720,3210), (2930,3160)..(3030,3120),
# (3440,3040)..(3705,2905), (3850,2880)..(4010,2805). The worn grass
# between them and the fade towards the right grove are inferred.
TRACE = np.array(
    [
        (-17.15, 115.93),
        (-11.56, 117.47),
        (-6.30, 118.50),
        (-3.77, 118.84),
        (6.77, 120.86),
        (14.14, 126.09),
        (18.06, 126.43),
        (22.71, 128.69),
        (29.6, 131.59),
    ]
)


def clearing(s, d):
    return (
        (d < 147 - 0.019 * (s - 9) ** 2 and -18 < s < 34)
        or (-52 < s < -35 and d < 137)
        or (36 < s < 61 and 132 < d < 149)
    )


def wear():
    """Tint the actual terrain, avoiding a floating ribbon on the uneven bed."""
    obj = bpy.data.objects["P3_RockHill"]
    mesh = obj.data
    verts = np.empty(3 * len(mesh.vertices), dtype="f")
    mesh.vertices.foreach_get("co", verts)
    pts = (verts.reshape(-1, 3)[:, :2] - A.origin[:2]) @ FRAME.T
    mask = np.zeros(len(pts), dtype="f")
    for i, (a, b) in enumerate(zip(TRACE, TRACE[1:])):
        v = b - a
        t = np.clip((pts - a) @ v / (v @ v), 0, 1)
        distance = np.linalg.norm(pts - a - t[:, None] * v, axis=1)
        strength = 0.32 if i % 2 else 0.63
        fade = 1 - t if i == 7 else 1
        mask = np.maximum(
            mask, strength * fade * np.clip((1.36 - distance) / 0.97, 0, 1)
        )
    attr = mesh.attributes.new("RearWear", "FLOAT", "POINT")
    attr.data.foreach_set("value", mask.astype("f"))
    # Only the hill carries the attribute. Elsewhere the factor is zero.
    tree = mesh.materials[MAT_ROCK].node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    base = bsdf.inputs["Base Color"]
    weight = tree.nodes.new("ShaderNodeAttribute")
    weight.attribute_name = attr.name
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.location = (bsdf.location.x - 280, bsdf.location.y + 360)
    weight.location = (mix.location.x - 240, mix.location.y)
    mix.inputs[2].default_value = (0.31, 0.217, 0.116, 1)
    tree.links.new(weight.outputs["Fac"], mix.inputs[0])
    tree.links.new(base.links[0].from_socket, mix.inputs[1])
    tree.links.new(mix.outputs[0], base)


def woodland(group, ground, mats, roots):
    """Narrow evergreens at the ravine and bastion, open crowns on the fringe."""
    rng = np.random.default_rng(4091)
    # Root positions and crown radii in metres. Leave the diagonal open.
    for i, (s, d, r, color) in enumerate(
        [
            (-39, 127, 2.2, 1),
            (-35, 129, 1.85, 1),
            (-38, 133, 2.0, 1),
            (-28, 128, 2.35, 1),
            (-24, 129, 1.75, 1),
            (-31, 132, 2.0, 4),
            (-8.3, 136.5, 4.15, 0),
            (11.2, 147.3, 2.15, 1),
            (20.2, 140.9, 1.9, 1),
            (16, 147, 3.5, 4),
            (24, 146, 2.25, 1),
            (27, 138, 3.25, 2),
            (33.8, 142, 3.9, 0),
            (31, 115.4, 3.25, 4),
            (40, 124, 2.15, 1),
            (55, 151, 2.4, 1),
            (50, 151, 2.2, 1),
            (46, 154, 3.55, 4),
        ]
    ):
        for ds, dd in [(0, 0), *rng.uniform(-2, 2, (18, 2))]:
            x, y = xy(s + ds, d + dd)
            hit = ground(x, y)
            if not hit or hit[1] < 0.62 or hit[2] < 2 * r + 1:
                continue
            if any(
                (x - a) ** 2 + (y - b) ** 2 < (0.78 * (r + c)) ** 2
                for a, b, _, c in roots
            ):
                continue
            z = hit[0]
            depth = r * rng.uniform(2.42, 3.02) if color == 1 else 1.21 * r
            plant = _Plant(group, f"RearCopse{i:02}", 6200 + i, mats, [], twigs=True)
            plant.crown(
                (x, y, z),
                (x, y, z + depth + 0.78 * r),
                (r, r * 0.94, depth),
                color,
                int(195 * r * depth),
                sparse=i == 13,
            )
            plant.finish()
            roots.append((x, y, z, r))
            break


def details(group, ground):
    wear()
    rng = np.random.default_rng(8206)
    b = Block("STUDY_Foliage_RearMeadowStone")
    # Broken riser edges only. These traces do not establish a new route.
    for i, count in zip((0, 2, 4, 6), (12, 6, 19, 10)):
        a, c = TRACE[i : i + 2]
        v = (c - a) / np.linalg.norm(c - a)
        normal = np.array([-v[1], v[0]])
        for t in (np.arange(count) + 0.5) / count:
            p = a + (c - a) * t
            half = rng.uniform(0.62, 0.84)
            points = []
            for side in (-1, 1):
                x, y = xy(*(p + side * normal * half))
                z = ground(x, y)[0]
                points.append(np.array([x, y, z + rng.uniform(0.045, 0.09)]))
            run = np.r_[v @ FRAME, 0] * 0.17
            top = [points[0], points[0] + run, points[1] + run, points[1]]
            b.loft([q - (0, 0, 0.42) for q in top], top, MAT_RETAINING)
    # Winter boulder groups centred at (3020,2970), (3290,2810), (3840,2780).
    for s, d, r in [(-4.2, 124.74, 1.08), (3.12, 131.48, 1.61), (18.23, 129.93, 0.83)]:
        for j in range(7):
            angle = rng.uniform(0, 2 * np.pi)
            size = r if j == 0 else r * rng.uniform(0.22, 0.62)
            a, c = (s, d) + r * (j != 0) * rng.uniform(0.64, 1.22) * np.array(
                [np.cos(angle), np.sin(angle)]
            )
            x, y = xy(a, c)
            z = ground(x, y)[0]
            theta = angle + np.arange(7) * 2 * np.pi / 7
            outline = np.c_[np.cos(theta), 0.78 * np.sin(theta)] * rng.uniform(
                0.82, 1.15, (7, 1)
            )

            def rim(scale, h):
                return [
                    (
                        *xy(a + u * size * scale, c + v * size * scale),
                        z + size * (h + 0.17 * u),
                    )
                    for u, v in outline
                ]

            b.loft_chain([rim(0.84, -0.85), rim(1, 0.24), rim(0.57, 0.78)], MAT_CRAG)
    surfaces.project(b.place(group))
    wood = _Plant(group, "RearDeadfall", 8207, [], [])
    for s, d, ds, dd in [
        (-12, 130, 3.1, 1.4),
        (24, 136, 2.6, -1.4),
        (34, 129, 1.3, 2.1),
    ]:
        last = None
        for t in np.linspace(0, 1, 6):
            x, y = xy(s + t * ds, d + t * dd)
            p = np.array([x, y, ground(x, y)[0] + 0.048])
            if last is not None:
                wood.branch(last, p, 0.12 - 0.075 * t, 0.10 - 0.075 * t, 7)
                if t < 0.7:
                    wood.branch(p, p + (-0.35, 0.25, 0.23), 0.044, 0.014)
            last = p
    wood.finish()
