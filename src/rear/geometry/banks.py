"""Raking walls, corner buttresses, stepped shelves and upper bastion platform.

The wall tips, buttress heads/toes and lower shelves follow specs/rear/lantern_steps.json
in A's horizontal S,D metre frame. Depths behind visible faces and inner platform
layouts are inferred.
"""

import numpy as np
from ..mass import xy
from ..upper.common import MAT_CRAG, MAT_PAVING, MAT_RETAINING, MAT_ROCK, MAT_TRIM, MAT_WALL
from ..approach.common import sd_box, sd_pointed_arch_spandrel

# T4: Separate raking parapets above terraced ground (anchored at Watch0 on the west
# and HighLantern_Shaft / CORNER on the east, staying clear of the stair landing
# and well below the forehouse sills/roof).
WEST = [
    (17.40, 202.60, 84.80),  # embeds into Watch0 east flank
    (19.90, 202.00, 84.96),  # west_rake[0] E=(0, 706)
    (24.76, 201.50, 80.22),  # west_rake[1] E=(70, 775)
    (28.69, 205.50, 76.78),  # west_rake[2] E=(119, 820)
    (34.01, 211.00, 74.68),  # west_rake[3] E=(180, 840)
    (37.37, 213.50, 70.78),  # west_rake[4] E=(219, 889), behind stair EDGES[0]
    (38.60, 214.60, 70.70),  # embeds into HighLantern_Shaft shoulder
]
CROWN = [
    (21.20, 211.50, 84.30),  # supported west terrace return
    (26.23, 211.80, 84.00),  # upper_lip[0] E=(74, 711), below Forehouse sills
    (30.39, 212.20, 78.29),  # upper_lip[1] E=(129, 789)
    (40.75, 213.20, 77.03),  # upper_lip[2] E=(268, 805)
    (42.80, 211.00, 77.30),
    (44.20, 206.50, 78.10),
    (46.20, 202.50, 78.90),  # ties into upper bend terrace
]
# T2: Great bend upper lip (tagged separately from the lower buttress head line).
CORNER = [
    (40.90, 209.65, 76.20),
    (41.20, 204.40, 77.35),
    (41.60, 200.00, 77.60),
    (42.50, 195.45, 78.30),
    (44.10, 193.30, 79.96),  # upper_lip[3] E=(379, 789) / legacy lip (4297, 1336)
    (44.50, 188.65, 79.15),  # outer west shoulder
    (48.35, 184.90, 78.55),  # upper_lip[4] E=(470, 823)
    (53.20, 185.15, 79.75),  # outer east bend
    (54.85, 189.00, 80.85),  # upper_lip[5] E=(552, 781)
    (59.25, 195.80, 80.70),
    (59.40, 204.20, 81.03),  # ties into MiddleWatch
]

# T3: Separate low-shelf retaining traces matching E fore_shelf and lower_return,
# with short inward returns and varying visible heights above sloping rock benches.
FORE_WEST = [
    (33.75, 187.80, 63.45),  # stepped down gently into the rock bank beside the stair
    (33.90, 185.95, 64.73),  # fore_shelf[0] E=(232, 1034)
    (37.22, 184.50, 65.26),  # fore_shelf[1] E=(292, 1030)
    (40.19, 181.50, 64.30),  # fore_shelf[2] E=(348, 1053)
    (40.90, 183.60, 64.30),
]
FORE_MID = [
    (42.55, 180.60, 64.55),
    (43.21, 178.50, 64.53),  # fore_shelf[3] E=(407, 1058)
    (49.32, 178.80, 64.47),  # fore_shelf[4] E=(504, 1058)
    (56.63, 179.50, 66.00),  # fore_shelf[5] E=(619, 1032), cleanly forward of FRONT (D=182)
    (57.10, 181.20, 65.95),
]
# Shifted forward to D=180.5..175.5 so a 5.5 m sloping Bench 2 shows clearly between
# FORE_WEST and LOW_WEST across winter x=4100 while preserving exact lower_return[0..2].
LOW_WEST = [
    (34.55, 182.25, 60.55),
    (34.93, 180.50, 60.57),  # lower_return[0] E=(266, 1114)
    (38.68, 178.00, 60.82),  # lower_return[1] E=(334, 1118)
    (41.07, 175.50, 59.71),  # lower_return[2] E=(381, 1144)
    (41.68, 177.45, 59.70),
]
LOW_MID = [
    (42.65, 176.60, 59.60),
    (43.23, 174.50, 59.61),  # lower_return[3] E=(420, 1149)
    (51.37, 176.00, 60.61),  # lower_return[4] E=(547, 1128)
    (58.40, 177.20, 62.35),  # lower_return[5] E=(655, 1094), cleanly forward of Spur0 (D=179.2)
    (58.75, 179.00, 62.30),
]
EAST_SPURS = (
    [
        (57.55, 181.00, 65.75),
        (57.84, 179.20, 65.75),
        (62.76, 179.50, 64.95),
        (64.80, 181.40, 64.95),
    ],
    [
        (68.40, 184.00, 64.12),
        (68.89, 182.00, 64.12),
        (74.90, 184.00, 64.52),
        (80.65, 186.00, 64.67),
        (82.10, 188.20, 64.55),
    ],
)


