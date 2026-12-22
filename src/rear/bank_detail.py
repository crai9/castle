"""Local changes of bedrock, soil and vegetation at three rear approaches.

The accepted relief is the support surface. All added chips and plants belong
to the planting collection and use independent seeds, leaving the groves intact.
"""

from math import cos, sin, tau

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from study import surfaces
from study.foliage import _Plant
from study.masonry import Block
from .mass import A, FRAME, xy
from .upper.common import MAT_ROCK

# Centre and radii in the Rear A ground plane. The outer quarter fades into
# the original hill. The long dimension of the stair follows its ascent.
PATCHES = (
    (-21.0, 158.0, 12.0, 9.5),  # beneath the enclosure
    (31.0, 195.0, 11.0, 15.0),  # lantern stair
    (-84.0, 223.0, 8.0, 11.0),  # bend between the cones and gable
)
COVER = "Rear_BankCover"
SLOPE = "Rear_BankSlope"
HOLLOW = "Rear_BankHollow"
CHIPS = "Rear_SplitRock"
STONE_NAME = "STUDY_Foliage_RearScree"
SHELF_NAME = "STUDY_Foliage_RearBedrock"
LIPS_NAME = "STUDY_Foliage_RearBankLips"
GRIT_NAME = "STUDY_Foliage_RearHollowGrit"
GRASS_NAME = "RearBankGrass"

# Three proven conspicuous straight exposed brow runs (from gate (1390,629) & stair (1290,445) probes):
# (name, s0, s1, d0, d1, z0, z1, n_trials)
LIP_RUNS = (
    ("gate_shoulder", -19.4, -16.6, 158.0, 160.8, 56.8, 59.0, 900),
    ("gate_lower_left", -23.8, -19.5, 153.2, 156.8, 54.0, 56.8, 700),
    ("stair_right_brow", 33.2, 36.2, 193.2, 201.5, 60.8, 65.5, 1400),
)


def _hollow_value(p, terrain, stone):
    """Estimate soil-bearing hollow factor in [0, 1] from concavity & sky shelter."""
    px, py, pz = float(p.x), float(p.y), float(p.z)
    nbr_zs = []
    for rad in (0.55, 1.20):
        for k in range(8):
            ang = k * (tau / 8.0)
            hx = px + cos(ang) * rad
            hy = py + sin(ang) * rad
            hit = terrain.ray_cast((hx, hy, pz + 3.0), (0.0, 0.0, -1.0), 6.0)
            if hit[0] is not None:
                nbr_zs.append(float(hit[0].z))
    concav = (sum(nbr_zs) / len(nbr_zs) - pz) if nbr_zs else 0.0
    hits = 0
    total = 0
    for k in range(6):
        az = k * (tau / 6.0)
        for el_deg in (35.0, 65.0):
            el = np.deg2rad(el_deg)
            d = Vector((cos(az) * cos(el), sin(az) * cos(el), sin(el)))
            orig = Vector((px, py, pz + 0.06))
            h_t = terrain.ray_cast(orig, d, 18.0)[0] is not None
            h_s = stone.ray_cast(orig, d, 18.0)[0] is not None if not h_t else True
            if h_t or h_s:
                hits += 1
            total += 1
    shelter = hits / max(total, 1)
    return float(np.clip(0.45 + 1.8 * concav + 0.55 * shelter, 0.0, 1.0))


def _slope_field(obj, terrain=None, stone=None):
    """Interpolate slope & soil-bearing hollow field across hill triangles (idempotent)."""
    mesh = obj.data
    assert obj.matrix_world.is_identity
    coords = np.empty((len(mesh.vertices), 3), dtype="f")
    mesh.vertices.foreach_get("co", coords.ravel())
    s, d = ((coords[:, :2] - A.origin[:2]) @ FRAME.T).T
    radius = np.minimum.reduce(
        [np.hypot((s - x) / w, (d - y) / h) for x, y, w, h in PATCHES]
    )
    weight = np.clip((1 - radius) * 4, 0, 1)
    weight = weight**2 * (3 - 2 * weight)
    normals = np.zeros_like(coords)
    if obj.name == "P3_RockHill":
        mesh.vertices.foreach_get("normal", normals.ravel())
    else:
        # The thin shoulders share their rim vertices with vertical skirts.
        # Keep the top grassy without bleeding their side normals into it.
        normals[:, 2] = 1
    field = mesh.attributes.get(COVER) or mesh.attributes.new(COVER, "FLOAT", "POINT")
    field.data.foreach_set("value", weight.astype("f"))
    field = mesh.attributes.get(SLOPE) or mesh.attributes.new(SLOPE, "FLOAT_VECTOR", "POINT")
    field.data.foreach_set("vector", normals.ravel())

    hollow = np.zeros(len(coords), dtype="f")
    if terrain is not None and stone is not None:
        active_idx = np.flatnonzero(weight > 0.01)
        for vi in active_idx:
            p = Vector((float(coords[vi, 0]), float(coords[vi, 1]), float(coords[vi, 2])))
            hollow[vi] = float(weight[vi]) * _hollow_value(p, terrain, stone)
    hfield = mesh.attributes.get(HOLLOW) or mesh.attributes.new(HOLLOW, "FLOAT", "POINT")
    hfield.data.foreach_set("value", hollow)
    return int(np.count_nonzero(weight))


