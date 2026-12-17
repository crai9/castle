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
        sd_dormer(
            b,
            f"{name}_Dormer{i}",
            s,
            d - 0.24,
            d + 3.05,
            2.15 * size,
            z - 0.48,
            z + 1.35 * size,
            z + 2.82 * size,
            group=GROUP,
        )


def _back(b):
    # The west eave overlaps the shoulder at x=1800. Keep this end low in
    # the lawn view, then step the inner half behind it toward the shaft.
    _range(b, "BackRoof", -66, -52, 235.9, 244.2, 93.15, 99.55, steps=8)
    _range(b, "BackRoof_Recess", -53.4, -41.9, 243.7, 253.4, 93.15, 99.65)
    _lights(b, "BackRoof_Lights", [-64, -60.4, -56.8, -53.5], 235.9, 88.75, 92, 1.72)
    _lights(b, "BackRoof_RearLights", [-52.2, -49.3, -45.6], 243.7, 88.75, 92, 1.72)
    _dormers(b, "BackRoof", [-59.3, -55.65], 235.9, 93.15, 0.86)
    _dormers(b, "BackRoof_Recess", [-50.4], 243.7, 93.15, 0.9)
    sd_chimney(b, "BackRoof_Stack", -43.25, 248.1, 1.15, 1.1, 96.8, 102.5, group=GROUP)

    sd_crow_stepped_gable(
        b,
        "BackRoof_RearEnd",
        -42.4,
        -41.75,
        243.7,
        253.4,
        93.15,
        99.65,
        steps=8,
        group=GROUP,
    )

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
    _range(b, "Step", -30.1, -12.8, 242.8, 252.5, 93.1, 99.65, steps=9)
    _dormers(b, "Step", [-24.45, -19.9], 242.8, 93.1, 1.3)
    _lights(b, "Step_Lights", [-28, -24.4, -20.5, -16.6], 242.8, 88.55, 91.55, 1.45)
    _lights(b, "Step_Lower", [-28, -24.4, -20.5, -16.6], 242.8, 83.3, 86.3)
    sd_chimney(b, "Step_Stack", -16.85, 247.8, 1.6, 1.2, 97.7, 101.55, group=GROUP)
    _range(b, "Step_RightShoulder", -13.2, -8.2, 238, 248.7, 90.65, 95.8, cross=True)
    # Parapeted tie behind the right return. Leave the D=234 alley open.
    _block(b, "Step_Link", -33.9, -28.1, 234.6, 252.5, 52, 92.2)
    _block(b, "Step_LinkCap", -34.1, -27.9, 234.4, 252.7, 91.9, 92.4, MAT_TRIM)
    for i in range(5):
        s = -33.86 + i * 1.26
        _block(b, f"Step_Merlon{i}", s, s + 0.68, 234.6, 235.2, 92.4, 93.23)
    _lights(b, "Step_LinkLight", [-32.5, -29.6], 234.6, 86.4, 89.7)


