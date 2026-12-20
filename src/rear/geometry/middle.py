"""Rear study, middle pitches. Coordinates are metres in the rear A plan.

The roof overlaps constrain *order* only. Keep the measured seven-bay face
and the spire in the narrow slot ahead of the garden. Fit the other roofs
on receding terraces. All picks below are local 6356 by 3256 winter pixels.
"""

from contextlib import contextmanager

import numpy as np

from ..mass import hit, xy
from ..approach import middle_roofs
from ..approach.common import (
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    P4_DATUMS,
    ShellBuilder,
    VIEW_ANGLE,
    sd_box,
    sd_chimney,
    sd_crow_stepped_gable,
    sd_dormer,
    sd_pointed_arch_spandrel,
    sd_gable,
    sd_hip_roof,
)

GROUP = "MiddleRoofs"


@contextmanager
def _turned(b, s, d, angle):
    """Lay out a return in its own frame, then seat it about its front gable."""
    local = ShellBuilder()
    yield local
    origin = xy(s, d)
    c, t = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    for name, (vertices, faces) in local.parts.items():
        vertices[:, :2] = origin + (vertices[:, :2] - origin) @ [[c, t], [-t, c]]
        b.solid(name, vertices, faces, local.materials[name], local.groups[name])


def _block(b, name, s0, s1, d0, d1, bottom, top, mat=MAT_WALL):
    sd_box(b, name, s0, s1, d0, d1, bottom, top, mat, GROUP)


def _lights(b, name, centres, d, sill, head, width=1.1):
    for i, s in enumerate(centres):
        key = f"{name}_{i}"
        a, c = s - width / 2, s + width / 2
        _block(b, key, a, c, d - 0.055, d + 0.1, sill, head, MAT_DARK)
        _block(
            b,
            key + "_Sill",
            a - 0.14,
            c + 0.14,
            d - 0.2,
            d + 0.1,
            sill - 0.16,
            sill,
            MAT_TRIM,
        )
        # Recess the glazing behind a projecting arch and slender jambs.
        if width >= 1:
            rise = min(1.06, width * 0.64)
            spring = head - rise
            sd_pointed_arch_spandrel(
                b,
                key + "_Hood",
                a - 0.18,
                c + 0.18,
                d - 0.25,
                d + 0.06,
                spring,
                head - 0.04,
                head + 0.16,
                width,
                mat=MAT_TRIM,
                group=GROUP,
            )
            for j, x in enumerate((a - 0.09, c + 0.09)):
                _block(
                    b,
                    key + f"_Reveal{j}",
                    x - 0.09,
                    x + 0.09,
                    d - 0.25,
                    d + 0.06,
                    sill,
                    spring,
                    MAT_TRIM,
                )
        else:
            # Narrow slits and lights (< 1 m) need real side jambs and a projecting
            # lintel so grazing rays see stone -> reveal -> recessed backing (>=165 mm).
            _block(
                b,
                key + "_Head",
                a - 0.14,
                c + 0.14,
                d - 0.24,
                d + 0.06,
                head - 0.01,
                head + 0.14,
                MAT_TRIM,
            )
            for j, x in enumerate((a - 0.06, c + 0.06)):
                _block(
                    b,
                    key + f"_Reveal{j}",
                    x - 0.06,
                    x + 0.06,
                    d - 0.22,
                    d + 0.06,
                    sill,
                    head,
                    MAT_TRIM,
                )
        if width > 1.3:
            _block(
                b,
                key + "_Bar",
                s - 0.065,
                s + 0.065,
                d - 0.13,
                d,
                sill,
                head - width * 0.32,
                MAT_TRIM,
            )


def _stack(b, name, s, d, w, depth, bottom, top, *, pots=0):
    """Retain the measured top. The paired flues and neck courses are inferred."""
    cap = top - (0.48 if pots else 0)
    sd_chimney(b, name, s, d, w, depth, bottom, cap, group=GROUP)
    _block(
        b,
        name + "_Neck",
        s - w / 2 - 0.08,
        s + w / 2 + 0.08,
        d - depth / 2 - 0.09,
        d + depth / 2 + 0.09,
        cap - 0.63,
        cap - 0.48,
        MAT_TRIM,
    )
    for i in range(pots):
        x = s + (i - (pots - 1) / 2) * w / pots
        r = min(0.29, 0.35 * w / pots)
        b.profile_tower(
            name + f"_Pot{i}",
            *xy(x, d),
            [
                (cap - 0.05, r, r),
                (top - 0.12, r * 0.83, r * 0.83),
                (top - 0.1, r, r),
                (top, r, r),
            ],
            sides=8,
            yaw_deg=VIEW_ANGLE,
            mat=MAT_WALL,
            group=GROUP,
        )


def _range(b, name, a, c, front, back, eave, ridge, *, cross=False, steps=0):
    """Solid body with a pitched cap and either one front or two end skews."""
    _block(b, name + "_Body", a, c, front, back, 43 if front < 219 else 52, eave)
    _block(
        b,
        name + "_Eave",
        a - 0.16,
        c + 0.16,
        front - 0.2,
        back + 0.15,
        eave - 0.27,
        eave + 0.04,
        MAT_TRIM,
    )
    sd_gable(
        b,
        name + "Roof",
        a - 0.1,
        c + 0.1,
        front - 0.12,
        back + 0.1,
        eave,
        ridge,
        cross=cross,
        group=GROUP,
    )
    if not cross:
        _block(
            b,
            name + "_Ridge",
            a,
            c,
            (front + back) / 2 - 0.15,
            (front + back) / 2 + 0.15,
            ridge - 0.23,
            ridge + 0.09,
            MAT_TRIM,
        )
        _block(
            b,
            name + "_Drip",
            a - 0.18,
            c + 0.18,
            front - 0.32,
            front + 0.12,
            eave - 0.17,
            eave - 0.05,
            MAT_TRIM,
        )
    else:
        _block(
            b,
            name + "_Ridge",
            (a + c) / 2 - 0.15,
            (a + c) / 2 + 0.15,
            front,
            back,
            ridge - 0.23,
            ridge + 0.09,
            MAT_TRIM,
        )
    if not steps:
        return
    ends = (
        [(a, c, front - 0.22, front + 0.36)]
        if cross
        else [(a - 0.13, a + 0.38, front, back), (c - 0.38, c + 0.13, front, back)]
    )
    for k, span in enumerate(ends):
        sd_crow_stepped_gable(
            b,
            f"{name}_Skew{k}",
            *span,
            eave,
            ridge,
            steps=steps,
            cross=cross,
            parapet_extra=0.27,
            finial_h=0.35,
            group=GROUP,
        )


