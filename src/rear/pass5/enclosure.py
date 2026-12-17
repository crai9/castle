"""Foreground lower enclosure: Drum, FrontWall, Projection, ChimneyGable, LowRoof, ShortReturn & Cluster0-3.

Replaces Pass 2's simple enclosure context blocks with coherent primary architectural shells
seated on the Z=50.0 m rock shelf (foundations embedded to Z=38.0 m), explicitly resolving
all three Pass 2 enclosure joint defects while keeping the hidden rear perimeter open:
1. Drum <-> FrontWall: FrontWall embeds solidly into Drum's right flank (eliminates 1.16 m gap).
2. Projection <-> ShortReturn: ShortReturn embeds 0.8 m into Projection's right flank (eliminates 0.16 m gap).
3. FrontWall <-> ChimneyGable: ChimneyGable sits at D=172.0 behind FrontWall (back face D~170.1),
   opening a ~1.8 m clear parapet walk behind the crenellations (eliminates 46 mm pinch).
"""

import math
import numpy as np

from .common import (
    MAT_CRAG,
    MAT_DARK,
    MAT_PAVING,
    MAT_RETAINING,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    P5_DATUMS,
    VIEW_ANGLE,
    crenellated_drum,
    local_xy,
    rock_crag,
    sd_box,
    sd_chimney,
    sd_crow_stepped_gable,
    sd_gable,
    sd_hip_roof,
    sd_pointed_arch_spandrel,
    xy,
)

GROUP = "ForegroundEnclosure"


def _build_drum(b):
    """Build the broad corbelled Drum tower (2231, 1668) and its stepped left side bastion."""
    z_found = P5_DATUMS["enclosure_found_z"]
    # Primary fortified drum tower (winter x=2080..2385, v=1630..2050)
    crenellated_drum(
        b,
        "Drum",
        sc=P5_DATUMS["drum_s"],
        dc=P5_DATUMS["drum_d"],
        r_shaft=4.42,
        r_crown=5.18,
        z_found=z_found,
        z_corbel_bot=66.45,
        z_parapet_bot=68.05,
        z_crown=P5_DATUMS["drum_crown_z"],  # 70.00 -> (2231, 1668)
        sides=20,
        n_merlons=12,
        n_corbels=24,
        slit_levels=[(58.0, 60.4), (62.5, 64.8)],
        group=GROUP,
    )
    # Lower stepped circular left flank bastion visible in winter at x=1975..2090, v=1725..1920
    crenellated_drum(
        b,
        "DrumLeftBastion",
        sc=-38.90,
        dc=175.20,
        r_shaft=3.05,
        r_crown=3.52,
        z_found=z_found,
        z_corbel_bot=62.50,
        z_parapet_bot=63.75,
        z_crown=65.40,
        sides=16,
        n_merlons=8,
        n_corbels=16,
        slit_levels=[(57.5, 59.6)],
        group=GROUP,
    )