def wall(b, label, stations, width, base=46, bands=(), group="Terrain"):
    """Mitre adjoining strips. Tilt each cap to follow the actual parapet."""
    points = np.array(stations, float)
    axis = np.diff(points[:, :2], axis=0)
    runs = np.linalg.norm(axis, axis=1)
    normals = axis[:, ::-1] * [-1, 1] / runs[:, None]
    bisector = normals[1:] + normals[:-1]
    mitres = np.vstack(
        (
            normals[0],
            bisector / np.sum(normals[1:] * bisector, axis=1)[:, None],
            normals[-1],
        )
    )
    for i, length in enumerate(runs):

        def ring(start, end, back, front, dz, flat=False):
            result = []
            for t, off in ((start, front), (end, front), (end, back), (start, back)):
                s, d, h = points[i] * (1 - t) + points[i + 1] * t
                p = (1 - t) * mitres[i] + t * mitres[i + 1]
                result.append(
                    (*xy(s + off * p[0], d + off * p[1]), dz if flat else h + dz)
                )
            return result

        # Reject a folded inside edge at an acute plan corner.
        inside = axis[i] + (width + 0.055) * (mitres[i + 1] - mitres[i])
        assert inside @ axis[i] > 0, (label, i)
        name = f"{label}{i}_"
        b.loft(
            name + "Wall",
            ring(0, 1, width, 0, base, True),
            ring(0, 1, width, 0, 0),
            MAT_RETAINING,
            group,
        )
        for j, dz in enumerate(bands):
            b.loft(
                name + f"Course{j}",
                ring(0, 1, 0.12, -0.16, dz - 0.145),
                ring(0, 1, 0.12, -0.16, dz + 0.09),
                MAT_TRIM,
                group,
            )
        count = max(2, round(length / 0.80))
        for j in range(count):
            a, c = (j + 0.024) / count, (j + 0.976) / count
            h = (
                0.22
                + 0.045 * np.sin(i * 6 + 3.7 * j)
                + (0.11 if (i + j) % 6 == 0 else 0)
            )
            b.loft(
                name + f"Cap{j}",
                ring(a, c, width + 0.055, -0.08, -0.08),
                ring(a, c, width + 0.055, -0.08, h),
                MAT_TRIM,
                group,
            )


def _coping_post(b, name, s, d, z_top, base=52.0, half=0.38, group="Terrain"):
    """Small square masonry post capping a wall turn or raking step."""
    sd_box(
        b,
        f"Retaining_{name}",
        s - half,
        s + half,
        d - half,
        d + half,
        base,
        z_top + 0.30,
        MAT_RETAINING,
        group,
    )
    sd_box(
        b,
        f"Retaining_{name}Cap",
        s - half - 0.08,
        s + half + 0.08,
        d - half - 0.08,
        d + half + 0.08,
        z_top + 0.26,
        z_top + 0.44,
        MAT_TRIM,
        group,
    )


