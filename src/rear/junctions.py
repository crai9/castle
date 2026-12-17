"""Short visible intervals and the concealed spaces behind them."""

import numpy as np
from PIL import Image, ImageDraw
from .mass import ROOT, xy, Masses
from . import high, fronts, shelves
from .sections import label, INK, PAPER, MUTED, CUT, ALERT


def separations(key):
    """Minimum edge distances between disjoint convex plans in the mass schedule."""
    m = Masses()
    high.build(m, key)
    fronts.build(m, key)

    def foot(n):
        p = m.parts[n][0]
        return p[p[:, 2] == p[:, 2].min(), :2]

    def distance(p, q):
        edge = np.roll(q, 1, axis=0) - q
        t = np.sum((p[:, None] - q) * edge, axis=-1) / np.sum(edge * edge, axis=-1)
        return np.linalg.norm(
            p[:, None] - q - edge * t.clip(0, 1)[:, :, None], axis=-1
        ).min()

    def gap(a, b):
        # Keep the distance calculation restricted to separated footprints.
        for poly in (a, b):
            edges = np.roll(poly, 1, axis=0) - poly
            normals = edges[:, ::-1].T * np.array([[1], [-1]])
            if ((a @ normals).max(0) < (b @ normals).min(0)).any() or (
                (b @ normals).max(0) < (a @ normals).min(0)
            ).any():
                return round(min(distance(a, b), distance(b, a)), 4)
        return 0.0

    result = {
        a + " / " + b: gap(foot(a), foot(b))
        for a, b in [
            ("Drum", "FrontWall"),
            ("ShortReturn", "Projection"),
            ("Middle", "BackRoof"),
            ("LowRoof", "ChimneyGable"),
            ("FrontWall", "ChimneyGable"),
            ("Middle", "Cross"),
        ]
    }
    a, b = shelves.FLIGHT[:2, :2]
    v = (a - b) / np.linalg.norm(a - b)
    c = np.array([-v[1], v[0]])
    half = (shelves.PROFILE[0][1] - shelves.PROFILE[0][0]) / 2
    landing = np.array(
        [
            xy(*(a + half * i * v + 1.7 * j * c))
            for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))
        ]
    )
    result["HighLantern / top landing"] = gap(foot("HighLantern"), landing)
    return result


def sheet(out):
    page = Image.new("RGB", (3100, 2235), PAPER)
    d = ImageDraw.Draw(page)
    label(
        d,
        (65, 64),
        "The ridge fits both layouts. The garden separates them.",
        53,
        INK,
        bold=True,
    )
    label(
        d,
        (67, 134),
        "Camera A    /    winter crops at identical scale across each row    /    cyan marks only the nearest structural edges",
        31,
        MUTED,
    )
    plate = Image.open(ROOT / "reference/rear-winter.png").convert("RGB")
    for col, (key, caption) in enumerate(
        [
            ("base", "Baseline"),
            ("A", "A   /   Separate range"),
            ("B", "B   /   Connected return"),
        ]
    ):
        x = 65 + 1000 * col
        label(d, (x, 216), caption, 38, CUT, bold=True)
        for i, (box, notes) in enumerate(
            [
                (
                    (3380, 0, 5150, 992),
                    (
                        "The saved arcade ends low and left.",
                        "A second peak shows beside the lantern.",
                        "Most of the second peak is hidden.",
                    ),
                ),
                (
                    None,
                    (
                        "1.65 m eye above the upper garden.",
                        "The ridge falls behind the balustrade.",
                        "The ridge rises above the arcade.",
                    ),
                ),
                (
                    (3460, 580, 4650, 1247),
                    (
                        "The high gallery is missing.",
                        "At x4250 the edges fall at 671, 777 and 875.",
                        "At x4250 the edges fall at 670, 775 and 873.",
                    ),
                ),
            ]
        ):
            y = 257 + 644 * i
            if box:
                image = plate.crop(box)
                layer = Image.open(out / key / "A_edges.png").convert("RGBA").crop(box)
                image.paste(layer, mask=layer.getchannel("A"))
            else:
                image = Image.open(out / key / "up.jpg").crop((0, 0, 1450, 814))
            page.paste(image.resize((970, 544), Image.Resampling.LANCZOS), (x, y))
            label(d, (x, y + 584), notes[col], 31, INK)
    label(
        d,
        (65, 2184),
        "Winter targets at x4250    /    ridge 670    /    upper datum 777    /    lower datum 874. The two lower edges mark levels only.",
        31,
        ALERT,
    )
    page.save(out / "junctions.jpg", quality=93, subsampling=0)