def _dormers(b, name, centres, d, z, size=1.0):
    for i, s in enumerate(centres):
        # Winter has narrow peaked openings, with projecting dark rakes on
        # the upper pair (2750,900), (2835,900) and on the low triple.
        key = f"{name}_Dormer{i}"
        half = (0.95 if name.startswith("BackRoof") else 1.075) * size
        spring, peak = z + 1.35 * size, z + 2.82 * size
        sd_dormer(
            b,
            key,
            s,
            d - 0.24,
            d + 3.05,
            2 * half,
            z - 0.48,
            spring,
            peak,
            group=GROUP,
        )
        # Bed the pointed head against the stone pediment. Give
        # each half of the slate hood a real underside and an overhang.
        sd_gable(
            b,
            key + "_Tympanum",
            s - half + 0.37,
            s + half - 0.37,
            d - 0.34,
            d - 0.16,
            spring - 0.02,
            peak - 0.46,
            cross=True,
            mat=MAT_DARK,
            group=GROUP,
        )
        _block(
            b,
            key + "_Lintel",
            s - half - 0.04,
            s + half + 0.04,
            d - 0.33,
            d + 0.16,
            spring - 0.17,
            spring + 0.015,
            MAT_TRIM,
        )
        for side in (-1, 1):
            x = s + side * (half + 0.22)
            rim = np.array(
                [
                    (*xy(s, d - 0.54), peak - 0.12),
                    (*xy(x, d - 0.54), spring - 0.2),
                    (*xy(x, d - 0.54), spring + 0.02),
                    (*xy(s, d - 0.54), peak + 0.1),
                ]
            )
            b.loft(
                key + f"_Rake{side}",
                rim,
                rim + [*(xy(0, 1.3) - xy(0, 0)), 0],
                MAT_SLATE,
                GROUP,
            )
        if name in ("Step", "Cross_ForeBay"):
            _block(
                b,
                key + "_Mullion",
                s - 0.055,
                s + 0.055,
                d - 0.16,
                d + 0.03,
                z - 0.27,
                spring,
                MAT_TRIM,
            )
            _block(
                b,
                key + "_Transom",
                s - half + 0.36,
                s + half - 0.36,
                d - 0.14,
                d + 0.04,
                spring - 0.54,
                spring - 0.44,
                MAT_TRIM,
            )


def _apron(b, name, a, c, start, end):
    """Folded lead over a sloping joint, specified by two (depth, height) beds."""

    def fold(d, z):
        return [
            (*xy(s, d), z + h)
            for s, h in ((a, -0.04), (c, -0.04), (c, 0.065), (a, 0.065))
        ]

    b.loft("BackRoof_Lead" + name, fold(*start), fold(*end), MAT_SLATE, GROUP)


def _west_return(b):
    # The eave projects to (1940,936). A short pitch dies against the
    # steeper deck where their planes intersect. Return the skew at the stack.
    _block(b, "BackRoof_WestAttic", -66, -58.5, 235.56, 238.7, 91.7, 95.05)
    sd_gable(
        b, "BackRoof_WestPitch", -66.08, -58.47, 235.46, 242, 95.02, 98.16, group=GROUP
    )
    sd_crow_stepped_gable(
        b,
        "BackRoof_WestSkew",
        -59.33,
        -58.81,
        235.47,
        242,
        95.05,
        98.03,
        steps=6,
        parapet_extra=0.14,
        finial_h=0.12,
        group=GROUP,
    )
    _block(
        b, "BackRoof_WestDrip", -66.12, -58.4, 235.38, 235.78, 94.82, 95.08, MAT_TRIM
    )
    _apron(b, "West", -58.86, -58.39, (235.46, 95.02), (238.73, 98.16))
    # The low back slope descends to meet the main pitch in a lead valley.
    slope = 6.4 / (240.04 - 235.78)
    fall = 3.14 / 3.27
    joint = (98.16 - 93.15 + slope * 235.78 + fall * 238.73) / (slope + fall)
    z = 93.15 + slope * (joint - 235.78)
    _apron(b, "Valley", -66.09, -58.45, (joint - 0.25, z + 0.25 * fall), (joint, z))
    _apron(b, "Upstand", -66.09, -58.45, (joint, z), (joint + 0.24, z + 0.24 * slope))
    _stack(b, "BackRoof_WestStack", -60.35, 237.96, 1.62, 1.14, 95.2, 101.65, pots=2)

    # Winter x 1890–1995. The lawn limits the crown height and depth.
    # A parapeted stair head rises directly out of the west attic.
    a, c = -61.12, -56.53
    front, rear = 239.02, 240.25
    _block(b, "BackRoof_Head", a, c, front, rear, 93.1, 100.21)
    _block(
        b,
        "BackRoof_HeadBand",
        a - 0.15,
        c + 0.15,
        front - 0.13,
        rear + 0.13,
        99.92,
        100.28,
        MAT_TRIM,
    )
    for i, s in enumerate(np.linspace(a + 0.38, c - 0.38, 4)):
        _block(
            b,
            f"BackRoof_Battlement{i}",
            s - 0.38,
            s + 0.38,
            front,
            rear,
            100.25,
            101.27,
        )
        _block(
            b,
            f"BackRoof_BattlementCap{i}",
            s - 0.43,
            s + 0.43,
            front - 0.06,
            rear + 0.06,
            101.20,
            101.39,
            MAT_TRIM,
        )
    _lights(b, "BackRoof_Slit", [-59.7, -57.3], front, 98.62, 99.82, 0.42)


