"""Rear investigation. Read the two evaluated snapshots from extract.py on the host."""

from functools import lru_cache
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

from src.greybox.plate_visibility import raster_faces

OUT = Path(__file__).resolve().parents[2] / "build/study/rear"
CUTS = (-13.75, 39.7)
VALLEY = "TER_DistantValley"
CLIFF = "TER_MainCliffCampus"
SLAB = "STR_CampusPlateauSlabs"
ARCADE = "STUDY_Range_GardenArcade"


def segment_sets(scene, x):
    """Cut each solid by a vertical plane, preserving the winding of closed sections."""
    v, f = scene["v"], scene["f"]
    positive = (v[:, 0] > x)[f]
    hit = positive.any(1) & ~positive.all(1)
    tri = v[f[hit]]
    # One edge enters the positive half-space. One leaves it.
    a = tri.reshape(-1, 3)
    b = np.roll(tri, -1, axis=1).reshape(-1, 3)
    edges = (b[:, 0] > x).astype(int) - (a[:, 0] > x)

    def cross(sign):
        p, q = a[edges == sign], b[edges == sign]
        t = (x - p[:, 0]) / (q[:, 0] - p[:, 0])
        return p[:, 1:] + t[:, None] * (q[:, 1:] - p[:, 1:])

    segments = np.stack([cross(1), cross(-1)], axis=1)
    ids = scene["ids"][hit]
    return {scene["names"][i]: segments[ids == i] for i in np.unique(ids)}


def crossings(segments, y):
    """Z intersections of a vertical line with an object's cut, sorted low to high."""
    p, q = segments.transpose(1, 0, 2)
    hits = (p[:, 0] > y) != (q[:, 0] > y)
    a, b = p[hits], q[hits]
    t = (y - a[:, 0]) / (b[:, 0] - a[:, 0])
    return sorted(a[:, 1] + (b[:, 1] - a[:, 1]) * t)


def wing_gap(scene):
    """Compare actual boundaries 1.65 m above Z 64. No axis-aligned box assumptions."""
    flat = segment_sets({**scene, "v": scene["v"][:, [2, 0, 1]]}, 65.65)
    wing = np.concatenate(
        [v for k, v in flat.items() if k.endswith("NWConnectingWing")]
    )
    arcade = flat[ARCADE]
    # Check for separation before using the endpoint-to-segment minimum.
    axis = np.array([1.0, 1.0])
    assert (wing @ axis).max() < (arcade @ axis).min()

    def closest(a, b):
        p = a.reshape(-1, 1, 2)
        u, v = b.transpose(1, 0, 2)
        d = v - u
        t = ((p - u) * d).sum(2) / np.maximum((d * d).sum(1), 1e-15)
        q = u + d * t.clip(0, 1)[:, :, None]
        distance = np.linalg.norm(p - q, axis=2)
        i, j = np.unravel_index(distance.argmin(), distance.shape)
        return distance[i, j], p[i, 0], q[i, j]

    distance, start, end = closest(wing, arcade)
    other, p, q = closest(arcade, wing)
    if other < distance:
        distance, start, end = other, q, p
    levels = [
        max(crossings(segment_sets(scene, x)[CLIFF], y))
        for x, y in np.linspace(start, end, 3)
    ]
    return {
        "gap": distance,
        "wing_xy": start.tolist(),
        "arcade_xy": end.tolist(),
        "cliff_z_start_mid_end": levels,
    }


