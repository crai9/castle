"""Metric material studies. Generated packed swatches are Blender previews, not UE bakes."""

import bpy
import numpy as np
from study import roofing

# One continuous scale across meshes. UVs belong to the copy in memory.
STONE = "MAT_Greybox_Stone_"
SWATCHES = {
    # width and height (m), rows, mean stones per row, linear RGB
    "Ashlar": (7.2, 6.0, 21, 14, (0.232, 0.185, 0.132)),
    "Freestone": (6.4, 5.4, 13, 7, (0.262, 0.215, 0.157)),
    "Slate": (5.4, 4.4, 22, 18, (0.052, 0.065, 0.077)),
    "Flags": (7.8, 7.8, 13, 10, (0.175, 0.157, 0.126)),
}
FINISHES = {
    STONE + "Warm": ("Ashlar", 1.0),
    STONE + "Trim": ("Freestone", 1.09),
    STONE + "Dark": ("Ashlar", 0.51),
    "MAT_GB_StoneWall": ("Ashlar", 0.94),
    "MAT_GB_StoneWalkway": ("Flags", 0.93),
    "MAT_Greybox_Paving": ("Flags", 1.0),
    "MAT_Greybox_Roof_Slate": ("Slate", 1.0),
    "MAT_GB_SlateRoof": ("Slate", 1.0),
}


