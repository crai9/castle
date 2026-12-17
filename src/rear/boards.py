"""Curated review sheets. Keep full native buffers and all other diagnostics local."""

import json
import shutil

import numpy as np
from PIL import Image

from src.greybox.plate_visibility import visible_edges
from .calibrate import View, ROOT, W, PICKS, SPEC, OUT, FIT
from .project import TARGET, relief
from .sections import ALERT, CUT, INK, MUTED, PAPER, label, sheet

GOLD = "#ffca63"
WINTER = ROOT / "reference" / PICKS["image"]


def line(d, points, colour=GOLD, width=5):
    d.line(points, INK, width + 4)
    d.line(points, colour, width)


def badge(d, pt, n):
    x, y = pt
    d.ellipse((x - 26, y - 26, x + 26, y + 26), ALERT, PAPER, width=3)
    label(d, pt, str(n), 32, PAPER, "mm", True)


def board(key, pose):
    a = key == "A"
    m = json.loads((OUT / f"{key}.json").read_text())
    title = (
        "A     /     Match the bell scale" if a else "B     /     Hold both tower axes"
    )
    page, d = sheet(
        3060,
        2190,
        title,
        f"{pose['bearing']:.0f}° east of north    /    {pose['pitch']}° down    /    {pose['lens']:.0f} mm on 36 mm    /    Cyan shows visible edges. Gold marks winter measurements.",
    )
    # Identical crops in the two rows. All numbers refer to the native frame.
    zoom = 0.36

    def p(x, y):
        return 80 + round(x * zoom), 192 + round(y * zoom)

    for name, dy in [("edges", 0), ("clay", 967)]:
        im = Image.open(OUT / f"{key}_{name}.png").crop((0, 0, W, 2500))
        page.paste(
            im.resize((round(W * zoom), 900), Image.Resampling.LANCZOS), (80, 192 + dy)
        )
    for pair in [
        TARGET["gallery_clip"],
        TARGET["shaft_edges"],
        TARGET["middle_ridge"],
        FIT["bell_lip"],
    ]:
        line(d, [p(*pt) for pt in pair])
    x0, x1, shaft = m["spans"]["shaft"]
    _, _, lip = m["spans"]["bell_lip"]
    bridge = m["spans"]["bridge"]
    ridge = m["gallery"]["ends"]["93.49"]
    label(
        d,
        (82, 1125),
        "UNCHANGED STUDY     /     Same crop to winter row 2500     /     Shading from face normals and depth, with planting and slate courses omitted",
        29,
        CUT,
        bold=True,
    )
    points = [
        (
            (1346, 595),
            (950, 328),
            "Left lantern",
            [
                "No matching crown here.",
                "East spire " + ("projects at x 408." if a else "tip is off frame."),
            ],
        ),
        (
            (1578, 705),
            (1770, 405),
            "Bell ledge",
            [
                f"{lip} px across the trim.",
                "Winter spans about 260 px.",
                "The pointed roof is absent.",
            ],
        ),
        (
            (x0, 100),
            (1900 if a else 1780, 120),
            "Cropped shaft",
            [
                f"{shaft} px wide against 346.",
                "Axis 204 px left of winter." if a else "Axis fixed by the fit.",
                "Crown enters at row 16." if a else "The tower is too broad.",
            ],
        ),
        (
            ((bridge[0] + bridge[1]) / 2, 710),
            (2880 if a else 3220, 280),
            "Bridge and spire",
            [
                f"{bridge[2]} px of bridge at row 710.",
                "The round tower breaks",
                "the open sky to the right.",
            ],
        ),
        (
            (2190, 1053),
            (2460, 1310),
            "Middle roof",
            [
                "The shaft shows through",
                "the seven painted bays.",
                "The Hall is farther right.",
            ],
        ),
        (
            (4250, 670),
            (4480, 355),
            "High gallery",
            [
                f"Back edge at rows {ridge[0][1]:.0f}–{ridge[1][1]:.0f}.",
                "Winter ridge at 665–673.",
                "No horizontal overlap." if a else "Covers the span too low.",
            ],
        ),
        (
            (4990, 570),
            (5370, 330),
            "Right skyline",
            [
                "Lantern, block and needle",
                "have no matching silhouette.",
                "Keep visible near x " + ("2800." if a else "3300."),
            ],
        ),
        (
            (2688, 1599),
            (2310, 2140),
            "Lower enclosure",
            ["Drum, gable and turrets", "have no counterpart on", "the exposed slope."],
        ),
        (
            (3920, 1790),
            (4350, 2160),
            "Stair and shelves",
            [
                "No matching descent.",
                "The sheer gallery base",
                "cuts across the slope.",
            ],
        ),
    ]
    for i, (tip, mark, title, notes) in enumerate(points, 1):
        line(d, [p(*tip), p(*mark)], PAPER, 3)
        x, y = p(*tip)
        d.ellipse((x - 7, y - 7, x + 7, y + 7), GOLD, INK, 2)
        badge(d, p(*mark), i)
        top = 218 + (i - 1) * 209
        badge(d, (2443, top), i)
        label(d, (2490, top), title, 34, INK, bold=True)
        for j, note in enumerate(notes):
            label(d, (2490, top + 49 + j * 39), note, 31, MUTED)
    for text, x, y in [
        ("East wing", 780 if a else 470, 1200),
        ("Clock", 1570, 960),
        ("Tall", 2120 if a else 2320, 440),
        ("Round", 2540 if a else 2980, 510),
        ("Keep", 2800 if a else 3350, 1140),
        ("Arcade back", 3510 if a else 4250, 1460),
        ("Slab", 1100, 1610 if a else 2070),
        ("Main cliff", 1580, 2210 if a else 2400),
    ]:
        u, v = p(x, y)
        label(d, (u, v + 967), text, 30, INK, "mm", True, True)
    label(
        d,
        (80, 2125),
        "All distances in native winter pixels. Read the two silhouettes together. A test of the existing layout cannot recover hidden rear depth.",
        31,
        MUTED,
    )
    page.save(OUT / f"{key}.jpg", quality=93, subsampling=0)


