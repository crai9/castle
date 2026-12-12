"""Metric material studies. Generated packed swatches are Blender previews, not UE bakes."""

import bpy
import numpy as np

# One continuous scale across meshes. UVs belong to the copy in memory.
STONE = "MAT_Greybox_Stone_"
SWATCHES = {
    # width and height (m), rows, mean stones per row, linear RGB
    "Ashlar": (7.2, 6.0, 20, 13, (0.232, 0.189, 0.143)),
    "Slate": (5.4, 4.4, 22, 18, (0.052, 0.065, 0.077)),
    "Flags": (8.0, 8.0, 13, 9, (0.195, 0.178, 0.155)),
}
FINISHES = {
    STONE + "Warm": ("Ashlar", 1.0),
    STONE + "Trim": ("Ashlar", 1.14),
    STONE + "Dark": ("Ashlar", 0.51),
    "MAT_GB_StoneWall": ("Ashlar", 0.79),
    "MAT_GB_StoneWalkway": ("Flags", 0.85),
    "MAT_Greybox_Paving": ("Flags", 1.0),
    "MAT_Greybox_Roof_Slate": ("Slate", 1.0),
    "MAT_GB_SlateRoof": ("Slate", 1.0),
}


def swatch(name, size=1536):
    """Tileable courses with split blocks, joint erosion, flaking and lap relief in alpha."""
    width, height, rows, cols, color = SWATCHES[name]
    rng = np.random.default_rng(678 + rows)
    t = np.arange(size, dtype="f") / size
    slate = name == "Slate"

    def field(n):
        # Periodic value noise in the original swatch coordinates.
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
    row = t[:, None] * height + 0.003 * (chip + field(27))
    # Non-uniform heights and staggered starts, including a wrapped last block.
    cuts = np.linspace(0, height, rows + 1)
    if not slate:
        cuts[1:-1] += rng.uniform(-0.041, 0.041, rows - 1)
    r = np.searchsorted(cuts, row % height, side="right") - 1
    r %= rows
    dy = row % height - cuts[r]
    h = cuts[r + 1] - cuts[r]
    raw = t * width + 0.004 * (chip + field(74))
    dx, w, tone, warmth, tilt = [np.empty_like(raw) for _ in range(5)]
    for j in range(rows):
        idx = r == j
        count = cols if slate else cols + rng.integers(-2, 3)
        starts = np.linspace(0, width, count + 1)
        a = 0.027 if slate else 0.124
        starts[1:-1] += rng.uniform(-a, a, count - 1)
        x = (raw[idx] + (j % 2 * 0.15 if slate else rng.uniform(0, width))) % width
        col = np.searchsorted(starts, x, side="right") - 1
        dx[idx], w[idx] = x - starts[col], np.diff(starts)[col]
        for layer in [tone, warmth, tilt]:
            layer[idx] = rng.normal(size=count)[col]
    # Softly clipped corners catch light along the top arris.
    ex = np.minimum(dx, w - dx)
    ey = np.minimum(dy, h - dy)
    edge = np.minimum(np.minimum(ex, ey), 0.707 * (ex + ey - 0.016))
    joint = (0.005 if slate else 0.008) + 0.006 * np.maximum(-chip, 0.0)
    mask = np.clip((edge - joint) / 0.009, 0, 1)
    bevel = np.clip((edge - joint) / 0.026, 0, 1) ** 0.62
    stains = 0.066 * field(11) + 0.083 * freq + 0.062 * fine + 0.109 * grain
    value = np.clip(1.0 + (0.23 if slate else 0.144) * tone + stains, 0.27, 1.86)
    value *= (0.33 if slate else 0.56) + 0.44 * mask + (0.12 if slate else 0.0) * bevel
    relief = 0.13 + 0.46 * bevel + 0.028 * grain + 0.018 * fine + 0.042 * freq + 0.042 * tone
    if slate:
        # Lower edge overhangs the next course.
        relief += mask * (0.34 * (1.0 - dy / h) + 0.038 * tilt)
        value *= 0.70 + 0.30 * np.clip(5 * (1 - dy / h), 0, 1)
    else:
        relief += 0.04 * tilt * (dx / w - 0.5)
    rgba = np.empty((size, size, 4), dtype="f")
    for i, bias in enumerate((0.078, 0.009, -0.106)):
        rgba[:, :, i] = color[i] * value * (1 + bias * (warmth + 0.22 * freq))
    # Sparse fragmented mineral blooms and losses in the surface. Small
    # flecks rather than uniform value noise on every block.
    blooms = field(23) + field(96) * 0.55 + grain * 0.36 + fine * 0.33
    pale = np.clip((blooms - 1.58) * 2.4, 0.0, 1.0)
    oxide = np.clip((-1.42 - blooms) * 2.2, 0.0, 1.0)
    for k in range(3):
        rgba[:, :, k] *= 1 + (0.67 if slate else 0.58) * pale
        rgba[:, :, k] *= 1 + ((-0.18, -0.23, -0.24) if slate else (0.14, -0.06, -0.29))[k] * oxide
    rgba[:, :, 3] = relief + 0.058 * pale - 0.091 * oxide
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
        uv[:, i] = np.einsum("ij,ij->i", points[idx], np.repeat(axis / scale[mat, None], lengths, 0))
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

    def bump(self, val, depth, strength=0.58):
        bump = self.node("Bump", 1)
        self.link(bump, "Height", val)
        self.link(bump, "Distance", depth)
        self.link(bump, "Strength", strength)
        self.link(self.bsdf, "Normal", bump.outputs["Normal"])

    def finish(self, color, rough, metal=0):
        for key, val in (("Base Color", color), ("Roughness", rough), ("Metallic", metal)):
            self.link(self.bsdf, key, val)