def swatch_core(
    width,
    height,
    rows,
    cols,
    color,
    drift,
    joint_base,
    tooth,
    contrast,
    mortar,
    x_jit,
    seed,
    rubble,
    carved,
    slate=False,
    size=1536,
    fixed_shift=False,
    warm_biases=(0.064, 0.008, -0.084),
    pale_thresh=1.58,
    pale_gain=0.58,
    oxide_thresh=-1.42,
    oxide_biases=(0.14, -0.06, -0.29),
    pit_thresh=-1.24,
    pit_gain=0.114,
    loss_scale=None,
    joint_denom=0.009,
    bevel_denom=0.026,
    stain_weights=(0.066, 0.083, 0.062, 0.109),
    carved_stain=0.7,
    rim_boost=0.16,
    relief_base=None,
    return_meta=False,
):
    """Shared deterministic masonry swatch kernel. Returns RGBA (and optional meta RGBA + cuts)."""
    rng = np.random.default_rng(seed)
    t = np.arange(size, dtype="f") / size

    def field(n):
        a = rng.normal(size=(n, n)).astype("f")
        u = t * n
        i = u.astype(int)
        v = u - i
        v = v * v * (3 - 2 * v)
        b = (1 - v) * a[:, i] + v * a[:, (i + 1) % n]
        return (1 - v[:, None]) * b[i] + v[:, None] * b[(i + 1) % n]

    grain = field(360) * 0.68 + field(112) * 0.42 + field(844) * 0.62
    fine = rng.normal(size=(size, size)).astype("f")
    freq = field(40)
    chip = 0.5 * grain + 0.18 * fine + 0.32 * freq
    fracture_edge = -0.78 if loss_scale is not None else -0.82
    fracture = np.clip(fracture_edge - field(64) - 0.56 * freq, 0.0, 1.0)
    if loss_scale is None:
        loss = (0.005 if carved else 0.021) * fracture * np.maximum(0, 0.52 - chip)
    else:
        loss = loss_scale * fracture * np.maximum(0, 0.55 - chip)
    row = t[:, None] * height + tooth * (chip + field(27))
    cuts = np.linspace(0, height, rows + 1)
    if not slate:
        cuts[1:-1] += rng.uniform(-drift, drift, rows - 1)
    r = np.searchsorted(cuts, row % height, side="right") - 1
    r %= rows
    dy = row % height - cuts[r]
    h = cuts[r + 1] - cuts[r]
    raw = t * width + tooth * (chip + field(74))
    dx, w, tone, warmth, tilt = [np.empty_like(raw) for _ in range(5)]
    col_id = np.empty_like(raw, dtype=np.int32)
    for j in range(rows):
        idx = r == j
        count = max(2, cols + (0 if (slate or (fixed_shift and carved)) else int(rng.integers(-2, 3))))
        starts = np.linspace(0, width, count + 1)
        starts[1:-1] += rng.uniform(-x_jit, x_jit, count - 1)
        if slate:
            shift = j % 2 * 0.15
        elif fixed_shift and carved:
            shift = (j % 2) * (width / count) * 0.5
        else:
            shift = rng.uniform(0, width)
        x = (raw[idx] + shift) % width
        col = np.searchsorted(starts, x, side="right") - 1
        dx[idx], w[idx] = x - starts[col], np.diff(starts)[col]
        col_id[idx] = col
        for layer in [tone, warmth, tilt]:
            layer[idx] = rng.normal(size=count)[col]
    ex = np.minimum(dx, w - dx)
    ey = np.minimum(dy, h - dy)
    edge = np.minimum(np.minimum(ex, ey), 0.707 * (ex + ey - 0.016))
    joint = joint_base + tooth * np.maximum(-chip, 0.0) + loss
    mask = np.clip((edge - joint) / joint_denom, 0, 1)
    bevel = np.clip((edge - joint) / bevel_denom, 0, 1) ** 0.62
    sw0, sw1, sw2, sw3 = stain_weights
    stains = sw0 * field(11) + sw1 * freq + sw2 * fine + sw3 * grain
    value = np.clip(1.0 + contrast * tone + stains * (carved_stain if carved else 1.0), 0.25 if fixed_shift else 0.29, 1.93)
    value *= mortar + (0.87 - mortar) * mask + 0.13 * bevel
    if not slate:
        cap_max = 0.29
        value *= 1 - (1 - dy / h) ** 6 * np.clip(0.11 + 0.07 * freq, 0.0, cap_max)
        value *= 1 + rim_boost * np.clip(1.0 - abs(edge - joint - 0.026) * 58, 0, 1)
    if relief_base is None:
        relief = (
            0.13 + 0.46 * bevel + 0.028 * grain + 0.018 * fine + 0.042 * freq + 0.042 * tone
        )
    else:
        relief = (
            0.13 + 0.46 * bevel + 0.030 * grain + 0.018 * fine + 0.044 * freq + 0.044 * tone
        )
    if slate:
        relief += mask * (0.34 * (1.0 - dy / h) + 0.038 * tilt)
        value *= 0.70 + 0.30 * np.clip(5 * (1 - dy / h), 0, 1)
    else:
        relief += 0.04 * tilt * (dx / w - 0.5)
    rgba = np.empty((size, size, 4), dtype="f")
    warmth_c = np.clip(warmth, -1.54, 2.4)
    for i, bias in enumerate(warm_biases):
        rgba[:, :, i] = color[i] * value * (1 + bias * (warmth_c + 0.22 * freq))
    blooms = field(23) + field(96) * 0.55 + grain * 0.36 + fine * 0.33
    pale = np.clip((blooms - pale_thresh) * 2.4, 0.0, 1.0)
    oxide = np.clip((oxide_thresh - blooms) * 2.2, 0.0, 1.0)
    for k in range(3):
        rgba[:, :, k] *= 1 + ((0.67 if slate else pale_gain) * pale)
        rgba[:, :, k] *= 1 + ((-0.18, -0.23, -0.24) if slate else oxide_biases)[k] * oxide
    pits = np.maximum(0.0, pit_thresh - grain - 0.4 * freq)
    rgba[:, :, 3] = relief + 0.048 * pale - (0.088 if fixed_shift else 0.083) * oxide - pit_gain * pits
    if not return_meta:
        return rgba
    # Companion meta texture: R=stone_mask, G=per_stone_id, B=height_mask, A=quarry_group
    id_rng = np.random.default_rng(seed + 4999)
    stone_lut = id_rng.random((rows, max(cols + 4, 20))).astype("f")
    quarry_lut = id_rng.random((rows, max(cols + 4, 20))).astype("f")
    stone_id = stone_lut[r, col_id % stone_lut.shape[1]]
    quarry_grp = quarry_lut[r, col_id % quarry_lut.shape[1]]
    # Physical height: deep worn mortar (0.0..0.12) -> bevel -> proud block face (0.52..1.0)
    proj_var = np.clip(0.5 + 0.24 * tone + 0.14 * tilt * (dx / w - 0.5), 0.20, 0.95)
    height_m = np.clip(mask * (0.48 + 0.46 * bevel * proj_var) + 0.06 * grain * mask, 0.0, 1.0)
    meta = np.empty((size, size, 4), dtype="f")
    meta[:, :, 0] = mask
    meta[:, :, 1] = stone_id
    meta[:, :, 2] = height_m
    meta[:, :, 3] = quarry_grp
    return rgba, meta, cuts


def swatch(name, size=1536):
    """Tileable courses with split blocks, joint erosion, flaking and lap relief in alpha."""
    width, height, rows, cols, color = SWATCHES[name]
    slate = name == "Slate"
    carved = name == "Freestone"
    rubble = name == "Ashlar"
    drift = 0.0 if slate else (0.068 if rubble else 0.019)
    tooth = 0.0014 if carved else 0.0036 if rubble else 0.002
    x_jit = 0.027 if slate else 0.149 if rubble else 0.115
    contrast = {"Slate": 0.22, "Flags": 0.105, "Ashlar": 0.166, "Freestone": 0.066}[name]
    mortar = 0.69 if carved else 0.38 if rubble else 0.43
    joint_base = 0.003 if carved else 0.006
    rgba = swatch_core(
        width, height, rows, cols, color, drift, joint_base, tooth,
        contrast, mortar, x_jit, 678 + rows, rubble, carved, slate=slate, size=size,
    )
    image = bpy.data.images.new("Study_" + name, size, size, alpha=True)
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(np.clip(rgba, 0.0, 1.0).ravel())
    image.update()
    image.pack()
    return image