class _BankGraph(surfaces.Graph):
    """Attach a second closure idempotently while preserving the approved meadow wear graph."""

    def __init__(self, mat):
        self.tree = mat.node_tree
        self.xy = {x: -9000 for x in range(-8, 6)}
        output = next(n for n in self.tree.nodes if n.type == "OUTPUT_MATERIAL")
        surf_node = output.inputs["Surface"].links[0].from_node
        if (
            surf_node.type == "MIX_SHADER"
            and surf_node.inputs[0].links
            and surf_node.inputs[0].links[0].from_node.type == "ATTRIBUTE"
            and surf_node.inputs[0].links[0].from_node.attribute_name == COVER
        ):
            # Already wrapped — collect only nodes exclusively upstream of socket 2 (bank branch)
            original = surf_node.inputs[1].links[0].from_socket
            keep = set()
            stack = [original.node]
            while stack:
                nd = stack.pop()
                if nd in keep:
                    continue
                keep.add(nd)
                for inp in nd.inputs:
                    for lk in inp.links:
                        stack.append(lk.from_node)
            keep.add(output)
            keep.add(surf_node)
            keep.add(surf_node.inputs[0].links[0].from_node)
            for nd in list(self.tree.nodes):
                if nd not in keep:
                    self.tree.nodes.remove(nd)
            self.bsdf = self.node("BsdfPrincipled", 2)
            self.link(surf_node, 2, self.bsdf.outputs[0])
        else:
            self.bsdf = self.node("BsdfPrincipled", 2)
            original = output.inputs["Surface"].links[0].from_socket
            mix = self.node("MixShader", 3)
            self.link(
                mix, 0, self.node("Attribute", -5, attribute_name=COVER).outputs["Fac"]
            )
            self.link(mix, 1, original)
            self.link(mix, 2, self.bsdf.outputs[0])
            self.link(output, "Surface", mix.outputs[0])