def _front(b):
    # The low stepped gable (2130,1310) occludes the foot of the seven
    # bays. The right cheek is short; its ridge slips left behind the stack.
    with _turned(b, -43.9, 204.4, 4.5) as wing:
        _range(
            wing,
            "Middle_Fore",
            -48.75,
            -39.05,
            204.4,
            221.8,
            74,
            79.25,
            cross=True,
            steps=8,
        )
        sd_chimney(
            wing, "Middle_ForeStack", -43.9, 205.2, 1.84, 1.52, 76.9, 80.45, group=GROUP
        )
        _lights(wing, "Middle_ForeLight", [-46.1, -41.7], 204.4, 69.85, 73.12, 1.36)
        _block(wing, "Middle_ForePier", -44.47, -43.33, 203.98, 204.45, 43, 78.1)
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
        # Stagger the west cheek behind the projecting stepped front.
        _lights(wing, "Middle_FlankLight", [-50.52], 209.7, 69.45, 73.25, 1.45)
        _block(
            wing, "Middle_FlankCill", -52.3, -48.3, 209.46, 210, 69.1, 69.46, MAT_TRIM
        )
        _range(wing, "Middle_ForeFlank", -52.2, -48.4, 209.7, 219.5, 74.6, 78.5)

    # Front gable x=2800, top v=1120. The exposed right slope identifies
    # a separate rake behind the stair and above the low three dormers.
    with _turned(b, -16.1, 212.5, -7.4) as wing:
        _range(
            wing,
            "Cross",
            -21.35,
            -10.85,
            212.5,
            230.1,
            79.1,
            86.65,
            cross=True,
            steps=10,
        )
        sd_chimney(wing, "Cross_Stack", -16.1, 213.65, 1.9, 1.5, 84, 87.86, group=GROUP)
        sd_chimney(
            wing, "Cross_StackBack", -16.1, 222.6, 1.7, 1.5, 84, 87.95, group=GROUP
        )
        _lights(wing, "Cross_Slits", [-19.6, -15.95, -12.45], 212.5, 73, 76.4)
    _range(b, "Cross_ForeBay", -25.5, -10.35, 204.9, 213.8, 75.35, 78.9, steps=5)
    _dormers(b, "Cross_ForeBay", [-23.2, -19.55, -15.85], 204.9, 75.35, 0.8)
    _lights(
        b, "Cross_ForeLight", [-23.2, -19.55, -15.85, -12.4], 204.9, 70.75, 74.12, 1.38
    )
    _range(b, "Cross_Rear", -16.5, -10.35, 227.5, 243.2, 78.5, 83.85, cross=True)


def _east(b):
    # High hipped roof v=900 behind the pair of overlapping gables.
    _block(b, "RightLink_Body", -2.65, 15.7, 233.5, 243.5, 52, 91.45)
    _block(b, "RightLink_Cornice", -2.8, 15.85, 233.35, 243.65, 91.15, 91.55, MAT_TRIM)
    sd_hip_roof(
        b,
        "RightLinkRoof",
        -2.8,
        15.85,
        233.35,
        243.65,
        91.52,
        97.05,
        inset_s=3.65,
        inset_d=5.05,
        group=GROUP,
    )
    sd_chimney(
        b, "RightLink_Stack", 7.68, 238.55, 1.15, 1.45, 94.75, 100.9, group=GROUP
    )
    _range(b, "RightLink_Return", 1.5, 9.9, 226.1, 234.8, 89.35, 94.5, cross=True)
    sd_gable(
        b,
        "RightLink_Pediment",
        1.5,
        9.9,
        225.85,
        226.4,
        89.35,
        94.5,
        cross=True,
        mat=MAT_WALL,
        group=GROUP,
    )
    _lights(b, "RightLink_Lights", [3.6, 7.8], 226.1, 84.7, 88.1, 1.45)
    # At x=3370 the *roof slope* faces us. Long ridge at v=1020, not
    # a full-height stone gable. A lower stepped face breaks it at x=3440.
    with _turned(b, 8, 216.5, 7.5) as wing:
        _range(wing, "EndGable", 2.4, 13.6, 216.5, 227.45, 85.83, 91.64, steps=9)
        _lights(wing, "EndGable_Lights", [4.15, 7.97, 11.79], 216.5, 79.8, 83.9, 1.6)
        _lights(wing, "EndGable_Lower", [4.15, 7.97, 11.79], 216.5, 74.1, 77.7, 1.6)
        sd_chimney(
            wing, "EndGable_Stack", 3.45, 222, 1.4, 1.25, 89.9, 93.65, group=GROUP
        )
    with _turned(b, 11.25, 207.6, -6) as wing:
        _range(
            wing,
            "EndGable_RightBay",
            6.75,
            15.75,
            207.6,
            219.3,
            81.45,
            86.55,
            cross=True,
            steps=8,
        )
        sd_chimney(
            wing,
            "EndGable_RightBayStack",
            11.25,
            208.4,
            1.75,
            1.6,
            84.25,
            87.88,
            group=GROUP,
        )
        sd_hip_roof(
            wing,
            "EndGableRoof_Porch",
            7.3,
            15.2,
            203.2,
            208.6,
            78.55,
            82.93,
            inset_s=3.85,
            inset_d=2.53,
            group=GROUP,
        )
        _block(wing, "EndGable_Porch", 7.57, 14.93, 203.5, 208.1, 43, 78.57)
        _block(
            wing,
            "EndGable_PorchBand",
            7.39,
            15.11,
            203.35,
            208.15,
            72.53,
            72.91,
            MAT_TRIM,
        )
        _block(wing, "EndGable_PorchSkirt", 7.39, 15.11, 203.35, 208.15, 43, 65.35)
        # A short, battered base meets the slope under the shallow hip.
        for i, x in enumerate((7.84, 11.25, 14.68)):
            for j, (lo, hi, depth) in enumerate(
                ((51, 65.36, 1.36), (65.36, 72.55, 0.88), (72.55, 78.52, 0.47))
            ):
                span = 0.48 - j * 0.105
                key = f"EndGable_PorchPier{i}_{j}"
                _block(wing, key, x - span, x + span, 203.5 - depth, 203.65, lo, hi)
                _block(
                    wing,
                    key + "_Cap",
                    x - span - 0.09,
                    x + span + 0.09,
                    203.39 - depth,
                    203.69,
                    hi - 0.18,
                    hi + 0.06,
                    MAT_TRIM,
                )
        _lights(wing, "EndGable_LowSlit", [9.4, 13.1], 203.5, 67.1, 69.75, 0.6)
        _lights(wing, "EndGable_PorchLight", [9.4, 13.1], 203.5, 72.9, 77.8, 1.7)