def project(obj):
    """Face-aligned masonry, continuous horizontal beds. Slate pitch measured on the slope."""
    mesh = obj.data
    kinds = [FINISHES.get(m.name, (None,))[0] if m else None for m in mesh.materials]
    if "STUDY_LanternGlass" in mesh.materials:
        # One graded core per disconnected lantern. Normalise its actual height
        # on each pane so lamps on different courses share the same material.
        slot = mesh.materials.find("STUDY_LanternGlass")
        core = np.zeros(len(mesh.loops), dtype="f")
        for face in mesh.polygons:
            if face.material_index != slot:
                continue
            z = np.array([mesh.vertices[i].co.z for i in face.vertices])
            if np.ptp(z) > 0.0001:
                core[list(face.loop_indices)] = (z - z.min()) / np.ptp(z)
        mesh.attributes.new("Study_Wick", "FLOAT", "CORNER").data.foreach_set(
            "value", core
        )
    if not any(kinds):
        return
    layer = mesh.uv_layers.new(name="Study_Metres", do_init=False)

    # Data arrays avoid per-loop RNA calls on the larger detail layers.
    def read(seq, key, n, dtype="f"):
        data = np.empty(len(seq) * n, dtype=dtype)
        seq.foreach_get(key, data)
        return data.reshape(-1, n) if n > 1 else data

    idx = read(mesh.loops, "vertex_index", 1, "i")
    world = np.array(obj.matrix_world, dtype="f")
    points = read(mesh.vertices, "co", 3) @ world[:3, :3].T + world[:3, 3]
    n = read(mesh.polygons, "normal", 3) @ world[:3, :3].T
    lengths = read(mesh.polygons, "loop_total", 1, "i")
    mat = read(mesh.polygons, "material_index", 1, "i")
    # U is the horizontal tangent. Group near-horizontal caps into a planar projection.
    u = np.column_stack((-n[:, 1], n[:, 0], np.zeros(len(n), dtype="f")))
    u /= np.maximum(1e-5, np.linalg.norm(u, axis=1, keepdims=True))
    v = np.cross(n, u)
    flat = np.abs(n[:, 2]) > 0.978
    u[flat], v[flat] = (1, 0, 0), (0, 1, 0)
    uv = np.empty((len(idx), 2), dtype="f")
    for i, axis in enumerate((u, v)):
        scale = np.array([SWATCHES[k][i] if k else 1.0 for k in kinds], dtype="f")
        uv[:, i] = np.einsum(
            "ij,ij->i", points[idx], np.repeat(axis / scale[mat, None], lengths, 0)
        )
    if obj.name in {
        "STR_CourtyardStairs",
        "STR_GrandStaircase",
        "STR_SunkenLawnLeftSteps",
    }:
        # One slab in depth, including the return down its riser. The mesh
        # contains stacked boxes extending behind each nosing. Map only the
        # exposed part of each step into the middle of one bed.
        run = 0 if obj.name == "STR_CourtyardStairs" else 1
        coord = points[idx]
        offset = np.cumsum(lengths) - lengths
        front = np.minimum.reduceat(coord[:, run], offset)
        height = np.maximum.reduceat(coord[:, 2], offset)
        tread = np.repeat(n[:, 2] > 0.99, lengths)
        dist = np.where(
            tread,
            coord[:, run] - np.repeat(front, lengths),
            coord[:, 2] - np.repeat(height, lengths),
        )
        stair = np.repeat((n[:, 2] > 0.99) | (n[:, run] < -0.99), lengths)
        for slot, kind in enumerate(kinds):
            if not kind:
                continue
            width, _, rows, _, _ = SWATCHES[kind]
            mask = stair & np.repeat(mat == slot, lengths)
            row = np.repeat(np.rint(height * 5.4), lengths)[mask]
            uv[mask, 0] = coord[mask, 1 - run] / width
            uv[mask, 1] = (row + 0.435 + dist[mask] * 1.19) / rows
        wear = mesh.attributes.new("Study_Nosing", "FLOAT", "CORNER")
        wear.data.foreach_set(
            "value", np.where(stair, 1 - abs(dist) / 0.11, 0).astype("f")
        )
        # Signed height below the tread. Keep the extra channel off walls,
        # landings and the two high parapets along the court flight.
        span = np.maximum.reduceat(coord[:, 1 - run], offset) - np.minimum.reduceat(
            coord[:, 1 - run], offset
        )
        face = np.repeat((n[:, run] < -0.99) & (span > 1.4), lengths)
        riser = mesh.attributes.new("Study_Riser", "FLOAT", "CORNER")
        riser.data.foreach_set("value", np.where(face, -dist, 0).astype("f"))
        layer = mesh.uv_layers["Study_Metres"]
    layer.data.foreach_set("uv", uv.ravel())
    layer.active_render = True


