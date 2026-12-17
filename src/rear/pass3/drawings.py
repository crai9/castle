"""Dimensioned orthographic plan and architectural/terrain sections for Pass 3."""

import json
import numpy as np
from PIL import Image, ImageColor, ImageDraw

from src.greybox.plate_visibility import raster_faces
from ..sections import (
    ALERT,
    ARCADE,
    CUT,
    INK,
    MUTED,
    PAPER,
    SLAB,
    fill,
    grid,
    label,
    segment_sets,
)
from .common import DEST, FRAME, N_VEC, U_VEC, A, point

COLOURS = {
    "Valley": "#d6e3eb",
    "Old hill": "#aec4b8",
    "Pass 3 rock": "#7ea892",
    "Plateau": "#e9c990",
    "Campus": "#57758e",
    "Arcade": "#303e60",
    "Pass 3 range": "#c26c42",
    "Pass 3 roof/path": "#6d7d8c",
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
    if name.startswith(("P3_Rock", "P3_Ctx_Rock")):
        return "Pass 3 rock"
    if name.startswith("P3_"):
        if name.endswith(("Ridge", "Cap", "Steps", "Landing", "Courtyard", "Road", "Shelf")):
            return "Pass 3 roof/path"
        return "Pass 3 range"
    if name.startswith("P2Ctx_"):
        return "Pass 3 roof/path" if name.endswith(("Roof", "Cap", "Peak")) else "Pass 3 range"
    return "Campus"


def board(variant, title, w, h):
    im = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(im)
    label(d, (85, 63), title, 49, INK, bold=True)
    caption = {
        "refined": "Pass 3  /  Alt A range + Alt B cuts & sculpted terrain",
        "groundA": "Pass 3  /  Alt A range on provisional Alt A ground",
    }[variant]
    label(d, (w - 85, 63), caption, 33, ALERT, "rm", True)
    for j, (s, c) in enumerate(COLOURS.items()):
        x = 90 + j * (w - 160) // len(COLOURS)
        d.rectangle((x, 119, x + 35, 143), c, INK)
        label(d, (x + 46, 131), s, 24)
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
    ground = np.isin(
        ids,
        [i for i, r in enumerate(roles) if r in ("Pass 3 rock", "Old hill", "Valley")],
    )
    for axis in (0, 1):
        tone[ids != np.roll(ids, 1, axis)] *= 0.62
        contour = np.floor((depth - 1.0) * 10.0 + 0.001)
        tone[ground & (contour != np.roll(contour, 1, axis))] *= 0.76
    rgb = np.array([ImageColor.getrgb(COLOURS[k]) for k in roles])[ids]
    return Image.fromarray(np.uint8((rgb * tone[:, :, None]).clip(0, 255)))


def section_axes():
    """Four Pass 3 architectural & terrain section planes."""
    # 1. Gallery, Garden Arcade & Intermediate Courtyard cut (U = -18.0 -> NE)
    yield point(-18.0, -45.0), U_VEC, N_VEC, "Gallery & arcade  U −18 m   /   NE"
    # 2. Projecting Lantern, Upper Stair & Cliff cut (U = -6.0 -> NE)
    yield point(-6.0, -45.0), U_VEC, N_VEC, "Lantern & stair  U −6 m   /   NE"
    # 3. Right-Hand Block, Needle & Crag Promontory cut (U = -47.65 -> NE)
    yield point(-47.65, -45.0), U_VEC, N_VEC, "Block & needle  U −47.65 m   /   NE"
    # 4. Eastern Plateau Slab & Supporting Cliff cut (X = 39.70 -> North, exact Pass 1/2 cut)
    yield np.array([39.70, 0.0]), np.array([1.0, 0.0]), np.array([0.0, 1.0]), "Slab & cliff  X 39.70 m   /   Y north"


def plan(scene, variant):
    page, d = board(variant, "Pass 3 northern high range    /    dimensioned plan in metres", 2870, 2300)

    def uv(x, y):
        return (100 + 8 * (x + 80), 202 + 8 * (230 - y))

    page.paste(top(scene), uv(-80, 230))
    grid(page, uv, (-80, 180), (-10, 230), ("X", "Y"))

    cut_ranges = [(25, 130), (20, 145), (30, 130), (0, 175)]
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
        label(d, uv(x, y), s, 25, INK, "mm", True, True)

    tag("Great Hall", -53, 2, -42, 21)
    tag("Keep", -9, 4, -12, 17)
    tag("NW wing", -44, 92, -20, 80)
    tag("Garden Arcade", -4, 58, -1, 86)
    tag("11.65 m court", -32, 114, -7, 113)
    tag("High Range", -44, 130, -3, 130)
    tag("Far Peak", 22, 108, *point(1.65, 24.8))
    tag("High Cone", 32, 96, *point(15.0, 24.6))
    tag("Lantern", 32, 126, *point(-6.0, 32.7))
    tag("Right Block", -52, 158, *point(-39.0, 24.0))
    tag("Needle", -48, 174, *point(-47.65, 26.2))
    tag("Crag Outshot", -58, 190, *point(-57.0, 25.0))
    tag("Upper stair (42)", 46, 152, 24, 141)
    tag("Retaining bends", -4, 186, -2, 160)
    tag("Shaft", 33, 9, 39.7, 28)
    tag("Bell", 68, 5, 65, 16)

    probes = json.loads((DEST / variant / "probes.json").read_text())
    x = 2240
    slab_y = "52.00" if variant == "refined" else "66.00"
    arcade_z = f"{probes['arcade_foot_z']:.1f}"
    cards = [
        (
            "01    High Range (Alt A)",
            [
                "Length × depth     37.9 × 10.0 m",
                "Gap to arcade     11.65 m clear",
                "Bay pitch     2.70 m (5.40 arcade)",
                "Ridge / eave     Z 107.0 / 104.7",
            ],
        ),
        (
            "02    Towers & Block",
            [
                "Lantern shaft     8.2 × 7.8 m (Z 134.1)",
                "Far Peak     8.6 × 8.2 m (Z 128.5)",
                "Cone     r 3.35 / 4.15 (Z 120.85)",
                "Block     5 bays + crag outshot",
            ],
        ),
        (
            "03    Ground & Cuts",
            [
                f"East slab north     Y {slab_y} m",
                f"Arcade footing     Z {arcade_z} m",
                "High range foot     Z 56.0 m",
                "Block & crags     Z 54.0–74.5 m",
            ],
        ),
        (
            "04    Upper Descent",
            [
                f"Lantern gap     {probes['lantern_to_landing_tread_m']:.2f} m tread",
                f"Cheek gap     {probes['lantern_to_landing_cheek_m']:.2f} m",
                f"Tread / rise     {probes['upper_stair_tread_m']*1000:.0f} / 180 mm",
                "Flights     2 × 21 (Z 64 → 56.44)",
            ],
        ),
    ]
    for j, (title, lines) in enumerate(cards):
        y = 290 + 388 * j
        d.line((x, y - 55, 2790, y - 55), MUTED, 2)
        label(d, (x, y), title, 32, CUT, bold=True)
        for i, s in enumerate(lines):
            label(d, (x, y + 64 + i * 54), s, 28)

    label(d, (x, 1850), "N   ↑", 45, bold=True)
    for i in range(4):
        d.rectangle((x + 80 * i, 1940, x + 80 * (i + 1), 1956), INK if i % 2 == 0 else PAPER, INK, 2)
    label(d, (x, 1996), "0", 28)
    label(d, (x + 320, 1996), "40 m", 28, anchor="mm")
    label(
        d,
        (105, 2242),
        "Pass 3 architectural plan. Contours every 10 m. Numbered dashed lines mark the four equal-scale sections.",
        30,
        MUTED,
    )
    page.save(DEST / variant / "plan.png")


def sections(scene, variant):
    page, d = board(variant, "Pass 3 architectural & terrain sections    /    1:1 scale", 2870, 2350)
    notes = [
        "Arcade back at 51.35 m (N=6.35), 11.65 m open court, High Range N=18–28, ridge Z 107.0.",
        "Projecting lantern shaft (N=32.7, Z 134.1), 2.17 m clearance to upper stair landing (Z 64 → 56.44).",
        "Stepped Right Block (N=18–29.8), flared needle tower (Z 130.55) anchored into crag promontory.",
        "East slab north edge Y " + ("52.0 m (Alt B cut)." if variant == "refined" else "66.0 m (Alt A).") + " Solid rock support to Z 64.",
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
        d.line([uv(-10, 64), uv(240, 64)], ALERT, 2)
        label(d, uv(225, 69), "Z 64", 24, ALERT, "mm", True, True)
        label(d, (left, top_y - 52), f"0{i + 1}    {title}", 33, CUT, bold=True)
        label(d, (left, top_y + 970), notes[i], 25, MUTED)

    page.save(DEST / variant / "sections.png")


if __name__ == "__main__":
    import sys
    for v in sys.argv[1:] or ["refined", "groundA"]:
        data = dict(np.load(DEST / v / "scene.npz"))
        plan(data, v)
        sections(data, v)
        print("drawings:", v, flush=True)