def _roof_lantern(b):
    # Narrow open lantern aligned with winter x 2057. Keep the shaft
    # behind the paired dormers. Its depth and octagonal cap are inferred.
    centre = xy(-53.51, 240.04)
    for name, stages, mat in (
        ("Seat", [(94, 0.78), (99.5, 0.78), (99.66, 0.94), (99.77, 0.94)], MAT_WALL),
        ("Curb", [(100.78, 0.82), (100.92, 0.92), (101.06, 0.92)], MAT_TRIM),
        (
            "Cap",
            [(101.02, 0.96), (101.25, 0.64), (101.83, 0.12), (102.25, 0.06)],
            MAT_SLATE,
        ),
    ):
        b.profile_tower(
            "BackRoof_Lantern" + name,
            *centre,
            [(z, r, r) for z, r in stages],
            sides=8,
            yaw_deg=VIEW_ANGLE,
            mat=mat,
            group=GROUP,
        )
    for i in range(8):
        angle = i * np.pi / 4
        point = centre + 0.68 * np.array([np.cos(angle), np.sin(angle)])
        b.profile_tower(
            f"BackRoof_LanternPost{i}",
            *point,
            [(99.5, 0.14, 0.14), (100.74, 0.115, 0.115), (100.94, 0.18, 0.18)],
            sides=8,
            mat=MAT_TRIM,
            group=GROUP,
        )


def _service_door(b, key, s, d):
    """Closed oak leaf in a projecting stone surround on the grass datum."""
    _block(
        b,
        key + "_Threshold",
        s - 0.95,
        s + 0.95,
        d - 0.39,
        d + 0.04,
        63.91,
        64.10,
        MAT_TRIM,
    )
    _block(
        b, key + "_Oak", s - 0.68, s + 0.68, d - 0.055, d + 0.04, 64.10, 66.94, MAT_DARK
    )
    for j, x in enumerate((s - 0.79, s + 0.79)):
        _block(
            b,
            key + f"_Jamb{j}",
            x - 0.11,
            x + 0.11,
            d - 0.29,
            d + 0.06,
            64.10,
            66.18,
            MAT_TRIM,
        )
        _block(
            b,
            key + f"_Stop{j}",
            x - 0.14,
            x + 0.14,
            d - 0.33,
            d + 0.07,
            64.10,
            64.42,
            MAT_TRIM,
        )
    sd_pointed_arch_spandrel(
        b,
        key + "_Arch",
        s - 0.90,
        s + 0.90,
        d - 0.29,
        d + 0.06,
        66.18,
        66.91,
        67.16,
        1.36,
        mat=MAT_TRIM,
        group=GROUP,
    )
    _block(b, key + "_Drip", s - 1, s + 1, d - 0.36, d + 0.04, 67.15, 67.27, MAT_TRIM)
    for i, z in enumerate((64.48, 65.92)):
        _block(
            b,
            key + f"_Strap{i}",
            s - 0.68,
            s + 0.17,
            d - 0.09,
            d - 0.05,
            z,
            z + 0.068,
            MAT_DARK,
        )
    _block(
        b,
        key + "_Latch",
        s + 0.36,
        s + 0.60,
        d - 0.12,
        d - 0.05,
        65.09,
        65.18,
        MAT_DARK,
    )


def _alley(b):
    """Inferred service elevations. Keep D 232.5–235.5 free at grade."""
    # The foot of the seven-bay wall projects 200 mm past the lower face.
    # Turn the lancets to face the alley and carry the pier spacing around.
    pitch = P4_DATUMS["middle_bay_pitch"]
    axes = [P4_DATUMS["middle_pier0_s"] + (i + 0.5) * pitch for i in range(7)]
    with _turned(b, axes[3], 232.15, 180) as rear:
        _lights(rear, "Middle_YardLow", axes, 232.15, 65.09, 67.30, 1.42)
        _lights(rear, "Middle_YardUpper", axes, 232.15, 70.84, 73.60, 1.16)
        _lights(rear, "Middle_YardHigh", axes, 232, 77.08, 80.36, 1.64)

    _service_door(b, "BackRoof_Yard", -50.1, 235.9)
    _lights(
        b, "BackRoof_YardLow", [-56.8, -53.5, -46.7, -44.6], 235.9, 65.18, 67.34, 1.12
    )
    for i, sill in enumerate((70.93, 77.1, 83.2)):
        _lights(
            b,
            f"BackRoof_YardTier{i}",
            [-56.8, -53.5, -50.1, -46.7],
            235.9,
            sill,
            sill + 2.86,
            1.50,
        )
    # A second threshold on the short transverse wall, facing down the lane.
    with _turned(b, -31.90, 233.41, -90) as end:
        _service_door(end, "Middle_Yard", -31.90, 233.41)
        _lights(end, "Middle_YardEnd", [-31.90], 233.41, 70.84, 73.6, 1.18)
    for key, s, d, angle in (
        ("BackRoof", -43.32, 240, 90),
        ("Step", -33.9, 239.5, -90),
    ):
        with _turned(b, s, d, angle) as wall:
            for i, sill in enumerate((65.18, 70.93, 77.1, 83.2, 88.65)):
                _lights(
                    wall,
                    f"{key}_YardSide{i}",
                    [s - 1.86, s + 1.86],
                    d,
                    sill,
                    sill + 2.5,
                    1.26,
                )

    # The existing LeftGable_RearLink closes the opposite end at S −62.5.
    with _turned(b, -62.5, 233.9, 90) as west:
        for i, sill in enumerate((65.2, 70.9, 77.1, 83.2)):
            _lights(
                west,
                f"LeftGable_YardEnd{i}",
                [-66.1, -62.5],
                233.9,
                sill,
                sill + 2.57,
                1.54,
            )

    # Shallow edge channels between stone lips, bridged by the threshold.
    for key, a, c, d in (
        ("Middle", -57.2, -32, 232.395),
        ("BackRoof", -57.2, -43.32, 235.70),
    ):
        _block(
            b, key + "_YardChannel", a, c, d - 0.055, d + 0.055, 63.92, 64.014, MAT_DARK
        )
        for i, x in enumerate((d - 0.078, d + 0.078)):
            _block(
                b,
                key + f"_YardKerb{i}",
                a,
                c,
                x - 0.023,
                x + 0.023,
                63.90,
                64.056,
                MAT_TRIM,
            )
    # Protect the exposed perimeter of the level link, leaving its roof tie clear.
    for i, s in enumerate((-33.84, -25.16)):
        _block(
            b,
            f"Step_LeadEdge{i}",
            s - 0.15,
            s + 0.15,
            235.2,
            248.6,
            92.36,
            92.58,
            MAT_SLATE,
        )
    _block(b, "Step_LeadBack", -34, -31, 252.23, 252.62, 92.34, 92.62, MAT_SLATE)