def _build_front_wall_and_projection(b):
    """Build crenellated FrontWall (Drum -> Projection), parapet walk, lower ramp buttress & Projection."""
    z_found = P5_DATUMS["enclosure_found_z"]
    p0 = np.array(P5_DATUMS["front_wall_p0"], dtype=float)  # (-30.80, 170.50) embeds in Drum
    p1 = np.array(P5_DATUMS["front_wall_p1"], dtype=float)  # (-6.60, 168.00) embeds in Projection
    w0, w1 = xy(*p0), xy(*p1)
    vec = w1 - w0
    length = float(np.linalg.norm(vec))
    yaw = float(np.degrees(np.arctan2(vec[1], vec[0])))
    mid = (w0 + w1) / 2.0
    thick = 1.75

    # 1. Sloped curtain wall body rising gently left-to-right (winter 2385,1845 -> 2925,1800)
    # Built as a closed extruded quad prism so the crest slopes smoothly without stair-step gaps.
    u_dir = vec / length
    n_dir = np.array([-u_dir[1], u_dir[0]])  # Points +D (inward/rear)
    hw = thick / 2.0
    z_base_l, z_base_r = 63.35, 64.95
    # Four bottom corners at z_found, four top corners at sloped wall-walk parapet base
    c_fl = w0 - n_dir * hw
    c_fr = w1 - n_dir * hw
    c_br = w1 + n_dir * hw
    c_bl = w0 + n_dir * hw
    b.loft(
        "FrontWall_Body",
        [(*c_fl, z_found), (*c_fr, z_found), (*c_br, z_found), (*c_bl, z_found)],
        [(*c_fl, z_base_l), (*c_fr, z_base_r), (*c_br, z_base_r), (*c_bl, z_base_l)],
        mat=MAT_WALL,
        group=GROUP,
    )
    # Continuous dressed stone parapet stringcourse along the outer face
    b.loft(
        "FrontWall_Cornice",
        [(*(c_fl - n_dir * 0.14), z_base_l - 0.35), (*(c_fr - n_dir * 0.14), z_base_r - 0.35),
         (*(c_br + n_dir * 0.10), z_base_r - 0.35), (*(c_bl + n_dir * 0.10), z_base_l - 0.35)],
        [(*(c_fl - n_dir * 0.14), z_base_l + 0.04), (*(c_fr - n_dir * 0.14), z_base_r + 0.04),
         (*(c_br + n_dir * 0.10), z_base_r + 0.04), (*(c_bl + n_dir * 0.10), z_base_l + 0.04)],
        mat=MAT_TRIM,
        group=GROUP,
    )

    # Seven bold crenellated merlons with overhanging stone coping caps (matching winter x=2425..2875)
    n_merlons = 7
    for k in range(n_merlons):
        t = (k + 0.5) / n_merlons
        # Keep merlons cleanly between Drum's right flank and Projection's left wall
        ts = 0.10 + t * 0.84
        mc = w0 * (1.0 - ts) + w1 * ts - n_dir * (hw - 0.36)
        zb = z_base_l * (1.0 - ts) + z_base_r * ts
        zt = zb + 1.15
        b.box(f"FrontWall_Merlon_{k}", float(mc[0]), float(mc[1]), 1.65, 0.72, zb, zt - 0.16, yaw, MAT_WALL, GROUP)
        b.box(f"FrontWall_MerlonCap_{k}", float(mc[0]), float(mc[1]), 1.78, 0.84, zt - 0.18, zt, yaw, MAT_TRIM, GROUP)

    # Paved courtyard / parapet walk apron behind FrontWall at Z=50.0 m shelf (probed cleanly in assemble.py)
    sd_box(b, "FrontWall_InnerApron", -30.5, -5.0, 169.5, 173.5, z_found, 50.02, MAT_PAVING, GROUP)

    # Raking lower stone retaining terrace visible below FrontWall in winter ((2650,2030) -> (2940,1915))
    t_fl, t_fr = xy(-20.2, 164.8), xy(-7.8, 165.4)
    t_br, t_bl = xy(-7.8, 168.8), xy(-20.2, 168.8)
    b.loft(
        "FrontWall_LowerTerrace",
        [(*t_fl, z_found), (*t_fr, z_found), (*t_br, z_found), (*t_bl, z_found)],
        [(*t_fl, 56.2), (*t_fr, 60.2), (*t_br, 60.2), (*t_bl, 56.2)],
        mat=MAT_RETAINING,
        group=GROUP,
    )
    b.loft(
        "FrontWall_LowerTerraceCap",
        [(*t_fl, 56.1), (*t_fr, 60.1), (*t_br, 60.1), (*t_bl, 56.1)],
        [(*t_fl, 56.45), (*t_fr, 60.45), (*t_br, 60.45), (*t_bl, 56.45)],
        mat=MAT_TRIM,
        group=GROUP,
    )
    # Small projecting shed-roofed stair/garderobe outshot on FrontWall left-mid (winter x=2410..2530, v=1880..1990)
    sd_box(b, "FrontWall_ForeButtress", -26.8, -23.0, 165.4, 169.5, z_found, 61.2, MAT_WALL, GROUP)
    sd_gable(b, "FrontWall_ForeButtressRoof", -26.8, -23.0, 165.3, 169.6, 61.2, 62.6, cross=False, mat=MAT_SLATE, group=GROUP)

    # 2. Projecting hip-roofed guard bastion (Projection: winter x=2935..3085, peak 3015,1755)
    ps0 = P5_DATUMS["projection_s0"]  # -7.80
    ps1 = P5_DATUMS["projection_s1"]  # -3.40
    pd0 = P5_DATUMS["projection_d0"]  # 166.80
    pd1 = P5_DATUMS["projection_d1"]  # 171.80
    peave = P5_DATUMS["projection_eave_z"]  # 65.50
    ppeak = P5_DATUMS["projection_peak_z"]  # 67.48
    pm = (ps0 + ps1) / 2.0

    sd_box(b, "Projection_Foundation", ps0 - 0.25, ps1 + 0.25, pd0 - 0.25, pd1 + 0.25, z_found, 49.85, MAT_DARK, GROUP)
    sd_box(b, "Projection_Body", ps0, ps1, pd0 + 0.45, pd1, 50.0, peave, MAT_WALL, GROUP)
    # Front articulated upper wall with twin warm-lit arched windows (winter x=3015..3070, v=1840..1885)
    sd_box(b, "Projection_FrontLow", ps0, ps1, pd0, pd0 + 0.50, 50.0, 62.0, MAT_WALL, GROUP)
    sd_box(b, "Projection_FrontSill", ps0 - 0.14, ps1 + 0.14, pd0 - 0.14, pd0 + 0.50, 61.85, 62.15, MAT_TRIM, GROUP)
    sd_box(b, "Projection_FrontPierL", ps0, ps0 + 0.72, pd0, pd0 + 0.50, 62.0, peave, MAT_WALL, GROUP)
    sd_box(b, "Projection_FrontPierM", pm - 0.24, pm + 0.24, pd0, pd0 + 0.50, 62.0, peave, MAT_WALL, GROUP)
    sd_box(b, "Projection_FrontPierR", ps1 - 0.72, ps1, pd0, pd0 + 0.50, 62.0, peave, MAT_WALL, GROUP)
    sd_box(b, "Projection_FrontBackL", ps0 + 0.68, pm - 0.20, pd0 + 0.36, pd0 + 0.50, 62.1, 64.45, MAT_DARK, GROUP)
    sd_box(b, "Projection_FrontBackR", pm + 0.20, ps1 - 0.68, pd0 + 0.36, pd0 + 0.50, 62.1, 64.45, MAT_DARK, GROUP)
    sd_pointed_arch_spandrel(
        b, "Projection_ArchL", ps0 + 0.72, pm - 0.24, pd0, pd0 + 0.50,
        z_spring=63.65, z_head=64.55, z_top=peave, open_width=(pm - 0.24) - (ps0 + 0.72) - 0.06, segs=4, group=GROUP,
    )
    sd_pointed_arch_spandrel(
        b, "Projection_ArchR", pm + 0.24, ps1 - 0.72, pd0, pd0 + 0.50,
        z_spring=63.65, z_head=64.55, z_top=peave, open_width=(ps1 - 0.72) - (pm + 0.24) - 0.06, segs=4, group=GROUP,
    )
    # Recessed dark arch niche on left flank facing FrontWall
    sd_box(b, "Projection_LeftNiche", ps0 - 0.06, ps0 + 0.16, pd0 + 1.2, pd0 + 2.8, 62.2, 64.6, MAT_DARK, GROUP)
    sd_box(b, "Projection_Cornice", ps0 - 0.22, ps1 + 0.22, pd0 - 0.22, pd1 + 0.18, peave - 0.28, peave + 0.06, MAT_TRIM, GROUP)
    # Low hipped slate roof matching winter (3015, 1755)
    sd_hip_roof(
        b,
        "ProjectionCap",
        ps0 - 0.14,
        ps1 + 0.14,
        pd0 - 0.14,
        pd1 + 0.14,
        peave + 0.02,
        ppeak,
        inset_s=1.80,
        inset_d=2.10,
        mat=MAT_SLATE,
        group=GROUP,
    )