def detail():
    page, d = sheet(
        3040,
        3580,
        "What fixes the camera and what tests it",
        "Winter pixels from the top left    /    Coral marks fit inputs. Gold marks independent checks. Cyan shows only the nearest visible structure.",
    )
    areas = [(1280, 0, 2980, 1250), (3210, 0, 4910, 1250)]
    for i, source in enumerate([WINTER, OUT / "A_edges.png", OUT / "B_edges.png"]):
        im = Image.open(source)
        y = 224 + i * 1108
        label(
            d,
            (80, y - 18),
            [
                "WINTER     /     Bell faces, verticals and courses",
                "A     /     Bell scale",
                "B     /     Tower spacing",
            ][i],
            31,
            CUT,
            bold=True,
        )
        label(
            d,
            (1540, y - 18),
            [
                "INDEPENDENT     /     Projecting lantern and clipped ridge",
                "A     /     Arcade falls short",
                "B     /     Arcade extends below the ridge",
            ][i],
            31,
            CUT,
            bold=True,
        )
        for j, box in enumerate(areas):
            x = 80 + 1460 * j
            page.paste(
                im.crop(box).resize((1410, 1037), Image.Resampling.LANCZOS), (x, y + 14)
            )

            def p(u, v):
                return x + round(
                    (u - box[0]) * 1410 / (box[2] - box[0])
                ), y + 14 + round(v * 1037 / box[3])

            if i == 0:
                for u in range((box[0] // 100 + 1) * 100, box[2], 200):
                    a, b = p(u, 0)
                    label(d, (a, b + 18), str(u), 21, INK, "mm", True, True)
                for v in range(100, 1250, 200):
                    a, b = p(box[0], v)
                    label(d, (a + 8, b), str(v), 21, INK, "lm", True, True)
            if j == 0:
                line(d, [p(*t) for t in TARGET["shaft_edges"]])
                if i == 0:
                    for row in [
                        FIT["bell_lip"],
                        FIT["bell_face"],
                        *FIT["verticals"].values(),
                    ][:5]:
                        line(d, [p(*t) for t in row], "#ff7355", 3)
                    for t in FIT["bell_face"]:
                        u, v = p(*t)
                        d.ellipse((u - 6, v - 6, u + 6, v + 6), "#ff7355", INK, 2)
                    for u, *rows in FIT["shaft_bands"]:
                        for v in rows:
                            line(d, [p(u - 19, v), p(u + 19, v)], "#ff7355", 4)
                    label(d, p(2302, 158), "346 px", 26, INK, "mm", True, True)
            else:
                line(d, [p(*t) for t in TARGET["gallery_clip"]])
                for v in TARGET["gallery_bands"]:
                    line(d, [p(4440, v), p(4500, v)], GOLD, 3)
                if i == 0:
                    for u in TARGET["gallery_piers"]:
                        line(d, [p(u, 738), p(u, 764)], GOLD, 3)
                    label(d, p(4290, 618), "314 px visible", 25, INK, "mm", True, True)
    label(
        d,
        (80, 3527),
        "Top row shows the picks before projection. Each column uses a fixed crop. The lantern hides the left side of the ridge and the block hides the right.",
        30,
        MUTED,
    )
    page.save(OUT / "details.jpg", quality=94, subsampling=0)


def garden():
    data = dict(np.load(OUT / "study.npz"))
    eye = View([-40, 70, 67.05], -138, -16, 32)
    mask, _, dep = visible_edges(data, eye.clip(), 1589, 814, with_depth=True)
    im = relief(data, eye, dep)
    im.paste((16, 40, 52), mask=Image.fromarray((mask * 90).astype("uint8")))
    im.save(OUT / "eye.png")


if __name__ == "__main__":
    for key, pose in json.loads((SPEC / "cameras.json").read_text()).items():
        board(key, pose)
    detail()
    garden()
    shutil.copyfile(ROOT / "src/rear/index.html", OUT / "index.html")