class Graph:
    """Small shader graph writer. Lay related nodes out together in Blender."""

    def __init__(self, mat):
        self.tree = mat.node_tree
        self.tree.nodes.clear()
        self.xy = {}
        self.bsdf = self.node("BsdfPrincipled", 2)
        out = self.node("OutputMaterial", 3)
        self.link(out, "Surface", self.bsdf.outputs[0])

    def node(self, kind, x, **attrs):
        node = self.tree.nodes.new("ShaderNode" + kind)
        node.location = (x * 285, self.xy.get(x, 360))
        self.xy[x] = node.location.y - 415
        for key, val in attrs.items():
            setattr(node, key, val)
        return node

    def link(self, node, name, val):
        if isinstance(val, bpy.types.NodeSocket):
            self.tree.links.new(val, node.inputs[name])
        else:
            node.inputs[name].default_value = val

    def mix(self, weight, a, b, x=0, mode="MIX"):
        m = self.node("MixRGB", x, blend_type=mode)
        for i, val in enumerate((weight, a, b)):
            self.link(m, i, val)
        return m.outputs[0]

    def noise(self, vector, scale, detail=5, rough=0.63):
        tex = self.node("TexNoise", -3)
        self.link(tex, "Vector", vector)
        self.link(tex, "Scale", scale)
        self.link(tex, "Detail", detail)
        self.link(tex, "Roughness", rough)
        return tex.outputs["Fac"]

    def spread(self, val, low, high, x=-2):
        node = self.node("MapRange", x)
        for i, value in enumerate((val, low, high, 0.0, 1.0)):
            self.link(node, i, value)
        return node.outputs[0]

    def scalar(self, operation, a, b, x=-1):
        op = self.node("Math", x, operation=operation)
        self.link(op, 0, a)
        self.link(op, 1, b)
        return op.outputs[0]

    def stretch(self, vector, scale):
        op = self.node("VectorMath", -4, operation="MULTIPLY")
        self.link(op, 0, vector)
        self.link(op, 1, scale)
        return op.outputs[0]

    def bump(self, val, depth, strength=0.58, radius=None):
        bump = self.node("Bump", 1)
        self.link(bump, "Height", val)
        self.link(bump, "Distance", depth)
        self.link(bump, "Strength", strength)
        if radius:
            arris = self.node("Bevel", 0, samples=3)
            self.link(arris, "Radius", radius)
            self.link(bump, "Normal", arris.outputs["Normal"])
        self.link(self.bsdf, "Normal", bump.outputs["Normal"])
        return bump

    def finish(self, color, rough, metal=0):
        for key, val in (
            ("Base Color", color),
            ("Roughness", rough),
            ("Metallic", metal),
        ):
            self.link(self.bsdf, key, val)


def slate_tiles(g, geo):
    """Individually split blue-grey slates, with iron freckles and lichen colonies."""
    pos = geo.outputs["Position"]
    cleavage = g.noise(g.stretch(pos, (0.77, 0.77, 2.6)), 17.0, 4)
    clouds = g.noise(pos, 0.54, 6)
    speck = g.noise(pos, 8.4, 5, 0.69)
    variation = g.mix(0.18, geo.outputs["Random Per Island"], clouds, -2)
    slate = g.mix(
        g.spread(variation, 0.07, 0.96),
        (0.015, 0.029, 0.040, 1),
        (0.140, 0.167, 0.180, 1),
        -1,
    )
    slate = g.mix(g.spread(cleavage, 0.52, 0.78), slate, (0.12, 0.12, 0.113, 1))
    growth = g.spread(g.mix(0.62, clouds, speck, -2), 0.61, 0.68)
    slate = g.mix(growth, slate, (0.22, 0.193, 0.105, 1), 1)
    # The sheltered head stays darker and damp. Exposed riven butts catch light.
    rise = g.node("Attribute", -3, attribute_name="SlateUp").outputs["Fac"]
    across = g.node("Attribute", -3, attribute_name="SlateAcross").outputs["Fac"]
    side = g.scalar("MINIMUM", across, g.scalar("SUBTRACT", 1, across))
    clean = g.scalar(
        "MULTIPLY", g.spread(rise, 1.04, 0.75), g.spread(side, 0.005, 0.084)
    )
    slate = g.mix(0.79, slate, clean, 1, "MULTIPLY")
    slate = g.mix(g.spread(rise, 0.055, 0.0), slate, (0.142, 0.154, 0.152, 1), 1)
    g.bump(g.mix(0.28, cleavage, growth), 0.009, 0.52)
    # Blue split slate has a soft, broad reflection on the weathered face.
    # Dry plates and wet colonies break up the continuous sky highlight.
    g.link(g.bsdf, "Specular IOR Level", 0.32)
    rough = g.mix(0.51, (0.64, 0.64, 0.64, 1), speck)
    g.finish(slate, g.mix(growth, rough, (0.72, 0.72, 0.72, 1)))


