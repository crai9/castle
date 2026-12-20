"""Upper keep, flanking bastions and spire, using the enhanced winter crop.

Coordinates are in the gallery U/N frame. Keep the existing garden elevation,
gallery junction, rock seats, principal wing ends and terminal spire axis.
"""

import math

from ..upper import block
from ..upper.common import (
    DATUMS,
    GALLERY_ANGLE,
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    ShellBuilder,
    rect_ring,
    point,
)

GROUP = "RightBlock"


def box(b, name, a, c, p, q, z, h, mat=MAT_WALL):
    b.gbox("HighBlock_" + name, a, c, p, q, z, h, mat, GROUP)


def light(b, key, u, n, sill, head, width, count=1):
    """Deep window order, with the heads cut between the individual shafts."""
    a, c = u - width / 2, u + width / 2
    pitch = width / count
    box(
        b,
        key + "Sill",
        a - 0.18,
        c + 0.18,
        n - 0.08,
        n + 0.38,
        sill - 0.14,
        sill + 0.05,
        MAT_TRIM,
    )
    for i in range(count + 1):
        x = a + i * pitch
        w = 0.049 if 0 < i < count else 0.095
        box(
            b,
            key + f"Post{i}",
            x - w,
            x + w,
            n - 0.035,
            n + 0.24,
            sill,
            head - 0.03,
            MAT_TRIM,
        )
    for i in range(count):
        x = a + i * pitch
        spring = head - min(0.74, pitch * 0.7)
        split = key.startswith("Triple")
        if split:
            box(
                b,
                key + f"FanGlass{i}",
                x + 0.045,
                x + pitch - 0.045,
                n - 0.08,
                n + 0.055,
                sill + 1.14,
                head - 0.04,
                MAT_DARK,
            )
        box(
            b,
            key + f"Glass{i}",
            x + 0.045,
            x + pitch - 0.045,
            n - 0.08,
            n + 0.055,
            sill,
            sill + 1.14 if split else head - 0.04,
            MAT_DARK,
        )
        b.pointed_arch_spandrel(
            "HighBlock_" + key + f"Hood{i}",
            x,
            x + pitch,
            n - (0.41 if key.startswith("CragTurret_") else 0.015),
            n + 0.26,
            spring,
            head,
            head + 0.14,
            pitch - 0.16,
            mat=MAT_TRIM,
            group=GROUP,
        )
    if key.startswith(("Triple", "East", "End", "Slot", "Drum")):
        # Project the label past the outer jambs, with short returned stops.
        box(
            b,
            key + "Label",
            a - 0.22,
            c + 0.22,
            n - 0.04,
            n + 0.42,
            head + 0.10,
            head + 0.25,
            MAT_TRIM,
        )
        for j, x in enumerate((a - 0.13, c + 0.13)):
            box(
                b,
                key + f"Stop{j}",
                x - 0.08,
                x + 0.08,
                n,
                n + 0.34,
                head - 0.30,
                head + 0.12,
                MAT_TRIM,
            )
    if count > 1:
        box(
            b, key + "Bar", a, c, n + 0.055, n + 0.17, sill + 1.1, sill + 1.18, MAT_TRIM
        )


def parapet(b, key, a, c, n, h, rise=1.42):
    """The coping throws a continuous shadow over a row of close corbels."""
    box(
        b,
        key + "Lip",
        a - 0.12,
        c + 0.12,
        n - 0.45,
        n + 0.56,
        h - 0.21,
        h + 0.09,
        MAT_TRIM,
    )
    num = max(2, round((c - a) / 0.7))
    for i in range(num):
        u = a + (i + 0.5) * (c - a) / num
        b.loft_chain(
            "HighBlock_" + key + f"Console{i}",
            [
                [
                    (*point(x, y), z)
                    for x, y in (
                        (u - 0.14, n - 0.04),
                        (u + 0.14, n - 0.04),
                        (u + 0.14, q),
                        (u - 0.14, q),
                    )
                ]
                for z, q in ((h - 0.78, n + 0.09), (h - 0.19, n + 0.47))
            ],
            MAT_TRIM,
            GROUP,
        )
    block._battlements(
        b, "HighBlock_" + key + "Par", a, c, n - 0.36, n + 0.29, h, h + rise, 1.53, 0.84
    )