def _shelf_bench(b, name, stations, depth=1.8, drop=0.85, base=46.0, group="Terrain"):
    """Narrow paved/stone retaining bench tucked behind a low terrace parapet."""
    pts = np.array(stations, float)
    axis = np.diff(pts[:, :2], axis=0)
    runs = np.linalg.norm(axis, axis=1)
    normals = axis[:, ::-1] * [-1, 1] / runs[:, None]
    bisector = normals[1:] + normals[:-1]
    mitres = np.vstack(
        (
            normals[0],
            bisector / np.sum(normals[1:] * bisector, axis=1)[:, None],
            normals[-1],
        )
    )
    for i in range(len(runs)):
        p0, p1 = pts[i], pts[i + 1]
        n0, n1 = mitres[i], mitres[i + 1]
        # Avoid inverted self-crossing on tight inner corners
        if (axis[i] + depth * (n1 - n0)) @ axis[i] <= 0.1:
            continue
        quad = [
            (p0[0] + 0.55 * n0[0], p0[1] + 0.55 * n0[1], p0[2] - drop),
            (p1[0] + 0.55 * n1[0], p1[1] + 0.55 * n1[1], p1[2] - drop),
            (p1[0] + depth * n1[0], p1[1] + depth * n1[1], p1[2] - drop + 0.14),
            (p0[0] + depth * n0[0], p0[1] + depth * n0[1], p0[2] - drop + 0.14),
        ]
        b.loft(
            f"{name}{i}",
            [(*xy(s, d), base) for s, d, _ in quad],
            [(*xy(s, d), z) for s, d, z in quad],
            MAT_PAVING,
            group,
        )


def pier(b, key, x, y, h, depth, yaw=0, drop=7.5, embed_back=1.45):
    """Stepped battered buttress with crest centroid aligned at (x, y, h) and toe at h - drop."""
    r = np.radians(yaw)
    # Shift anchor so the top crest ring's centroid sits accurately at (x, y, h)
    # while the front battered toe at z = h - drop projects forward by depth.
    cx = x + 0.34 * np.sin(r)
    cy = y - 0.34 * np.cos(r)

    def course(z, w, d):
        return [
            (
                *xy(
                    cx + u * np.cos(r) - v * np.sin(r),
                    cy + v * np.cos(r) + u * np.sin(r),
                ),
                z,
            )
            for u, v in ((-w, -d), (w, -d), (w, embed_back), (-w, embed_back))
        ]

    d_mid = max(1.15, depth * 0.66)
    d_hi = max(0.70, depth * 0.36)
    rows = [
        (46.0, 1.18, depth + 0.85),
        (h - drop, 1.00, depth),
        (h - drop * 0.62, 0.82, d_mid + 0.28),
        (h - drop * 0.55, 0.74, d_mid - 0.18),
        (h - drop * 0.24, 0.60, d_hi),
        (h - 0.32, 0.54, 0.44),
        (h, 0.52, 0.08),
    ]
    b.loft_chain(
        "Retaining_" + key, [course(*s) for s in rows], MAT_RETAINING, "Terrain"
    )
    for i, (z, w, d) in enumerate((rows[1], rows[2], rows[-2])):
        b.loft(
            f"Retaining_{key}Cap{i}",
            course(z - 0.13, w + 0.07, d + 0.14),
            course(z + 0.12, w + 0.07, d + 0.06),
            MAT_TRIM,
            "Terrain",
        )