def masonry(g, geo, image, tint, kind):
    """Weather courses in world space, with runoff from real projecting masonry."""
    tex = g.node("TexImage", -3, image=image, interpolation="Linear")
    trim, paving = kind == "Freestone", kind == "Flags"
    pos = geo.outputs["Position"]
    if kind == "Slate":
        # Dark continuous deck under the laps and around the small roof returns.
        g.finish(
            g.mix(0.6, tex.outputs["Color"], (0.32, 0.31, 0.29, 1), 0, "MULTIPLY"), 0.71
        )
        g.bump(tex.outputs["Alpha"], 0.022)
        return
    stretch = g.stretch(pos, (1.0, 1.0, 0.22 if not paving else 1))
    weather = g.noise(stretch, 0.57, 5)
    streaks = g.noise(g.stretch(pos, (1, 1, 0.065)), 5.1, 4)
    flecks = g.noise(pos, 8.8, 4, 0.72)
    shadow = g.node("AmbientOcclusion", -3, samples=4)
    g.link(shadow, "Distance", 1.24 if not paving else 0.66)
    contact = shadow.outputs["AO"]
    warm = (1.22 * tint, 1.18 * tint, 1.16 * tint, 1)
    cold = (0.51 * tint, 0.54 * tint, 0.50 * tint, 1)
    variation = g.mix(g.spread(weather, 0.33, 0.60), cold, warm, -1)
    colour = g.mix(1, tex.outputs["Color"], variation, 0, "MULTIPLY")
    colour = g.mix(0.52, colour, contact, 0, "MULTIPLY")
    # Vertical rivulets darken under drip courses and deep window reveals.
    # On traffic surfaces, grit and moss gather in the sheltered margins.
    wash = g.mix(0.56, weather, flecks if paving else streaks, -2)
    weathered = g.scalar("SUBTRACT", wash, g.scalar("MULTIPLY", contact, 0.21))
    wet = g.spread(weathered, 0.345, 0.53)
    colour = g.mix(wet, colour, (0.475, 0.465, 0.42, 1), 0, "MULTIPLY")
    # Seeping salts leave chalk at the dry margin and olive colonies in the pores.
    wet_grain = g.scalar("ADD", weathered, g.scalar("MULTIPLY", flecks, 0.72))
    lichen = g.spread(wet_grain, 0.824, 0.957)
    colony = g.mix(
        g.spread(flecks, 0.46, 0.66),
        (0.044, 0.052, 0.016, 1),
        (0.134, 0.136, 0.053, 1),
        -1,
    )
    colour = g.mix(lichen, colour, colony, 0)
    scale = g.spread(g.scalar("SUBTRACT", flecks, weathered), 0.40, 0.56)
    colour = g.mix(scale, colour, (1.37, 1.405, 1.37, 1), 0, "MULTIPLY")
    depth = 0.018 if trim else 0.035 if paving else 0.043
    relief = g.mix(0.107, tex.outputs["Alpha"], flecks)
    roughness = g.mix(wet, (0.78, 0.78, 0.78, 1), (0.56, 0.56, 0.56, 1))
    if trim or paving:
        # A worn and polished arris follows the actual rise, independently of UV seams.
        nosing = g.node("Attribute", -3, attribute_name="Study_Nosing")
        edge = g.spread(nosing.outputs["Fac"], 0.05, 0.97)
        wear = g.scalar("MULTIPLY", edge, g.spread(weather, 0.28, 0.59))
        colour = g.mix(wear, colour, (1.36, 1.35, 1.31, 1), 1, "MULTIPLY")
        roughness = g.mix(wear, roughness, (0.39, 0.39, 0.39, 1), 1)
        relief = g.mix(wear, relief, (0.38, 0.38, 0.38, 1))
        # Surface dirt accumulates immediately below the polished lip,
        # and in the sheltered angle between the riser and the next tread.
        riser = g.node("Attribute", -3, attribute_name="Study_Riser").outputs["Fac"]
        channel = g.scalar(
            "MULTIPLY", g.spread(riser, 0.039, 0.046), g.spread(riser, 0.068, 0.048)
        )
        shoe = g.spread(riser, 0.093, 0.182)
        dirt = g.scalar("MAXIMUM", channel, g.scalar("MULTIPLY", shoe, flecks))
        colour = g.mix(dirt, colour, (0.38, 0.34, 0.27, 1), 1, "MULTIPLY")
        relief = g.mix(channel, relief, (0.14, 0.14, 0.14, 1))
    g.bump(relief, depth, 0.54 if trim else 0.64, 0.012 if trim else 0.019)
    # Lime dressings on the Hall contrast with the deeply stained, wooded
    # cloister elevation. This is a fabric property shared by all its returns.
    seasoning = g.node(
        "Attribute", -3, attribute_name="study_patina", attribute_type="OBJECT"
    )
    oxides = g.mix(weather, (0.288, 0.36, 0.435, 1), (0.49, 0.64, 0.755, 1))
    colour = g.mix(seasoning.outputs["Fac"], colour, oxides, 1, "MULTIPLY")
    g.finish(colour, roughness)