def _build_chimney_gable_and_low_roof(b):
    """Build crow-stepped ChimneyGable (D=172..182.5, clear of FrontWall) and extended LowRoof."""
    z_found = P5_DATUMS["enclosure_found_z"]

    # 1. Crow-stepped ChimneyGable (winter apex 2680,1599; chimney cap 2680,1530)
    cs0 = P5_DATUMS["chimney_gable_s0"]  # -23.50
    cs1 = P5_DATUMS["chimney_gable_s1"]  # -11.50
    cd0 = P5_DATUMS["chimney_gable_d0"]  # 172.00 (~1.8 m clear behind FrontWall)
    cd1 = P5_DATUMS["chimney_gable_d1"]  # 182.50 (ties into LowRoof)
    ceave = P5_DATUMS["chimney_gable_eave_z"]  # 66.70
    cridge = P5_DATUMS["chimney_gable_ridge_z"]  # 72.55
    csm = (cs0 + cs1) / 2.0  # -17.50

    sd_box(b, "ChimneyGable_Foundation", cs0 - 0.30, cs1 + 0.30, cd0 - 0.30, cd1 + 0.30, z_found, 49.85, MAT_DARK, GROUP)
    sd_box(b, "ChimneyGable_Body", cs0, cs1, cd0, cd1, 50.0, ceave, MAT_WALL, GROUP)
    # Restrained horizontal stringcourse & subtle shallow blind recess on gable front (no invented spring window)
    sd_box(b, "ChimneyGable_Band", cs0 - 0.18, cs1 + 0.18, cd0 - 0.18, cd1 + 0.10, 66.35, 66.75, MAT_TRIM, GROUP)
    sd_box(b, "ChimneyGable_BlindRecess", csm - 0.72, csm + 0.72, cd0 - 0.13, cd0 + 0.04, 67.15, 69.55, MAT_DARK, GROUP)

    # 8-step crow-stepped gable facing Camera A (winter x=2505..2855, v=1599..1765)
    sd_crow_stepped_gable(
        b,
        "ChimneyGable_FrontStep",
        cs0 - 0.08,
        cs1 + 0.08,
        cd0 - 0.10,
        cd0 + 0.72,
        ceave,
        cridge,
        steps=8,
        cross=True,
        parapet_extra=0.25,
        finial_h=0.0,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )
    # Heavy rectangular stone chimney stack crowning the gable peak (winter 2680, 1530)
    sd_chimney(b, "ChimneyGable_Chimney", csm, cd0 + 0.32, 2.35, 1.35, cridge - 0.80, P5_DATUMS["chimney_cap_z"], group=GROUP)
    # Pitched slate roof seated cleanly behind the crow-stepped gable & meeting LowRoof
    sd_gable(b, "ChimneyGableRoof", cs0 + 0.10, cs1 - 0.10, cd0 + 0.55, cd1 + 0.60, ceave, cridge, cross=True, mat=MAT_SLATE, group=GROUP)

    # 2. Long LowRoof hall range behind Drum & ChimneyGable (winter x=2200..3235, v=1445..1600)
    ls0 = P5_DATUMS["low_roof_s0"]  # -35.20
    ls1 = P5_DATUMS["low_roof_s1"]  # +1.80
    ld0 = P5_DATUMS["low_roof_d0"]  # 180.50
    ld1 = P5_DATUMS["low_roof_d1"]  # 192.00
    leave = P5_DATUMS["low_roof_eave_z"]  # 71.75
    lridge = P5_DATUMS["low_roof_ridge_z"]  # 76.55
    ldm = (ld0 + ld1) / 2.0  # 186.25

    sd_box(b, "LowRoof_Foundation", ls0 - 0.30, ls1 + 0.30, ld0 - 0.30, ld1 + 0.30, z_found, 49.85, MAT_DARK, GROUP)
    sd_box(b, "LowRoof_Body", ls0, ls1, ld0, ld1, 50.0, leave, MAT_WALL, GROUP)
    sd_box(b, "LowRoof_EaveCornice", ls0 - 0.22, ls1 + 0.22, ld0 - 0.26, ld1 + 0.22, leave - 0.32, leave + 0.08, MAT_TRIM, GROUP)
    # Small upper windows tucked below the front eave (visible between ChimneyGable and Cluster0)
    for k, sw in enumerate([-9.2, -5.8, -2.4]):
        sd_box(b, f"LowRoof_Win_{k}", sw - 0.65, sw + 0.65, ld0 - 0.08, ld0 + 0.14, 68.5, 70.6, MAT_DARK, GROUP)

    # Long slate roof with hipped left shoulder behind Drum and crow-stepped right gable at S=+1.8 (winter x=3195)
    sd_gable(b, "LowRoofRoof", ls0 + 0.55, ls1 - 0.55, ld0 + 0.12, ld1 - 0.12, leave, lridge, cross=False, mat=MAT_SLATE, group=GROUP)
    sd_crow_stepped_gable(
        b,
        "LowRoof_GableR",
        ls1 - 0.68,
        ls1 + 0.08,
        ld0 - 0.10,
        ld1 + 0.10,
        leave,
        lridge,
        steps=6,
        cross=False,
        parapet_extra=0.35,
        finial_h=0.55,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )
    sd_crow_stepped_gable(
        b,
        "LowRoof_GableL",
        ls0 - 0.08,
        ls0 + 0.65,
        ld0 - 0.10,
        ld1 + 0.10,
        leave,
        lridge,
        steps=5,
        cross=False,
        parapet_extra=0.30,
        finial_h=0.45,
        mat=MAT_WALL,
        trim_mat=MAT_TRIM,
        group=GROUP,
    )

    # Four stone chimney stacks along LowRoof ridge (matching winter x=2465, 2675, 2845, 3020)
    for ci, (sc_ch, z_ch) in enumerate([(-26.8, 78.6), (-18.6, 78.8), (-11.8, 78.7), (-4.9, 78.9)]):
        sd_chimney(b, f"LowRoof_Chimney_{ci}", sc_ch, ldm - 0.3, 1.55, 1.25, lridge - 0.9, z_ch, group=GROUP)
    # Lower front roof stack visible between Drum and ChimneyGable (winter x=2515, v=1575)
    sd_chimney(b, "LowRoof_SideChimney", -24.0, ld0 + 1.4, 1.35, 1.15, leave - 0.4, 75.4, group=GROUP)


