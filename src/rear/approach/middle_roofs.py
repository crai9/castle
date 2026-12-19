"""Seven-bay frontage and the original Pass 4 roof studies.

The current assembly uses _build_middle_seven_bay for the common frontage.
The remaining ranges in this file belong to Pass 4. For the paired dormers,
ridge lantern, flue and stepped roofs see geometry/middle.py.
"""

from .common import (
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    P4_DATUMS,
    sd_box,
    sd_chimney,
    sd_crow_stepped_gable,
    sd_dormer,
    sd_gable,
    sd_hip_roof,
    sd_pointed_arch_spandrel,
    xy,
)

from .gable import _arc

GROUP = "MiddleRoofs"


def _bay(b, i, centre, face, sill, top, span):
    """Two lancets under a common hood. Depths measured inward from the pier."""
    radius = span - 0.36
    spring = top - 2.37
    rise = 1.58

    def at(x, y, z):
        return (*xy(centre + x, face + y), z)

    def block(name, x, half, front, back, z0, z1, mat=MAT_TRIM):
        sd_box(b, f"Middle_{name}_{i}", centre + x - half, centre + x + half,
               face + front, face + back, z0, z1, mat, GROUP)

    def arch(name, x, r, z, height, width, front, back):
        for side in (-1, 1):
            inner = _arc(r, z, height, side)
            outer = _arc(r + width, z, height + 1.35 * width, side)
            rings = [
                [at(x + a, front, h), at(x + c, front, k),
                 at(x + c, back, k), at(x + a, back, h)]
                for (a, h), (c, k) in zip(inner, outer)
            ]
            b.loft_chain(f"Middle_{name}_{i}_{side}", rings, MAT_TRIM, GROUP)

    # Two-centred arch cut through the entire facing down to the glass.
    for side in (-1, 1):
        edge = side * span
        profile = [(side * radius, sill), *_arc(radius, spring, rise, side), (0, top)]
        b.loft_chain(
            f"Middle_Pier{i}_{side}",
            [[at(x, 0, z), at(edge, 0, z), at(edge, .75, z), at(x, .75, z)]
             for x, z in profile],
            MAT_WALL, GROUP,
        )
        block(f"Roll{side}", side * (radius - .02), .07, -.09, .17, sill, spring)
        block(f"Jamb{side}", side * (radius - .12), .075, .19, .65, sill, spring)
    arch("Hood", 0, radius - .09, spring, rise, .14, -.09, .17)
    arch("Order", 0, radius - .195, spring, rise, .15, .19, .65)

    # The lights share one narrow spine. Leave a glazed eye above their heads.
    block("Mul", 0, .077, .18, .65, sill, spring + .03)
    block("Fillet", 0, .034, .13, .20, sill, spring)
    for side in (-1, 1):
        arch(f"Light{side}", side * .57, .50, spring, .82, .114, .18, .65)
        for j, height in enumerate((1.47, 2.22, 2.97)):
            block(f"Lead{side}_{j}", side * .57, .51, .51, .61,
                  sill + height, sill + height + .04, MAT_DARK)
        # Divide the low glazing into three quarries per light. The warm
        # reflections are strongest at the east end in winter.
        for j in (-1, 1):
            block(f"LeadBar{side}_{j}", side * .57 + .17 * j, .023, .52, .60,
                  sill + .96, sill + 1.49, MAT_DARK)
        if i == 6 or (i == 5 and side == 1):
            block(f"Lit{side}", side * .57, .49, .56, .62,
                  sill + .97, sill + 1.49, MAT_DARK)

    block("WinBack", 0, radius + .02, .59, .74, sill, spring + rise + .02, MAT_DARK)
    if i == 6:
        # A small lozenge in the glazed eye above the paired arches.
        eye = ((0, .41), (.21, .78), (0, 1.12), (-.21, .78))
        b.loft("Middle_LitEye", *[[at(x, d, spring + z) for x, z in eye]
                                   for d in (.555, .62)], MAT_DARK, GROUP)

    # Keep the lower wall and pier datums. Raise the stepped breast to
    # interrupt the foot of the glazing around winter row 1340.
    block("Breast", 0, radius + .01, -.03, .74, sill + .06, sill + .86, MAT_WALL)
    block("Stool", 0, radius + .06, -.19, .66, sill + .78, sill + .94)
    block("SillDrip", 0, radius + .12, -.27, .67, sill + .91, sill + 1.02)


