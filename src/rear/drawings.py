"""Dimensioned orthographic drawings from the same triangle soup as the views."""

import json
import numpy as np
from PIL import Image, ImageDraw, ImageColor
from src.greybox.plate_visibility import raster_faces
from .mass import DEST, FRAME, A
from . import high
from .sections import (
    grid,
    fill,
    label,
    segment_sets,
    INK,
    PAPER,
    MUTED,
    ALERT,
    CUT,
    ARCADE,
    SLAB,
)

COLOURS = {
    "Valley": "#d6e3eb",
    "Old hill": "#aec4b8",
    "Added rock": "#80ad96",
    "Plateau": "#e9c990",
    "Campus": "#57758e",
    "Arcade": "#303e60",
    "Proposals": "#c96439",
    "Path": "#ffda80",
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
    if name.startswith("P2_Rock"):
        return "Added rock"
    if name.endswith(
        ("Road", "Steps", "Landing", "Apron", "Shelf")
    ) and name.startswith("P2_"):
        return "Path"
    return "Proposals" if name.startswith("P2_") else "Campus"


def board(key, title, w, h):
    im = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(im)
    label(d, (85, 63), title, 49, INK, bold=True)
    caption = {
        "base": "Saved campus",
        "A": "Separate range",
        "B": "Connected return",
        "C": "Span pivot",
    }[key]
    label(d, (w - 85, 63), f"{key.upper()}    /    {caption}", 36, ALERT, "rm", True)
    for j, (s, c) in enumerate(COLOURS.items()):
        x = 90 + j * (w - 160) // 8
        d.rectangle((x, 119, x + 37, 143), c, INK)
        label(d, (x + 50, 131), s, 26)
    return im, d


def top(scene):
    # Reciprocal depth encodes world elevation, without perspective foreshortening.
    x, y, z = scene["v"].astype(float).T
    w = 1 / (1 + z / 100)
    v = np.array([w * ((x + 80) / 130 - 1), w * ((y + 10) / 120 - 1), w]).T
    m = np.eye(4)
    m[3] = (0, 0, 1, 0)
    f = scene["f"]
    index, depth = raster_faces(dict(v=v, f=f), m, 2080, 1920)
    ids = scene["ids"][index]
    tri = scene["v"][f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-8)
    tone = (0.69 + 0.44 * np.maximum(0, n @ [-0.45, 0.35, 0.8]))[index]
    roles = [role(k) for k in scene["names"]]
    ground = np.isin(
        ids,
        [i for i, r in enumerate(roles) if r in ["Added rock", "Old hill", "Valley"]],
    )
    for a in [0, 1]:
        tone[ids != np.roll(ids, 1, a)] *= 0.61
        contour = np.floor((depth - 1) * 10 + 0.001)
        tone[ground & (contour != np.roll(contour, 1, a))] *= 0.75
    rgb = np.array([ImageColor.getrgb(COLOURS[k]) for k in roles])[ids]
    return Image.fromarray(np.uint8((rgb * tone[:, :, None]).clip(0, 255)))


def axes():
    # origin, transverse normal, positive direction of section, displayed label
    for x in [-13.75, 39.70]:
        yield (
            np.array([x, 0]),
            np.array([1, 0]),
            np.array([0, 1]),
            f"X {x:.2f} m    /    Y north",
        )
    yield high.point(-6, -70), high.U, high.N, "Arcade station −6 m    /    NE"
    yield (
        A.origin[:2] - 33.6 * FRAME[0] + 110 * FRAME[1],
        FRAME[0],
        FRAME[1],
        "Drum axis    /    SW",
    )


def plan(scene, key):
    page, d = board(key, "Northern campus    /    plan in metres", 2870, 2300)

    def uv(x, y):
        return (100 + 8 * (x + 80), 202 + 8 * (230 - y))

    page.paste(top(scene), uv(-80, 230))
    grid(page, uv, (-80, 180), (-10, 230), ("X", "Y"))
    for i, (o, n, v, _) in enumerate(axes()):
        a, b = [(0, 185), (0, 175), (36, 127), (24, 148)][i]
        for t in range(a, b - 1, 4):
            pts = [uv(*(o + v * q)) for q in [t, t + 2.5]]
            d.line(pts, PAPER, 6)
            d.line(pts, INK, 3)
        for t in [a, b]:
            x, y = uv(*(o + v * t))
            d.ellipse((x - 18, y - 18, x + 18, y + 18), INK, PAPER, 2)
            label(d, (x, y), str(i + 1), 25, PAPER, "mm", True)

    def tag(s, x, y, u, v):
        p = uv(u, v)
        d.line([uv(x, y), p], PAPER, 6)
        d.line([uv(x, y), p], INK, 3)
        d.ellipse((p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5), INK, PAPER, 1)
        label(d, uv(x, y), s, 26, INK, "mm", True, True)

    tag("Great Hall", -53, 2, -42, 21)
    tag("Keep", -9, 4, -12, 17)
    tag("NW wing", -44, 98, -20, 80)
    tag("Arcade", -5, 61, -1, 86)
    tag("Round", 10, 42, 7, 26)
    tag("Shaft", 33, 9, 39.7, 30 if key == "C" else 28)
    tag("Bell", 68, 5, 65, 16)
    tag("East wing", 127, 5, 109, 20)
    if key != "base":
        dims = json.loads((DEST / key / "dimensions.json").read_text())
        for name, s, x, y in [
            ("HighBlock", "Block", -54, 165),
            ("HighRange", "High range", -45, 126),
            ("HighLantern", "Lantern", 31, 123),
            ("Middle", "Seven bays", 82, 84),
            ("LeftLantern", "Left lantern", 125, 66),
            ("Drum", "Drum", 112, 130),
            ("FrontWall", "Short wall", 98, 153),
            ("MiddleSpire", "Spire", 16, 71),
        ]:
            tag(s, x, y, *dims[name]["centre"])
        tag("Road", 152, 84, 118.2, 102.5)
        tag("42 rises", 40, 166, 24, 142)
        tag("28 rises", 41, 198, 11, 196)
    x = 2240
    data = [
        (
            "01    Inherited axes",
            [
                "NW end     Y 84.60",
                "Gap to arcade     8.96",
                "Arcade depth     6.35",
                "Bell to shaft     " + ("29.13" if key == "C" else "28.00"),
            ],
        ),
        (
            "02    Upper plateau",
            [
                "Floor     Z 64.00",
                "Soffit     Z 58.00",
                "East edge     X 132.00",
                "North edge     Y " + ("66.00" if key in ("base", "A") else "52.00"),
            ],
        ),
        (
            "03    High range",
            ["No added mass", "Arcade ridge     Z 93.49"]
            if key == "base"
            else [
                "Length     " + ("37.67" if key == "A" else "38.89"),
                "Depth     10.00",
                "Gap at back     " + ("11.65" if key == "A" else "0.00"),
                "Right block     26 × 13",
            ],
        ),
        (
            "04    Foreground",
            ["No added mass"]
            if key == "base"
            else [
                "Seat     Z 50.00",
                "Drum     Ø 10.30",
                "Wall     25 × 1.65",
                "Low roof     26 × 9.6",
            ],
        ),
    ]
    for j, (title, lines) in enumerate(data):
        y = 290 + 388 * j
        d.line((x, y - 55, 2790, y - 55), MUTED, 2)
        label(d, (x, y), title, 34, CUT, bold=True)
        for i, s in enumerate(lines):
            label(d, (x, y + 67 + i * 56), s, 31)
    label(d, (x, 1850), "N   ↑", 45, bold=True)
    for i in range(4):
        d.rectangle(
            (x + 80 * i, 1940, x + 80 * (i + 1), 1956),
            INK if i % 2 == 0 else PAPER,
            INK,
            2,
        )
    label(d, (x, 1996), "0", 28)
    label(d, (x + 320, 1996), "40 m", 28, anchor="mm")
    label(
        d,
        (105, 2242),
        "Roof outlines include overhangs. Contours every 10 m. Numbered lines locate the four cuts. Heights are world Z in metres.",
        31,
        MUTED,
    )
    page.save(DEST / key / "plan.png")


def sections(scene, key):
    page, d = board(
        key, "Four cuts    /    equal horizontal and vertical scale", 2870, 2350
    )
    for i, (o, n, v, title) in enumerate(axes()):
        left = 90 + 1410 * (i % 2)
        top = 265 + (i // 2) * 1060

        def uv(y, z):
            return left + (y + 10) * 5, top + (150 - z) * 5

        p = scene["v"][:, :2] - o
        cut = segment_sets(
            dict(scene, v=np.column_stack((p @ n, p @ v, scene["v"][:, 2]))), 0
        )
        field = np.full((900, 1250, 3), 255, np.uint8)
        for r, c in COLOURS.items():
            seg = [s for name, s in cut.items() if role(name) == r]
            if not seg:
                continue
            mask = fill(np.concatenate(seg), 5, 1250, 900)
            field[mask] = ImageColor.getrgb(c)
            field[mask & ~np.roll(mask, 1, axis=0)] = ImageColor.getrgb(INK)
        page.paste(Image.fromarray(field), (left, top))
        grid(page, uv, (-10, 240), (-30, 150), ("m", "Z"))
        d.line([uv(-10, 64), uv(240, 64)], ALERT, 2)
        label(d, uv(225, 69), "Z 64", 24, ALERT, "mm", True, True)
        label(d, (left, top - 52), f"0{i + 1}    {title}", 34, CUT, bold=True)
        notes = [
            "NW wing ends at 84.60. Garden arcade foot Z "
            + ("−9." if key in ("base", "A") else "56."),
            "27.84 m of air under the slab at Y 66."
            if key == "base"
            else "Slab to Y "
            + ("66." if key == "A" else "52.")
            + " Rock rises to Z 64 at Y 66.",
            "Front plane at 70 m. "
            + (
                "End drum only."
                if key == "base"
                else "Ridge Z "
                + ("107.00." if key == "A" else "107.55.")
                + " Lantern tip Z 134."
            ),
            "Chainage starts at D 110. "
            + ("Original valley." if key == "base" else "Drum at 63 m. Seat Z 50."),
        ]
        label(d, (left, top + 970), notes[i], 27, MUTED)
    page.save(DEST / key / "sections.png")


if __name__ == "__main__":
    for key in ("base", "A", "B", "C"):
        data = dict(np.load(DEST / key / "scene.npz"))
        plan(data, key)
        sections(data, key)