def ring(b, key, centre, profile, sides=16, mat=MAT_WALL):
    b.profile_tower(
        key,
        *centre,
        [(z, r, r) for z, r in profile],
        sides,
        GALLERY_ANGLE,
        mat=mat,
        group=GROUP,
    )


def _keep_face(b, key, a, c, n, h, columns):
    """Return the outer leaf into each opening, leaving 225 mm to glass."""
    back = n - 0.28
    box(b, key + "Core", a, c, 18, back, 54, h)
    edge = a
    for name, u, width, count, offset, top in columns:
        left, right = u - width / 2, u + width / 2
        box(b, name + "Pier", edge, left, back, n, 54, h)
        edge = right
        base = 54
        for j, z in enumerate((99.57, 103.65)):
            sill, head = z + offset, z + top
            box(b, f"{name}{j}Apron", left, right, back, n, base, sill)
            light(b, f"{name}{j}", u, back, sill, head, width, count)
            base = head + 0.12
        box(b, name + "Crown", left, right, back, n, base, h)
    box(b, key + "Quoin", edge, c, back, n, 54, h)


def _keep(b):
    # Enhanced crop. Paired triple lancets at (526,410) and (526,474). The shallow towers
    # and central projecting pavilion conceal most of the intermediate wall.
    old = ShellBuilder()
    block._build_main_block(old)
    for name, (v, f) in old.parts.items():
        if "_SW_" in name or "_BandSW" in name:
            b.solid(name, v, f, old.materials[name], GROUP)
    windows = {
        0: (
            ("West", -32.41, 0.47, 1, 0.23, 2.55),
            ("Triple", -30.32, 1.83, 3, 0, 2.70),
        ),
        3: (("East", -44.72, 1.04, 2, 0.1, 2.49),),
        5: (("End", -50.55, 0.73, 1, 0.35, 2.28),),
    }
    for i, (a, c, n, h) in enumerate(
        (
            (-34.2, -26, 30.2, 108.25),
            (-38.4, -34.2, 28.4, 108.10),
            (-42.6, -38.4, 30.4, 108.03),
            (-45.6, -42.6, 28.6, 107.9),
            (-49.4, -45.6, 25.65, 107.6),
            (-51.6, -49.4, 29.8, 107.6),
        )
    ):
        key = f"Bay{i}_"
        if i in windows:
            _keep_face(b, key, a, c, n, h, windows[i])
        else:
            box(b, key + "Core", a, c, 18, n, 54, h)
        box(
            b,
            key + "Deck",
            a + 0.11,
            c - 0.11,
            18.14,
            n - 0.12,
            h - 0.03,
            h + 0.08,
            MAT_SLATE,
        )
        box(b, key + "String", a, c, n - 0.03, n + 0.12, 102.38, 102.56, MAT_TRIM)
        block._battlements(
            b,
            "HighBlock_" + key + "Back",
            a,
            c,
            17.94,
            18.6,
            h,
            h + (1.24, 1.72, 1.72, 1.12, 1.12, 1.56)[i],
        )
        parapet(b, key, a, c, n, h, (1.73, 1.22, 1.42, 1.18, 1.22, 1.52)[i])
    # Keep the roof between the walkways, with 1.56 m clear of the rear caps.
    b.hip_roof(
        "HighBlock_InnerRoof",
        *point(-36.8, 22.95),
        16.8,
        5.5,
        107.74,
        110.52,
        angle=GALLERY_ANGLE,
        group=GROUP,
    )
    for i, z in enumerate([99.57, 103.65]):
        light(b, f"Slot{i}", -37.28, 28.4, z + 0.2, z + 2.47, 0.53)
    # Narrow domed bartizan behind the join with the gallery.
    u, n = -27.54, 30.42
    centre = point(u, n)
    ring(
        b,
        "HighBlock_Watch",
        centre,
        [
            (94.52, 1.16),
            (95.2, 1.16),
            (96.14, 0.89),
            (107.5, 0.89),
            (108.1, 1.26),
            (110.96, 1.26),
        ],
    )
    ring(
        b,
        "HighBlock_WatchBand",
        centre,
        [(107.69, 1.04), (108, 1.40), (108.16, 1.40)],
        mat=MAT_TRIM,
    )
    light(b, "WatchSlit", u, n + 0.89, 99.6, 101.21, 0.44)
    ring(
        b,
        "HighBlock_DomeRim",
        centre,
        [(110.76, 1.3), (110.99, 1.47), (111.15, 1.47)],
        mat=MAT_TRIM,
    )
    ring(
        b,
        "HighBlock_Dome",
        centre,
        [
            (111.12, 1.31),
            (111.53, 1.20),
            (111.86, 0.93),
            (112.14, 0.48),
            (112.21, 0.11),
        ],
        mat=MAT_SLATE,
    )
    ring(
        b,
        "HighBlock_DomeTip",
        centre,
        [
            (112.15, 0.12),
            (112.34, 0.08),
            (112.41, 0.15),
            (112.52, 0.12),
            (112.59, 0.025),
        ],
        12,
        MAT_DARK,
    )
    ring(
        b,
        "HighBlock_DomeSkirt",
        centre,
        [
            (111.14, 1.4),
            (111.25, 1.35),
            (111.31, 1.21),
        ],
        24,
        MAT_SLATE,
    )
    light(b, "Watch", -27.54, 31.66, 109.36, 110.51, 0.55)

    # Shallow drum below the flag. Top merlons align with the two banks
    # of flues to either side. Lower stages butt against the terrace.
    u, n = -34.94, 30.24
    centre = point(u, n)
    ring(
        b,
        "HighBlock_Drum",
        centre,
        [
            (54, 2.45),
            (96, 2.45),
            (97, 2.07),
            (108.38, 2.07),
            (108.7, 2.26),
            (110.68, 2.26),
        ],
    )
    for i, z in enumerate([96.53, 104.4, 108.42, 110.51]):
        ring(
            b,
            "HighBlock_DrumBand" + str(i),
            centre,
            [(z, 2.12), (z + 0.13, 2.38), (z + 0.27, 2.38)],
            mat=MAT_TRIM,
        )
    for i in range(9):
        t = math.tau * i / 9
        b.box(
            f"HighBlock_DrumMer{i}",
            *point(u + 1.98 * math.cos(t), n + 1.98 * math.sin(t)),
            0.64,
            0.86,
            110.76,
            111.34,
            GALLERY_ANGLE + math.degrees(t),
            MAT_WALL,
            GROUP,
        )
    for i, z in enumerate([99.1, 104.91, 109.15]):
        light(
            b,
            f"Drum{i}",
            u,
            n + (2.26 if i == 2 else 2.07),
            z,
            z + (1.01 if i == 2 else 1.57),
            0.51,
        )
    ring(
        b,
        "HighBlock_Mast",
        centre,
        [
            (110.51, 0.19),
            (111.42, 0.14),
            (111.53, 0.08),
            (114.48, 0.055),
            (114.51, 0.11),
            (114.65, 0.11),
            (114.68, 0.052),
            (115.04, 0.05),
            (115.12, 0.14),
            (115.26, 0.035),
        ],
        12,
        MAT_DARK,
    )
    ring(
        b,
        "HighBlock_MastFoot",
        centre,
        [
            (110.71, 0.48),
            (110.96, 0.44),
            (111.16, 0.18),
        ],
        8,
        MAT_TRIM,
    )
    # The merlons along the side returns remain low at the tower notch.
    for j, (u, n) in enumerate(((-26.0, 29.98), (-51.6, 29.62))):
        box(b, f"Return{j}", u - 0.29, u + 0.29, 18, n, 107.4, 108.71)
        for k in range(7):
            m = 18.9 + k * 1.54
            box(
                b,
                f"ReturnCrenel{j}_{k}",
                u - 0.32,
                u + 0.32,
                m - 0.44,
                m + 0.44,
                108.63,
                109.36,
            )
    # Clustered chimney pots along the back of the roof. The original
    # black marks are only a few pixels high, so flue counts are inferred.
    for i, (u, w, h) in enumerate(
        [(-30.82, 1.92, 111.64), (-40.61, 4.16, 112.08), (-45.98, 2.13, 111.26)]
    ):
        k = f"Chimney{i}"
        box(b, k, u - w / 2, u + w / 2, 21.5, 23.4, 107, h)
        box(
            b,
            k + "Cap",
            u - w / 2 - 0.13,
            u + w / 2 + 0.13,
            21.38,
            23.52,
            h - 0.15,
            h + 0.07,
            MAT_TRIM,
        )
        belt = h - (0.76, 1.12, 0.58)[i]
        box(
            b,
            k + "Course",
            u - w / 2 - 0.08,
            u + w / 2 + 0.08,
            21.43,
            23.47,
            belt,
            belt + 0.18,
            MAT_TRIM,
        )
        banks = ((-0.44, 0.26), (-1.54, -0.91, 0.10, 1.07, 1.66), (-0.32, 0.39))
        for j, offset in enumerate(banks[i]):
            x = u + offset
            lip = h + (0.46, 0.32, 0.55, 0.41)[(i + j) % 4]
            # Fold the inner rim back down to a recessed soot-dark throat.
            ring(
                b,
                "HighBlock_" + k + f"Pot{j}",
                point(x, 22.8),
                [
                    (h, 0.21),
                    (lip - 0.13, 0.17),
                    (lip - 0.09, 0.22),
                    (lip, 0.22),
                    (lip, 0.14),
                    (h + 0.09, 0.13),
                ],
                12,
                MAT_DARK,
            )


