"""Middle roofs: 7-bay windowed frontage, BackRoof, Step, Cross, EndGable & RightLink.

Built at coherent primary architectural shell detail matching native winter grids:
- Middle: seven recessed pointed-arch Gothic window bays at measured 3.40 m pitch
  (S=-56.25..-32.45), corbelled eave cornice (2190, 1232), parapet lip (2190, 1202),
  steep slate roof (1950, 1053)-(2480, 1052), and crow-stepped end gables with finial.
- BackRoof: higher rear range (D=236..245.5, ridge Z=99.65 -> v=838) preserving the 4 m
  service alley behind Middle and 19 m clearance in front of the tall grand tower shaft,
  articulated with crow-stepped end gables and three steep roof dormers.
- Step & Cross: stepped upper range (v=840) with two dormers, crenellated connecting wall,
  and forward crow-stepped cross-gable seated cleanly into Step (apex 2805, 1120).
- EndGable & RightLink: prominent crow-stepped cross-gable (apex ~3265, 925) and rear
  linking roof bridging seamlessly from MiddleSpire into P3_HighCone's SE flank while
  keeping the 11.65 m intermediate courtyard, Great Hall and lawn sky completely untouched.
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
)

GROUP = "MiddleRoofs"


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

    # 3. Seven measured Gothic window bays on the front (NE) elevation (S=-56.25..-32.45)
    piers = [pier0 + k * pitch for k in range(8)]
    sd_box(b, "Middle_FrontEndL", s0, piers[0], d0, d0 + 0.75, z_sill, z_eave, MAT_WALL, GROUP)
    sd_box(b, "Middle_FrontEndR", piers[-1], s1, d0, d0 + 0.75, z_sill, z_eave, MAT_WALL, GROUP)

    pier_hw = 0.42
    for idx, (pa, pc) in enumerate(zip(piers, piers[1:])):
        # Vertical stone piers framing each bay
        sd_box(b, f"Middle_PierL_{idx}", pa, pa + pier_hw, d0, d0 + 0.75, z_sill, z_eave, MAT_WALL, GROUP)
        sd_box(b, f"Middle_PierR_{idx}", pc - pier_hw, pc, d0, d0 + 0.75, z_sill, z_eave, MAT_WALL, GROUP)
        # Projecting shallow buttress strip on each pier face (catches raking light & winter rhythm)
        sd_box(b, f"Middle_Butt_{idx}", pa - 0.18, pa + 0.18, d0 - 0.18, d0 + 0.04, 71.0, z_eave - 0.25, MAT_TRIM, GROUP)
        # Central stone mullion (2-light Gothic window)
        pm = (pa + pc) / 2.0
        sd_box(b, f"Middle_Mul_{idx}", pm - 0.12, pm + 0.12, d0 + 0.20, d0 + 0.64, z_sill + 0.10, z_eave - 1.05, MAT_TRIM, GROUP)
        # Dark recessed glazing backing
        sd_box(b, f"Middle_WinBack_{idx}", pa + pier_hw - 0.04, pc - pier_hw + 0.04, d0 + 0.58, d0 + 0.74, z_sill + 0.08, z_eave - 0.45, MAT_DARK, GROUP)
        # Pointed Gothic arch spandrel above each bay
        sd_pointed_arch_spandrel(
            b,
            f"Middle_Arch_{idx}",
            pa + pier_hw,
            pc - pier_hw,
            d0,
            d0 + 0.75,
            z_spring=z_eave - 1.95,
            z_head=z_eave - 0.55,
            z_top=z_eave,
            open_width=(pc - pa) - 2.0 * pier_hw - 0.06,
            segs=4,
            along_d=False,
            mat=MAT_WALL,
            group=GROUP,
        )
    # Final right pier buttress strip
    sd_box(b, "Middle_Butt_7", piers[-1] - 0.18, piers[-1] + 0.18, d0 - 0.18, d0 + 0.04, 71.0, z_eave - 0.25, MAT_TRIM, GROUP)

    # 4. Corbelled eave cornice (Z=82.05 -> winter 1232) & parapet/snow lip (Z=83.40 -> winter 1202)
    sd_box(b, "Middle_EaveCornice", s0 - 0.25, s1 + 0.25, d0 - 0.30, d1 + 0.25, z_eave - 0.32, z_eave + 0.12, MAT_TRIM, GROUP)
    # Low parapet / gutter curb along the front eave
    sd_box(b, "Middle_FrontParapet", s0 - 0.12, s1 + 0.12, d0 - 0.16, d0 + 0.38, z_eave + 0.10, z_par - 0.18, MAT_WALL, GROUP)
    sd_box(b, "Middle_FrontParapetCap", s0 - 0.18, s1 + 0.18, d0 - 0.22, d0 + 0.44, z_par - 0.18, z_par, MAT_TRIM, GROUP)

    # 5. Steep pitched slate roof matching winter ridge (1950, 1053)-(2480, 1052)
    sd_gable(b, "MiddleRoof", s0 + 0.55, s1 - 0.55, d0 + 0.22, d1 - 0.22, z_eave + 0.10, z_ridge, cross=False, mat=MAT_SLATE, group=GROUP)

    # 6. Crow-stepped end gables at both ends of Middle (winter right stepped gable x=2450..2530)
    sd_crow_stepped_gable(
        b,
        "Middle_GableL",
        s0 - 0.08,
        s0 + 0.68,
        d0 - 0.12,
        d1 + 0.12,
        z_eave,
        z_ridge,
        steps=6,
        cross=False,
        parapet_extra=0.38,
        finial_h=0.55,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )
    sd_crow_stepped_gable(
        b,
        "Middle_GableR",
        s1 - 0.68,
        s1 + 0.08,
        d0 - 0.12,
        d1 + 0.12,
        z_eave,
        z_ridge,
        steps=6,
        cross=False,
        parapet_extra=0.40,
        finial_h=0.95,  # Taller chimney/finial peak visible at winter (2475, 1020)
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )

    # 7. Recessed stepped right return wing linking Middle (S=-31.5) cleanly toward Step & Cross
    sd_box(b, "Middle_RightReturn", -31.90, -27.20, 224.20, 235.00, z_found, 80.80, MAT_WALL, GROUP)
    sd_box(b, "Middle_RightReturnCornice", -32.00, -27.10, 224.00, 235.10, 80.50, 80.95, MAT_TRIM, GROUP)
    sd_gable(b, "Middle_RightReturnRoof", -31.80, -27.30, 224.30, 234.80, 80.80, 86.10, cross=True, mat=MAT_SLATE, group=GROUP)
    sd_box(b, "Middle_RightReturnWin", -30.50, -28.60, 224.05, 224.30, 75.50, 79.40, MAT_DARK, GROUP)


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
