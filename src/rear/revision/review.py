"""Publish the matched rear comparison only after the existing gates pass."""

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from src.greybox.plate_visibility import raster_faces
from ..mass import A, FRAME, ROOT
from ..pass5.common import DEST
from ..pass5.drawings import top
from ..pass5.publish import survey
from ..sections import INK, MUTED, PAPER, CUT, label

OUT = DEST / "revision"
PUBLIC = ROOT / "renders/rear/revision"
OLD = DEST / "refined"


def plan():
    page = Image.new("RGB", (3370, 1450), PAPER)
    draw = ImageDraw.Draw(page)
    label(draw, (70, 62), "Rear campus    /    Depth from camera A", 49, INK, bold=True)
    label(
        draw,
        (3300, 64),
        "Metres   ·   Camera below plan   ·   Depth increases upwards",
        31,
        MUTED,
        "rm",
    )
    measures = {}
    for left, path, title in [
        (80, OLD, "Before   /   Pass 5"),
        (1760, OUT, "Revised   /   Winter study"),
    ]:
        scene = dict(np.load(path / "scene.npz"))
        # Use the same orthographic raster as the previous north-up plan,
        # rigidly turned into the horizontal camera frame for a direct reading.
        v = scene["v"].astype(float)
        v[:, :2] = (v[:, :2] - A.origin[:2]) @ FRAME.T
        scene["v"] = v + [20, -110, 0]
        label(draw, (left, 152), title, 37, CUT, bold=True)
        page.paste(top(scene).crop((32, 480, 1568, 1568)), (left, 204))

        def pos(s, d):
            return left + (s + 96) * 8, 204 + (280 - d) * 8

        for d in range(160, 281, 20):
            x, y = pos(-96, d)
            draw.line((x - 10, y, x + 1536, y), fill=INK, width=1)
            label(draw, (x - 16, y), str(d), 23, MUTED, "rm")
        axes = {}
        for k, name in enumerate(("HighLantern", "HighCone", "HighFarPeak"), 1):
            idx = list(scene["names"]).index("P3_" + name + "Cap")
            pts = v[np.unique(scene["f"][scene["ids"] == idx])]
            s, d, _ = pts[pts[:, 2] == pts[:, 2].max()].mean(0)
            axes[name] = round(float(d), 2)
            x, y = pos(s, d)
            draw.ellipse((x - 21, y - 21, x + 21, y + 21), INK, PAPER, 3)
            label(draw, (x, y), str(k), 25, PAPER, "mm", True)
        measures[path.name] = axes
        for i, (key, lab) in enumerate(zip(axes, ("Lantern", "Cone", "Far peak")), 1):
            label(
                draw,
                (left + (i - 1) * 449, 1364),
                f"{i}    {lab}    {axes[key]:.1f} m",
                31,
                INK,
                bold=True,
            )
        for j in range(4):
            x = left + 1350 + j * 40
            draw.rectangle(
                (x, 1348, x + 40, 1361), INK if j % 2 == 0 else PAPER, INK, 2
            )
        label(draw, (left + 1430, 1388), "20 m", 22, INK, "mm")
    page.save(OUT / "plan.png")
    return measures


def links(depths):
    """Draw only the two assemblies, using the actual reopened mesh silhouettes."""
    scene = np.load(OUT / "scene.npz")
    colors = {
        "STUDY_Range_GardenArcade": "#447994",
        "P3_GardenArcadeRear": "#2d9589",
        "P3_HighRange": "#c37038",
        "P3_HighRidge": "#c37038",
        "P3_HighBlock": "#647288",
        "P3_HighNeedle": "#647288",
        "P3_HighLantern": "#293f59",
        "P3_HighCone": "#293f59",
        "P3_HighFarPeak": "#293f59",
    }
    page = Image.new("RGB", (1820, 1000), PAPER)
    draw = ImageDraw.Draw(page)
    label(draw, (42, 53), "Two ranges   /   Camera A", 41, INK, bold=True)
    label(
        draw,
        (42, 109),
        "Plan in metres   ·   The rear camera looks up the page",
        25,
        MUTED,
    )
    # Same depth convention as the main plan, 10 px per metre.
    xyz = scene["v"].astype(float)
    s, d = ((xyz[:, :2] - A.origin[:2]) @ FRAME.T).T
    z = 1 / (1 + xyz[:, 2] / 100)
    v = np.column_stack((z * ((s + 14) / 50.4 - 1), z * ((d - 197.2) / 38.4 - 1), z))
    proj = np.eye(4)
    proj[3] = (0, 0, 1, 0)
    from PIL import ImageColor

    def colour(name):
        return next(
            (c for prefix, c in colors.items() if name.startswith(prefix)), None
        )

    palette = [colour(k) for k in scene["names"]]
    mask = np.array([bool(c) for c in palette])[scene["ids"]]
    idx, _ = raster_faces(dict(v=v, f=scene["f"][mask]), proj, 1008, 768)
    ids = scene["ids"][mask][idx]
    rgb = np.array([ImageColor.getrgb(c or "#ffffff") for c in palette], dtype="uint8")[
        ids
    ]
    im = Image.fromarray(rgb)
    page.paste(im, (48, 149), Image.fromarray(idx >= 0))
    for d in range(210, 271, 10):
        y = 149 + (274 - d) * 10
        label(draw, (45, y), str(d), 19, MUTED, "rm")
        draw.line((48, y, 1056, y), fill="#abc1c2")
    for text, x, y in (
        ("GardenArcade", 6, 259),
        ("Rear range", 26, 248),
        ("Far peak", 32, 254),
        ("Cone", 17, 241),
        ("Lantern", 35, 220),
        ("HighRange", 47, 224),
        ("RightBlock", 68, 220),
    ):
        label(
            draw,
            (48 + (x + 14) * 10, 149 + (274 - y) * 10),
            text,
            22,
            INK,
            "mm",
            True,
            True,
        )
    draw.line((70, 893, 170, 893), fill=INK, width=5)
    label(draw, (182, 893), "10 m", 21, INK)
    for i, (file, caption) in enumerate(
        (
            (ROOT / "reference/rear-winter.png", "Winter reference"),
            (OUT / "A.jpg", "Revised geometry"),
        )
    ):
        label(draw, (1100, 45 + i * 476), caption, 27, INK, bold=True)
        with Image.open(file) as im:
            page.paste(
                im.crop((3300, 0, 4930, 1000)).resize(
                    (676, 415), Image.Resampling.LANCZOS
                ),
                (1100, 75 + i * 476),
            )
    label(
        draw,
        (42, 959),
        f"Depth from A     Lantern {depths['HighLantern']:.1f} m     /     Cone {depths['HighCone']:.1f} m     /     Far peak {depths['HighFarPeak']:.1f} m",
        25,
        INK,
        bold=True,
    )
    page.save(OUT / "links.png")