def _spire(b):
    # A slender solid shaft reads through both roof valleys. The pierced
    # triangles sit above its band (v=846), not in a second open storey.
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
        [(52, 3.95), (64, 3.84), (68, 3.4), (94.1, 3.26), (99.5, 3.31)],
        MAT_WALL,
    )
    for i, z in enumerate((71.5, 83.2, 93.1)):
        octagon(f"Band{i}", [(z - 0.17, 3.42), (z + 0.12, 3.42)], MAT_TRIM)
    octagon("Eave", [(99.1, 3.31), (99.45, 3.68), (99.8, 3.68), (100, 3.53)], MAT_TRIM)
    octagon("Roof", [(99.93, 3.54), (100.8, 3.28), (109.88, 0.21)], MAT_SLATE)
    octagon("Rib", [(104.57, 2.13), (104.82, 2.04)], MAT_TRIM)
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
            for j, z in enumerate((76, 86, 95)):
                sd_box(
                    face,
                    f"MiddleSpire_Slit{i}_{j}",
                    s - 0.23,
                    s + 0.23,
                    d - 3.16,
                    d - 2.89,
                    z,
                    z + 2.9,
                    MAT_DARK,
                    group,
                )
            # Rake the triangular cheeks back with the taper of the cap.
            for label, width, radius, height, mat in (
                ("Lucarne", 0.93, 3.25, 104.1, MAT_TRIM),
                ("Vent", 0.66, 3.32, 103.18, MAT_DARK),
            ):
                front = np.array(
                    [
                        (*xy(s - width, d - radius), 99.99),
                        (*xy(s + width, d - radius), 99.99),
                        (*xy(s, d - radius + 0.23 * (height - 99.99)), height),
                    ]
                )
                shift = xy(0, 0.58) - xy(0, 0)
                face.loft(
                    f"MiddleSpire_{label}{i}", front, front + [*shift, 0], mat, group
                )
    _range(b, "Step_Stair", -10.2, -6.3, 239.25, 246.8, 95.8, 99.45, cross=True)
    sd_chimney(b, "Step_StairStack", -8.8, 244.7, 2.36, 1.55, 96.2, 102.66, group=GROUP)
    _block(b, "Step_Porch", -10.5, -6, 233.6, 239.65, 52, 84.65)
    sd_hip_roof(
        b, "StepRoof_Porch", -10.8, -5.7, 233.3, 239.95, 84.6, 88.8, group=GROUP
    )


def build(b):
    middle_roofs._build_middle_seven_bay(b)
    _spire(b)
    # Narrow corbels under the measured long lip (v=1202).
    for i, s in enumerate(np.linspace(-56.7, -32, 34)):
        _block(
            b,
            f"Middle_Corbel{i}",
            s - 0.135,
            s + 0.135,
            220.58,
            220.94,
            82.2,
            83.26,
            MAT_TRIM,
        )
    _back(b)
    _front(b)
    _east(b)