def _back(b):
    # Winter shows one uninterrupted slope between the two skews. The
    # eastern skew now follows both dormers and screens a lower recessed tie.
    _range(b, "BackRoof", -66, -43.32, 235.9, 244.2, 93.15, 99.55, steps=10)
    _west_return(b)
    _roof_lantern(b)
    _lights(
        b,
        "BackRoof_Lights",
        [-64, -60.4, -56.8, -53.5, -50.1, -46.7],
        235.9,
        88.75,
        92,
        1.72,
    )
    _dormers(b, "BackRoof", [-55.44, -51.52], 235.9, 93.15, 0.87)
    _range(b, "BackRoof_Recess", -53.4, -41.9, 244.2, 251.9, 92.65, 98.15)
    _lights(b, "BackRoof_RearLights", [-42.62], 244.2, 88.75, 91.8, 0.76)
    _apron(b, "Skew", -43.94, -43.62, (235.78, 93.15), (240.04, 99.55))
    _apron(b, "Reverse", -43.94, -43.62, (240.04, 99.55), (244.3, 93.15))
    _block(b, "BackRoof_LeadTie", -53.4, -43.4, 244.08, 244.64, 93.09, 93.27, MAT_SLATE)

    # Stop the ridge at the stair link to keep sky below the lawn bridge.
    _range(b, "Step_Upper", -45.5, -38.8, 251.9, 260.6, 96.3, 102.95)
    # Turn back to the alley at a lower height so the western end stays
    # connected without crossing the lower edge of the lawn skybridge.
    _range(b, "Step_WestTie", -39.4, -32.7, 249.25, 254.5, 86.8, 90.5)
    # A corbelled return closes the last sliver of daylight under the
    # bridge from A. Its height is bounded by the protected lawn silhouette.
    _block(b, "Step_WestReturn", -45.88, -41.02, 253.2, 258.5, 52, 104.42)
    _block(
        b, "Step_WestCoping", -46.05, -40.85, 253.05, 258.65, 104.22, 104.64, MAT_TRIM
    )
    _lights(b, "Step_WestSlits", [-44.41, -42.42], 253.2, 100.21, 102.98, 0.68)
    # Winter left skew x=2660. Recess the upper storey behind the
    # crenellations, leaving the west end of the roof in profile.
    _range(b, "Step", -25.5, -12.8, 242.8, 252.5, 93.1, 99.65, steps=9)
    # The rear slope and the paired flue sit on the back of Step and its
    # existing link. The back edge stays below the lawn bridge opening.
    _block(b, "Step_Attic", -30.65, -19.22, 248.7, 252.3, 92.1, 99.4)
    sd_gable(
        b, "StepRoof_Attic", -30.75, -19.12, 248.55, 252.43, 99.36, 102.58, group=GROUP
    )
    _block(
        b, "Step_AtticRidge", -30.72, -19.16, 250.35, 250.63, 102.32, 102.76, MAT_TRIM
    )
    _lights(b, "Step_AtticLight", [-29.32, -26.98], 248.7, 94.48, 98.01, 1.16)
    _block(b, "Step_AtticDrip", -30.78, -19.1, 248.43, 248.83, 99.16, 99.42, MAT_TRIM)
    _flues(b, "Step_Flue", -19.93, 250.55, 1.49, 1.18, 99, 107.07, 0.48)
    _hoods(
        b,
        "Step",
        242.68,
        93.1,
        6.55 / 4.96,
        [(-20.78, 1.21, 3.52, 0.51), (-16.65, 1.38, 3.72, 0.58)],
    )
    centres = [-23.95, -20.78, -16.65, -14.15]
    _lights(b, "Step_Lights", centres, 242.8, 88.55, 91.55, 1.45)
    _lights(b, "Step_Lower", centres, 242.8, 83.3, 86.3)
    _flues(b, "Step_Stack", -14.82, 247.8, 1.6, 1.2, 97.7, 101.1)
    _range(b, "Step_RightShoulder", -13.2, -8.2, 238, 248.7, 90.65, 95.8, cross=True)
    # Parapeted tie behind the right return. Leave the D=234 alley open.
    _block(b, "Step_Link", -33.9, -25.1, 234.6, 252.5, 52, 92.2)
    _block(b, "Step_LinkCap", -34.1, -24.9, 234.4, 252.7, 91.9, 92.4, MAT_TRIM)
    for i in range(7):
        s = -33.86 + i * 1.26
        _block(b, f"Step_Merlon{i}", s, s + 0.68, 234.6, 235.2, 92.4, 93.23)
    _lights(b, "Step_LinkLight", [-32.5, -29.6, -26.7], 234.6, 86.4, 89.7)


def _flues(b, name, s, d, w, depth, bottom, top, height=0.42):
    """Raised pairs with hollow rolled rims. Keep the surveyed top of the stack."""
    cap = top - height
    _stack(b, name, s, d, w, depth, bottom, cap)
    for i, sign in enumerate((-1, 1)):
        pos = xy(s + sign * w * 0.225, d)
        rim = top - 0.045 * i
        r = min(0.31, w * 0.185)
        b.profile_tower(
            name + f"_Pot{i}",
            *pos,
            [
                (z, r * k, r * k)
                for z, k in (
                    (cap - 0.04, 1),
                    (rim - 0.12, 0.84),
                    (rim - 0.09, 1),
                    (rim, 1),
                    (rim, 0.63),
                    (cap + 0.05, 0.61),
                )
            ],
            sides=10,
            yaw_deg=VIEW_ANGLE,
            group=GROUP,
            mat=MAT_WALL,
        )
        b.profile_tower(
            name + f"_Soot{i}",
            *pos,
            [(cap + 0.04, r * 0.65, r * 0.65), (cap + 0.07, r * 0.65, r * 0.65)],
            sides=10,
            yaw_deg=VIEW_ANGLE,
            group=GROUP,
            mat=MAT_DARK,
        )