def _stone_shader(g, loose=False):
    """Inclined fractured beds, weathered faces and a porous edge under the turf."""
    geo = g.node("NewGeometry", -6)
    pos = geo.outputs["Position"]
    bed = g.node("VectorMath", -5, operation="DOT_PRODUCT")
    g.link(bed, 0, pos)
    g.link(bed, 1, (-0.24, 0.13, 1.27))
    broad = g.noise(pos, 0.82, 5)
    grit = g.noise(pos, 37.0, 3, 0.68)
    specks = g.noise(pos, 8.0, 4, 0.66)
    mineral = g.noise(g.stretch(pos, (1, 1, 3.4)), 3.8, 5)
    # Trace breaks along bedding rather than across the painted turf.
    dipped = g.scalar("MULTIPLY", bed.outputs["Value"], 2.35)
    warped = g.scalar("ADD", dipped, g.scalar("MULTIPLY", broad, 1.35))
    seam = g.scalar(
        "FRACT", g.scalar("ADD", warped, g.scalar("MULTIPLY", mineral, 0.21)), 0
    )
    edge = g.scalar("MINIMUM", seam, g.scalar("SUBTRACT", 1, seam))
    fracture = g.spread(edge, 0.012, 0.083)
    rock = g.mix(
        g.spread(mineral, 0.25, 0.76),
        (0.042, 0.041, 0.038, 1),
        (0.29, 0.264, 0.226, 1),
    )
    oxide = g.mix(
        g.spread(broad, 0.38, 0.68), (0.70, 0.76, 0.81, 1), (1.27, 1.10, 0.84, 1)
    )
    rock = g.mix(1, rock, oxide, mode="MULTIPLY")
    rock = g.mix(0.38, rock, fracture, mode="MULTIPLY")
    rock = g.mix(0.36, rock, g.spread(grit, 0.24, 0.67), mode="MULTIPLY")
    relief = g.mix(0.33, mineral, fracture)
    chips = g.spread(
        g.scalar("ADD", specks, g.scalar("MULTIPLY", grit, 0.45)), 0.857, 0.983
    )
    rock = g.mix(chips, rock, (0.248, 0.25, 0.158, 1))
    if loose:
        tone = g.mix(
            geo.outputs["Random Per Island"],
            (0.79, 0.80, 0.77, 1),
            (1.23, 1.18, 1.10, 1),
        )
        moss = g.spread(
            g.scalar("ADD", broad, g.scalar("MULTIPLY", specks, 0.59)), 0.87, 1.04
        )
        rock = g.mix(moss, rock, (0.077, 0.097, 0.031, 1))
        g.bump(g.mix(0.42, relief, grit), 0.036, 0.66, 0.0025)
        g.finish(g.mix(1, rock, tone, mode="MULTIPLY"), 0.79)
        return

    slope = g.node("Attribute", -5, attribute_name=SLOPE)
    split = g.node("SeparateXYZ", -4)
    g.link(split, 0, slope.outputs["Vector"])
    # Independent metre, palm and grain scales break up the leading edge.
    patch = g.noise(pos, 1.91, 5, 0.68)
    cover = split.outputs["Z"]
    for value, strength in ((broad, 1.32), (patch, 0.91), (specks, 0.82), (grit, 0.48)):
        offset = g.scalar("SUBTRACT", value, 0.5)
        cover = g.scalar("ADD", cover, g.scalar("MULTIPLY", offset, strength))
    soil = g.spread(cover, 0.48, 0.64)
    turf = g.spread(cover, 0.59, 0.83)
    earth = g.mix(
        g.spread(grit, 0.31, 0.67), (0.033, 0.021, 0.012, 1), (0.165, 0.114, 0.062, 1)
    )
    moss = g.mix(
        g.spread(specks, 0.29, 0.71), (0.038, 0.058, 0.015, 1), (0.193, 0.226, 0.062, 1)
    )
    green = g.mix(turf, earth, moss)
    green = g.mix(0.39, green, g.spread(patch, 0.33, 0.68), mode="MULTIPLY")
    green = g.mix(0.64, green, g.spread(grit, 0.19, 0.8), mode="MULTIPLY")
    green = g.mix(chips, green, (0.18, 0.168, 0.061, 1))
    colour = g.mix(soil, rock, green)
    # Stage 3: concave sheltered hollows collect darker granular damp soil;
    # convex drained ridges stay slightly rockier and drier (feathered at patch edges).
    hollow = g.node("Attribute", -5, attribute_name=HOLLOW).outputs["Fac"]
    pocket_mask = g.scalar(
        "MULTIPLY",
        g.spread(hollow, 0.38, 0.78),
        g.spread(patch, 0.25, 0.75),
    )
    damp_earth = g.mix(
        g.spread(grit, 0.25, 0.70), (0.025, 0.017, 0.010, 1), (0.115, 0.082, 0.048, 1)
    )
    colour = g.mix(g.scalar("MULTIPLY", pocket_mask, 0.62), colour, damp_earth)
    # Preserve organic Stage 1 root soil darkening beneath replaced foreground shrubs.
    shrub_soil = g.node("Attribute", -5, attribute_name="Rear_ShrubSoil").outputs["Fac"]
    ss_mask = g.scalar("MULTIPLY", shrub_soil, g.noise(pos, 6.5, 4))
    colour = g.mix(ss_mask, colour, (0.041, 0.029, 0.017, 1))
    # Section 7: damp mossy splash patch strictly beneath verified drain spout drops.
    splash = g.node("Attribute", -5, attribute_name="Rear_Splash").outputs["Fac"]
    sp_mask = g.scalar("MULTIPLY", g.spread(splash, 0.06, 0.85), g.spread(patch, 0.25, 0.85))
    colour = g.mix(g.scalar("MULTIPLY", sp_mask, 0.52), colour, (0.42, 0.48, 0.34, 1), mode="MULTIPLY")
    # Small grit rides on top of the deeper stone splits and earth pockets.
    bed_bump = g.bump(g.mix(soil, relief, g.mix(0.53, specks, turf)), 0.084, 0.64)
    normal = g.node("VectorMath", -2, operation="NORMALIZE")
    g.link(normal, 0, g.mix(0.63, geo.outputs["Normal"], slope.outputs["Vector"]))
    g.link(bed_bump, "Normal", normal.outputs[0])
    fine = g.bump(grit, 0.009, 0.58)
    g.link(fine, "Normal", bed_bump.outputs[0])
    rough = g.mix(soil, (0.73,) * 3 + (1,), (0.91,) * 3 + (1,))
    rough = g.mix(g.scalar("MULTIPLY", pocket_mask, 0.45), rough, (0.86,) * 3 + (1,))
    rough = g.mix(ss_mask, rough, (0.94,) * 3 + (1,))
    rough = g.mix(g.scalar("MULTIPLY", sp_mask, 0.65), rough, (0.54,) * 3 + (1,))
    g.finish(colour, rough)


# Focus on the visible face of each shoulder, stopping well inside the
# feathered mask. Dimensions are metres. Counts are trials before exclusions.
BEDS = (
    (-28, -12, 154, 163, 4500),
    (24, 37, 186, 204, 7200),
    (-89, -78, 217, 229, 3400),
)


def _anchors(terrain, stone, rng):
    """Ray seats on the existing hill. Keep an empty sphere against architecture."""
    for bed, (left, right, near, far, count) in zip(PATCHES, BEDS):
        x0, y0, w, h = bed
        for s, d in rng.uniform((left, near), (right, far), (count, 2)):
            if ((s - x0) / w) ** 2 + ((d - y0) / h) ** 2 > 0.82**2:
                continue
            origin = (*xy(s, d), 180)
            p, normal, _, distance = terrain.ray_cast(origin, (0, 0, -1))
            if p is None or normal.z < 0.10 or p.z < 37:
                continue
            if stone.ray_cast(origin, (0, 0, -1), distance + 0.012)[0] is not None:
                continue
            gap = stone.find_nearest(p, 1.5)[3]
            if gap is not None and gap < 0.055:
                continue
            patch = (
                0.5
                + 0.24 * sin(2.6 * s + 1.2 * d)
                + 0.18 * cos(4.2 * d - 1.3 * s)
                + 0.12 * sin(9 * s + 5 * d)
            )
            yield p, normal, 1.5 if gap is None else gap, patch