def _subordinate_niche(b, name, x, y, h, w=0.38, tall=1.35, group="Terrain"):
    """Shallow stone-backed blind recess (no solid black cutout)."""
    def stone(key, a, c, p, q, lo, hi, mat=MAT_RETAINING):
        sd_box(b, name + key, x + a, x + c, y + p, y + q, h + lo, h + hi, mat, group)

    stone("Back", -w, w, 0.26, 0.92, -tall, -0.25, MAT_RETAINING)
    for j, sign in enumerate((-1, 1)):
        p = sign * (w + 0.16)
        stone(f"Jamb{j}", p - 0.16, p + 0.16, -0.06, 0.32, -tall, -tall * 0.48, MAT_WALL)
    sd_pointed_arch_spandrel(
        b,
        name + "Arch",
        x - w - 0.32,
        x + w + 0.32,
        y - 0.06,
        y + 0.32,
        h - tall * 0.48,
        h - 0.30,
        h - 0.14,
        2 * w,
        group=group,
    )
    stone("Sill", -w - 0.36, w + 0.36, -0.14, 0.34, -tall - 0.16, -tall + 0.02, MAT_TRIM)
    stone("Hood", -w - 0.36, w + 0.36, -0.14, 0.34, -0.16, 0.02, MAT_TRIM)


def _west_terraces(b):
    """T4: Terraced ground behind west_rake and upper_lip + small coping posts."""
    # Stepped terraced beds strictly between WEST and CROWN (diagonal quads so
    # zero corners encroach into the upper stair corridor).
    quad_beds = [
        ([(17.8, 202.8), (24.5, 202.2), (24.5, 211.6), (17.8, 211.6)], 83.40),
        ([(24.3, 202.2), (28.3, 205.8), (28.3, 211.9), (24.3, 211.7)], 78.90),
        ([(28.2, 206.0), (33.6, 211.4), (33.6, 212.7), (28.2, 212.1)], 75.50),
        ([(33.5, 211.6), (37.2, 214.0), (37.2, 214.6), (33.5, 213.3)], 73.30),
        # Upper terrace narrow ledge behind CROWN, cleanly meeting Forehouse base
        ([(21.4, 212.2), (26.4, 212.3), (26.4, 215.2), (21.4, 215.2)], 82.80),
        ([(26.2, 212.6), (30.8, 212.9), (30.8, 215.0), (26.2, 215.0)], 77.10),
        ([(30.6, 213.4), (40.8, 213.8), (40.8, 215.0), (30.6, 215.0)], 75.80),
    ]
    for i, (pts, z_top) in enumerate(quad_beds):
        b.loft(
            f"Retaining_WestTerrace{i}",
            [(*xy(s, d), 52.0) for s, d in pts],
            [(*xy(s, d), z_top) for s, d in pts],
            MAT_PAVING,
            "Terrain",
        )
    # Small square coping posts anchoring each turn/step of west_rake and upper_lip.
    for i, (s, d, h) in enumerate(
        (
            WEST[1],
            WEST[2],
            WEST[3],
            WEST[4],
            WEST[5],
            CROWN[0],
            CROWN[1],
            CROWN[2],
            CROWN[3],
        )
    ):
        _coping_post(b, f"RakePost{i}", s, d + 0.35, h, base=52.0, half=0.38)
    # Battered buttresses supporting the mid-west retaining wall face cleanly (clear of stair).
    for i, (s, d, h, dep, yaw) in enumerate(
        (
            (20.6, 201.9, 82.0, 1.45, -8),
            (24.9, 201.6, 77.6, 1.50, 12),
            (26.8, 203.7, 75.2, 1.25, 16),
        )
    ):
        pier(b, f"WestButt{i}", s, d, h, dep, yaw=yaw, drop=7.2, embed_back=1.1)


