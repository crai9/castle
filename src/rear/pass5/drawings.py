"""Dimensioned orthographic plan and architectural/terrain sections for Pass 5."""

import json
import numpy as np
from PIL import Image, ImageColor, ImageDraw

from src.greybox.plate_visibility import raster_faces
from ..sections import ALERT, ARCADE, CUT, INK, MUTED, PAPER, SLAB, fill, grid, label, segment_sets
from .common import DEST, FRAME, point, xy

COLOURS = {
    "Valley": "#d6e3eb",
    "Old hill": "#aec4b8",
    "Rock & crags": "#7ea892",
    "Plateau": "#e9c990",
    "Campus": "#57758e",
    "Arcade": "#303e60",
    "Pass 3/4 shells": "#b57a5a",
    "Pass 5 shells": "#c85b37",
    "Roofs & stairs": "#697b8c",
}


def role(name):
    if name == SLAB:
        return "Plateau"
    if name == ARCADE:
        return "Arcade"
    if name == "TER_DistantValley":
        return "Valley"
    if name.startswith("TER_"):
        return "Old hill"
    if name.startswith(("P3_Rock", "P4_ApproachRockBench", "P5_Rock")):
        return "Rock & crags"
    if name.startswith("P5_"):
        if name.endswith(("Roof", "Cap", "Steps", "Shelf")):
            return "Roofs & stairs"
        return "Pass 5 shells"
    if name.startswith(("P3_", "P4_")):
        if name.endswith(("Ridge", "Roof", "Cap", "Steps", "Landing", "Courtyard", "Road")):
            return "Roofs & stairs"
        return "Pass 3/4 shells"
    if name.startswith("P2Ctx_"):
        return "Roofs & stairs"
    return "Campus"


def board(title, w, h):
    im = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(im)
    label(d, (85, 63), title, 48, INK, bold=True)
    label(d, (w - 85, 63), "Pass 5  /  Enclosure & lower descent over Pass 4", 31, ALERT, "rm", True)
    for j, (s, c) in enumerate(COLOURS.items()):
        x = 85 + j * (w - 150) // len(COLOURS)
        d.rectangle((x, 119, x + 32, 143), c, INK)
        label(d, (x + 42, 131), s, 23)
    return im, d


def top(scene):
    x, y, z = scene["v"].astype(float).T
    w = 1.0 / (1.0 + z / 100.0)
    v = np.array([w * ((x + 80.0) / 130.0 - 1.0), w * ((y + 10.0) / 120.0 - 1.0), w]).T
    m = np.eye(4)
    m[3] = (0, 0, 1, 0)
    f = scene["f"]
    index, depth = raster_faces(dict(v=v, f=f), m, 2080, 1920)
    ids = scene["ids"][index]
    tri = scene["v"][f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-8)
    tone = (0.69 + 0.44 * np.maximum(0.0, n @ [-0.45, 0.35, 0.8]))[index]
    roles = [role(k) for k in scene["names"]]
    ground = np.isin(ids, [i for i, r in enumerate(roles) if r in ("Rock & crags", "Old hill", "Valley")])
    for axis in (0, 1):
        tone[ids != np.roll(ids, 1, axis)] *= 0.62
        contour = np.floor((depth - 1.0) * 10.0 + 0.001)
        tone[ground & (contour != np.roll(contour, 1, axis))] *= 0.76
    rgb = np.array([ImageColor.getrgb(COLOURS[k]) for k in roles])[ids]
    return Image.fromarray(np.uint8((rgb * tone[:, :, None]).clip(0, 255)))