def _shelves(group, terrain, stone):
    """Intersect the bank with dipping beds that erode to a broken lip.

    Every solid extends from behind the support plane. The outline is a
    cut through a relief field, so it can split, taper and reappear rather
    than showing a ring of loose stones on a nearly vertical cliff.
    """
    rng = np.random.default_rng(25619)
    rows, cols = 17, 37
    y, x = np.mgrid[-1 : 1 : complex(rows), -1 : 1 : complex(cols)]
    grid = np.arange(x.size).reshape(x.shape)
    perimeter = np.r_[grid[0, :-1], grid[:-1, -1], grid[-1, :0:-1], grid[:0:-1, 0]]
    i = grid[:-1, :-1].ravel()
    j = i + cols
    front = np.vstack((np.c_[i, i + 1, j], np.c_[j, i + 1, j + 1]))
    k = np.arange(len(perimeter)) + x.size
    sides = np.c_[perimeter, k, np.roll(k, -1), np.roll(perimeter, -1)]
    verts, faces = [], []
    for p, n, gap, patch in _anchors(terrain, stone, rng):
        if n.z > 0.64 or gap < 0.46:
            continue
        dip = Vector((-0.24, 0.13, 1.27))
        if sin(11 * dip.dot(p) + patch) < 0.22 or rng.random() > 0.28:
            continue
        radius = min(rng.uniform(0.54, 1.35), (gap - 0.04) * 0.76)
        u = n.cross(dip).normalized()
        v = n.cross(u)
        length = radius * rng.uniform(0.27, 0.56)
        # Jitter only the inside. A full buried perimeter closes the solid.
        a, b = x.copy(), y.copy()
        for arr, span in ((a, cols), (b, rows)):
            arr[1:-1, 1:-1] += rng.uniform(-0.48, 0.48, (rows - 2, cols - 2)) / span
        phase = rng.uniform(0, tau, 7)
        strata = b + 0.09 * np.sin(5 * a + phase[0]) + a * rng.uniform(-0.32, 0.32)
        split = a + b * rng.uniform(-0.26, 0.26) + 0.035 * np.sin(8 * b + phase[1])
        bed = (strata * rng.uniform(1.3, 2.6) + phase[2]) % 1
        cut = (split * rng.uniform(1.3, 2.3) + phase[3]) % 1
        # Broad planes separated by short, sharply recessed fractures.
        seam = np.minimum(np.minimum(bed, 1 - bed), np.minimum(cut, 1 - cut))
        rough = (
            0.015 * np.sin(9 * a + phase[4]) * np.cos(7 * b + phase[5])
            + 0.009 * np.sin(21 * a + 14 * b + phase[6])
            + rng.normal(0, 0.005, a.shape)
        )
        surface = 0.067 + 0.069 * bed - 0.04 * cut + rough - 0.065 * np.exp(-seam * 19)
        taper = np.maximum(abs(a), abs(b)) + 0.16 * abs(a * b)
        height = np.maximum(-0.12, surface - 0.57 * np.maximum(taper - 0.59, 0))
        height[rows // 2, cols // 2] = max(0.035, height[rows // 2, cols // 2])
        base = (
            np.array(p)
            + a[..., None] * radius * np.array(u)
            + b[..., None] * length * np.array(v)
        )
        # Project the whole bed back to the actual support. A tangent plane
        # diverges sharply at the brow of the spur. Reject split horizons,
        # and bury the full perimeter before closing the volume behind it.
        offset_ray = 0.40 * radius
        distances = []
        for q in base.reshape(-1, 3):
            _, face_normal, _, dist = terrain.ray_cast(
                Vector(q) + offset_ray * n, -n, 2 * offset_ray
            )
            if dist is None or face_normal.dot(n) < 0.39:
                break
            distances.append(offset_ray - dist)
        if len(distances) != x.size:
            continue
        contact = np.asarray(distances).reshape(x.shape)
        depth = contact + radius * np.minimum(height, height * 0.52)
        top = base + depth[..., None] * np.array(n)
        back = base.reshape(-1, 3)[perimeter] - 0.56 * radius * np.array(n)
        offset = len(verts)
        verts.extend(top.reshape(-1, 3))
        verts.extend(back)
        faces.extend((front + offset).tolist())
        faces.extend((sides + offset).tolist())
        faces.append((k[::-1] + offset).tolist())
    mesh = bpy.data.meshes.new(SHELF_NAME)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(bpy.data.materials[CHIPS])
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.update()
    obj = bpy.data.objects.new(SHELF_NAME, mesh)
    group.objects.link(obj)
    obj["faces_per_bed"] = len(front) + len(sides) + 1
    return len(faces) // obj["faces_per_bed"]


def _flake(block, rng, p, n, radius):
    """Embed a closed shard across the contact plane, aligned with local dip."""
    along = n.cross(Vector((-0.24, 0.13, 1.27))).normalized()
    up = n.cross(along)
    turn = rng.uniform(0, tau)
    u = (cos(turn) * along + sin(turn) * up) * radius
    depth = rng.uniform(0.37, 0.80)
    v = n.cross(u) * depth
    thickness = radius * rng.uniform(0.14, 0.39)
    # Split corners and offset a smaller crown. The foot penetrates the
    # slope even at the thinnest end of the wedge.
    angles = (np.arange(7) + rng.uniform(-0.27, 0.27, 7)) * (tau / 7)
    rim = [u * cos(a) + v * sin(a) for a in angles]
    drift = u * rng.uniform(-0.19, 0.19) + v * rng.uniform(-0.26, 0.26)
    crown = rng.uniform(0.53, 0.86)
    block.loft_chain(
        [
            [p + 0.82 * r - n * (radius * 0.53) for r in rim],
            [p + r + n * (thickness * rng.uniform(0.06, 0.49)) for r in rim],
            [p + crown * r + drift + n * thickness for r in rim],
        ],
        CHIPS,
    )


def _scree(group, terrain, stone):
    rng = np.random.default_rng(25617)
    block = Block(STONE_NAME)
    total = 0
    for p, n, gap, patch in _anchors(terrain, stone, rng):
        if n.z < 0.65 or rng.random() > 0.68 - patch * 0.53:
            continue
        radius = 0.013 + 0.132 * rng.random() ** 4
        if gap < 1.34 * radius + 0.018:
            continue
        _flake(block, rng, p, n, radius)
        total += 1
    _stone_shader(surfaces.Graph(bpy.data.materials.new(CHIPS)), loose=True)
    ledges = _shelves(group, terrain, stone)
    obj = block.place(group)
    bpy.context.view_layer.update()
    tree = BVHTree.FromPolygons(
        [obj.matrix_world @ v.co for v in obj.data.vertices],
        [tuple(f.vertices) for f in obj.data.polygons],
    )
    return tree, {"shelves": ledges, "chips": total}


def _blades(plant, seats):
    """Two tapered segments per blade. Mottled tufts share a prevailing lean."""
    rng = plant.rng
    x, y, z, height, tint = np.repeat(np.asarray(seats), 11, axis=0).T
    roots = np.column_stack((x, y, z))
    angle = rng.uniform(0, tau, len(roots))
    out = np.column_stack((np.cos(angle), np.sin(angle), np.zeros(len(angle))))
    across = np.column_stack((-out[:, 1], out[:, 0], out[:, 2]))
    width = np.clip(height * 0.026, 0.0018, 0.0048) * rng.uniform(0.68, 1.17, len(x))
    across *= width[:, None]
    reach = height * rng.uniform(0.48, 1.0, len(x))
    bent = (out * rng.uniform(0.20, 0.83, (len(x), 1)) + (0.12, 0.05, 0)) * reach[
        :, None
    ]
    knee = roots + 0.29 * bent
    knee[:, 2] += 0.58 * reach
    tips = roots + bent
    tips[:, 2] += reach * rng.uniform(0.7, 1.04, len(x))
    # Winding faces upwards for the foliage card audit.
    plant.leaves.extend(
        [
            np.stack(
                (
                    roots - across,
                    knee - 0.69 * across,
                    knee + 0.69 * across,
                    roots + across,
                ),
                axis=1,
            ),
            np.stack(
                (
                    knee - 0.69 * across,
                    tips - 0.07 * across,
                    tips + 0.07 * across,
                    knee + 0.69 * across,
                ),
                axis=1,
            ),
        ]
    )
    plant.tints.extend([tint.astype(int), tint.astype(int)])


def _ferns(group, seats, mats):
    """Arched fronds in small groups on sheltered, soil-bearing shoulders."""
    # The centreline of each frond is a tapered strip. Paired pinnae
    # share the strip vertices so that even the curled tips remain attached.
    plant = _Plant(group, "RearBankFern", 25621, mats, (), grass=True)
    rng = plant.rng
    count = 0
    for p, size in seats:
        origin = np.array(p) - (0, 0, 0.014)
        phase = rng.uniform(0, tau)
        for j in range(rng.integers(5, 9)):
            az = phase + 2.40 * j + rng.uniform(-0.22, 0.22)
            out = np.array((cos(az), sin(az), 0))
            side = np.array((-sin(az), cos(az), 0))
            r = size * rng.uniform(0.62, 1.00)
            rise = rng.uniform(0.55, 0.96)
            t = np.linspace(0, 1, 13)
            centre = origin + np.outer(r * (0.4 * t + 0.6 * t**2), out)
            centre[:, 2] += r * (1.88 * t - (1.81 - rise) * t**2)
            centre += np.outer(r * rng.uniform(-0.22, 0.22) * t**2, side)
            width = np.outer(r * (0.009 - 0.007 * t), side)
            left, rim = centre + width, centre - width
            stem = np.stack((rim[:-1], rim[1:], left[1:], left[:-1]), axis=1)
            plant.leaves.append(stem)
            plant.tints.append(np.full(len(stem), 2))
            t = t[2:-1]
            base = centre[2:-1]
            for sign in (-1, 1):
                tip = r * np.outer(
                    (0.22 - 0.165 * t) * rng.uniform(0.84, 1.15, len(t)), side * sign
                )
                tip += r * np.outer(0.058 + 0.046 * t, out)
                tip[:, 2] += r * rng.uniform(-0.036, 0.075, len(t))
                across = r * np.outer(0.062 - 0.039 * t, -sign * out)
                mid = base + 0.38 * tip
                mid[:, 2] += r * 0.016
                plant.leaves.append(
                    np.stack((base, mid - across, base + tip, mid + across), axis=1)
                )
                plant.tints.append(np.full(len(base), rng.choice([0, 1, 2, 3, 3])))
        count += 1
    plant.finish()
    return count


def _grass(group, terrain, stone, scree):
    mats = [bpy.data.materials[f"STUDY_Foliage_Sward{i}"] for i in range(5)]
    plant = _Plant(group, GRASS_NAME, 25618, mats, (), grass=True)
    rng = plant.rng
    seats = []
    fern_sites = []
    scatter = np.random.default_rng(25622)
    for p, n, gap, patch in _anchors(terrain, stone, rng):
        if n.z < 0.34 or rng.random() > patch * (n.z + 0.26):
            continue
        if scree.ray_cast(p + Vector((0, 0, 0.28)), (0, 0, -1), 0.30)[0] is not None:
            continue
        height = min((gap - 0.014) / 1.6, rng.uniform(0.085, 0.32) * (0.33 + patch))
        if height < 0.048:
            continue
        if gap > 0.39 and patch > 0.45 and scatter.random() < 0.11:
            fern_sites.append((p, min(0.64 * gap, scatter.uniform(0.21, 0.46))))
        seats.append(
            (p.x, p.y, p.z - 0.012, height, rng.choice([0, 1, 1, 2, 2, 3, 3, 4]))
        )
    _blades(plant, seats)
    plant.finish()
    return len(seats), _ferns(group, fern_sites, mats)


def _lamp_positions():
    from .geometry import steps
    out = []
    for i, sign in ((2, -1), (13, -1), (28, -1), (40, -1), (18, 1), (36, 1)):
        p = steps.UPPER_FLIGHT[i, :2] + sign * steps.SIDES[i] * 2.68
        out.append(Vector((*xy(*p), float(steps.HEIGHTS[i]))))
    return out


def _build_lips(group, terrain, stone):
    """Break ONLY the three proven conspicuous straight exposed brow runs.

    Every footprint vertex is projected onto terrain via an inward-tilted ray.
    Any lip with a missing hit or depth discontinuity > 0.35 m is rejected,
    and both ends + perimeter are buried -0.08..-0.18 m into the bank.
    """
    rng = np.random.default_rng(25631)
    lamps = _lamp_positions()
    dip = Vector((-0.24, 0.13, 1.27))
    rows, cols = 13, 27
    y, x = np.mgrid[-1 : 1 : complex(rows), -1 : 1 : complex(cols)]
    grid = np.arange(x.size).reshape(x.shape)
    perimeter = np.r_[grid[0, :-1], grid[:-1, -1], grid[-1, :0:-1], grid[:0:-1, 0]]
    i = grid[:-1, :-1].ravel()
    j = i + cols
    front = np.vstack((np.c_[i, i + 1, j], np.c_[j, i + 1, j + 1]))
    k = np.arange(len(perimeter)) + x.size
    sides = np.c_[perimeter, k, np.roll(k, -1), np.roll(perimeter, -1)]
    verts, faces = [], []
    per_run = {}
    rejected_void = 0
    rejected_stone = 0
    rejected_lamp = 0
    lip_records = []

    for run_name, s0, s1, d0, d1, z0, z1, count in LIP_RUNS:
        built = 0
        placed_centers = []
        for s, d in rng.uniform((s0, d0), (s1, d1), (count, 2)):
            origin = (*xy(s, d), 180.0)
            p, n, _, dist = terrain.ray_cast(origin, (0.0, 0.0, -1.0))
            if p is None or p.z < z0 or p.z > z1 or n.z < 0.08 or n.z > 0.78:
                continue
            if stone.ray_cast(origin, (0.0, 0.0, -1.0), dist + 0.02)[0] is not None:
                continue
            gap = stone.find_nearest(p, 1.5)[3]
            if gap is not None and gap < 0.36:
                continue
            # Unevenly spaced overlapping lips (avoid uniform sawtooth rhythm)
            min_sep = float(rng.uniform(0.32, 0.72))
            if any((p - c).length < min_sep for c in placed_centers):
                continue
            if any(hypot_xy(p, lp) < 0.45 for lp in lamps):
                rejected_lamp += 1
                continue
            inward_up = (0.65 * n + 0.35 * Vector((0.0, 0.0, 1.0))).normalized()
            radius = min(float(rng.uniform(0.40, 1.05)), (1.5 if gap is None else gap - 0.08) * 0.72)
            if radius < 0.34:
                continue
            u = inward_up.cross(dip)
            if u.length < 1e-4:
                continue
            u.normalize()
            v = inward_up.cross(u).normalized()
            length = radius * float(rng.uniform(0.30, 0.56))
            a, b = x.copy(), y.copy()
            for arr, span in ((a, cols), (b, rows)):
                arr[1:-1, 1:-1] += rng.uniform(-0.42, 0.42, (rows - 2, cols - 2)) / span
            phase = rng.uniform(0, tau, 5)
            # Natural irregular bedding lip + shallow shadow recess between steps
            strata = b + 0.14 * np.sin(4.5 * a + phase[0]) + a * rng.uniform(-0.24, 0.24)
            bed = (strata * rng.uniform(1.1, 2.2) + phase[1]) % 1
            cut = (a * rng.uniform(1.2, 2.0) + phase[2]) % 1
            seam = np.minimum(np.minimum(bed, 1 - bed), np.minimum(cut, 1 - cut))
            rough = 0.016 * np.sin(8 * a + phase[3]) * np.cos(6 * b + phase[4]) + rng.normal(0, 0.005, a.shape)
            proud = 0.08 + 0.12 * bed - 0.05 * cut + rough - 0.07 * np.exp(-seam * 14)
            # Taper outer rim smoothly below support (-0.09..-0.18 m buried!)
            edge_t = np.maximum(abs(a), abs(b))
            burial_drop = np.clip((edge_t - 0.52) / 0.48, 0.0, 1.0) ** 1.4
            h_rel = proud * (1.0 - burial_drop) - float(rng.uniform(0.09, 0.18)) * burial_drop
            h_rel[rows // 2, cols // 2] = max(0.06, float(h_rel[rows // 2, cols // 2]))
            base = (
                np.array(p)
                + a[..., None] * radius * np.array(u)
                + b[..., None] * length * np.array(v)
            )
            # STRICT full-footprint inward-tilted projection & void rejection
            offset_ray = 0.45 * radius
            distances = []
            for q in base.reshape(-1, 3):
                _, fn, _, d_hit = terrain.ray_cast(
                    Vector(q) + offset_ray * inward_up, -inward_up, 2.0 * offset_ray
                )
                if d_hit is None or fn.dot(inward_up) < 0.25:
                    break
                distances.append(offset_ray - d_hit)
            if len(distances) != x.size:
                rejected_void += 1
                continue
            contact = np.asarray(distances).reshape(x.shape)
            # Reject spans over sharp voids (> 0.35 m jump between adjacent grid cells)
            if np.abs(np.diff(contact, axis=0)).max() > 0.35 or np.abs(np.diff(contact, axis=1)).max() > 0.35:
                rejected_void += 1
                continue
            top = base + (contact + radius * h_rel)[..., None] * np.array(inward_up)
            back = base.reshape(-1, 3)[perimeter] - 0.55 * radius * np.array(inward_up)
            lip_v = np.vstack((top.reshape(-1, 3), back))
            lip_f = front.tolist() + sides.tolist() + [k[::-1].tolist()]
            lip_tree = BVHTree.FromPolygons(lip_v.tolist(), lip_f)
            if len(lip_tree.overlap(stone)) > 0:
                rejected_stone += 1
                continue
            offset = len(verts)
            verts.extend(lip_v.tolist())
            faces.extend((front + offset).tolist())
            faces.extend((sides + offset).tolist())
            faces.append((k[::-1] + offset).tolist())
            placed_centers.append(p)
            lip_records.append({
                "run": run_name,
                "center": [round(float(p.x), 3), round(float(p.y), 3), round(float(p.z), 3)],
                "normal": [round(float(inward_up.x), 3), round(float(inward_up.y), 3), round(float(inward_up.z), 3)],
                "axis_u": [round(float(u.x), 3), round(float(u.y), 3), round(float(u.z), 3)],
                "radius": round(radius, 3),
                "max_step_m": round(float(max(np.abs(np.diff(contact, axis=0)).max(), np.abs(np.diff(contact, axis=1)).max())), 4),
            })
            built += 1
            if built >= (26 if run_name == "stair_right_brow" else 18):
                break
        per_run[run_name] = built

    mesh = bpy.data.meshes.new(LIPS_NAME)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(bpy.data.materials[CHIPS])
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.update()
    obj = bpy.data.objects.new(LIPS_NAME, mesh)
    group.objects.link(obj)
    obj["faces_per_bed"] = len(front) + len(sides) + 1
    return {
        "lips": len(lip_records),
        "per_run": per_run,
        "rejected_void": rejected_void,
        "rejected_stone": rejected_stone,
        "rejected_lamp": rejected_lamp,
        "records": lip_records,
    }


def hypot_xy(a, b):
    return float(np.hypot(a.x - b.x, a.y - b.y))


def _build_hollow_grit(group, terrain, stone):
    """Scatter sparse embedded shards at the downhill edge of soil-bearing hollows."""
    rng = np.random.default_rng(25633)
    scree_obj = bpy.data.objects.get(STONE_NAME)
    scree_bvh = None
    if scree_obj is not None:
        m = scree_obj.data
        scree_bvh = BVHTree.FromPolygons(
            [scree_obj.matrix_world @ v.co for v in m.vertices],
            [tuple(p.vertices) for p in m.polygons],
        )
    lamps = _lamp_positions()
    block = Block(GRIT_NAME)
    total = 0
    for p, n, gap, _patch in _anchors(terrain, stone, rng):
        if n.z < 0.42 or gap < 0.14 or rng.random() > 0.35:
            continue
        if any(hypot_xy(p, lp) < 0.35 for lp in lamps):
            continue
        hv = _hollow_value(p, terrain, stone)
        if hv <= 0.52:
            continue
        # Shift slightly downhill along slope tangent
        down = Vector((n.x, n.y, 0.0))
        if down.length > 1e-4:
            down.normalize()
            q = p + down * float(rng.uniform(0.08, 0.24))
            hit = terrain.ray_cast((q.x, q.y, p.z + 1.2), (0.0, 0.0, -1.0), 2.4)
            if hit[0] is not None and hit[1].z >= 0.40:
                p, n = hit[0], hit[1]
        if stone.find_nearest(p, 0.11)[0] is not None:
            continue
        if scree_bvh is not None and scree_bvh.find_nearest(p, 0.12)[0] is not None:
            continue
        radius = float(rng.uniform(0.012, 0.065))
        _flake(block, rng, p, n, radius)
        total += 1
        if total >= 420:
            break
    if block.bm.faces:
        obj = block.place(group)
        obj["faces_per_bed"] = 16
    else:
        block.bm.free()
    return total


def ensure_bank_lip_material(scene):
    """Subtle moss-tint darkening ONLY on Stage 3 STUDY_Foliage_RearBankLips (leaves scree/bedrock untouched)."""
    lip_mat_name = "Rear_BankLipRock"
    mat = bpy.data.materials.get(lip_mat_name)
    if mat is None:
        mat = bpy.data.materials.new(lip_mat_name)
    g = surfaces.Graph(mat)
    geo = g.node("NewGeometry", -6)
    pos = geo.outputs["Position"]
    bed = g.node("VectorMath", -5, operation="DOT_PRODUCT")
    g.link(bed, 0, pos)
    g.link(bed, 1, (-0.24, 0.13, 1.27))
    broad = g.noise(pos, 0.82, 5)
    grit = g.noise(pos, 37.0, 3, 0.68)
    specks = g.noise(pos, 8.0, 4, 0.66)
    mineral = g.noise(g.stretch(pos, (1, 1, 3.4)), 3.8, 5)
    dipped = g.scalar("MULTIPLY", bed.outputs["Value"], 2.35)
    warped = g.scalar("ADD", dipped, g.scalar("MULTIPLY", broad, 1.35))
    seam = g.scalar("FRACT", g.scalar("ADD", warped, g.scalar("MULTIPLY", mineral, 0.21)), 0)
    edge = g.scalar("MINIMUM", seam, g.scalar("SUBTRACT", 1, seam))
    fracture = g.spread(edge, 0.012, 0.083)
    rock = g.mix(g.spread(mineral, 0.25, 0.76), (0.036, 0.036, 0.032, 1), (0.22, 0.20, 0.17, 1))
    oxide = g.mix(g.spread(broad, 0.38, 0.68), (0.68, 0.72, 0.74, 1), (1.08, 0.98, 0.80, 1))
    rock = g.mix(1, rock, oxide, mode="MULTIPLY")
    rock = g.mix(0.42, rock, fracture, mode="MULTIPLY")
    rock = g.mix(0.38, rock, g.spread(grit, 0.24, 0.67), mode="MULTIPLY")
    tone = g.mix(geo.outputs["Random Per Island"], (0.76, 0.77, 0.74, 1), (0.98, 0.96, 0.90, 1))
    rock = g.mix(1.0, rock, tone, mode="MULTIPLY")
    # Upward-facing olive-moss patina matching mossy bedrock immediately below
    n_sep = g.node("SeparateXYZ", -5)
    g.link(n_sep, 0, geo.outputs["Normal"])
    up_mask = g.spread(n_sep.outputs["Z"], 0.26, 0.72)
    moss_n = g.scalar("ADD", broad, g.scalar("MULTIPLY", specks, 0.55))
    moss_w = g.scalar("MULTIPLY", up_mask, g.spread(moss_n, 0.62, 1.05))
    moss_col = g.mix(g.spread(specks, 0.25, 0.75), (0.036, 0.052, 0.016, 1), (0.072, 0.092, 0.030, 1))
    rock = g.mix(g.scalar("MULTIPLY", moss_w, 0.78), rock, moss_col)
    relief = g.mix(0.33, mineral, fracture)
    g.bump(g.mix(0.42, relief, grit), 0.036, 0.66, 0.0025)
    g.finish(rock, 0.84)
    lips_ob = scene.objects.get(LIPS_NAME)
    if lips_ob is not None:
        lips_ob.data.materials.clear()
        lips_ob.data.materials.append(mat)
    return mat


def build_profiles_and_pockets(scene, group, terrain, stone, rebuild_attrs=True):
    """Stage 3 standalone updater (never doubles the 4 approved bank meshes)."""
    fields = {}
    if rebuild_attrs:
        fields = {
            name: _slope_field(scene.objects[name], terrain=terrain, stone=stone)
            for name in ("P3_RockHill", "P3_TerraceSteps", "P4_ApproachRockBench")
        }
        _stone_shader(_BankGraph(bpy.data.materials[MAT_ROCK]))
    for old_nm in (LIPS_NAME, GRIT_NAME):
        old_o = scene.objects.get(old_nm)
        if old_o is not None:
            m = old_o.data
            bpy.data.objects.remove(old_o, do_unlink=True)
            bpy.data.meshes.remove(m, do_unlink=True)
    lip_stats = _build_lips(group, terrain, stone)
    ensure_bank_lip_material(scene)
    grit_count = _build_hollow_grit(group, terrain, stone)
    return {"slope_vertices": fields, "lips": lip_stats, "hollow_grit": grit_count}


def build(scene, group, terrain, stone):
    fields = {
        name: _slope_field(scene.objects[name], terrain=terrain, stone=stone)
        for name in ("P3_RockHill", "P3_TerraceSteps", "P4_ApproachRockBench")
    }
    _stone_shader(_BankGraph(bpy.data.materials[MAT_ROCK]))
    scree, stats = _scree(group, terrain, stone)
    stats["tufts"], stats["ferns"] = _grass(group, terrain, stone, scree)
    stats["slope_vertices"] = fields
    pockets = build_profiles_and_pockets(scene, group, terrain, stone, rebuild_attrs=False)
    stats["lips"] = pockets["lips"]["lips"]
    stats["hollow_grit"] = pockets["hollow_grit"]
    return stats