def landscape(g, geo, name):
    pos = geo.outputs["Position"]
    small = g.noise(pos, 20.0, 3)
    clumps = g.noise(pos, 1.45)
    pattern = g.noise(pos, 0.24, 7, 0.73)
    if name.endswith(("Hedge", "BoxwoodHedge")):
        colors = ((0.012, 0.024, 0.005, 1.0), (0.109, 0.132, 0.022, 1.0))
        amount = small
    elif name.endswith(("GrassLawn", "_Lawn")):
        # The clipped lawn reads as a much finer, darker sward than the
        # scrub above it. A broad uniform base keeps the figures legible.
        colors = ((0.057, 0.078, 0.017, 1.0), (0.149, 0.183, 0.044, 1.0))
        amount = small
    else:
        colors = ((0.055, 0.083, 0.023, 1.0), (0.219, 0.252, 0.077, 1.0))
        amount = clumps
    grass = g.mix(g.spread(amount, 0.3, 0.70), *colors, -1)
    if name.endswith(("GrassLawn", "_Lawn")):
        grass = g.mix(0.57, grass, g.mix(g.spread(clumps, 0.33, 0.69), *colors, -1), -1)
        # Sparse worn areas and fine blades break the uniform patch at grazing angles.
        pale = g.spread(small, 0.59, 0.72)
        worn = g.mix(pale, (0.92, 0.98, 0.92, 1.0), (1.78, 1.42, 1.71, 1.0), -1)
        grass = g.mix(0.77, grass, worn, 0, "MULTIPLY")
    if name.endswith("DistantValley"):
        far = g.mix(
            g.spread(clumps, 0.26, 0.72),
            (0.031, 0.057, 0.035, 1.0),
            (0.128, 0.167, 0.096, 1.0),
        )
        g.bump(pattern, 0.43)
        g.finish(far, 0.93)
        return
    if name.endswith(("TerrainRock", "CragOutcrop")):
        # Broken, angled strata through the cliff. Moss and scrub settle on shelves.
        vec = g.node("VectorMath", -4, operation="MULTIPLY")
        g.link(vec, 0, pos)
        g.link(vec, 1, (0.74, 0.52, 1.24))
        # Bedding planes dip through the bank in world space. Vary the
        # thickness and offset at fractures rather than repeating a sine wave.
        bed = g.node("VectorMath", -4, operation="DOT_PRODUCT")
        g.link(bed, 0, pos)
        g.link(bed, 1, (-0.24, 0.13, 1.27))
        seam = g.scalar("ADD", bed.outputs[1], g.scalar("MULTIPLY", pattern, 1.6))
        seam = g.scalar("ADD", seam, g.scalar("MULTIPLY", clumps, 0.31))
        section = g.scalar("FRACT", seam, 0.0)
        lamina = g.spread(
            g.scalar("MINIMUM", section, g.scalar("SUBTRACT", 1, section)), 0.005, 0.082
        )
        mineral = g.noise(g.stretch(pos, (0.81, 0.56, 2.6)), 4.61, 4)
        strata = g.mix(0.37, g.noise(vec.outputs[0], 1.25, 6, 0.7), mineral, -2)
        rock = g.mix(
            g.spread(strata, 0.31, 0.62),
            (0.041, 0.041, 0.039, 1.0),
            (0.214, 0.195, 0.171, 1.0),
            -1,
        )
        dot = g.node("VectorMath", -3, operation="DOT_PRODUCT")
        g.link(dot, 0, geo.outputs["Normal"])
        g.link(dot, 1, (0, 0, 1))
        cover = g.node("Math", -2, operation="ADD")
        g.link(cover, 0, dot.outputs[1])
        g.link(cover, 1, pattern)
        threshold = 1.29 if name.endswith("CragOutcrop") else 1.075
        moss = g.spread(cover.outputs[0], threshold, threshold + 0.21, -1)
        cells = g.node("TexVoronoi", -3, feature="DISTANCE_TO_EDGE")
        fractures = g.node("VectorMath", -3, operation="ADD")
        g.link(fractures, 0, vec.outputs[0])
        g.link(fractures, 1, clumps)
        g.link(cells, "Vector", fractures.outputs[0])
        g.link(cells, "Scale", 0.94)
        crease = g.spread(cells.outputs[0], 0.006, 0.036)
        roughness = g.mix(0.19, strata, crease, -1)
        fractured = g.mix(crease, (0.45, 0.44, 0.39, 1.0), (1.0, 1.0, 1.0, 1.0), -1)
        rock = g.mix(0.76, rock, fractured, 0, "MULTIPLY")
        oxide = g.spread(g.mix(0.48, mineral, pattern), 0.535, 0.672)
        rock = g.mix(oxide, rock, (1.42, 1.12, 0.75, 1), 0, "MULTIPLY")
        rock = g.mix(0.41, rock, lamina, 1, "MULTIPLY")
        lichen = g.spread(g.mix(0.52, small, clumps), 0.585, 0.704)
        rock = g.mix(lichen, rock, (0.17, 0.174, 0.089, 1), 1)
        grass = g.mix(moss, rock, grass)
        relief = g.mix(0.12, g.mix(0.24, roughness, lamina), small)
        g.bump(g.mix(moss, relief, small), 0.164, 0.67)
    else:
        g.bump(small, 0.036, 0.68)
    mottling = g.mix(
        g.spread(pattern, 0.32, 0.67),
        (0.36, 0.39, 0.32, 1.0),
        (1.2, 1.14, 1.05, 1.0),
        0,
    )
    strength = 0.66 if name.endswith(("GrassLawn", "_Lawn")) else 0.83
    grass = g.mix(strength, grass, mottling, 1, "MULTIPLY")
    if name.endswith("GrassLawn"):
        # A richer sward in the level enclosed lawn. Clipped tips and the
        # worn approaches still share the smaller noise field with the banks.
        z = g.node("SeparateXYZ", -3)
        g.link(z, 0, pos)
        sod = g.spread(z.outputs["Z"], 0.74, 0.1)
        grass = g.mix(sod, grass, (1.48, 1.62, 1.34, 1), 1, "MULTIPLY")
    g.finish(grass, 0.87)