def survey(study, base):
    sections = [segment_sets(study, x) for x in CUTS]
    report = {}
    for x, cut in zip(CUTS, sections):
        control = segment_sets(base, x)
        probes = {}
        for y in (28, 44, 53, 65, 65.9999, 75, 80, 100, 104.9999, 112):
            hits = {}
            for name in (CLIFF, VALLEY, SLAB):
                zs = crossings(cut[name], y)
                np.testing.assert_allclose(zs, crossings(control[name], y), atol=0.001)
                hits[name] = [round(float(z), 4) for z in zs]
            probes[y] = hits
        report[x] = probes

    a, b = sections
    arcade = a[ARCADE]
    foot = arcade[(arcade[:, :, 1] == arcade[:, :, 1].min()).all(1), :, 0]
    slab_end = b[SLAB][:, :, 0].max()
    soffit = min(crossings(b[SLAB], slab_end - 0.001))
    cliff = b[CLIFF]
    # Intersect the ground line with the underside of the slab.
    joint = max(crossings(cliff[:, :, ::-1], soffit))
    found = {
        "nw_to_arcade_at_z65.65": wing_gap(study),
        "arcade_y_span_at_foot": [foot.min(), foot.max()],
        "arcade_y_span_all": [arcade[:, :, 0].min(), arcade[:, :, 0].max()],
        "arcade_foot_z": arcade[:, :, 1].min(),
        "nw_y_end": a["STR_NWConnectingWing"][:, :, 0].max(),
        "tower_slab_end_y": slab_end,
        "tower_slab_soffit_z": soffit,
        "tower_slab_last_contact_y": joint,
        "tower_slab_edge_gap": soffit - max(crossings(cliff, slab_end)),
        "base_and_study_z_by_x_y": report,
    }
    (OUT / "sections.json").write_text(
        json.dumps(found, indent=2, default=float) + "\n"
    )
    return sections, found


INK, PAPER, MUTED = "#182F3E", "#F9F8F3", "#496473"
ALERT, CUT = "#AB3C25", "#164E67"
COLORS = {
    VALLEY: "#C9DCE3",
    CLIFF: "#B4C4B8",
    SLAB: "#E5CB91",
    "masonry": "#8195A8",
    "skyline": "#316485",
    ARCADE: "#B55933",
}


def group(name):
    if name in COLORS:
        return name
    if name.startswith("STUDY_Skyline_") or name in {
        "STR_TallGrandTower",
        "STR_ClockBellTower",
        "STR_RoundGrandTower",
        "STR_SkybridgeArch",
        "STR_ArchedGalleryWing",
        "STR_BellTowerTurret",
        "STR_EastConicalTower",
        "STR_EastGothicWing",
        "STR_EastSpireTower",
        "STR_CliffsideArchedConnector",
    }:
        return "skyline"
    return "masonry"


@lru_cache(None)
def font(size, bold):
    for family in (
        ("Arial Bold.ttf", "DejaVuSans-Bold.ttf")
        if bold
        else ("Arial.ttf", "DejaVuSans.ttf")
    ):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def label(draw, p, text, size=26, color=INK, anchor="lm", bold=False, halo=False):
    draw.text(
        p,
        text,
        fill=color,
        font=font(size, bold),
        anchor=anchor,
        stroke_width=4 if halo else 0,
        stroke_fill=PAPER,
    )


def sheet(width, height, title, description):
    page = Image.new("RGB", (width, height), PAPER)
    d = ImageDraw.Draw(page)
    label(d, (80, 67), title, 54, bold=True)
    label(d, (width - 80, 68), "REAR STUDY    /    01", 28, CUT, "rm", True)
    label(d, (82, 132), description, 30, MUTED)
    return page, d


def key(draw, x, y):
    for name, color in COLORS.items():
        title = {
            VALLEY: "Distant valley",
            CLIFF: "Main cliff",
            SLAB: "Plateau slabs",
            ARCADE: "Garden arcade",
            "skyline": "Eastern skyline",
            "masonry": "Other structures",
        }[name]
        draw.rectangle((x, y - 13, x + 32, y + 13), color, INK)
        label(draw, (x + 44, y), title)
        x += 280