def _bastion(b):
    # Faceted front with canted side lights, winter x4740..4890.
    u, n = -40.64, 30.1
    centre = point(u, n)
    b.rect_profile_tower(
        "HighBlock_Pavilion",
        *centre,
        [(54, 6.54, 7.72), (96, 6.54, 7.72), (108, 6.54, 7.72)],
        GALLERY_ANGLE,
        chamfer=1.72,
        mat=MAT_WALL,
        group=GROUP,
    )
    for i, z in enumerate([96.2, 103.61, 107.93]):
        b.rect_profile_tower(
            f"HighBlock_PavilionBand{i}",
            *centre,
            [(z, 6.61, 7.79), (z + 0.14, 6.99, 8.17), (z + 0.29, 6.99, 8.17)],
            GALLERY_ANGLE,
            chamfer=1.78,
            mat=MAT_TRIM,
            group=GROUP,
        )
    light(b, "Pavilion", u, n + 3.86, 99.47, 102.15, 1.04)
    parapet(b, "Pavilion", u - 1.64, u + 1.64, n + 3.86, 108.24)
    for i, sign in enumerate([-1, 1]):
        x = u + sign * 2.41
        y = n + 3
        for j, z in enumerate((98.06, 101.28, 104.55)):
            b.box(
                f"HighBlock_Return{i}_{j}",
                *point(x, y),
                0.74,
                0.18,
                z,
                z + 1.96,
                GALLERY_ANGLE - 45 * sign,
                MAT_DARK,
                GROUP,
            )
            b.box(
                f"HighBlock_ReturnSill{i}_{j}",
                *point(x, y),
                1,
                0.44,
                z - 0.12,
                z + 0.05,
                GALLERY_ANGLE - 45 * sign,
                MAT_TRIM,
                GROUP,
            )
        b.box(
            f"HighBlock_Rake{i}",
            *point(x, y),
            2.66,
            0.78,
            108.05,
            109.07,
            GALLERY_ANGLE - 45 * sign,
            MAT_WALL,
            GROUP,
        )
        b.box(
            f"HighBlock_Merlon{i}",
            *point(x, y),
            1.1,
            0.84,
            109.04,
            109.72,
            GALLERY_ANGLE - 45 * sign,
            MAT_TRIM,
            GROUP,
        )