def _build_short_return_and_clusters(b):
    """Build machicolated ShortReturn, four crenellated Cluster0-3 turrets, RightBastion & RightLowDrum."""
    z_found = P5_DATUMS["enclosure_found_z"]
    rs0 = P5_DATUMS["short_return_s0"]  # -4.20 (embeds 0.8 m solidly into Projection!)
    rs1 = P5_DATUMS["short_return_s1"]  # +10.50
    rd0 = P5_DATUMS["short_return_d0"]  # 169.30
    rd1 = P5_DATUMS["short_return_d1"]  # 172.60
    rtop = P5_DATUMS["short_return_top_z"]  # 66.95

    # 1. Machicolated battlemented bastion return wall connecting Projection through Cluster0-3
    sd_box(b, "ShortReturn_Foundation", rs0 - 0.25, rs1 + 0.25, rd0 - 0.25, rd1 + 0.25, z_found, 49.85, MAT_DARK, GROUP)
    sd_box(b, "ShortReturn_Wall", rs0, rs1, rd0, rd1, 50.0, rtop - 1.20, MAT_WALL, GROUP)
    # Overhanging machicolated gallery cornice & brackets (winter x=3175..3410, v=1780..1830)
    sd_box(b, "ShortReturn_MachFlare", rs0 - 0.12, rs1 + 0.12, rd0 - 0.55, rd1 + 0.12, rtop - 1.25, rtop - 0.65, MAT_TRIM, GROUP)
    for k in range(14):
        sk = rs0 + 0.65 + k * ((rs1 - rs0 - 1.30) / 13.0)
        sd_box(b, f"ShortReturn_Corbel_{k}", sk - 0.16, sk + 0.16, rd0 - 0.58, rd0 + 0.08, rtop - 2.35, rtop - 1.20, MAT_TRIM, GROUP)
    # Crenellated parapet along ShortReturn
    sd_box(b, "ShortReturn_ParapetBase", rs0, rs1, rd0 - 0.50, rd0 + 0.22, rtop - 0.65, rtop - 0.25, MAT_WALL, GROUP)
    for k in range(8):
        sk = rs0 + 0.90 + k * ((rs1 - rs0 - 1.80) / 7.0)
        sd_box(b, f"ShortReturn_Merlon_{k}", sk - 0.45, sk + 0.45, rd0 - 0.50, rd0 + 0.18, rtop - 0.25, rtop + 0.58, MAT_WALL, GROUP)
        sd_box(b, f"ShortReturn_MerlonCap_{k}", sk - 0.50, sk + 0.50, rd0 - 0.55, rd0 + 0.23, rtop + 0.56, rtop + 0.72, MAT_TRIM, GROUP)

    # 2. Four clustered crenellated turrets (Cluster0-3: winter x=3045, 3158, 3280, 3405)
    cluster_specs = [
        ("Cluster0", -4.72, 173.50, 1.88, 2.24, 71.45),
        ("Cluster1", -0.69, 169.50, 1.88, 2.24, 70.65),
        ("Cluster2", 3.64, 174.50, 1.96, 2.34, 72.20),
        ("Cluster3", 7.96, 171.50, 1.92, 2.28, 71.40),
    ]
    for cname, sc, dc, r_sh, r_cr, z_top in cluster_specs:
        crenellated_drum(
            b,
            cname,
            sc=sc,
            dc=dc,
            r_shaft=r_sh,
            r_crown=r_cr,
            z_found=z_found,
            z_corbel_bot=z_top - 2.60,
            z_parapet_bot=z_top - 1.45,
            z_crown=z_top,
            sides=12,
            n_merlons=6,
            n_corbels=12,
            slit_levels=[(62.0, 64.0), (66.0, 67.8)],
            group=GROUP,
        )

    # 3. Stepped right bastion wing & low cliff drum terminating cleanly into rock (no continuous curtain!)
    # Matches winter x=3455..3570 (v=1755) and x=3590..3705 (v=1890)
    sd_box(b, "RightBastion_Body", 9.4, 14.3, 170.0, 174.5, z_found, 65.8, MAT_WALL, GROUP)
    sd_box(b, "RightBastion_Cornice", 9.25, 14.45, 169.8, 174.6, 65.5, 65.9, MAT_TRIM, GROUP)
    for k in range(3):
        sk = 10.3 + k * 1.55
        sd_box(b, f"RightBastion_Merlon_{k}", sk - 0.44, sk + 0.44, 169.95, 170.65, 65.9, 66.95, MAT_WALL, GROUP)
        sd_box(b, f"RightBastion_MerlonCap_{k}", sk - 0.48, sk + 0.48, 169.90, 170.70, 66.92, 67.08, MAT_TRIM, GROUP)
    sd_box(b, "RightBastion_Slit", 11.4, 12.2, 169.92, 170.12, 61.8, 63.8, MAT_DARK, GROUP)

    crenellated_drum(
        b,
        "RightLowDrum",
        sc=16.20,
        dc=168.00,
        r_shaft=2.15,
        r_crown=2.48,
        z_found=36.0,
        z_corbel_bot=60.50,
        z_parapet_bot=61.55,
        z_crown=62.95,
        sides=14,
        n_merlons=6,
        n_corbels=12,
        slit_levels=[(57.2, 59.0)],
        group=GROUP,
    )
    # Sculpted rock crag shoulder cradling RightLowDrum & DrumLeftBastion into the hillside
    rock_crag(b, "Enclosure_CragRight", 19.2, 166.0, 5.8, 5.2, 34.0, 48.0, 53.5, 16.0, mat=MAT_CRAG, group=GROUP)
    rock_crag(b, "Enclosure_CragLeft", -42.5, 170.5, 6.2, 5.4, 34.0, 47.0, 52.8, -14.0, mat=MAT_CRAG, group=GROUP)


def build(b):
    """Build all Pass 5 Foreground Enclosure architectural shells."""
    _build_drum(b)
    _build_front_wall_and_projection(b)
    _build_chimney_gable_and_low_roof(b)
    _build_short_return_and_clusters(b)