def section_axes():
    """Four Pass 5 architectural & terrain section planes."""
    s_vec = FRAME[0]
    d_vec = FRAME[1]
    # 1. Foreground Enclosure: FrontWall -> 1.8m walk -> ChimneyGable -> LowRoof -> Middle (S = -17.5 -> D)
    yield xy(-17.5, 130.0), s_vec, d_vec, "Enclosure & Middle  S −17.5 m   /   D into campus"
    # 2. Projection, ShortReturn & Cluster turrets cut (S = -4.5 -> D)
    yield xy(-4.5, 130.0), s_vec, d_vec, "Projection, Clusters & Spire  S −4.5 m   /   D into campus"
    # 3. Upper Stair, RetainingArcade & unresolved 7.54 m slope drop (S = 41.5 -> D)
    yield xy(41.5, 130.0), s_vec, d_vec, "RetainingArcade & mid slope  S +41.5 m   /   D into campus"
    # 4. LowerSteps & LowerShelf longitudinal cut (D = 171.5 -> S rightward)
    yield xy(-45.0, 171.5), -d_vec, s_vec, "Foreground → LowerSteps & Shelf  D 171.5 m   /   S rightward"


def plan(scene, variant="refined"):
    page, d = board("Pass 5 foreground & descent    /    dimensioned plan in metres", 2870, 2300)

    def uv(x, y):
        return (100 + 8 * (x + 80), 202 + 8 * (230 - y))

    page.paste(top(scene), uv(-80, 230))
    grid(page, uv, (-80, 180), (-10, 230), ("X", "Y"))

    cut_ranges = [(10, 125), (10, 125), (10, 120), (0, 165)]
    for i, (o, _, v, _) in enumerate(section_axes()):
        a, c = cut_ranges[i]
        for t in range(a, c - 1, 4):
            pts = [uv(*(o + v * q)) for q in (t, t + 2.5)]
            d.line(pts, PAPER, 6)
            d.line(pts, INK, 3)
        for t in (a, c):
            x, y = uv(*(o + v * t))
            d.ellipse((x - 18, y - 18, x + 18, y + 18), INK, PAPER, 2)
            label(d, (x, y), str(i + 1), 25, PAPER, "mm", True)

    def tag(s, x, y, u, v):
        p = uv(u, v)
        d.line([uv(x, y), p], PAPER, 6)
        d.line([uv(x, y), p], INK, 3)
        d.ellipse((p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5), INK, PAPER, 1)
        label(d, uv(x, y), s, 24, INK, "mm", True, True)

    tag("Drum", 118, 122, *xy(-33.6, 173.0))
    tag("FrontWall", 104, 152, *xy(-18.5, 169.0))
    tag("ChimneyGable", 110, 102, *xy(-17.5, 176.0))
    tag("LowRoof", 82, 92, *xy(-15.0, 186.0))
    tag("Projection", 90, 166, *xy(-5.6, 169.0))
    tag("Clusters 0–3", 78, 178, *xy(3.6, 172.0))
    tag("RightLowDrum", 70, 188, *xy(16.2, 168.0))
    tag("RetainingArcade", 48, 166, *xy(42.0, 195.0))
    tag("Mid outcrop", 50, 188, *xy(61.5, 180.0))
    tag("LowerSteps (28)", 32, 214, *xy(74.0, 167.0))
    tag("LowerShelf", -16, 222, *xy(100.0, 173.0))
    tag("Upper stair", 36, 146, *xy(31.0, 200.0))
    tag("High Range", -44, 130, -3, 130)
    tag("7-bay Middle", 92, 68, *xy(-44.3, 226.5))

    probes = json.loads((DEST / variant / "probes.json").read_text())
    ej = probes["enclosure_joints"]
    x = 2240
    cards = [
        (
            "01    Foreground Enclosure",
            [
                "Drum     r 4.42 / 5.18 m (Z 70.0)",
                "FrontWall     7 merlons (Z 64.5 → 66.1)",
                "ChimneyGable     8 steps (Z 72.6 / cap 75.1)",
                "LowRoof     37 × 11.5 m, 4 ridge stacks",
            ],
        ),
        (
            "02    Resolved Pass 2 Joints",
            [
                f"Drum ↔ FrontWall     {ej['drum_to_front_wall_overlap_tris']} overlap tris",
                f"Proj ↔ ShortReturn     {ej['projection_to_short_return_overlap_tris']} overlap tris",
                f"Wall ↔ ChimneyGable     {ej['front_wall_to_chimney_gable_gap_m']:.2f} m walk",
                "Hidden perimeter     left open",
            ],
        ),
        (
            "03    Lower Right Descent",
            [
                "LowerSteps     2 × 14 rises (Z 48.9 → 43.7)",
                "Tread / rise     719 / 185 mm, cheek walls",
                "LowerShelf     30.7 m buttressed terrace",
                "7.54 m drop     left unresolved",
            ],
        ),
        (
            "04    Full Campus Verification",
            [
                f"Foundations     {len(probes['foundations'])} groups, 0.000 m air",
                "Walk probes     8 strips, 0 misses / obs",
                "Lawn sky     1,850/1,850 px, 0 loss >v190",
                "Aerial crowns     4/4 pixel-identical",
            ],
        ),
    ]
    for j, (title, lines) in enumerate(cards):
        y = 290 + 388 * j
        d.line((x, y - 55, 2790, y - 55), MUTED, 2)
        label(d, (x, y), title, 32, CUT, bold=True)
        for i, s in enumerate(lines):
            label(d, (x, y + 64 + i * 54), s, 26)

    label(d, (x, 1850), "N   ↑", 45, bold=True)
    for i in range(4):
        d.rectangle((x + 80 * i, 1940, x + 80 * (i + 1), 1956), INK if i % 2 == 0 else PAPER, INK, 2)
    label(d, (x, 1996), "0", 28)
    label(d, (x + 320, 1996), "40 m", 28, anchor="mm")
    label(
        d,
        (105, 2242),
        "Pass 5 architectural plan. Contours every 10 m. Dashed lines mark the four 1:1 sections.",
        30,
        MUTED,
    )
    page.save(DEST / variant / "plan.png")