def _needle(b):
    # The lower drum can now be read down to the terrace. Its six
    # horizontal courses carry through the stepped notch in the parapet.
    u, n = DATUMS["needle_u"], DATUMS["needle_n"]
    centre = point(u, n)
    ring(
        b,
        "HighNeedle_Shaft",
        centre,
        [(64, 2.28), (101.3, 2.28), (108.4, 2.17), (116.94, 2.08)],
        20,
    )
    for j, z in enumerate((97.56, 101.45, 105.16, 109.15, 112.78, 116.79)):
        r = 2.27 - j * 0.033
        ring(
            b,
            f"HighNeedle_Course{j}",
            centre,
            [(z - 0.12, r), (z, r + 0.16), (z + 0.12, r + 0.16)],
            20,
            MAT_TRIM,
        )
        for i in range(8):
            angle = math.tau * (i + 0.5) / 8
            deg = GALLERY_ANGLE + math.degrees(angle)
            ca, sa = math.cos(angle), math.sin(angle)
            ta_x, ta_y = -sa, ca
            # Set loop recessed behind slim jambs/sill/lintel flush with the course band (120 mm reveal).
            b.box(
                f"HighNeedle_Loop{j}_{i}",
                *point(u + (r - 0.04) * ca, n + (r - 0.04) * sa),
                0.16,
                0.24,
                z - 1.95,
                z - 1.21,
                deg,
                MAT_DARK,
                GROUP,
            )
            r_fr = r + 0.06
            b.box(
                f"HighNeedle_LoopSill{j}_{i}",
                *point(u + r_fr * ca, n + r_fr * sa),
                0.20,
                0.38,
                z - 2.04,
                z - 1.94,
                deg,
                MAT_TRIM,
                GROUP,
            )
            b.box(
                f"HighNeedle_LoopHead{j}_{i}",
                *point(u + r_fr * ca, n + r_fr * sa),
                0.20,
                0.38,
                z - 1.22,
                z - 1.12,
                deg,
                MAT_TRIM,
                GROUP,
            )
            for sgn, tg in ((-1, "L"), (1, "R")):
                off_t = sgn * 0.155
                b.box(
                    f"HighNeedle_LoopJamb{tg}{j}_{i}",
                    *point(u + r_fr * ca + off_t * ta_x, n + r_fr * sa + off_t * ta_y),
                    0.20,
                    0.075,
                    z - 1.95,
                    z - 1.21,
                    deg,
                    MAT_TRIM,
                    GROUP,
                )
    ring(
        b,
        "HighNeedle_Balcony",
        centre,
        [
            (116.88, 2.08),
            (117.28, 2.34),
            (117.64, 2.46),
            (118.04, 2.46),
            (118.62, 2.39),
        ],
        20,
    )
    ring(b, "HighNeedle_Coping", centre, [(117.51, 2.6), (117.71, 2.6)], 20, MAT_TRIM)
    ring(
        b,
        "HighNeedle_Lip",
        centre,
        [(118.47, 2.4), (118.55, 2.49), (118.65, 2.49)],
        20,
        MAT_TRIM,
    )
    for i in range(16):
        angle = math.tau * i / 16

        def at(r):
            return point(u + r * math.cos(angle), n + r * math.sin(angle))

        yaw = GALLERY_ANGLE + math.degrees(angle)
        b.box(
            f"HighNeedle_Bracket{i}",
            *at(2.2),
            0.58,
            0.29,
            116.91,
            117.55,
            yaw,
            MAT_TRIM,
            GROUP,
        )
        if i % 2 == 0:
            b.box(
                f"HighNeedle_Head{i}",
                *at(2.25),
                0.5,
                0.87,
                118.55,
                118.99,
                yaw,
                MAT_WALL,
                GROUP,
            )
            b.box(
                f"HighNeedle_HeadLip{i}",
                *at(2.25),
                0.62,
                0.95,
                118.96,
                119.12,
                yaw,
                MAT_TRIM,
                GROUP,
            )
    # Small projecting rod to the left of the spire, visible from A.
    ring(
        b,
        "HighNeedle_Rod",
        point(u + 1.93, n + 0.93),
        [(118.15, 0.078), (121.19, 0.055), (121.28, 0.14), (121.42, 0.06)],
        8,
        MAT_DARK,
    )
    # Narrower slate cone runs all the way down to the balcony, interrupted
    # by a single course of small gabled lights at native winter v=295.
    ring(
        b,
        "HighNeedle_Skirt",
        centre,
        [(118.57, 1.78), (119.6, 1.63), (122.57, 1.24)],
        16,
        MAT_SLATE,
    )
    ring(b, "HighNeedle_Hoop", centre, [(119.86, 1.66), (119.97, 1.66)], 16, MAT_TRIM)
    b.pyramid(
        "HighNeedleCap",
        *centre,
        1.24,
        1.24,
        122.56,
        130.55,
        sides=16,
        yaw_deg=GALLERY_ANGLE,
        mat=MAT_SLATE,
        group=GROUP,
    )
    # Eight raised slate seams track alternate hips up to the last half metre.
    for i in range(8):
        t = math.pi * i / 4
        seams = []
        for z, r, width in (
            (118.6, 1.78, 0.075),
            (119.6, 1.63, 0.065),
            (122.56, 1.24, 0.055),
            (130.05, 0.078, 0.022),
        ):
            pos = point(u + r * math.cos(t), n + r * math.sin(t))
            seams.append(
                [(*p, z) for p in rect_ring(*pos, width, width, GALLERY_ANGLE + 45 * i)]
            )
        b.loft_chain(f"HighNeedle_Seam{i}", seams, MAT_SLATE, GROUP)
    for i, (z, r) in enumerate(((120.32, 1.56), (121.57, 1.4), (122.55, 1.27))):
        ring(
            b,
            f"HighNeedle_Fillet{i}",
            centre,
            [(z - 0.09, r - 0.05), (z, r + 0.035), (z + 0.065, r + 0.035)],
            16,
            MAT_TRIM,
        )
    for i in range(5):
        t = math.tau * i / 5 + 0.30
        yaw = GALLERY_ANGLE + math.degrees(t)
        for suffix, r, w, d, z, h, mat in (
            ("Wall", 1.26, 0.39, 0.54, 121.77, 122.95, MAT_WALL),
            ("Sill", 1.38, 0.45, 0.62, 121.87, 122.01, MAT_TRIM),
            ("Light", 1.46, 0.06, 0.30, 122.0, 122.91, MAT_DARK),
        ):
            b.box(
                f"HighNeedle_{suffix}{i}",
                *point(u + r * math.cos(t), n + r * math.sin(t)),
                w,
                d,
                z,
                h,
                yaw,
                mat,
                GROUP,
            )
        for side in (-1, 1):
            x = 1.49 * math.cos(t) - side * 0.204 * math.sin(t)
            y = 1.49 * math.sin(t) + side * 0.204 * math.cos(t)
            b.box(
                f"HighNeedle_Jamb{i}_{side}",
                *point(u + x, n + y),
                0.19,
                0.11,
                121.99,
                122.95,
                yaw,
                MAT_TRIM,
                GROUP,
            )
        b.gable(
            f"HighNeedle_Gable{i}",
            *point(u + 1.31 * math.cos(t), n + 1.31 * math.sin(t)),
            0.89,
            0.81,
            122.91,
            123.36,
            yaw,
            MAT_SLATE,
            GROUP,
        )