def grid(page, xy, xlim, ylim, labels=("Y", "Z")):
    d = ImageDraw.Draw(page, "RGBA")
    d.rectangle([xy(xlim[0], ylim[1]), xy(xlim[1], ylim[0])], outline=MUTED, width=2)
    for x in range(int(np.ceil(xlim[0] / 20)) * 20, xlim[1], 20):
        a, b = xy(x, ylim[0]), xy(x, ylim[1])
        d.line([a, b], (0, 30, 45, 42), width=2)
        label(d, (a[0], a[1] + 29), str(x), 24, MUTED, "mm")
    for y in range(int(np.ceil(ylim[0] / 20)) * 20, ylim[1], 20):
        a, b = xy(xlim[0], y), xy(xlim[1], y)
        d.line([a, b], (0, 30, 45, 42), width=2)
        label(d, (a[0] - 15, a[1]), str(y), 24, MUTED, "rm")
    label(d, xy(xlim[1], ylim[0] - 4), labels[0], 24, INK, "rm", True)
    label(d, xy(xlim[0] - 2, ylim[1]), labels[1], 24, INK, "rm", True)


def fill(segments, scale, width, height):
    """Rasterise signed crossings. Nested or overlapping solids still read as solid."""
    diff = np.zeros((height + 1, width), np.int16)
    for (y0, z0), (y1, z1) in segments:
        i, j = np.rint((np.array([y0, y1]) + 10) * scale).astype(int)
        if i == j:
            continue
        cols = np.arange(max(min(i, j), 0), min(max(i, j), width))
        t = ((cols + 0.5) / scale - 10 - y0) / (y1 - y0)
        rows = np.rint((150 - z0 - (z1 - z0) * t) * scale).astype(int)
        diff[rows.clip(0, height), cols] += 1 if i < j else -1
    return diff.cumsum(axis=0)[:-1] != 0