def _hoods(b, name, front, eave, slope, bays):
    """Carry the hoods back to their valley on the host pitch, including the oblique pair."""
    for i, (s, half, rise, projection) in enumerate(bays):
        key = f"{name}_Dormer{i}"
        sill = eave - 0.48
        spring = eave + rise * 0.48
        peak = eave + rise
        face = front - projection
        back = front + rise / slope
        sd_dormer(b, key, s, face, back, 2 * half, sill, spring, peak, group=GROUP)
        _block(
            b,
            key + "_Stool",
            s - half - 0.13,
            s + half + 0.13,
            face - 0.15,
            front + 0.18,
            sill - 0.16,
            sill + 0.02,
            MAT_TRIM,
        )
        _block(
            b,
            key + "_Lintel",
            s - half - 0.04,
            s + half + 0.04,
            face - 0.07,
            front + 0.08,
            spring - 0.17,
            spring + 0.02,
            MAT_TRIM,
        )
        sd_gable(
            b,
            key + "_Tympanum",
            s - half + 0.34,
            s + half - 0.34,
            face - 0.09,
            face + 0.05,
            spring,
            peak - 0.46,
            cross=True,
            mat=MAT_DARK,
            group=GROUP,
        )
        if half > 1:
            _block(
                b,
                key + "_Mullion",
                s - 0.05,
                s + 0.05,
                face + 0.08,
                face + 0.29,
                sill + 0.24,
                spring - 0.16,
                MAT_TRIM,
            )
        if rise > 2.6:
            _block(
                b,
                key + "_Transom",
                s - half + 0.39,
                s + half - 0.39,
                face + 0.11,
                face + 0.28,
                spring - 0.60,
                spring - 0.51,
                MAT_TRIM,
            )
        for sign in (-1, 1):
            # Both rake boards overlap the slate hood. The lead chase follows
            # the intersection of the two pitches up to the hood ridge.
            x = s + sign * (half + 0.18)
            rim = np.array(
                [
                    (*xy(a, face - 0.23), z)
                    for a, z in (
                        (s, peak - 0.14),
                        (x, spring - 0.21),
                        (x, spring + 0.02),
                        (s, peak + 0.09),
                    )
                ]
            )
            b.loft(
                key + f"_Rake{sign}",
                rim,
                rim + [*(xy(0, 0.84) - xy(0, 0)), 0],
                MAT_SLATE,
                GROUP,
            )

            def bed(a, z):
                depth = front + (z - eave) / slope
                return [
                    (*xy(a + offset, depth), z + h)
                    for offset, h in (
                        (-0.095, -0.055),
                        (0.095, -0.055),
                        (0.095, 0.09),
                        (-0.095, 0.09),
                    )
                ]

            b.loft(
                key + f"_Lead{sign}",
                bed(s + sign * (half + 0.12), spring - 0.06),
                bed(s, peak - 0.12),
                MAT_SLATE,
                GROUP,
            )


def _stepped_front(
    b, name, s, front, back, half, eave, ridge, count, stack, second=None
):
    """Shoulder copings stop at the next riser. Hip down before the rear windows."""
    a, c = s - half, s + half
    _block(b, name + "_Body", a, c, front, back, 43, eave)
    _block(
        b,
        name + "_Eave",
        a - 0.17,
        c + 0.17,
        front - 0.23,
        back + 0.13,
        eave - 0.3,
        eave + 0.02,
        MAT_TRIM,
    )

    def bed(width, start, end, z):
        return [
            (*xy(s + x, d), z)
            for x, d in ((-width, start), (width, start), (width, end), (-width, end))
        ]

    end = back - half
    b.loft(
        name + "Roof",
        bed(half + 0.1, front + 0.24, back - 0.72, eave),
        bed(0.08, front + 0.24, end, ridge),
        MAT_SLATE,
        GROUP,
    )
    _block(
        b,
        name + "_LeadGutter",
        a - 0.05,
        c + 0.05,
        back - 0.82,
        back - 0.1,
        eave,
        eave + 0.08,
        MAT_SLATE,
    )
    # Replace the apex finial with a flue breast in front of the skew.
    _flues(b, stack, s, front + 0.19, 1.92, 1.48, ridge - 1.92, ridge + 1.2, 0.28)
    b.loft(
        stack + "_Corbel",
        bed(0.77, front - 0.27, front + 0.1, ridge - 2.22),
        bed(1.01, front - 0.62, front + 0.1, ridge - 1.89),
        MAT_TRIM,
        GROUP,
    )
    segments = [(front + 0.93, end)]
    if second:
        segments = [(front + 0.93, second - 0.76), (second + 0.76, end)]
        _flues(
            b, name + "_StackBack", s, second, 1.68, 1.52, ridge - 1.75, ridge + 1.49
        )
    for i, (start, stop) in enumerate(segments):
        _block(
            b,
            name + f"_Ridge{i}",
            s - 0.17,
            s + 0.17,
            start,
            stop,
            ridge - 0.18,
            ridge + 0.11,
            MAT_TRIM,
        )
    for i in range(count):
        w = half * (1 - i / count)
        low = eave + i * (ridge - eave) / count
        high = eave + (i + 1) * (ridge - eave) / count
        _block(
            b, name + f"_Skew{i}", s - w, s + w, front - 0.24, front + 0.38, low, high
        )
        if i == count - 1:
            continue  # The shaft replaces the uppermost coping.
        for sign in (-1, 1):
            x0, x1 = sorted(
                (s + sign * (w + 0.075), s + sign * (w - half / count - 0.015))
            )
            _block(
                b,
                name + f"_Coping{i}_{sign}",
                x0,
                x1,
                front - 0.34,
                front + 0.47,
                high - 0.05,
                high + 0.155,
                MAT_TRIM,
            )
    for sign in (-1, 1):

        def fold(width, z):
            return [
                (*xy(s + sign * width, front + d), z + h)
                for d, h in ((0.36, -0.06), (0.58, -0.06), (0.58, 0.095), (0.36, 0.095))
            ]

        b.loft(
            name + f"_LeadSkew{sign}",
            fold(half + 0.1, eave),
            fold(0.08, ridge),
            MAT_SLATE,
            GROUP,
        )