def _outshot(b):
    # The cropped east edge shows two arches beneath a flat parapet.
    old = ShellBuilder()
    block._build_lower_right_outshot(old)
    for name, (v, f) in old.parts.items():
        if name.startswith("HighBlock_Outshot_") and not name.endswith("_Roof"):
            # Keep these tall bays blind. The core forms their recessed back.
            mat = (
                MAT_WALL
                if name.startswith("HighBlock_Outshot_Dark")
                else old.materials[name]
            )
            b.solid(name, v, f, mat, GROUP)
    block._battlements(
        b,
        "HighBlock_Outshot_Bridge",
        -59.2,
        -51.6,
        29.14,
        29.81,
        91.64,
        92.91,
        pitch=1.2,
        width=0.58,
    )
    for i in range(4):
        u = -59.2 + i * (7.6 / 3)
        box(b, f"Outshot_Pier{i}", u - 0.24, u + 0.24, 29.7, 30.23, 58, 91.2)
        box(
            b,
            f"Outshot_Impost{i}",
            u - 0.31,
            u + 0.31,
            29.56,
            30.31,
            87.99,
            88.25,
            MAT_TRIM,
        )
    for i in range(3):
        u = -59.2 + (i + 0.5) * (7.6 / 3)
        box(
            b,
            f"Outshot_Sill{i}",
            u - 0.88,
            u + 0.88,
            28.86,
            29.86,
            79.07,
            79.34,
            MAT_TRIM,
        )
        light(b, f"Outshot_Rear{i}", u, 29.0, 81.3, 87.6, 0.52)
    # Low belvedere and lateral stack at crop x954, y531. Keep its footprint
    # and splay the cornice over the ledge.
    key = "HighBlock_CragTurret_"
    centre = point(-61.85, 24.3)
    b.rect_profile_tower(
        key + "Body",
        *centre,
        [(46, 5.3, 6.6), (87.52, 5.3, 6.6), (88.23, 5.86, 7.16), (91.3, 5.86, 7.16)],
        GALLERY_ANGLE,
        chamfer=0.72,
        mat=MAT_WALL,
        group=GROUP,
    )
    for i, z in enumerate((84.53, 88.1, 91.18)):
        b.rect_profile_tower(
            key + f"Band{i}",
            *centre,
            [(z, 5.98, 7.4), (z + 0.22, 6.2, 7.62)],
            GALLERY_ANGLE,
            chamfer=0.8,
            mat=MAT_TRIM,
            group=GROUP,
        )
    for i, u in enumerate([-63.31, -61.94, -60.57]):
        light(b, "CragTurret_Window" + str(i), u, 27.86, 88.61, 90.74, 0.56)
    b.hip_roof(
        key + "Roof",
        *centre,
        6.36,
        7.79,
        91.34,
        94.26,
        2.24,
        2.96,
        GALLERY_ANGLE,
        MAT_SLATE,
        GROUP,
    )
    for i, u in enumerate((-63.86, -62.4, -60.88, -59.65)):
        box(b, f"CragTurret_Dormer{i}", u - 0.34, u + 0.34, 26.78, 27.75, 91.41, 92.13)
        b.gable(
            key + f"DormerCap{i}",
            *point(u, 27.17),
            1.5,
            1.1,
            92.11,
            92.83,
            GALLERY_ANGLE + 90,
            MAT_SLATE,
            GROUP,
        )
        box(
            b,
            f"CragTurret_Light{i}",
            u - 0.16,
            u + 0.16,
            27.69,
            27.85,
            91.53,
            92.05,
            MAT_DARK,
        )
    # Return wall and low, stepped battlement around the stack at crop x955.
    box(b, "CragTurret_Court", -64.5, -59.12, 27.32, 29.02, 49, 82.8)
    box(b, "CragTurret_CourtCap", -64.6, -59.02, 27.26, 29.14, 82.69, 83.02, MAT_TRIM)
    block._battlements(
        b, key + "LowPar", -64.5, -59.12, 28.44, 29.02, 82.9, 84.11, 1.51, 0.93
    )
    for i, u in enumerate((-63.47, -61.85, -60.23)):
        box(
            b,
            f"CragTurret_Slit{i}",
            u - 0.1,
            u + 0.1,
            27.44,
            27.67,
            85.15,
            86.8,
            MAT_DARK,
        )
        box(b, f"CragTurret_SlitSill{i}", u - 0.20, u + 0.20, 27.48, 27.82, 85.02, 85.16, MAT_TRIM)
        box(b, f"CragTurret_SlitHead{i}", u - 0.20, u + 0.20, 27.48, 27.82, 86.79, 86.94, MAT_TRIM)
        for sgn, tg in ((-1, "L"), (1, "R")):
            ux = u + sgn * 0.145
            box(b, f"CragTurret_SlitJamb{tg}{i}", ux - 0.055, ux + 0.055, 27.48, 27.80, 85.15, 86.80, MAT_TRIM)
    for i in range(8):
        u = -64.08 + i * 0.62
        box(
            b,
            f"CragTurret_Bracket{i}",
            u - 0.12,
            u + 0.12,
            27.43,
            28.02,
            87.64,
            88.14,
            MAT_TRIM,
        )
    box(b, "CragTurret_Chimney", -61.04, -59.92, 26.22, 27.46, 91.19, 94.95)
    ring(
        b,
        key + "Pot",
        point(-60.48, 26.84),
        [(95.09, 0.36), (95.47, 0.30), (95.56, 0.35), (95.70, 0.35)],
        8,
        MAT_TRIM,
    )
    box(b, "CragTurret_ChimneyCap", -61.18, -59.78, 26.08, 27.6, 94.87, 95.18, MAT_TRIM)


def build(b):
    _keep(b)
    _bastion(b)
    _needle(b)
    _outshot(b)