def masonry(graph, geo, image, tint, slate, trim):
    tex = graph.node("TexImage", -3, image=image, interpolation="Linear")
    # Streaks cross block boundaries, including on adjacent meshes.
    stretch = graph.node("VectorMath", -4, operation="MULTIPLY")
    graph.link(stretch, 0, geo.outputs["Position"])
    graph.link(stretch, 1, (1.0, 1.0, 0.38))
    weather = graph.noise(stretch.outputs[0], 0.62)
    shadow = graph.node("AmbientOcclusion", -2, samples=3)
    graph.link(shadow, "Distance", 0.75)
    dark = (0.42 * tint, 0.455 * tint, 0.405 * tint, 1.0)
    light = (1.19 * tint, 1.16 * tint, 1.18 * tint, 1.0)
    variation = graph.mix(graph.spread(weather, 0.325, 0.585), dark, light, -1)
    rgb = graph.mix(1.0, tex.outputs["Color"], variation, 0, "MULTIPLY")
    rgb = graph.mix(0.52, rgb, shadow.outputs["Color"], 1, "MULTIPLY")
    if not slate:
        # Rain staining below projecting courses. The long slow variation
        # lives in world space so its boundaries never follow the tile repeat.
        speckle = graph.noise(stretch.outputs[0], 2.35, 6, 0.74)
        moss = graph.spread(speckle, 0.581, 0.729)
        mottled = graph.mix(moss, (1.0, 1.0, 1.0, 1.0), (0.58, 0.60, 0.46, 1.0), -1)
        rgb = graph.mix(1.0, rgb, mottled, 1, "MULTIPLY")
    graph.bump(tex.outputs["Alpha"], 0.045 if slate else 0.035, 0.41 if trim else 0.58)
    graph.finish(rgb, 0.65 if slate else 0.79)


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
        colors = ((0.058, 0.086, 0.028, 1.0), (0.132, 0.184, 0.047, 1.0))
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
            g.spread(clumps, 0.26, 0.72), (0.025, 0.053, 0.032, 1.0), (0.107, 0.159, 0.075, 1.0)
        )
        g.bump(pattern, 0.43)
        g.finish(far, 0.93)
        return
    if name.endswith(("TerrainRock", "CragOutcrop")):
        # Broken, angled strata through the cliff. Moss and scrub settle on shelves.
        vec = g.node("VectorMath", -4, operation="MULTIPLY")
        g.link(vec, 0, pos)
        g.link(vec, 1, (0.74, 0.52, 1.24))
        strata = g.noise(vec.outputs[0], 1.25, 6, 0.7)
        rock = g.mix(
            g.spread(strata, 0.31, 0.62), (0.041, 0.041, 0.039, 1.0), (0.214, 0.195, 0.171, 1.0), -1
        )
        dot = g.node("VectorMath", -3, operation="DOT_PRODUCT")
        g.link(dot, 0, geo.outputs["Normal"])
        g.link(dot, 1, (0, 0, 1))
        cover = g.node("Math", -2, operation="ADD")
        g.link(cover, 0, dot.outputs[1])
        g.link(cover, 1, pattern)
        threshold = 1.55 if name.endswith("CragOutcrop") else 1.18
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
        grass = g.mix(moss, rock, grass)
        g.bump(g.mix(moss, roughness, small), 0.21, 0.72)
    else:
        g.bump(small, 0.036, 0.68)
    mottling = g.mix(g.spread(pattern, 0.32, 0.67), (0.36, 0.39, 0.32, 1.0), (1.2, 1.14, 1.05, 1.0), 0)
    strength = 0.47 if name.endswith(("GrassLawn", "_Lawn")) else 0.83
    grass = g.mix(strength, grass, mottling, 1, "MULTIPLY")
    g.finish(grass, 0.87)