def board():
    # Same native crop in all three rows, with the labels outside the image.
    boxes = [(1710, 1290, 3690, 2270), (3060, 0, 5220, 1070)]
    page = Image.new("RGB", (2530, 2035), PAPER)
    draw = ImageDraw.Draw(page)
    for x, title in zip(
        (40, 1280),
        (
            "Foreground   /   roof turn and bastion",
            "Upper range   /   three tower planes",
        ),
    ):
        label(draw, (x, 53), title, 38, INK, bold=True)
    for i, (src, caption) in enumerate(
        (
            (ROOT / "reference/rear-winter.png", "Winter reference"),
            (OLD / "A.jpg", "Before   /   Pass 5"),
            (OUT / "A.jpg", "Revised   /   Camera A"),
        )
    ):
        y = 115 + 644 * i
        with Image.open(src) as im:
            for x, box in zip((40, 1280), boxes):
                label(draw, (x, y), caption, 26, CUT, bold=True)
                page.paste(
                    im.crop(box).resize((1208, 598), Image.Resampling.LANCZOS),
                    (x, y + 28),
                )
    page.save(OUT / "details.jpg", quality=94, subsampling=0)


def run():
    report = survey("revision")
    assert len(report["probes"]["foundations"]) == 44
    east = report["probes"]["east_stairs"]
    assert not east["misses"] and not east["centre_obstacles"], east
    contacts = report["probes"]["range_wall_intersections"]
    assert len(contacts) == 5 and min(contacts.values()) > 0, contacts
    axes = plan()
    links(axes["revision"])
    board()
    after = axes["revision"]
    assert after["HighFarPeak"] > after["HighCone"] > after["HighLantern"] + 20
    views = report["views"]
    marks = views["A"]["landmarks"]
    for name in ("P3_HighConeCap", "P3_HighFarPeakCap"):
        assert max(abs(n) for n in marks[name]["delta"]) < 1
    result = dict(
        horizontal_depth_m=axes,
        counts=report["counts"],
        gates=report["checks"],
        probes=report["probes"],
        winter_landmarks=marks,
        lawn={k: v for k, v in views["below"].items() if k != "objects"},
        aerial={k: v for k, v in views["above"].items() if k != "objects"},
    )
    (OUT / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")
    PUBLIC.mkdir(exist_ok=True, parents=True)
    for name in (
        "A.jpg",
        "A_edges.jpg",
        "B.jpg",
        "aerial_ne.jpg",
        "enclosure_front.jpg",
        "enclosure_walk.jpg",
        "close_clusters.jpg",
        "below.jpg",
        "above.jpg",
        "details.jpg",
        "lantern_stair.jpg",
        "terrace_plan.jpg",
        "plan.png",
        "links.png",
        "measurements.json",
    ):
        shutil.copyfile(OUT / name, PUBLIC / name)
    for path, key in ((OLD, "before"), (OUT, "daylight")):
        with Image.open(path / "clay.png") as im:
            im.convert("RGB").save(PUBLIC / (key + ".jpg"), quality=95, subsampling=0)
    with Image.open(OUT / "lantern.png") as im:
        assert abs(im.width - 2259) <= 2 and abs(im.height - 1998) <= 2, im.size
        im.convert("RGB").save(PUBLIC / "lantern.jpg", quality=96, subsampling=0)
        im.crop((0, 887, 1830, 1998)).convert("RGB").save(
            PUBLIC / "terraces.jpg", quality=96, subsampling=0
        )
    # Match the crop to A using the registered scale and vertical offset.
    with Image.open(ROOT / "reference/enhanced_crops/enhanced-winter-lantern-high.png") as im:
        im.crop((0, 525, 1080, 1180)).convert("RGB").save(
            PUBLIC / "terraces_winter.jpg", quality=96, subsampling=0
        )
    shutil.copyfile(Path(__file__).with_name("index.html"), PUBLIC / "index.html")
    print(PUBLIC, axes)


if __name__ == "__main__":
    run()