def section_pair(sections, m):
    page, d = sheet(
        2870,
        2100,
        "Where the hill ends",
        "Vertical cuts through the saved study   /   metres at equal scale   /   south at left, north at right",
    )
    key(d, 80, 196)
    scale, top = 8, 337
    w, h = 160 * scale, 180 * scale
    for i, cut in enumerate(sections):
        left = 100 + i * 1410
        title = (
            "1    Garden arcade     /     X = −13.75 m",
            "2    Tall tower     /     X = 39.70 m",
        )[i]
        label(d, (left, top - 53), title, 36, CUT, bold=True)

        def xy(y, z):
            return left + (y + 10) * scale, top + (150 - z) * scale

        field = np.full((h, w, 3), 255, np.uint8)
        for kind, color in COLORS.items():
            parts = [seg for name, seg in cut.items() if group(name) == kind]
            if not parts:
                continue
            mask = fill(np.concatenate(parts), scale, w, h)
            field[mask] = ImageColor.getrgb(color)
            edge = mask & ~np.roll(mask, 1, axis=0)
            field[edge] = ImageColor.getrgb(INK)
        page.paste(Image.fromarray(field), (left, top))
        grid(page, xy, (-10, 150), (-30, 150))

        def tag(y, z, text, anchor="mm", color=INK):
            label(d, xy(y, z), text, 26, color, anchor, True, True)

        def mark(y, z, delta):
            end = y + delta
            d.line([xy(y, z), xy(end, z)], ALERT, 3)
            d.ellipse((xy(y - 0.8, z + 0.8), xy(y + 0.8, z - 0.8)), fill=ALERT)

        def depth(y, z0, z1, text):
            d.line([xy(y, z0), xy(y, z1)], ALERT, 4)
            for z in (z0, z1):
                d.line([xy(y - 1.2, z), xy(y + 1.2, z)], ALERT, 4)
            tag(y + 2, (z0 + z1) / 2, text, "lm", ALERT)

        d.line([xy(-10, 64), xy(150, 64)], CUT, 2)
        tag(-7, 68, "64 m", "lm", CUT)
        d.line([xy(105, -14), xy(105, 0 if i else 19.60)], ALERT, 3)
        if not i:
            gap = m["nw_to_arcade_at_z65.65"]
            start, mid, end = gap["cliff_z_start_mid_end"]
            label(d, xy(-4, 140), "Nearest approach in plan", 32, CUT, bold=True)
            label(
                d,
                xy(-4, 133),
                f"At Z 65.65 the NW wing and arcade are {gap['gap']:.2f} m apart.",
                29,
            )
            label(
                d,
                xy(-4, 127),
                f"Along the red line on the plan, the rock falls from {start:.2f} to {end:.2f} m.",
                29,
            )
            label(
                d,
                xy(-4, 121),
                f"At the midpoint it is already {64 - mid:.2f} m below floor level.",
                29,
            )
            tag(19, 100, "Keep")
            tag(74, 87, "NW wing")
            tag(106, 99, "Arcade", color=ALERT)
            tag(67, 49, "Y 66")
            d.line([xy(66, 58), xy(66, 52)], INK, 3)
            tag(83, 23, "Cliff ends")
            tag(83, 18, "at Y 105")
            mark(105, 19.6, -11)
            v = max(crossings(cut[VALLEY], 112))
            depth(117, v, 64, f"{64 - v:.2f} m")
            mark(112, v, 5)
            tag(110, -17, "Plinth base −9 m", color=ALERT)
            notes = [
                f"The NW wing ends at Y {m['nw_y_end']:.2f}. The plinth spans Y %.2f–%.2f."
                % tuple(m["arcade_y_span_at_foot"]),
                f"At Y 112 it enters the valley mesh by {v - m['arcade_foot_z']:.2f} m. The bare wall rises {64 - v:.2f} m to the floor.",
            ]
        else:
            tag(42, 137, "Tall tower", "lm")
            tag(42, 131, "Axis Y 28", "lm", MUTED)
            tag(72, 74, "Slab edge Y 66")
            d.line([xy(66, 71), xy(66, 64)], INK, 3)
            hgap = m["tower_slab_edge_gap"]
            depth(66, 58 - hgap, 58, f"{hgap:.2f} m air")
            mark(75, 10.875, 10)
            tag(87, 10.875, "10.87 m at Y 75", "lm")
            tag(117, -17, "Valley")
            notes = [
                f"The cliff drops below the slab underside (Z 58) at Y {m['tower_slab_last_contact_y']:.2f}.",
                f"That leaves {m['tower_slab_end_y'] - m['tower_slab_last_contact_y']:.2f} m of slab beyond contact. Check support before adding mass.",
            ]
        for j, note in enumerate(notes):
            label(d, (left, 1887 + 46 * j), note, 29, INK)
    d.line([(80, 1995), (2790, 1995)], MUTED, 2)
    label(
        d,
        (80, 2044),
        "Intersections with evaluated triangles. Masonry covers terrain in overlaps. The greybox and study agree at all sampled ground and slab levels.",
        28,
        MUTED,
    )
    page.save(OUT / "sections.png")