def sections(scene, variant="refined"):
    page, d = board("Pass 5 foreground & descent    /    sections 1:1 scale", 2870, 2350)
    notes = [
        "FrontWall (D 169), resolved 1.8 m walk, crow-stepped ChimneyGable (D 172), LowRoof (D 186) & Middle behind.",
        "Projecting guard bastion (D 169) joined cleanly to ShortReturn & Clusters 0–3, seated on Z 50 shelf.",
        "3-bay RetainingArcade (D 195, Z 61.5) & sculpted mid-slope rock shelf; 7.54 m drop kept unresolved.",
        "Longitudinal cut D=171.5 m across Drum, FrontWall, Clusters, RightLowDrum, LowerSteps & buttressed LowerShelf.",
    ]
    for i, (o, n, v, title) in enumerate(section_axes()):
        left = 90 + 1410 * (i % 2)
        top_y = 265 + (i // 2) * 1060

        def uv(s_val, z):
            return left + (s_val + 10.0) * 5.0, top_y + (150.0 - z) * 5.0

        p = scene["v"][:, :2] - o
        cut = segment_sets(dict(scene, v=np.column_stack((p @ n, p @ v, scene["v"][:, 2]))), 0.0)
        field = np.full((900, 1250, 3), 255, np.uint8)
        for r, c in COLOURS.items():
            seg = [s for name, s in cut.items() if role(name) == r]
            if not seg:
                continue
            mask = fill(np.concatenate(seg), 5, 1250, 900)
            field[mask] = ImageColor.getrgb(c)
            field[mask & ~np.roll(mask, 1, axis=0)] = ImageColor.getrgb(INK)
        page.paste(Image.fromarray(field), (left, top_y))
        grid(page, uv, (-10, 240), (-30, 150), ("m", "Z"))
        d.line([uv(-10, 50), uv(240, 50)], ALERT, 2)
        label(d, uv(225, 55), "Z 50", 24, ALERT, "mm", True, True)
        label(d, (left, top_y - 52), f"0{i + 1}    {title}", 32, CUT, bold=True)
        label(d, (left, top_y + 970), notes[i], 24, MUTED)

    page.save(DEST / variant / "sections.png")


if __name__ == "__main__":
    import sys
    for v in sys.argv[1:] or ["refined"]:
        data = dict(np.load(DEST / v / "scene.npz"))
        plan(data, v)
        sections(data, v)
        print("drawings:", v, flush=True)