def _front(b):
    # A low hip sheds into a gutter below the seven bays instead of
    # continuing the ridge through their glazing.
    with _turned(b, -43.9, 204.4, 4.5) as wing:
        _stepped_front(
            wing,
            "Middle_Fore",
            -43.9,
            204.4,
            221.8,
            4.85,
            74,
            79.25,
            8,
            "Middle_ForeStack",
        )
        _lights(wing, "Middle_ForeEye", [-43.9], 204.16, 74.45, 76.82, 1.18)
        _lights(wing, "Middle_ForeLight", [-45.55, -42.25], 204.4, 69.98, 73.12, 1.36)
        _block(wing, "Middle_ForePier", -44.47, -43.33, 203.98, 204.45, 43, 74.24)
        _block(
            wing,
            "Middle_ForeBand",
            -48.91,
            -38.89,
            204.21,
            221.15,
            69.45,
            69.86,
            MAT_TRIM,
        )
        _lights(wing, "Middle_ForeLower", [-46.1, -41.7], 204.4, 64.3, 67.85, 1.22)
        _lights(wing, "Middle_FlankLight", [-50.52], 209.7, 69.45, 73.25, 1.45)
        _block(
            wing, "Middle_FlankCill", -52.3, -48.3, 209.46, 210, 69.1, 69.46, MAT_TRIM
        )
        _range(wing, "Middle_ForeFlank", -52.2, -48.4, 209.7, 219.5, 74.6, 78.5)
        _flues(wing, "Middle_FlankStack", -49.34, 214, 1.72, 1.46, 76.6, 80.25)

    # Projecting stack at (2800,1120). The two smaller hoods share
    # the oblique slate pitch but differ in width, stand-off and height.
    with _turned(b, -16.1, 212.5, -12) as wing:
        _stepped_front(
            wing,
            "Cross",
            -16.1,
            212.5,
            230.1,
            5.25,
            79.1,
            86.65,
            10,
            "Cross_Stack",
            222.6,
        )
        _lights(wing, "Cross_Slits", [-19.6, -15.95, -12.45], 212.5, 73, 76.4)
        with _turned(wing, -10.85, 216, 90) as side:
            slope = 7.55 / 5.27
            _hoods(
                side,
                "Cross_Side",
                217.6,
                79.1 + 1.7 * slope,
                slope,
                [(-10.85, 1.04, 2.51, 0.51), (-6.75, 0.88, 2.32, 0.44)],
            )
            _lights(side, "Cross_Flank", [-10.85, -6.75, -2.65], 216, 74.6, 78.4)
        _lights(wing, "Cross_Attic", [-16.1], 212.26, 80.15, 83.4, 1.34)
    _range(b, "Cross_ForeBay", -25.5, -10.35, 204.9, 213.8, 75.35, 78.9, steps=5)
    _hoods(
        b,
        "Cross_ForeBay",
        204.78,
        75.35,
        3.55 / 4.56,
        [
            (-22.96, 0.95, 2.41, 0.41),
            (-19.43, 1.04, 2.62, 0.49),
            (-15.69, 0.98, 2.53, 0.45),
        ],
    )
    _lights(
        b, "Cross_ForeLight", [-23.2, -19.55, -15.85, -12.4], 204.9, 70.75, 74.12, 1.38
    )
    _range(b, "Cross_Rear", -16.5, -10.35, 227.5, 243.2, 78.5, 83.85, cross=True)

    # Turn the cheek back short of the shoulder. Its recessed side is
    # inferred. Corbel out from the existing wall, clear of the ground.
    def cheek(x, z):
        return [
            (*xy(a, d), z)
            for a, d in ((-12.72, 230.50), (x, 230.50), (x, 233.1), (-12.72, 233.1))
        ]

    b.loft("Cross_CheekBed", cheek(-10.35, 77.1), cheek(-9.39, 78.6), MAT_TRIM, GROUP)
    _block(b, "Cross_Cheek", -12.65, -9.45, 230.55, 233.05, 78.58, 84.65)
    _block(b, "Cross_CheekDrip", -12.84, -9.26, 230.4, 233.2, 84.42, 84.7, MAT_TRIM)
    _lights(b, "Cross_CheekLight", [-10.35], 230.55, 80.38, 83.36, 0.74)
    sd_hip_roof(
        b,
        "Cross_CheekRoof",
        -12.79,
        -9.31,
        230.44,
        233.16,
        84.68,
        87.42,
        inset_s=1.56,
        inset_d=1.23,
        group=GROUP,
    )