def relief(scene, scale):
    """Orthographic plan. Encode height in reciprocal w for the shared z-buffer."""
    x, y, z = scene["v"].astype(float).T
    w = 1 / (1 + z / 100)
    # Pre-multiply x and y by w so their projected positions do not depend on z.
    vertices = np.array([w * ((x + 90) / 120 - 1), w * ((y + 20) / 72.5 - 1), w]).T
    matrix = np.eye(4)
    matrix[3] = (0, 0, 1, 0)
    faces, ids, names = scene["f"], scene["ids"], scene["names"]

    def project(f):
        indices, depth = raster_faces(
            {"v": vertices, "f": f}, matrix, 240 * scale, 145 * scale
        )
        return indices, (depth - 1) * 100

    index, height = project(faces)
    owner = ids[index]
    cliff_id = list(names).index(CLIFF)
    _, ground = project(faces[ids == cliff_id])
    # Only test the exposed top of the 6 m upper slab north of the towers.
    yy, xx = np.ogrid[: len(height), : height.shape[1]]
    void = (
        (owner == list(names).index(SLAB))
        & (np.abs(height - 64) < 0.001)
        & (yy < 95 * scale)
        & (ground < 58)
    )
    tri = scene["v"][faces]
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-10)
    light = 0.64 + 0.45 * np.maximum(0, normal @ [-0.54, 0.47, 0.69])
    tone = light[index].astype(np.float32)
    # 10 m contours on exposed rock, with a lighter outline at object boundaries.
    for axis in range(2):
        edge = owner != np.roll(owner, 1, axis)
        edge |= (owner == cliff_id) & (
            np.floor((ground + 0.005) / 10)
            != np.floor((np.roll(ground, 1, axis) + 0.005) / 10)
        )
        edge |= np.abs(height - np.roll(height, 1, axis)) > 1
        tone[edge] *= 0.60
    colors = np.array(
        [ImageColor.getrgb(COLORS[group(n)]) for n in names], dtype=np.uint8
    )
    rgb = colors[owner]
    rgb[void & ((xx + yy) % 20 < 5)] = ImageColor.getrgb(ALERT)
    return Image.fromarray((rgb * tone[:, :, None]).clip(0, 255).astype(np.uint8))


def bearings(d, xy, cameras):
    # Directions are parallel to the view
    # axes, independent of the distance and framing of each camera.
    d.rounded_rectangle(
        [xy(63, 122), xy(147, 71)], 18, fill=PAPER, outline=MUTED, width=2
    )
    label(d, xy(66, 117), "Viewing directions", 30, bold=True)
    label(d, xy(66, 112), "Back bearings and camera origins", 24, MUTED)
    for i, (key, camera) in enumerate(cameras.items()):
        angle = camera["bearing"]
        color = (CUT, ALERT)[i]
        label(
            d,
            xy(66, 105 - i * 16),
            f"{key}   {angle:.2f}° E of N",
            27,
            color,
            bold=True,
        )
        x, y, _ = camera["origin"]
        label(d, xy(66, 100 - i * 16), f"X {x:.1f}    Y {y:.1f}", 23, MUTED)

        cx, cy = xy(124, 96)
        dx, dy = np.sin(np.deg2rad(angle)), -np.cos(np.deg2rad(angle))
        start = (cx + dx * 168, cy + dy * 168)
        end = (cx + dx * 78, cy + dy * 78)
        d.line([start, end], color, 6)
        d.polygon(
            [
                end,
                *[
                    (end[0] + dx * 28 + sign * dy * 7, end[1] + dy * 28 - sign * dx * 7)
                    for sign in (-1, 1)
                ],
            ],
            color,
        )
        label(d, (cx + dx * 196, cy + dy * 196), key, 28, color, "mm", True)
    label(d, xy(66, 76), "Parallel to each optical axis", 23, MUTED)
    d.line([xy(124, 96), xy(124, 113)], MUTED, 3)
    label(d, xy(124, 115), "N", 23, INK, "mm", True)
    d.ellipse([xy(123.2, 96.8), xy(124.8, 95.2)], fill=INK)