def _bend_platform(b):
    """T5: Resolved multi-level upper platform inside the great bend.

    Replaces the flat bare stone pocket with:
    - Front crescent bastion walk (Z=77.45) with clean dressed inner curb,
    - Short dressed flight rising to a higher inner terrace landing (Z=79.43),
    - Low guard return parapets framing the drop,
    - Stepped rock pockets in both inner corners.
    """
    # 1. Front crescent bastion walk behind CORNER (realistic ~1.1-2.4 m guard wall)
    walk_poly = [
        (42.20, 205.80),
        (42.55, 200.00),
        (43.35, 195.80),
        (44.85, 193.60),
        (45.35, 189.25),
        (48.90, 185.95),
        (52.75, 186.10),
        (54.20, 189.45),
        (58.05, 195.85),
        (58.15, 203.80),
        (54.80, 203.80),
        (54.20, 197.00),
        (46.20, 197.00),
        (44.80, 205.80),
    ]
    b.loft(
        "Retaining_BendYard",
        *[[(*xy(s, d), z) for s, d in walk_poly] for z in (49.0, 77.45)],
        MAT_PAVING,
        "Terrain",
    )
    # Clean inner paving curb & drain border outlining the front walk (trimmed cleanly at corners)
    curb_segs = [
        ((44.60, 195.60), (46.85, 195.60)),
        ((50.25, 195.60), (54.40, 195.60)),
        ((54.46, 195.88), (55.20, 199.80)),
        ((44.58, 195.88), (44.40, 204.20)),
    ]
    for i, ((s0, d0), (s1, d1)) in enumerate(curb_segs):
        a, c = xy(s0, d0), xy(s1, d1)
        vec = c - a
        yaw = float(np.degrees(np.arctan2(*vec[::-1])))
        b.box(
            f"Retaining_BendCurb{i}",
            *((a + c) / 2.0),
            float(np.linalg.norm(vec)) + 0.16,
            0.24,
            77.38,
            77.58,
            yaw,
            MAT_TRIM,
            "Terrain",
        )
    # 2. Higher inner terrace landing (Z=79.43) tying into Break1..3 & MiddleWatch
    sd_box(
        b,
        "Retaining_BendUpper",
        44.90,
        55.60,
        197.30,
        206.70,
        52.0,
        79.43,
        MAT_PAVING,
        "Terrain",
    )
    # 11 dressed stone steps (0.18 m rise x 0.34 m tread, 3.2 m wide) linking walk to upper landing
    # Step 10 stops flush at D=197.298 (strictly ahead of BendUpper D=197.30, zero coplanar overlap).
    for i in range(11):
        d_front = 193.56 + i * 0.34
        d_back = 197.298 if i == 10 else d_front + 0.36
        z_step = 77.45 + (i + 1) * 0.18
        sd_box(
            b,
            f"Retaining_BendStep{i}",
            46.95,
            50.15,
            d_front,
            d_back,
            76.80,
            z_step,
            MAT_PAVING,
            "Terrain",
        )
        sd_box(
            b,
            f"Retaining_BendNose{i}",
            46.95,
            50.15,
            d_front - 0.02,
            d_front + 0.08,
            z_step - 0.05,
            z_step + 0.002,
            MAT_TRIM,
            "Terrain",
        )
    # Low guard parapet returns flanking the upper terrace drop (Z=80.55)
    for tag, seg in (
        ("GuardL", [(44.70, 202.80, 80.55), (44.70, 196.95, 80.55), (46.85, 196.95, 80.55)]),
        ("GuardR", [(50.25, 196.95, 80.55), (55.40, 196.95, 80.55), (55.40, 202.20, 80.55)]),
    ):
        wall(b, f"Retaining_Bend{tag}_", seg, 0.56, base=77.20)
    _coping_post(b, "BendStepPostL", 46.75, 196.95, 80.55, base=77.20, half=0.34)
    _coping_post(b, "BendStepPostR", 50.35, 196.95, 80.55, base=77.20, half=0.34)
    # Deliberate west termination return behind CORNER[0..1] (reserved upper continuation)
    wall(
        b,
        "Retaining_BendWestStop_",
        [(41.80, 205.80, 78.65), (44.70, 205.80, 78.65)],
        0.60,
        base=76.80,
    )
    # 3. Low natural rock pockets strictly INSIDE BendYard (S in [43.2, 57.2],
    # D in [195.5, 203.8]) and strictly BELOW parapet coping (west <= 78.35, east <= 79.35).
    rock_pockets = [
        ("BendRock0", 44.15, 198.40, 0.82, 1.45, 76.90, 77.75, 78.18, -10.0, MAT_CRAG),
        ("BendRock1", 44.25, 201.60, 0.78, 1.35, 76.90, 77.95, 78.30, 14.0, MAT_ROCK),
        ("BendRock2", 55.65, 197.80, 0.88, 1.45, 76.90, 78.40, 79.10, 18.0, MAT_CRAG),
        ("BendRock3", 55.75, 201.40, 0.86, 1.35, 76.90, 78.65, 79.28, -12.0, MAT_ROCK),
    ]
    for rname, sc, dc, rx, ry, z0, z1, z2, yaw, mat in rock_pockets:
        cx, cy = xy(sc, dc)
        ang = np.deg2rad([0, 48, 102, 155, 208, 262, 315])
        rm = [1.04, 0.88, 1.08, 0.90, 1.02, 0.86, 0.96]
        rad = np.deg2rad(yaw)
        ca, sa = np.cos(rad), np.sin(rad)

        def rring(scale, zv, jits):
            out = []
            for a_i, m_i, jz in zip(ang, rm, jits):
                lx = np.cos(a_i) * rx * m_i * scale
                ly = np.sin(a_i) * ry * m_i * scale
                out.append(
                    (float(cx + lx * ca - ly * sa), float(cy + lx * sa + ly * ca), float(zv + jz))
                )
            return out

        b.loft_chain(
            f"Retaining_{rname}",
            [
                rring(1.08, z0, [0.0] * 7),
                rring(0.88, z1, [0.15, -0.20, 0.22, -0.14, 0.18, -0.16, 0.10]),
                rring(0.46, z2, [0.10, -0.12, 0.14, -0.08, 0.10, -0.10, 0.06]),
            ],
            mat,
            "Terrain",
        )