def _east(b):
    # Fit between the spire at S=-4.33 and HighCone at S=17.22.
    # The short hips and flue offsets are inferred from the winter skyline.
    _block(b, "RightLink_Body", -0.45, 13.1, 233.5, 243.5, 52, 91.45)
    _block(b, "RightLink_Cornice", -0.65, 13.3, 233.35, 243.65, 91.15, 91.55, MAT_TRIM)
    sd_hip_roof(
        b,
        "RightLinkRoof",
        -0.65,
        13.3,
        233.35,
        243.65,
        91.52,
        96.69,
        inset_s=2.12,
        inset_d=5.05,
        group=GROUP,
    )
    _block(b, "RightLink_Ridge", 1.43, 11.22, 238.25, 238.75, 96.6, 96.83, MAT_TRIM)
    # The narrow peak at (3307,815) has a shoulder below its tip.
    b.profile_tower(
        "RightLink_Stack",
        *xy(6.14, 238.55),
        [
            (94.75, 0.52, 0.52),
            (98.43, 0.49, 0.49),
            (98.55, 0.55, 0.55),
            (98.7, 0.55, 0.55),
            (100.21, 0.16, 0.16),
            (100.74, 0.12, 0.12),
        ],
        sides=8,
        yaw_deg=VIEW_ANGLE,
        mat=MAT_WALL,
        group=GROUP,
    )
    _stack(b, "RightLink_WestFlue", 5.01, 238.45, 0.61, 0.83, 95.3, 99.03, pots=1)
    _stack(b, "RightLink_Flues", 7.98, 238.5, 1.38, 0.82, 95.4, 97.87, pots=2)
    _stack(b, "RightLink_EndFlue", 10.55, 238.53, 0.47, 0.65, 95.72, 97.76, pots=1)
    sd_dormer(
        b,
        "RightLink_Dormer",
        2.13,
        235.73,
        238.24,
        1.39,
        94.39,
        96.07,
        96.75,
        group=GROUP,
    )

    # Inset the triangular tympanum behind two sloping stone verges.
    # The cross ridge dies into the hip. Its foot sits on the main cornice.
    _range(b, "RightLink_Return", 1.75, 10.65, 226.29, 236.45, 89.35, 94.4, cross=True)
    sd_gable(
        b,
        "RightLink_Pediment",
        1.75,
        10.65,
        226.1,
        226.6,
        89.35,
        94.5,
        cross=True,
        mat=MAT_WALL,
        group=GROUP,
    )
    for sign in (-1, 1):
        rim = np.array(
            [
                (*xy(6.2 + sign * x, 225.77), z)
                for x, z in [(0, 94.28), (4.54, 89.03), (4.54, 89.55), (0, 94.8)]
            ]
        )
        b.loft(
            f"RightLink_Skew{sign}",
            rim,
            rim + [*(xy(0, 0.68) - xy(0, 0)), 0],
            MAT_TRIM,
            GROUP,
        )
    _block(b, "RightLink_Finial", 5.83, 6.57, 225.68, 226.59, 94.15, 95.24, MAT_TRIM)
    _lights(b, "RightLink_Lights", [6.2], 226.1, 90.1, 93.03, 1.06)
    sd_dormer(
        b,
        "RightLink_EastDormer",
        10.9,
        234.12,
        237.91,
        1.51,
        92.17,
        93.64,
        94.57,
        group=GROUP,
    )

    # Keep the visible slates between the two staggered stair skews.
    with _turned(b, 8, 216.5, 11) as wing:
        _range(wing, "EndGable", 3.23, 13.59, 216.5, 226.78, 85.83, 91.64, steps=10)
        _lights(wing, "EndGable_Lights", [4.94], 216.5, 79.8, 83.9, 1.36)
        _lights(wing, "EndGable_Lower", [4.94], 216.5, 74.1, 77.7, 1.36)
        _stack(wing, "EndGable_Stack", 5.7, 221.48, 0.92, 1.1, 89.91, 92.95, pots=2)
        sd_dormer(
            wing,
            "EndGable_Dormer",
            8.64,
            217.23,
            220.1,
            1.62,
            86.6,
            87.94,
            88.88,
            group=GROUP,
        )
        _block(
            wing,
            "EndGable_Gutter",
            3.51,
            13.35,
            216.04,
            216.39,
            85.57,
            85.78,
            MAT_SLATE,
        )

    # West0 caps reach D=210.05. Keep the gable behind their high end
    # and run a narrower link down the west cheek of both raked walls.
    _range(
        b,
        "EndGable_RightBay",
        6.24,
        15.96,
        210.7,
        218.44,
        81.45,
        86.55,
        cross=True,
        steps=9,
    )
    _block(b, "EndGable_RightBayNeck", 10.49, 11.71, 210.32, 211.26, 86.72, 87.62)
    _block(
        b, "EndGable_RightBayCap", 10.35, 11.85, 210.23, 211.36, 87.5, 87.79, MAT_TRIM
    )
    _range(b, "EndGable_Link", 7.42, 11.55, 202.52, 211, 78.06, 81.07, cross=True)

    # The hip stands forward of WestFoot0. Splay the porch corners back
    # beneath it and step the two narrow angle piers down onto the rock.
    def ring(z, offset):
        return [
            (*xy(s + ds * offset, d + dd * offset), z)
            for s, d, ds, dd in [
                (7, 201, -1, -0.4),
                (8, 200, -0.4, -1),
                (12.95, 200, 0.4, -1),
                (13.95, 201, 1, -0.4),
                (13.95, 203.49, 1, 1),
                (7, 203.49, -1, 1),
            ]
        ]

    for key, lo, hi, offset, mat in [
        ("Porch", 43, 78.94, 0, MAT_WALL),
        ("PorchSkirt", 42.95, 65.35, 0.17, MAT_WALL),
        ("PorchBand", 72.53, 72.91, 0.15, MAT_TRIM),
        ("PorchEave", 78.67, 78.97, 0.21, MAT_TRIM),
    ]:
        b.loft("EndGable_" + key, ring(lo, offset), ring(hi, offset), mat, GROUP)
    b.loft(
        "EndGableRoof_Porch",
        ring(78.93, 0.28),
        [
            (*xy(s, d), 83.29)
            for s, d in [
                (9.61, 201.75),
                (9.71, 201.65),
                (11.22, 201.65),
                (11.32, 201.75),
                (11.32, 201.91),
                (9.61, 201.91),
            ]
        ],
        MAT_SLATE,
        GROUP,
    )
    for i, (s, d, angle) in enumerate(
        [(7.5, 200.5, -45), (10.48, 200, 0), (13.45, 200.5, 45)]
    ):
        with _turned(b, s, d, angle) as pier:
            for j, (lo, hi, depth) in enumerate(
                ((51, 65.36, 1.16), (65.36, 72.55, 0.78), (72.55, 78.81, 0.4))
            ):
                span = 0.42 - j * 0.092
                key = f"EndGable_PorchPier{i}_{j}"
                _block(pier, key, s - span, s + span, d - depth, d + 0.15, lo, hi)
                _block(
                    pier,
                    key + "_Cap",
                    s - span - 0.08,
                    s + span + 0.08,
                    d - depth - 0.11,
                    d + 0.19,
                    hi - 0.17,
                    hi + 0.06,
                    MAT_TRIM,
                )
    _lights(b, "EndGable_LowSlit", [9.17, 11.78], 200, 67.1, 69.75, 0.6)
    _lights(b, "EndGable_PorchLight", [9.17, 11.78], 200, 73.09, 77.86, 1.43)