def glazing(g, skylight):
    """A sheet of dark mouth-blown quarries held in raised lead cames."""
    geo = g.node("NewGeometry", -6)
    pos = geo.outputs["Position"]
    # Resolve the local horizon of each reveal, including the octagonal towers.
    up = (0, 0, 1)
    tangent = g.node("VectorMath", -5, operation="CROSS_PRODUCT")
    g.link(tangent, 0, up)
    g.link(tangent, 1, geo.outputs["True Normal"])
    along = g.node("VectorMath", -5, operation="NORMALIZE")
    g.link(along, 0, tangent.outputs[0])
    proj = g.node("VectorMath", -4, operation="DOT_PRODUCT")
    g.link(proj, 0, pos)
    g.link(proj, 1, along.outputs[0])
    z = g.node("SeparateXYZ", -4)
    g.link(z, 0, pos)
    # Crossed lead diamonds, 215 x 308 mm between opposite points.
    u = g.scalar("MULTIPLY", proj.outputs[1], 4.65, -3)
    v = g.scalar("MULTIPLY", z.outputs["Z"], 3.25, -3)
    pane_id = g.node("CombineXYZ", -1)
    sides = []
    for index, op in enumerate(("ADD", "SUBTRACT")):
        axis = g.scalar(op, u, v, -3)
        g.link(pane_id, index, g.scalar("FLOOR", axis, 0, -2))
        t = g.scalar("FRACT", axis, 0, -2)
        sides.append(g.scalar("MINIMUM", t, g.scalar("SUBTRACT", 1, t)))
    lead = g.spread(g.scalar("MINIMUM", *sides), 0.035, 0.013)
    random = g.node("TexWhiteNoise", 0)
    g.link(random, "Vector", pane_id.outputs[0])
    glass = g.mix(
        random.outputs["Value"], (0.002, 0.004, 0.008, 1), (0.023, 0.041, 0.055, 1)
    )
    wave = g.noise(pos, 4.8, 2, 0.45)
    tarnish = g.mix(wave, (0.059, 0.048, 0.036, 1), (0.095, 0.093, 0.089, 1))
    base = g.mix(lead, glass, tarnish, 1)
    # Ripples and slight facet tilt break the reflection into panes.
    ripple = g.mix(0.56, wave, random.outputs["Value"])
    # The came holds each piece a few degrees off the main plane. Its
    # orientation stays constant across the pane, even away from the edges.
    tilt = g.node("VectorMath", -1, operation="SUBTRACT")
    g.link(tilt, 0, random.outputs["Color"])
    g.link(tilt, 1, (0.5, 0.5, 0.5))
    plane = g.node("VectorMath", 0, operation="MULTIPLY_ADD")
    g.link(plane, 0, tilt.outputs[0])
    g.link(plane, 1, (0.071, 0.071, 0.113))
    g.link(plane, 2, geo.outputs["Normal"])
    unit = g.node("VectorMath", 0, operation="NORMALIZE")
    g.link(unit, 0, plane.outputs[0])
    bump = g.bump(g.mix(0.66, ripple, lead), 0.0075, 0.69)
    g.link(bump, "Normal", unit.outputs[0])
    g.link(g.bsdf, "Coat Normal", bump.outputs[0])
    gloss = g.mix(random.outputs["Value"], (0.144,) * 3 + (1,), (0.315,) * 3 + (1,))
    rough = g.mix(lead, gloss, (0.53, 0.53, 0.53, 1))
    g.finish(base, rough, g.scalar("MULTIPLY", lead, 0.78))
    g.link(g.bsdf, "IOR", 1.52)
    g.link(g.bsdf, "Coat Weight", g.scalar("SUBTRACT", 0.34, lead))
    g.link(g.bsdf, "Coat Roughness", rough)
    # The model has solid masonry behind some reveals. Reduce their contribution.
    g.link(g.bsdf, "Transmission Weight", 0.32 if skylight else 0.044)