def _build_middle_seven_bay(b):
    """Build the seven-bay windowed Gothic frontage (Middle) at measured 3.40 m pitch."""
    z_found = P4_DATUMS["foundation_z"]  # 52.0
    s0 = P4_DATUMS["middle_s0"]  # -57.20
    s1 = P4_DATUMS["middle_s1"]  # -31.50
    d0 = P4_DATUMS["middle_d0"]  # 221.00
    d1 = P4_DATUMS["middle_d1"]  # 232.00
    z_sill = P4_DATUMS["middle_sill_z"]  # 76.10
    z_eave = P4_DATUMS["middle_eave_z"]  # 82.05
    z_par = P4_DATUMS["middle_parapet_z"]  # 83.40
    z_ridge = P4_DATUMS["middle_ridge_z"]  # 89.90
    pitch = P4_DATUMS["middle_bay_pitch"]  # 3.40 m
    pier0 = P4_DATUMS["middle_pier0_s"]  # -56.25

    # 1. Deep foundation, battered substructure & lower stringcourses
    sd_box(b, "Middle_Foundation", s0 - 0.35, s1 + 0.35, d0 - 0.35, d1 + 0.35, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "Middle_LowerWall", s0 - 0.15, s1 + 0.15, d0 - 0.15, d1 + 0.15, 64.0, z_sill - 0.35, MAT_WALL, GROUP)
    sd_box(b, "Middle_SillBand", s0 - 0.25, s1 + 0.25, d0 - 0.24, d1 + 0.20, z_sill - 0.35, z_sill + 0.10, MAT_TRIM, GROUP)

    # 2. Recessed upper wall core behind the 7 Gothic window bays
    sd_box(b, "Middle_UpperCore", s0, s1, d0 + 0.72, d1 - 0.55, z_sill, z_eave, MAT_WALL, GROUP)
    # Rear (SW) wall articulated simply with pilasters & recessed bays
    sd_box(b, "Middle_RearWall", s0, s1, d1 - 0.55, d1, z_sill, z_eave, MAT_WALL, GROUP)

    # Winter A x 1920, 1997, 2073, 2149, 2225, 2302, 2377, 2453.
    piers = [pier0 + k * pitch for k in range(8)]
    sd_box(b, "Middle_FrontEndL", s0, piers[0], d0, d0 + .75, z_sill, z_eave, MAT_WALL, GROUP)
    sd_box(b, "Middle_FrontEndR", piers[-1], s1, d0, d0 + .75, z_sill, z_eave, MAT_WALL, GROUP)
    for i, s in enumerate(piers):
        if i < 7:
            _bay(b, i, s + pitch / 2, d0, z_sill, z_eave, pitch / 2)
        for part, half, out, bottom, top, material in (
            ("Butt", .235, .22, 71, 78.48, MAT_WALL),
            ("PierCap", .35, .47, 78.39, 78.61, MAT_TRIM),
            ("Shaft", .145, .37, 78.59, z_eave, MAT_TRIM),
            ("Abacus", .28, .42, z_eave - .46, z_eave - .24, MAT_TRIM),
        ):
            sd_box(b, f"Middle_{part}{i}", s - half, s + half, d0 - out,
                   d0 + .05, bottom, top, material, GROUP)

    # Separate the metal lip (y 1202) from the lower drip (y 1232).
    sd_box(b, "Middle_EaveCornice", s0 - .17, s1 + .17, d0 - .26, d1 + .25,
           z_eave - .32, z_eave + .12, MAT_WALL, GROUP)
    sd_box(b, "Middle_Drip", s0 - .21, s1 + .21, d0 - .45, d0 + .12,
           z_eave - .09, z_eave + .14, MAT_TRIM, GROUP)
    sd_box(b, "Middle_FrontParapet", s0, s1, d0, d0 + 1.16,
           z_eave + .1, z_par - .10, MAT_WALL, GROUP)
    sd_box(b, "Middle_LeadGutter", s0 - .13, s1 + .13, d0 - .39, d0 + 1.14,
           z_par - .17, z_par + .02, MAT_SLATE, GROUP)
    # Four short brackets per bay and one deeper bearing over each pier.
    for i in range(36):
        s = pier0 + pitch * i / 5
        half, extent = (.105, .23) if i % 5 else (.19, .32)
        sd_box(b, f"Middle_Corbel{i}", s - half, s + half, d0 - extent, d0 + .04,
               z_par - extent * 2.6, z_par - .14, MAT_TRIM, GROUP)

    ridge_d = (d0 + d1) / 2
    sd_gable(b, "MiddleRoof", s0 + .55, s1 - .55, d0 + .22, d1 - .22,
             z_eave + .10, z_ridge, group=GROUP)
    sd_box(b, "Middle_Ridge", s0 + .53, s1 - .53, ridge_d - .18, ridge_d + .18,
           z_ridge - .29, z_ridge + .12, MAT_TRIM, GROUP)
    for side, s, height in (("L", s0 + .30, 92.8), ("R", s1 - .30, 93.10)):
        sd_crow_stepped_gable(
            b, "Middle_Gable" + side, s - .38, s + .38, d0 - .12, d1 + .12,
            z_eave, z_ridge, steps=10, parapet_extra=.23, finial_h=0, group=GROUP,
        )
        sd_chimney(b, "Middle_EndStack" + side, s, ridge_d, 1.04, 1.25,
                   z_ridge - 1.7, height, group=GROUP)

    # Inferred hipped cheek. Retain the tie into Step_Link behind the alley.
    sd_box(b, "Middle_RightReturn", -31.90, -28.85, 226, 235, z_found, 80.8, MAT_WALL, GROUP)
    sd_box(b, "Middle_RightReturnCornice", -32, -28.75, 225.8, 235.1, 80.5, 80.95, MAT_TRIM, GROUP)
    sd_hip_roof(b, "Middle_RightReturnRoof", -31.8, -28.8, 225.85, 234.8,
                80.80, 85.95, inset_s=1.35, inset_d=2.55, group=GROUP)
    sd_box(b, "Middle_RightReturnWin", -30.9, -29.6, 225.85, 226.3, 75.5, 79.4, MAT_DARK, GROUP)