def build():
    images = {name: swatch(name) for name in SWATCHES}
    bpy.context.view_layer.update()
    done = set()
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.data not in done and not obj.hide_render:
            project(obj)
            done.add(obj.data)
    for m in bpy.data.materials:
        if m.name in FINISHES:
            name, tint = FINISHES[m.name]
            m.diffuse_color = (*[x * tint for x in SWATCHES[name][-1]], 1.0)
            g = Graph(m)
            masonry(
                g,
                g.node("NewGeometry", -5),
                images[name],
                tint,
                name == "Slate",
                m.name == STONE + "Trim",
            )
        elif m.name.startswith(("MAT_GB_", "MAT_Greybox_")) and m.name.endswith(
            ("Hedge", "GrassLawn", "_Lawn", "TerrainRock", "CragOutcrop", "DistantValley")
        ):
            g = Graph(m)
            landscape(g, g.node("NewGeometry", -5), m.name)
        elif m.name == "MAT_Greybox_Clock_Dial":
            g = Graph(m)
            oxides = g.noise(g.node("NewGeometry", -4).outputs["Position"], 5.8, 3)
            g.finish(g.mix(oxides, (0.037, 0.059, 0.058, 1.0), (0.246, 0.214, 0.146, 1.0)), 0.47, 0.35)
        elif m.name == "MAT_GB_TreeTrunk":
            g = Graph(m)
            groove = g.node("VectorMath", -4, operation="MULTIPLY")
            g.link(groove, 0, g.node("NewGeometry", -5).outputs["Position"])
            g.link(groove, 1, (1.0, 1.0, 0.112))
            striation = g.noise(groove.outputs[0], 21, 4)
            bark = g.mix(
                g.spread(striation, 0.32, 0.61), (0.019, 0.016, 0.013, 1.0), (0.119, 0.083, 0.042, 1.0)
            )
            g.bump(striation, 0.048)
            g.finish(bark, 0.86)
        elif m.name == "MAT_Greybox_Metal_Bronze":
            g = Graph(m)
            grain = g.noise(g.node("NewGeometry", -4).outputs["Position"], 8.0)
            patina = g.mix(
                g.spread(grain, 0.33, 0.68), (0.061, 0.032, 0.014, 1.0), (0.174, 0.149, 0.086, 1.0)
            )
            g.bump(grain, 0.008)
            g.finish(patina, 0.39, 0.84)
        elif m.name.startswith("MAT_Greybox_Glass"):
            m.diffuse_color = (0.015, 0.041, 0.051, 1.0)
            g = Graph(m)
            pos = g.node("NewGeometry", -4).outputs["Position"]
            broad = g.noise(pos, 1.6, 3)
            glint = g.mix(
                g.spread(broad, 0.31, 0.72), (0.004, 0.009, 0.012, 1.0), (0.039, 0.080, 0.089, 1.0)
            )
            # Two crossing strips of lead came. The diamond dimensions stay fixed in metres.
            strips = []
            for sign in (-1, 1):
                dot = g.node("VectorMath", -3, operation="DOT_PRODUCT")
                g.link(dot, 0, pos)
                g.link(dot, 1, (3.27, 3.27, sign * 2.25))
                cycle = g.node("Math", -2, operation="FRACT")
                g.link(cycle, 0, dot.outputs[1])
                strips.append(cycle.outputs[0])
            narrow = g.node("Math", -1, operation="MINIMUM")
            for i, val in enumerate(strips):
                g.link(narrow, i, val)
            panes = g.spread(narrow.outputs[0], 0.026, 0.056, 0)
            metal = (0.055, 0.049, 0.038, 1.0)
            glint = g.mix(panes, metal, glint, 1)
            g.bump(panes, 0.006)
            g.finish(glint, 0.21, 0.38)