def plan(study, cameras, m):
    page, d = sheet(
        2870,
        2100,
        "The northern edge of the campus",
        "From above   /   world metres   /   roof outlines include overhangs   /   10 m contours on exposed rock",
    )
    key(d, 80, 196)
    scale = 11

    def xy(x, y):
        return 120 + (x + 90) * scale, 260 + (125 - y) * scale

    page.paste(relief(study, scale), xy(-90, 125))
    grid(page, xy, (-90, 150), (-20, 125), ("X", "Y"))
    for j, x in enumerate(CUTS):
        for y in range(-17, 119, 3):
            d.line([xy(x, y), xy(x, y + 1.8)], PAPER, 8)
            d.line([xy(x, y), xy(x, y + 1.8)], INK, 4)
        for y in (-16, 120):
            p = xy(x, y)
            d.ellipse(
                [xy(x - 2.3, y + 2.3), xy(x + 2.3, y - 2.3)],
                fill=INK,
                outline=PAPER,
                width=3,
            )
            label(d, p, str(j + 1), 30, PAPER, "mm", True)

    def point(text, pos, tip=None, color=INK):
        if tip:
            d.line([xy(*pos), xy(*tip)], PAPER, 8)
            d.line([xy(*pos), xy(*tip)], color, 4)
            d.ellipse(
                [xy(tip[0] - 0.7, tip[1] + 0.7), xy(tip[0] + 0.7, tip[1] - 0.7)],
                fill=color,
                outline=PAPER,
                width=2,
            )
        label(d, xy(*pos), text, 30, color, "mm", True, True)

    point("Garden arcade", (9, 106), (-4, 93))
    g = m["nw_to_arcade_at_z65.65"]
    a, b = xy(*g["wing_xy"]), xy(*g["arcade_xy"])
    d.line([a, b], PAPER, 10)
    d.line([a, b], ALERT, 6)
    for p in (a, b):
        d.ellipse(
            (p[0] - 8, p[1] - 8, p[0] + 8, p[1] + 8), fill=ALERT, outline=PAPER, width=2
        )
    point(f"{g['gap']:.2f} m", (-7, 82.5), color=ALERT)
    point("NW wing", (-39, 91), (-18, 81))
    point("Formal garden", (-50, 56))
    point("Skylit corridor", (-33, 43), (-17, 39))
    point("Great Hall", (-43, 20))
    point("Keep", (-9, 4), (-10, 18))
    point("Round tower", (7, 45), (7.2, 26))
    point("Skybridge", (23, 37), (24, 27))
    point("Tall tower", (46, 45), (41, 31))
    point("Clock", (69, 31), (65, 16))
    point("East gallery", (48, 3), (53, 15))
    point("Cone", (86, 36), (88.55, 20))
    point("East wing", (103, 3), (104, 19))
    point("Spire", (122, 31), (120.8, 20))
    point("Cliff ends at Y 105", (-59, 109))
    point("Slab ends at Y 66", (25, 71))
    point("Approach", (-4, -12))
    point("N", (-82, 117))
    d.polygon([xy(-82, 114), xy(-83.5, 108), xy(-82, 109), xy(-80.5, 108)], INK)
    for k in range(4):
        d.rectangle(
            [xy(95 + 10 * k, -10), xy(105 + 10 * k, -11)],
            fill=INK if k % 2 == 0 else PAPER,
            outline=INK,
        )
    for k in (0, 20, 40):
        label(
            d,
            xy(95 + k, -7),
            str(k) + (" m" if k == 40 else ""),
            24,
            INK,
            "mm",
            True,
            True,
        )
    bearings(d, xy, cameras)
    label(
        d,
        (120, 1950),
        "1    X = −13.75 m    /    NW wing and garden arcade",
        32,
        INK,
        bold=True,
    )
    label(
        d, (1530, 1950), "2    X = 39.70 m    /    tall tower axis", 32, INK, bold=True
    )
    label(
        d,
        (120, 2020),
        "Red hatching marks exposed upper slab north of Y 30 where rock falls below the underside (Z 58). See the matching cuts for the vertical gaps.",
        30,
        ALERT,
    )
    page.save(OUT / "plan.png")


if __name__ == "__main__":
    study = dict(np.load(OUT / "study.npz"))
    base = dict(np.load(OUT / "base.npz"))
    cuts, metrics = survey(study, base)
    section_pair(cuts, metrics)
    plan(
        study,
        json.loads((OUT.parents[2] / "specs/rear/cameras.json").read_text()),
        metrics,
    )