def _build_back_roof(b):
    """Build BackRoof: higher rear range (D=236..245.5) with 3 dormers & stepped gables."""
    z_found = P4_DATUMS["foundation_z"]
    s0 = P4_DATUMS["back_roof_s0"]  # -65.50
    s1 = P4_DATUMS["back_roof_s1"]  # -44.20
    d0 = P4_DATUMS["back_roof_d0"]  # 236.00 (4.0 m clear alley behind Middle, 19 m clear to Tall Tower)
    d1 = P4_DATUMS["back_roof_d1"]  # 245.50
    z_eave = P4_DATUMS["back_roof_eave_z"]  # 93.80
    z_ridge = P4_DATUMS["back_roof_ridge_z"]  # 99.65

    # Foundation, lower wall & upper articulated wall
    sd_box(b, "BackRoof_Foundation", s0 - 0.30, s1 + 0.30, d0 - 0.30, d1 + 0.30, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "BackRoof_Body", s0, s1, d0, d1, 64.0, z_eave, MAT_WALL, GROUP)
    sd_box(b, "BackRoof_Band", s0 - 0.18, s1 + 0.18, d0 - 0.20, d1 + 0.18, 88.8, 89.2, MAT_TRIM, GROUP)
    sd_box(b, "BackRoof_EaveCornice", s0 - 0.24, s1 + 0.24, d0 - 0.28, d1 + 0.24, z_eave - 0.34, z_eave + 0.06, MAT_TRIM, GROUP)

    # Upper arched clerestory window recesses along the visible front wall (Z=89.6..93.0)
    for k in range(5):
        sk = s0 + 2.3 + k * 4.15
        sd_box(b, f"BackRoof_Win_{k}", sk - 0.95, sk + 0.95, d0 - 0.08, d0 + 0.16, 89.6, 92.8, MAT_DARK, GROUP)
        sd_box(b, f"BackRoof_Mul_{k}", sk - 0.10, sk + 0.10, d0 - 0.10, d0 + 0.05, 89.6, 92.6, MAT_TRIM, GROUP)

    # Pitched slate roof & crow-stepped end gables
    sd_gable(b, "BackRoofRoof", s0 + 0.55, s1 - 0.55, d0 + 0.12, d1 - 0.12, z_eave, z_ridge, cross=False, mat=MAT_SLATE, group=GROUP)
    sd_crow_stepped_gable(
        b,
        "BackRoof_GableL",
        s0 - 0.06,
        s0 + 0.65,
        d0 - 0.08,
        d1 + 0.08,
        z_eave,
        z_ridge,
        steps=5,
        cross=False,
        parapet_extra=0.36,
        finial_h=0.65,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )
    sd_crow_stepped_gable(
        b,
        "BackRoof_GableR",
        s1 - 0.65,
        s1 + 0.06,
        d0 - 0.08,
        d1 + 0.08,
        z_eave,
        z_ridge,
        steps=5,
        cross=False,
        parapet_extra=0.36,
        finial_h=0.55,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )

    # Three steep gabled stone dormers on the front slope (winter x=1965, 2045, 2125, v=900..960)
    for di, sc in enumerate([-59.6, -55.4, -51.2]):
        sd_dormer(
            b,
            f"BackRoof_Dormer_{di}",
            sc=sc,
            d_front=d0 + 0.25,
            d_back=d0 + 4.30,
            width=2.10,
            z_base=z_eave - 0.20,
            z_eave=z_eave + 1.85,
            z_peak=z_eave + 3.55,
            group=GROUP,
        )