def build(b):
    _west_terraces(b)
    for name, path, width, bands in (
        ("West", WEST, 0.96, (-2.6,)),
        ("Inner", CROWN, 0.88, (-3.4,)),
        ("Bend", CORNER, 1.18, (-3.2, -3.93, -7.51)),
    ):
        wall(b, "Retaining_" + name, path, width, bands=bands)

    # T2: Three battered buttresses on the great bend (verified in A and B against
    # E corner_ribs heads (389,875),(465,870),(520,868) & feet (371,1027),(458,1028),(538,997))
    # plus flanking west corner rib.
    for idx, (s, d, h, depth, yaw, drop) in (
        (4, (42.75, 195.40, 74.80, 2.55, -34.0, 9.20)),
        (5, (44.17, 189.10, 74.73, 3.60, -24.8, 9.45)),
        (6, (48.23, 185.70, 75.46, 3.20, -15.5, 9.73)),
        (7, (51.36, 184.30, 75.75, 3.10, +8.0, 7.81)),
    ):
        pier(b, f"Rib{idx}", s, d, h, depth, yaw=yaw, drop=drop)

    # Low terraced shelf advancing from Watch0/west hillside towards the stair head
    # (strictly >= 2.0 m clear of stair centerline, supported return into hillside at both ends).
    verge = [
        (17.50, 197.40, 67.45),
        (22.65, 195.80, 67.20),
        (25.54, 197.72, 66.95),
        (26.75, 201.32, 66.74),
        (28.45, 204.60, 66.82),
        (30.75, 207.10, 66.67),
        (33.15, 209.65, 66.22),
        (33.65, 211.35, 66.15),  # supported return >= 2.0 m clear of stair left edge
    ]
    wall(b, "Retaining_Verge", verge, 0.64)
    _coping_post(b, "VergeEndPost", 33.25, 209.95, 66.25, base=52.0, half=0.34)
    for i, (a, c) in enumerate(zip(verge, verge[1:])):
        # Terraced walk behind Verge parapet (0.95 m below coping, reaching west retaining toe)
        lip = [
            (x - shift * 0.55, d + shift * 0.88, h - 0.95)
            for (x, d, h), shift in ((a, 0.40), (c, 0.40), (c, 5.2), (a, 5.2))
        ]
        b.loft(
            f"Retaining_WestShelf{i}",
            [(*xy(x, d), 52) for x, d, h in lip],
            [(*xy(x, d), h) for x, d, h in lip],
            MAT_PAVING,
            "Terrain",
        )
    # Shallow landing paving beneath the stair head (Z=64.00)
    sd_box(
        b,
        "Retaining_HeadYard",
        30.75,
        40.22,
        210.42,
        213.67,
        52,
        64,
        MAT_PAVING,
        "Terrain",
    )

    # T5: Multi-level upper bastion platform inside the great bend
    _bend_platform(b)

    # T3: Separate mid-tier (fore_shelf + east spurs) and lower-tier (lower_return)
    # low retaining walls separated by sloping rock benches, with subordinate stone-backed
    # recesses instead of isolated black-slot arches.
    wall(b, "Retaining_ForeMid_", FORE_MID, 0.80, base=46, bands=(-1.45,))
    _shelf_bench(b, "Retaining_ForeMidBench", FORE_MID[1:-1], depth=2.1, drop=0.80, base=46)

    wall(b, "Retaining_LowMid_", LOW_MID, 0.74, base=44, bands=(-1.25,))
    _shelf_bench(b, "Retaining_LowMidBench", LOW_MID[1:-1], depth=1.9, drop=0.75, base=44)

    for i, spur in enumerate(EAST_SPURS):
        wall(b, f"Retaining_Spur{i}_", spur, 0.78, base=44, bands=(-1.35,))
        _shelf_bench(b, f"Retaining_SpurBench{i}_", spur[1:-1], depth=1.9, drop=0.80, base=44)

    # Small battered corner fins & subordinate shallow stone-backed recesses
    for i, (s, d, h, dep, yaw, drop) in enumerate(
        (
            (43.21, 178.50, 64.35, 1.25, -16, 2.8),
            (56.40, 179.45, 65.75, 1.30, -10, 3.1),
            (62.76, 179.55, 64.75, 1.30, -14, 3.0),
            (74.90, 184.05, 64.35, 1.35, -12, 3.0),
            (51.35, 176.00, 60.45, 1.15, -10, 2.8),
        )
    ):
        pier(b, f"ShelfFin{i}", s, d, h, dep, yaw=yaw, drop=drop, embed_back=0.95)

    for i, (s, d, h, w) in enumerate(
        (
            (46.50, 178.65, 63.95, 0.34),
            (53.20, 179.15, 64.80, 0.34),
            (72.00, 183.05, 63.80, 0.34),
            (54.80, 176.60, 60.95, 0.32),
        )
    ):
        _subordinate_niche(b, f"Retaining_Niche{i}_", s, d, h, w=w, tall=1.25)


