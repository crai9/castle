"""Dimensioned orthographic plan and architectural/terrain sections for Pass 4."""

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
from .common import DEST, FRAME, point, xy

COLOURS = {
    "Valley": "#d6e3eb",
    "Old hill": "#aec4b8",
    "Rock & bench": "#7ea892",
    "Plateau": "#e9c990",
    "Campus": "#57758e",
    "Arcade": "#303e60",
    "Pass 3 range": "#b57a5a",
    "Pass 4 shells": "#c85b37",
    "Roofs & road": "#697b8c",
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
    if name.startswith(("P3_Rock", "P3_Ctx_Rock", "P4_ApproachRockBench")):
        return "Rock & bench"
    if name.startswith("P4_"):
        if name.endswith(("Roof", "Cap", "Road")):
            return "Roofs & road"
        return "Pass 4 shells"
    if name.startswith("P3_"):
        if name.endswith(("Ridge", "Cap", "Steps", "Landing", "Courtyard", "Shelf")):
            return "Roofs & road"
        return "Pass 3 range"
    if name.startswith("P2Ctx_"):
        return "Roofs & road" if name.endswith(("Roof", "Cap", "Peak")) else "Pass 3 range"
    return "Campus"


def board(title, w, h):
    im = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(im)
    label(d, (85, 63), title, 49, INK, bold=True)
    label(d, (w - 85, 63), "Pass 4  /  Left approach, road & middle roofs over Pass 3 Refined", 32, ALERT, "rm", True)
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
    ground = np.isin(
        ids,
        [i for i, r in enumerate(roles) if r in ("Rock & bench", "Old hill", "Valley")],
    )
    for axis in (0, 1):
        tone[ids != np.roll(ids, 1, axis)] *= 0.62
        contour = np.floor((depth - 1.0) * 10.0 + 0.001)
        tone[ground & (contour != np.roll(contour, 1, axis))] *= 0.76
    rgb = np.array([ImageColor.getrgb(COLOURS[k]) for k in roles])[ids]
    return Image.fromarray(np.uint8((rgb * tone[:, :, None]).clip(0, 255)))


def section_axes():
    """Four Pass 4 architectural & terrain section planes (Camera A basis & X=39.70)."""
    s_vec = FRAME[0]
    d_vec = FRAME[1]  # Points SW (into the campus along Camera A viewing direction)
    # 1. Left approach & East Wing return cut (along D at S = -92.5 -> SW through road, WestCone, InnerCone, EastWing)
    yield xy(-92.5, 160.0), s_vec, d_vec, "Left approach & East Wing  S −92.5 m   /   D into campus"
    # 2. LeftLantern, LeftGable & Clock Tower cut (along D at S = -74.3)
    yield xy(-74.3, 160.0), s_vec, d_vec, "LeftLantern & LeftGable  S −74.3 m   /   D into campus"
    # 3. 7-bay Middle, 4 m alley, BackRoof & Tall Shaft cut (along D at S = -50.0)
    yield xy(-50.0, 160.0), s_vec, d_vec, "7-bay Middle, BackRoof & Shaft  S −50 m   /   D into campus"
    # 4. MiddleSpire, EndGable & HighCone longitudinal cut (along S at D = 234.0 -> NW)
    yield xy(-100.0, 234.0), -d_vec, s_vec, "Middle roofs → HighCone  D 234 m   /   S rightward"


def plan(scene, variant="refined"):
    page, d = board("Pass 4 left approach & middle roofs    /    dimensioned plan in metres", 2870, 2300)

    def uv(x, y):
        return (100 + 8 * (x + 80), 202 + 8 * (230 - y))

    page.paste(top(scene), uv(-80, 230))
    grid(page, uv, (-80, 180), (-10, 230), ("X", "Y"))

    cut_ranges = [(10, 105), (15, 118), (10, 130), (0, 135)]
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

    tag("Approach road", 148, 128, *xy(-72.8, 181.0))
    tag("WestCone", 122, 46, *xy(-92.76, 228.5))
    tag("InnerCone", 108, 22, *xy(-87.72, 226.0))
    tag("LeftLantern", 122, 82, *xy(-74.31, 204.5))
    tag("LeftGable", 116, 62, *xy(-72.5, 224.0))
    tag("7-bay Middle", 92, 106, *xy(-44.3, 226.5))
    tag("BackRoof", 66, 36, *xy(-55.0, 240.5))
    tag("Step & Cross", 56, 114, *xy(-17.0, 228.0))
    tag("MiddleSpire", 44, 126, *xy(-4.33, 240.0))
    tag("EndGable", 38, 138, *xy(4.2, 229.0))
    tag("HighCone", 24, 136, *point(15.0, 24.6))
    tag("High Range", -44, 130, -3, 130)
    tag("East Wing", 126, 4, 104, 18)
    tag("Shaft", 33, 4, 39.7, 28)
    tag("Bell", 68, 2, 65, 16)
    tag("Great Hall", -53, 2, -42, 21)

    probes = json.loads((DEST / variant / "probes.json").read_text())
    rm = probes["road_metrics"]
    x = 2240
    cards = [
        (
            "01    Left Approach & Road",
            [
                f"Road length     {rm['length_m']:.1f} m (Z {rm['start_z']:.0f} → {rm['end_z']:.0f})",
                f"Width / max grade     {rm['min_width_m']:.1f}–{rm['max_width_m']:.1f} m / {rm['max_grade_pct']:.1f}%",
                "WestCone / InnerCone     (1150,910) / (1239,910)",
                "LeftLantern     D 204.5 m (Z 109.1, 0 sky loss)",
            ],
        ),
        (
            "02    Middle 7-Bay & BackRoof",
            [
                "7-bay pitch     3.40 m (25.7 × 11.0 m)",
                "Ridge / eave     Z 89.9 / 82.05 (lip 83.4)",
                "BackRoof     4.0 m alley / ridge Z 99.65",
                "Tall shaft clear     19.3 m open gap",
            ],
        ),
        (
            "03    Spire, Cross & HighCone",
            [
                "Step / Cross     Z 99.55 / crow-step 87.0",
                "MiddleSpire     D 240.0 m (Z 112.46)",
                "EndGable     crow-step apex Z 95.3",
                "RightLink     joins HighCone (U ≥ 16.2)",
            ],
        ),
        (
            "04    Preservation & Support",
            [
                f"Road → InnerCone     {probes['road_centre_to_inner_cone_m']:.2f} m centre",
                f"EastWing tie     {probes['east_wing_return_overlap_tris']} overlap tris",
                "Foundations     25 groups, 0.000 m air",
                "Pass 3 / lawn / aerial     100% preserved",
            ],
        ),
    ]
    for j, (title, lines) in enumerate(cards):
        y = 290 + 388 * j
        d.line((x, y - 55, 2790, y - 55), MUTED, 2)
        label(d, (x, y), title, 32, CUT, bold=True)
        for i, s in enumerate(lines):
            label(d, (x, y + 64 + i * 54), s, 27)

    label(d, (x, 1850), "N   ↑", 45, bold=True)
    for i in range(4):
        d.rectangle((x + 80 * i, 1940, x + 80 * (i + 1), 1956), INK if i % 2 == 0 else PAPER, INK, 2)
    label(d, (x, 1996), "0", 28)
    label(d, (x + 320, 1996), "40 m", 28, anchor="mm")
    label(
        d,
        (105, 2242),
        "Pass 4 architectural plan. Contours every 10 m. Dashed lines mark the four 1:1 sections.",
        30,
        MUTED,
    )
    page.save(DEST / variant / "plan.png")


def sections(scene, variant="refined"):
    page, d = board("Pass 4 architectural & terrain sections    /    1:1 scale", 2870, 2350)
    notes = [
        "Approach road climbs to Z 71, passing WestCone (D 228.5) & InnerCone (D 236.5) joined to EastGothicWing.",
        "LeftLantern (D 204.5, Z 109.1) tied by stone neck to crow-stepped LeftGable (Z 92.65); Clock Tower behind.",
        "7-bay Middle (D 221–232, Z 89.9), 4.0 m alley, BackRoof (D 236–245.5, Z 99.65), 19 m clear to Tall Shaft.",
        "Longitudinal cut D=234 m from EastWing/LeftGable across BackRoof, Step, MiddleSpire & RightLink to HighCone.",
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