def _build_step_and_cross(b):
    """Build Step (upper rear wing v=840), crenellated wall link, and forward crow-stepped Cross."""
    z_found = P4_DATUMS["foundation_z"]

    # 1. Crenellated parapet wall linking Middle's rear to Step (winter x=2520..2650, v=950..1040)
    sd_box(b, "Step_LinkWall", -32.2, -27.6, 234.5, 238.5, z_found, 91.8, MAT_WALL, GROUP)
    sd_box(b, "Step_LinkCornice", -32.3, -27.5, 234.3, 238.6, 91.5, 91.95, MAT_TRIM, GROUP)
    for k in range(3):
        sm = -31.5 + k * 1.45
        sd_box(b, f"Step_LinkMerlon_{k}", sm - 0.42, sm + 0.42, 234.5, 235.2, 91.95, 93.0, MAT_WALL, GROUP)
        sd_box(b, f"Step_LinkMerlonCap_{k}", sm - 0.46, sm + 0.46, 234.45, 235.25, 93.0, 93.14, MAT_TRIM, GROUP)

    # 2. Step upper range (S=-28.0..-14.0, D=234.5..243.5, ridge Z=99.55 -> winter v=840)
    s0 = P4_DATUMS["step_s0"]  # -28.0
    s1 = P4_DATUMS["step_s1"]  # -14.0
    d0 = P4_DATUMS["step_d0"]  # 234.5
    d1 = P4_DATUMS["step_d1"]  # 243.5
    z_eave = P4_DATUMS["step_eave_z"]  # 93.80
    z_ridge = P4_DATUMS["step_ridge_z"]  # 99.55

    sd_box(b, "Step_Foundation", s0 - 0.30, s1 + 0.30, d0 - 0.30, d1 + 0.30, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "Step_Body", s0, s1, d0, d1, 64.0, z_eave, MAT_WALL, GROUP)
    sd_box(b, "Step_Band", s0 - 0.16, s1 + 0.16, d0 - 0.20, d1 + 0.16, 88.6, 89.0, MAT_TRIM, GROUP)
    sd_box(b, "Step_EaveCornice", s0 - 0.22, s1 + 0.22, d0 - 0.26, d1 + 0.22, z_eave - 0.32, z_eave + 0.06, MAT_TRIM, GROUP)

    for k in range(3):
        sk = s0 + 2.4 + k * 4.5
        sd_box(b, f"Step_Win_{k}", sk - 0.90, sk + 0.90, d0 - 0.08, d0 + 0.15, 89.4, 92.6, MAT_DARK, GROUP)

    sd_gable(b, "StepRoof", s0 + 0.55, s1 - 0.25, d0 + 0.10, d1 - 0.10, z_eave, z_ridge, cross=False, mat=MAT_SLATE, group=GROUP)
    sd_crow_stepped_gable(
        b,
        "Step_GableL",
        s0 - 0.06,
        s0 + 0.65,
        d0 - 0.08,
        d1 + 0.08,
        z_eave,
        z_ridge,
        steps=5,
        cross=False,
        parapet_extra=0.35,
        finial_h=0.55,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )
    # Two steep roof dormers on Step's front slope (winter x=2720, 2815)
    for di, sc in enumerate([-23.4, -18.2]):
        sd_dormer(
            b,
            f"Step_Dormer_{di}",
            sc=sc,
            d_front=d0 + 0.22,
            d_back=d0 + 4.10,
            width=2.15,
            z_base=z_eave - 0.15,
            z_eave=z_eave + 1.85,
            z_peak=z_eave + 3.55,
            group=GROUP,
        )
    # Modest stone chimney stack on Step ridge (kept <= Z=102.2 so below.png stays well below v=190)
    sd_chimney(b, "Step_Chimney", -21.0, d1 - 1.2, 1.35, 1.10, z_ridge - 1.0, 102.2, group=GROUP)

    # Connecting shoulder bay from Step (S=-14.0) to MiddleSpire stair turret (S=-7.2)
    sd_box(b, "Step_RightShoulder", -14.4, -7.2, 235.5, 243.0, z_found, 91.5, MAT_WALL, GROUP)
    sd_box(b, "Step_RightShoulderCornice", -14.5, -7.1, 235.3, 243.1, 91.2, 91.6, MAT_TRIM, GROUP)
    sd_gable(b, "Step_RightShoulderRoof", -14.3, -7.3, 235.6, 242.9, 91.5, 96.4, cross=False, mat=MAT_SLATE, group=GROUP)

    # 3. Forward crow-stepped Cross-gable seated cleanly into Step (S=-22.6..-11.4, D=222.5..235.0)
    cs0 = P4_DATUMS["cross_s0"]  # -22.60
    cs1 = P4_DATUMS["cross_s1"]  # -11.40
    cd0 = P4_DATUMS["cross_d0"]  # 222.50
    cd1 = P4_DATUMS["cross_d1"]  # 235.00
    cz_eave = P4_DATUMS["cross_eave_z"]  # 80.50
    cz_ridge = P4_DATUMS["cross_ridge_z"]  # 87.00
    csm = (cs0 + cs1) / 2.0  # -17.00

    sd_box(b, "Cross_Foundation", cs0 - 0.30, cs1 + 0.30, cd0 - 0.30, cd1 + 0.20, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "Cross_Body", cs0, cs1, cd0 + 0.55, cd1, 64.0, cz_eave, MAT_WALL, GROUP)
    # Front wall with recessed arched gable window
    sd_box(b, "Cross_FrontLow", cs0, cs1, cd0, cd0 + 0.60, 64.0, 74.6, MAT_WALL, GROUP)
    sd_box(b, "Cross_FrontPierL", cs0, csm - 1.65, cd0, cd0 + 0.60, 74.6, cz_eave, MAT_WALL, GROUP)
    sd_box(b, "Cross_FrontPierR", csm + 1.65, cs1, cd0, cd0 + 0.60, 74.6, cz_eave, MAT_WALL, GROUP)
    sd_box(b, "Cross_FrontSill", cs0 - 0.14, cs1 + 0.14, cd0 - 0.16, cd0 + 0.60, 74.4, 74.8, MAT_TRIM, GROUP)
    sd_box(b, "Cross_FrontBack", csm - 1.60, csm + 1.60, cd0 + 0.45, cd0 + 0.60, 74.7, 79.8, MAT_DARK, GROUP)
    sd_box(b, "Cross_FrontMul", csm - 0.11, csm + 0.11, cd0 + 0.18, cd0 + 0.48, 74.8, 79.4, MAT_TRIM, GROUP)
    sd_pointed_arch_spandrel(
        b,
        "Cross_FrontArch",
        csm - 1.65,
        csm + 1.65,
        cd0,
        cd0 + 0.60,
        z_spring=78.10,
        z_head=79.85,
        z_top=cz_eave,
        open_width=3.18,
        segs=4,
        along_d=False,
        mat=MAT_WALL,
        group=GROUP,
    )
    sd_box(b, "Cross_EaveCornice", cs0 - 0.20, cs1 + 0.20, cd0 - 0.18, cd1 + 0.10, cz_eave - 0.28, cz_eave + 0.06, MAT_TRIM, GROUP)

    sd_crow_stepped_gable(
        b,
        "Cross_FrontStep",
        cs0 - 0.06,
        cs1 + 0.06,
        cd0 - 0.08,
        cd0 + 0.66,
        cz_eave,
        cz_ridge,
        steps=6,
        cross=True,
        parapet_extra=0.32,
        finial_h=0.45,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )
    sd_gable(b, "CrossRoof", cs0 + 0.08, cs1 - 0.08, cd0 + 0.45, cd1 + 0.50, cz_eave, cz_ridge, cross=True, mat=MAT_SLATE, group=GROUP)

    # Lower staggered front bay on Cross left flank (clears Cross arched front window cleanly)
    sd_box(b, "Cross_ForeBay", -22.5, -18.2, 218.5, 223.0, z_found, 76.2, MAT_WALL, GROUP)
    sd_box(b, "Cross_ForeBayCornice", -22.6, -18.1, 218.3, 223.0, 75.9, 76.3, MAT_TRIM, GROUP)
    sd_gable(b, "Cross_ForeBayRoof", -22.4, -18.3, 218.6, 223.2, 76.2, 79.8, cross=True, mat=MAT_SLATE, group=GROUP)