def lantern(g):
    """Amber light through smoke-darkened glass on the evening route."""
    glass = g.node("Attribute", -4, attribute_name="Study_Wick")
    height = g.scalar("SUBTRACT", glass.outputs["Fac"], 0.46, -3)
    centre = g.spread(g.scalar("ABSOLUTE", height, 0), 0.48, 0.015)
    facing = g.node("LayerWeight", -3)
    glow = g.scalar("MULTIPLY", centre, g.spread(facing.outputs["Facing"], 1.0, 0.015))
    g.link(
        g.bsdf, "Emission Color", g.mix(glow, (1, 0.375, 0.083, 1), (1, 0.63, 0.218, 1))
    )
    g.link(
        g.bsdf,
        "Emission Strength",
        g.scalar("ADD", 0.24, g.scalar("MULTIPLY", glow, 5.4)),
    )
    g.link(g.bsdf, "IOR", 1.51)
    g.link(g.bsdf, "Transmission Weight", 0.36)
    g.finish((0.088, 0.032, 0.011, 1), 0.17)


def build():
    images = {name: swatch(name) for name in SWATCHES}
    bpy.context.view_layer.update()
    done = set()
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.data not in done and not obj.hide_render:
            if obj.name.startswith("STUDY_Range_"):
                obj["study_patina"] = 1.0
            project(obj)
            done.add(obj.data)
    for m in bpy.data.materials:
        if m.name == roofing.SLATE:
            g = Graph(m)
            slate_tiles(g, g.node("NewGeometry", -5))
        elif m.name == "STUDY_LanternGlass":
            lantern(Graph(m))
        elif m.name in FINISHES:
            name, tint = FINISHES[m.name]
            m.diffuse_color = (*[x * tint for x in SWATCHES[name][-1]], 1.0)
            g = Graph(m)
            masonry(
                g,
                g.node("NewGeometry", -5),
                images[name],
                tint,
                name,
            )
        elif m.name.startswith(("MAT_GB_", "MAT_Greybox_")) and m.name.endswith(
            (
                "Hedge",
                "GrassLawn",
                "_Lawn",
                "TerrainRock",
                "CragOutcrop",
                "DistantValley",
            )
        ):
            g = Graph(m)
            landscape(g, g.node("NewGeometry", -5), m.name)
        elif m.name == "MAT_Greybox_Clock_Dial":
            g = Graph(m)
            oxides = g.noise(g.node("NewGeometry", -4).outputs["Position"], 5.8, 3)
            g.finish(
                g.mix(oxides, (0.194, 0.209, 0.205, 1.0), (0.421, 0.403, 0.348, 1.0)),
                0.47,
                0.35,
            )
        elif m.name == "MAT_GB_TreeTrunk":
            g = Graph(m)
            groove = g.node("VectorMath", -4, operation="MULTIPLY")
            g.link(groove, 0, g.node("NewGeometry", -5).outputs["Position"])
            g.link(groove, 1, (1.0, 1.0, 0.112))
            striation = g.noise(groove.outputs[0], 21, 4)
            bark = g.mix(
                g.spread(striation, 0.32, 0.61),
                (0.019, 0.016, 0.013, 1.0),
                (0.119, 0.083, 0.042, 1.0),
            )
            g.bump(striation, 0.048)
            g.finish(bark, 0.86)
        elif m.name == "MAT_Greybox_Metal_Bronze":
            g = Graph(m)
            grain = g.noise(g.node("NewGeometry", -4).outputs["Position"], 8.0)
            patina = g.mix(
                g.spread(grain, 0.33, 0.68),
                (0.061, 0.032, 0.014, 1.0),
                (0.174, 0.149, 0.086, 1.0),
            )
            g.bump(grain, 0.008)
            g.finish(patina, 0.39, 0.84)
        elif m.name.startswith("MAT_Greybox_Glass"):
            m.diffuse_color = (0.012, 0.021, 0.032, 1.0)
            glazing(Graph(m), m.name.endswith("Skylight"))