def _spire(b):
    # Winter: finial (3087,566), upper fillet v=750, vent feet v=828,
    # lower eave v=846. The depth of the vent chamber is inferred.
    s, d, peak = hit(3087, 566, 240)
    origin = xy(s, d)
    group = "MiddleSpire"

    def octagon(label, levels, mat):
        b.profile_tower(
            "MiddleSpire_" + label,
            *origin,
            [(z, r, r) for z, r in levels],
            sides=8,
            yaw_deg=VIEW_ANGLE,
            offset_deg=22.5,
            mat=mat,
            group=group,
        )

    octagon(
        "Shaft",
        [
            (52, 3.95),
            (64, 3.84),
            (68, 3.4),
            (71, 3.29),
            (93, 3.29),
            (93.24, 3.17),
            (99.26, 3.17),
        ],
        MAT_WALL,
    )
    for i, z in enumerate((71.5, 91.46, 93.03)):
        octagon(
            f"Band{i}",
            [(z - 0.12, 3.3), (z, 3.44), (z + 0.1, 3.44), (z + 0.16, 3.3)],
            MAT_TRIM,
        )
    octagon(
        "Eave",
        [(98.96, 3.16), (99.25, 3.56), (99.36, 3.56), (99.88, 3.13), (100.1, 3.13)],
        MAT_TRIM,
    )
    octagon("Drip", [(99.14, 3.48), (99.21, 3.59), (99.29, 3.59)], MAT_SLATE)
    # Recess the weather screen behind eight open triangular bays.
    octagon("VentCore", [(100, 2.17), (103.59, 1.45)], MAT_DARK)
    octagon(
        "Rib", [(103.51, 2.06), (103.7, 2.12), (103.81, 2.12), (103.86, 2.01)], MAT_TRIM
    )
    octagon("Roof", [(103.8, 2.03), (109.88, 0.21)], MAT_SLATE)
    octagon("Collar", [(105.96, 1.4), (106.08, 1.4)], MAT_TRIM)
    octagon("Neck", [(109.7, 0.29), (109.93, 0.33), (110.45, 0.16)], MAT_TRIM)
    b.pyramid(
        "MiddleSpireCap",
        *origin,
        0.17,
        0.17,
        110.4,
        peak,
        sides=8,
        yaw_deg=VIEW_ANGLE,
        offset_deg=22.5,
        mat=MAT_SLATE,
        group=group,
    )

    for i in range(8):
        with _turned(b, s, d, i * 45) as face:
            # The stairs climb between the lower and upper lights, near
            # rows 1210, 1080 and 918. Seat each sill on its own shaft stage.
            for j, (z, radius, height) in enumerate(
                ((80.2, 3.04, 2.15), (86.66, 3.04, 2.18), (95.13, 2.93, 2.5))
            ):
                z += 0.27 * (i % 2)
                x = s + (0.22, 0.1, -0.05)[j]
                key = f"MiddleSpire_Slit{i}_{j}"
                front = d - radius
                sd_box(
                    face,
                    key,
                    x - 0.18,
                    x + 0.18,
                    front - 0.04,
                    front + 0.1,
                    z,
                    z + height,
                    MAT_DARK,
                    group,
                )
                sd_box(
                    face,
                    key + "_Sill",
                    x - 0.31,
                    x + 0.31,
                    front - 0.17,
                    front + 0.1,
                    z - 0.11,
                    z + 0.01,
                    MAT_TRIM,
                    group,
                )
                for side in (-1, 1):
                    a = x + side * 0.23
                    sd_box(
                        face,
                        key + f"_Jamb{side}",
                        a - 0.05,
                        a + 0.05,
                        front - 0.16,
                        front + 0.1,
                        z,
                        z + height + 0.09,
                        MAT_TRIM,
                        group,
                    )
                sd_box(
                    face,
                    key + "_Head",
                    x - 0.30,
                    x + 0.30,
                    front - 0.17,
                    front + 0.1,
                    z + height - 0.01,
                    z + height + 0.12,
                    MAT_TRIM,
                    group,
                )

        # Build one continuous pier per arris. In its radial frame the
        # wings spread along both faces, meeting at the vent apex.
        with _turned(b, s, d, i * 45 + 22.5) as corner:

            def pier_ring(z, radius, run):
                dx, dy = run * np.cos(np.pi / 8), run * np.sin(np.pi / 8)
                return [
                    (*xy(s + x, d - radius + y), z)
                    for x, y in (
                        (-dx, dy),
                        (0, 0),
                        (dx, dy),
                        (dx, dy + 0.21),
                        (-dx, dy + 0.21),
                    )
                ]

            corner.loft(
                "MiddleSpire_Pier" + str(i),
                pier_ring(100.05, 3.1, 0.18),
                pier_ring(103.6, 2.04, 0.78),
                MAT_TRIM,
                group,
            )

            def rib(z, r, w):
                return [
                    (*xy(s + x, d - r + y), z)
                    for x, y in ((-w, 0), (0, -w), (w, 0), (0, 2 * w))
                ]

            corner.loft_chain(
                f"MiddleSpire_Seam{i}",
                [
                    rib(99.99, 3.12, 0.105),
                    rib(103.7, 2.04, 0.09),
                    rib(109.8, 0.24, 0.035),
                ],
                MAT_TRIM,
                group,
            )

    _range(b, "Step_Stair", -10.2, -6.3, 239.25, 246.8, 95.8, 100.55, cross=True)
    # Seat the flues across the joint with Step_RightShoulder, west of
    # the small stair ridge. Keep the notch beside the spire open.
    _flues(b, "Step_StairStack", -10.65, 244.7, 2.36, 1.55, 90.5, 102.66)
    _block(b, "Step_Porch", -10.5, -6, 233.6, 239.65, 52, 84.65)
    _block(b, "Step_PorchDrip", -10.75, -5.76, 233.34, 239.8, 84.46, 84.64, MAT_TRIM)
    sd_hip_roof(
        b,
        "StepRoof_Porch",
        -10.8,
        -5.7,
        233.3,
        239.95,
        84.6,
        88.15,
        inset_s=2.45,
        inset_d=2.82,
        group=GROUP,
    )


def build(b):
    middle_roofs._build_middle_seven_bay(b)
    _spire(b)
    _back(b)
    _alley(b)
    _front(b)
    _east(b)