def _build_end_gable_and_right_link(b):
    """Build RightLink (MiddleSpire -> P3_HighCone) and crow-stepped EndGable (apex ~3265, 925)."""
    z_found = P4_DATUMS["foundation_z"]

    # 1. Rear linking range bridging MiddleSpire (S=-4.33, D=240) cleanly into P3_HighCone (S=16.61, D=233.36)
    # Verified in UN coords: U >= 16.2, N >= 22.6 -> completely outside the 11.65 m courtyard (U <= 14.0, N <= 18.0)!
    rs0 = P4_DATUMS["right_link_s0"]  # -2.50
    rs1 = P4_DATUMS["right_link_s1"]  # 15.20 (embeds cleanly into HighCone shaft S=13.26..19.96)
    rd0 = P4_DATUMS["right_link_d0"]  # 230.50
    rd1 = P4_DATUMS["right_link_d1"]  # 239.50
    rz_eave = P4_DATUMS["right_link_eave_z"]  # 91.50
    rz_ridge = P4_DATUMS["right_link_ridge_z"]  # 97.30

    sd_box(b, "RightLink_Foundation", rs0 - 0.30, rs1 + 0.30, rd0 - 0.30, rd1 + 0.30, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "RightLink_Body", rs0, rs1, rd0, rd1, 64.0, rz_eave, MAT_WALL, GROUP)
    sd_box(b, "RightLink_Band", rs0 - 0.16, rs1 + 0.16, rd0 - 0.20, rd1 + 0.16, 86.4, 86.8, MAT_TRIM, GROUP)
    sd_box(b, "RightLink_EaveCornice", rs0 - 0.22, rs1 + 0.22, rd0 - 0.26, rd1 + 0.22, rz_eave - 0.30, rz_eave + 0.06, MAT_TRIM, GROUP)
    for k in range(3):
        sk = rs0 + 3.2 + k * 5.2
        sd_box(b, f"RightLink_Win_{k}", sk - 0.90, sk + 0.90, rd0 - 0.08, rd0 + 0.15, 87.2, 90.4, MAT_DARK, GROUP)

    # Hipped slate roof so the right slope descends cleanly into HighCone's left flank (winter x=3405..3475)
    sd_hip_roof(
        b,
        "RightLinkRoof",
        rs0 - 0.10,
        rs1 + 0.10,
        rd0 - 0.10,
        rd1 + 0.10,
        rz_eave,
        rz_ridge,
        inset_s=3.40,
        inset_d=4.40,
        mat=MAT_SLATE,
        group=GROUP,
    )

    # 2. Prominent crow-stepped EndGable projecting forward from RightLink (winter apex ~3265, 925)
    es0 = P4_DATUMS["end_gable_s0"]  # -0.80
    es1 = P4_DATUMS["end_gable_s1"]  # 9.20
    ed0 = P4_DATUMS["end_gable_d0"]  # 224.50
    ed1 = P4_DATUMS["end_gable_d1"]  # 236.00
    ez_eave = P4_DATUMS["end_gable_eave_z"]  # 86.80
    ez_ridge = P4_DATUMS["end_gable_ridge_z"]  # 95.30
    esm = (es0 + es1) / 2.0  # 4.20

    sd_box(b, "EndGable_Foundation", es0 - 0.30, es1 + 0.30, ed0 - 0.30, ed1 + 0.20, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "EndGable_Body", es0, es1, ed0 + 0.65, ed1, 64.0, ez_eave, MAT_WALL, GROUP)
    # Front wall with recessed tall Gothic window
    sd_box(b, "EndGable_FrontLow", es0, es1, ed0, ed0 + 0.70, 64.0, 78.6, MAT_WALL, GROUP)
    sd_box(b, "EndGable_FrontPierL", es0, esm - 1.75, ed0, ed0 + 0.70, 78.6, ez_eave, MAT_WALL, GROUP)
    sd_box(b, "EndGable_FrontPierR", esm + 1.75, es1, ed0, ed0 + 0.70, 78.6, ez_eave, MAT_WALL, GROUP)
    sd_box(b, "EndGable_FrontSill", es0 - 0.16, es1 + 0.16, ed0 - 0.16, ed0 + 0.70, 78.4, 78.85, MAT_TRIM, GROUP)
    sd_box(b, "EndGable_FrontBack", esm - 1.70, esm + 1.70, ed0 + 0.54, ed0 + 0.70, 78.75, 86.0, MAT_DARK, GROUP)
    sd_box(b, "EndGable_FrontMul", esm - 0.11, esm + 0.11, ed0 + 0.20, ed0 + 0.58, 78.85, 85.4, MAT_TRIM, GROUP)
    sd_pointed_arch_spandrel(
        b,
        "EndGable_FrontArch",
        esm - 1.75,
        esm + 1.75,
        ed0,
        ed0 + 0.70,
        z_spring=83.60,
        z_head=86.10,
        z_top=ez_eave,
        open_width=3.38,
        segs=4,
        along_d=False,
        mat=MAT_WALL,
        group=GROUP,
    )
    sd_box(b, "EndGable_EaveCornice", es0 - 0.22, es1 + 0.22, ed0 - 0.20, ed1 + 0.10, ez_eave - 0.30, ez_eave + 0.06, MAT_TRIM, GROUP)

    sd_crow_stepped_gable(
        b,
        "EndGable_FrontStep",
        es0 - 0.06,
        es1 + 0.06,
        ed0 - 0.08,
        ed0 + 0.74,
        ez_eave,
        ez_ridge,
        steps=7,
        cross=True,
        parapet_extra=0.35,
        finial_h=0.55,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )
    sd_gable(b, "EndGableRoof", es0 + 0.08, es1 - 0.08, ed0 + 0.50, ed1 + 0.50, ez_eave, ez_ridge, cross=True, mat=MAT_SLATE, group=GROUP)

    # Lower right shoulder wing settling down toward HighCone's base (S=8.8..14.0, D=226.5..233.5)
    sd_box(b, "EndGable_RightBay", 8.8, 14.0, 226.5, 233.5, z_found, 84.6, MAT_WALL, GROUP)
    sd_box(b, "EndGable_RightBayCornice", 8.7, 14.1, 226.3, 233.6, 84.3, 84.7, MAT_TRIM, GROUP)
    sd_gable(b, "EndGable_RightBayRoof", 8.9, 13.9, 226.6, 233.4, 84.6, 89.2, cross=False, mat=MAT_SLATE, group=GROUP)


def build(b):
    """Build all Pass 4 Middle Roof architectural shells."""
    _build_middle_seven_bay(b)
    _build_back_roof(b)
    _build_step_and_cross(b)
    _build_end_gable_and_right_link(b)