def apron(b):
    """T3 west fore_shelf and lower_return short walls beside the stair foot (P5_RetainingArcade)."""
    wall(b, "RetainingArcade_ForeWest_", FORE_WEST, 0.78, base=46, group="LowerDescent")
    _shelf_bench(
        b,
        "RetainingArcade_ForeBench",
        FORE_WEST[1:-1],
        depth=1.8,
        drop=0.78,
        base=46,
        group="LowerDescent",
    )
    wall(b, "RetainingArcade_LowWest_", LOW_WEST, 0.72, base=44, group="LowerDescent")
    _shelf_bench(
        b,
        "RetainingArcade_LowBench",
        LOW_WEST[1:-1],
        depth=1.7,
        drop=0.72,
        base=44,
        group="LowerDescent",
    )
    # Small battered corner piers at the west shelf turns (replacing exposed blind arcade)
    for i, (x, y, z) in enumerate((FORE_WEST[2], LOW_WEST[2])):
        sd_box(
            b,
            f"RetainingArcade_Break{i}",
            x - 0.38,
            x + 0.38,
            y - 0.56,
            y + 0.42,
            44.0,
            z + 0.08,
            MAT_RETAINING,
            "LowerDescent",
        )
        sd_box(
            b,
            f"RetainingArcade_BreakCap{i}",
            x - 0.45,
            x + 0.45,
            y - 0.62,
            y + 0.48,
            z + 0.04,
            z + 0.22,
            MAT_TRIM,
            "LowerDescent",
        )
