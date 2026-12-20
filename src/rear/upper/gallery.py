"""High northern range shell, roof geometry, and 2.70 m structural bay rhythm.

Footprint inherits Alternative A (U = -26.0..11.90, N = 18.0..28.0), preserving
the 11.65 m clear separation behind the existing garden arcade (N = 6.35).
Both the rear (NE) and garden-facing (SW) elevations are articulated at primary
architectural shell detail so the range reads coherently from every camera.
"""

from .common import (
    DATUMS,
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
)

GROUP = "HighRange"


# First shared NE pier in the pivoted winter assembly. Keep the older
# standalone gallery datum independent of this measured elevation.
WINTER_FIRST_PIER = -24.50


def _crenellations(b, prefix, u0, u1, n0, n1, z_base, z_top, pitch=1.35, width=0.82):
    """Add evenly spaced battlements along gallery U."""
    count = max(1, int(round((u1 - u0) / pitch)))
    step = (u1 - u0) / count
    for i in range(count):
        um = u0 + (i + 0.5) * step
        hw = min(width / 2.0, step * 0.34)
        b.gbox(f"{prefix}_{i}", um - hw, um + hw, n0, n1, z_base, z_top, mat=MAT_WALL, group=GROUP)
        b.gbox(
            f"{prefix}_{i}_Cap",
            um - hw - 0.05,
            um + hw + 0.05,
            n0 - 0.04,
            n1 + 0.04,
            z_top,
            z_top + 0.08,
            mat=MAT_TRIM,
            group=GROUP,
        )


def build(b, *, lantern_end=None):
    """Build the high northern gallery shell, upper rows, lower arcade and roof."""
    u0 = DATUMS["range_u_right"]  # -26.0
    u1 = DATUMS["range_u_left"] if lantern_end is None else lantern_end
    n_back = DATUMS["range_back_n"]  # 18.0 (SW garden face)
    n_front = DATUMS["range_front_n"]  # 28.0 (NE rear face)
    z_found = DATUMS["foundation_z"]  # 56.0
    z_terr = DATUMS["terrace_z"]  # 64.0
    z_plinth = 67.20
    z_arc_top = DATUMS["lower_arcade_z"]  # 96.80
    z_low = DATUMS["lower_row_sill"]  # 97.90
    z_low_h = DATUMS["lower_row_head"]  # 100.75
    z_mid_b = 101.20
    z_mid = DATUMS["mid_band_top"]  # 102.15
    z_up_h = DATUMS["upper_row_head"]  # 104.15
    z_eave = DATUMS["eave_z"]  # 104.70
    z_par = DATUMS["parapet_z"]  # 105.30
    z_ridge = DATUMS["ridge_z"]  # 107.00

    # 1. Foundation & battered stone plinth (embedded 8 m below terrace to Z=56)
    b.gbox("HighRange_Foundation", u0, u1, n_back - 0.35, n_front + 0.35, z_found, z_terr + 0.2, MAT_DARK, GROUP)
    b.gbox("HighRange_Plinth", u0, u1, n_back - 0.25, n_front + 0.25, z_terr, z_plinth, MAT_TRIM, GROUP)

    # 2. Recessed masonry cores (lower grand arcade stage + upper twin-row stage)
    # Recessed 1.05 m on NE face (lower) and 0.95 m (upper), 0.70 m on SW garden face.
    b.gbox("HighRange_LowerCore", u0, u1, n_back + 0.70, n_front - 1.05, z_plinth, z_arc_top, MAT_WALL, GROUP)
    b.gbox("HighRange_UpperCore", u0, u1, n_back + 0.65, n_front - 0.95, z_arc_top, z_eave, MAT_WALL, GROUP)

    # Solid interior wall floor slab & cornice band at gallery floor (Z=96.8..97.9)
    b.gbox("HighRange_FloorBand", u0, u1, n_back - 0.22, n_front + 0.30, z_arc_top, z_low, MAT_TRIM, GROUP)
    # Mid stringcourse band between lower and upper rows (Z=101.20..102.15)
    b.gbox("HighRange_MidBand", u0, u1, n_back - 0.15, n_front + 0.16, z_mid_b, z_mid, MAT_WALL, GROUP)
    b.gbox("HighRange_MidCornice", u0, u1, n_back - 0.24, n_front + 0.28, z_mid - 0.34, z_mid, MAT_TRIM, GROUP)
    # Eave corbelled cornice (Z=104.42..104.75)
    b.gbox("HighRange_EaveCornice", u0, u1, n_back - 0.30, n_front + 0.34, z_eave - 0.28, z_eave + 0.05, MAT_TRIM, GROUP)

    # 3. Upper two rows of openings at measured 2.70 m bay pitch (anchored to winter piers)
    pitch = DATUMS["bay_pitch"]
    first = -24.30 if lantern_end is None else WINTER_FIRST_PIER
    piers = [first + k * pitch for k in range(14)]
    piers = [u for u in piers if u < u1 - 0.45]
    bounds = [u0] + piers + [u1]

    # Build both NE (rear) and SW (garden-facing) upper elevations
    for side, n_in, n_out, dark_n0, dark_n1 in [
        ("NE", n_front - 0.95, n_front, n_front - 0.98, n_front - 0.86),
        ("SW", n_back, n_back + 0.65, n_back + 0.56, n_back + 0.68),
    ]:
        # Continuous sill ledges
        s0, s1 = (n_out - 0.15, n_out + 0.14) if side == "NE" else (n_in - 0.14, n_in + 0.15)
        b.gbox(f"HighRange_{side}_LowSill", u0, u1, s0, s1, z_low, z_low + 0.20, MAT_TRIM, GROUP)
        b.gbox(f"HighRange_{side}_UpSill", u0, u1, s0, s1, z_mid, z_mid + 0.18, MAT_TRIM, GROUP)

        for idx, (a, c) in enumerate(zip(bounds, bounds[1:])):
            span = c - a
            # Narrow end returns stay solid masonry
            if span < (1.45 if lantern_end is not None else 1.60):
                b.gbox(f"HighRange_{side}_EndLow_{idx}", a, c, n_in, n_out, z_low, z_mid_b, MAT_WALL, GROUP)
                b.gbox(f"HighRange_{side}_EndUp_{idx}", a, c, n_in, n_out, z_mid, z_eave, MAT_WALL, GROUP)
                continue

            winter = side == "NE" and lantern_end is not None
            pier_hw = 0.36 if winter and span > 2 else 0.26
            open_w = span - 2.0 * pier_hw
            # Piers on each bay side
            b.gbox(f"HighRange_{side}_LowPierL_{idx}", a, a + pier_hw, n_in, n_out, z_low, z_mid_b, MAT_WALL, GROUP)
            b.gbox(f"HighRange_{side}_LowPierR_{idx}", c - pier_hw, c, n_in, n_out, z_low, z_mid_b, MAT_WALL, GROUP)
            b.gbox(f"HighRange_{side}_UpPierL_{idx}", a, a + pier_hw, n_in, n_out, z_mid, z_eave, MAT_WALL, GROUP)
            b.gbox(f"HighRange_{side}_UpPierR_{idx}", c - pier_hw, c, n_in, n_out, z_mid, z_eave, MAT_WALL, GROUP)

            # Central mullion pier inside each 2.70 m bay (bifora rhythm seen in winter)
            um = (a + c) / 2.0
            m_n0, m_n1 = (n_in + 0.12, n_out - 0.28) if side == "NE" else (n_in + 0.14, n_out - 0.12)
            half = 0.055 if winter else 0.11
            if winter:
                m_n0, m_n1 = n_in + 0.06, n_out - 0.33
            b.gbox(f"HighRange_{side}_LowMul_{idx}", um - half, um + half, m_n0, m_n1, z_low + 0.20, z_low_h + 0.03 if winter else z_low_h - 0.10, MAT_TRIM, GROUP)
            b.gbox(f"HighRange_{side}_UpMul_{idx}", um - half, um + half, m_n0, m_n1, z_mid + 0.18, z_up_h + 0.03 if winter else z_up_h - 0.10, MAT_TRIM, GROUP)

            # Pointed arch spandrels above openings
            b.pointed_arch_spandrel(
                f"HighRange_{side}_LowArch_{idx}",
                a + pier_hw,
                c - pier_hw,
                n_in,
                n_out,
                z_low + (2.27 if winter else 1.85),
                z_low_h,
                z_mid_b,
                open_w,
                segs=4,
                mat=MAT_WALL,
                group=GROUP,
            )
            b.pointed_arch_spandrel(
                f"HighRange_{side}_UpArch_{idx}",
                a + pier_hw,
                c - pier_hw,
                n_in,
                n_out,
                z_mid + (1.54 if winter else 1.15),
                z_up_h,
                z_eave,
                open_w,
                segs=4,
                mat=MAT_WALL,
                group=GROUP,
            )
            # Carry the winter sills right back to the glass and mullion feet.
            if winter:
                for row, z in enumerate((z_low, z_mid)):
                    b.gbox(f"HighRange_NE_Cill{row}_{idx}", a, c, n_in, n_out + 0.20, z - 0.03, z + 0.21, MAT_TRIM, GROUP)
            # Dark recessed opening backing
            b.gbox(
                f"HighRange_{side}_LowRec_{idx}",
                a + pier_hw + 0.04,
                c - pier_hw - 0.04,
                dark_n0,
                dark_n1,
                z_low + 0.20,
                z_low_h - 0.05,
                MAT_DARK,
                GROUP,
            )
            b.gbox(
                f"HighRange_{side}_UpRec_{idx}",
                a + pier_hw + 0.04,
                c - pier_hw - 0.04,
                dark_n0,
                dark_n1,
                z_mid + 0.18,
                z_up_h - 0.05,
                MAT_DARK,
                GROUP,
            )

    # 4. Lower grand arcade & buttressed substructure (5.40 m rhythm = 2x upper pitch)
    # Primary buttresses align with every second upper pier.
    major_piers = piers[::2]  # 7 primary piers at 5.40 m intervals
    major_bounds = [u0] + major_piers + [u1]

    # Horizontal sub-band on NE face separating upper grand pointed arches (Z=84..96.8) from substructure (Z=67.2..84)
    z_sub = 84.00
    b.gbox("HighRange_NE_SubBand", u0, u1, n_front - 1.10, n_front + 0.12, z_sub - 0.45, z_sub, MAT_TRIM, GROUP)
    # Horizontal stringcourses on SW garden face aligned with existing garden arcade levels (79.2 & 88.5)
    b.gbox("HighRange_SW_Band79", u0, u1, n_back - 0.20, n_back + 0.72, 78.90, 79.35, MAT_TRIM, GROUP)
    b.gbox("HighRange_SW_Band88", u0, u1, n_back - 0.22, n_back + 0.72, 88.35, 88.85, MAT_TRIM, GROUP)

    for idx, (a, c) in enumerate(zip(major_bounds, major_bounds[1:])):
        span = c - a
        if span < 2.2:
            b.gbox(f"HighRange_NE_EndSub_{idx}", a, c, n_front - 1.05, n_front, z_plinth, z_arc_top, MAT_WALL, GROUP)
            b.gbox(f"HighRange_SW_EndSub_{idx}", a, c, n_back, n_back + 0.70, z_plinth, z_arc_top, MAT_WALL, GROUP)
            continue

        # NE Rear Face: bold deep pointed-arch grand arcade bay (Z=84.0..96.8) + lower blind recess (Z=67.2..83.55)
        p_hw = 0.50
        open_w = span - 2.0 * p_hw
        b.gbox(f"HighRange_NE_ArcPierL_{idx}", a, a + p_hw, n_front - 1.05, n_front, z_plinth, z_arc_top, MAT_WALL, GROUP)
        b.gbox(f"HighRange_NE_ArcPierR_{idx}", c - p_hw, c, n_front - 1.05, n_front, z_plinth, z_arc_top, MAT_WALL, GROUP)
        b.pointed_arch_spandrel(
            f"HighRange_NE_GrandArch_{idx}",
            a + p_hw,
            c - p_hw,
            n_front - 1.05,
            n_front,
            92.20,
            95.95,
            z_arc_top,
            open_w,
            segs=6,
            mat=MAT_WALL,
            group=GROUP,
        )
        b.gbox(
            f"HighRange_NE_GrandRec_{idx}",
            a + p_hw + 0.08,
            c - p_hw - 0.08,
            n_front - 1.08,
            n_front - 0.94,
            z_sub,
            95.80,
            MAT_DARK,
            GROUP,
        )
        # Lower substructure blind pointed arch (Z=67.2..83.55)
        b.pointed_arch_spandrel(
            f"HighRange_NE_SubArch_{idx}",
            a + p_hw,
            c - p_hw,
            n_front - 1.05,
            n_front - 0.35,
            79.00,
            82.40,
            z_sub - 0.45,
            open_w,
            segs=5,
            mat=MAT_WALL,
            group=GROUP,
        )

        # SW Garden Face: coherent Gothic blind arcade bays so the range reads naturally behind the garden
        sw_hw = 0.45
        sw_w = span - 2.0 * sw_hw
        b.gbox(f"HighRange_SW_PierL_{idx}", a, a + sw_hw, n_back, n_back + 0.70, z_plinth, z_arc_top, MAT_WALL, GROUP)
        b.gbox(f"HighRange_SW_PierR_{idx}", c - sw_hw, c, n_back, n_back + 0.70, z_plinth, z_arc_top, MAT_WALL, GROUP)
        b.pointed_arch_spandrel(
            f"HighRange_SW_HighArch_{idx}",
            a + sw_hw,
            c - sw_hw,
            n_back,
            n_back + 0.70,
            92.50,
            95.60,
            z_arc_top,
            sw_w,
            segs=5,
            mat=MAT_WALL,
            group=GROUP,
        )
        b.pointed_arch_spandrel(
            f"HighRange_SW_MidArch_{idx}",
            a + sw_hw,
            c - sw_hw,
            n_back,
            n_back + 0.70,
            84.20,
            87.40,
            88.35,
            sw_w,
            segs=5,
            mat=MAT_WALL,
            group=GROUP,
        )
        b.pointed_arch_spandrel(
            f"HighRange_SW_BaseArch_{idx}",
            a + sw_hw,
            c - sw_hw,
            n_back,
            n_back + 0.70,
            74.50,
            77.80,
            78.90,
            sw_w,
            segs=5,
            mat=MAT_WALL,
            group=GROUP,
        )

    # Stepped exterior buttresses on the 5.40 m major piers (skip pier inside lantern neck U=-8.1..-2.7)
    for k, u_p in enumerate(major_piers):
        if -9.8 < u_p < -2.2:
            # Covered by projecting lantern neck on NE side; keep SW pilaster only
            pass
        else:
            # NE stepped buttress
            b.gbox(f"HighRange_NE_ButLow_{k}", u_p - 0.52, u_p + 0.52, n_front, n_front + 0.85, z_terr, 83.60, MAT_WALL, GROUP)
            b.gbox(f"HighRange_NE_ButCap1_{k}", u_p - 0.56, u_p + 0.56, n_front, n_front + 0.90, 83.60, 83.95, MAT_TRIM, GROUP)
            b.gbox(f"HighRange_NE_ButUp_{k}", u_p - 0.42, u_p + 0.42, n_front, n_front + 0.52, 83.95, z_arc_top, MAT_WALL, GROUP)
        # SW garden-facing shallow pilaster buttress
        b.gbox(f"HighRange_SW_But_{k}", u_p - 0.40, u_p + 0.40, n_back - 0.34, n_back, z_terr, z_arc_top, MAT_WALL, GROUP)

    # 5. Parapet walls & crenellated battlements (split cleanly around HighFarPeak on NE/SW where needed)
    # HighFarPeak sits at U = 1.65, width 8.6 m -> U = -2.65..+5.95
    peak_u0 = DATUMS["far_peak_u"] - 4.30  # -2.65
    peak_u1 = DATUMS["far_peak_u"] + 4.30  # +5.95

    if lantern_end is None:
        segments = [("Right", u0, peak_u0), ("Left", peak_u1, u1)]
    else:
        segments = [("Right", u0, u1)]
    for seg_name, sa, sc in segments:
        # NE parapet & crenellations
        b.gbox(f"HighRange_NE_Par_{seg_name}", sa, sc, n_front - 0.60, n_front + 0.05, z_eave + 0.05, z_par - 0.30, MAT_WALL, GROUP)
        _crenellations(
            b,
            f"HighRange_NE_Mer_{seg_name}",
            sa + 0.25,
            sc - 0.25,
            n_front - 0.58,
            n_front + 0.05,
            z_par - 0.30,
            z_par,
            pitch=2.70 if lantern_end is not None else 1.35,
            width=0.28 if lantern_end is not None else 0.78,
        )
        # SW parapet & crenellations
        b.gbox(f"HighRange_SW_Par_{seg_name}", sa, sc, n_back - 0.05, n_back + 0.60, z_eave + 0.05, z_par - 0.30, MAT_WALL, GROUP)
        _crenellations(
            b,
            f"HighRange_SW_Mer_{seg_name}",
            sa + 0.25,
            sc - 0.25,
            n_back - 0.05,
            n_back + 0.58,
            z_par - 0.30,
            z_par,
            pitch=1.35,
            width=0.78,
        )

    # 6. Steep pitched slate roof seated inside the parapets (clean breaks at HighFarPeak)
    # Solid roof deck plate below the pitched gable slopes
    b.gbox("HighRange_RoofDeck", u0, u1, n_back + 0.55, n_front - 0.55, z_eave - 0.20, z_eave + 0.05, MAT_DARK, GROUP)

    if lantern_end is not None:
        # Continuous pitched span into the lantern, no separate tower socket.
        b.ggable("HighRidge", u0, u1, n_back + .60, n_front - .60, z_eave, z_ridge, MAT_SLATE, GROUP)
        b.gbox("HighRidge_Crest", u0, u1, 22.86, 23.14, z_ridge - .06, z_ridge + .10, MAT_TRIM, GROUP)
        return

    # Right roof span (visible in winter between lantern and block: x4136..4450)
    b.ggable("HighRidge", u0, peak_u0 + 0.20, n_back + 0.60, n_front - 0.60, z_eave, z_ridge, MAT_SLATE, GROUP)
    b.gbox("HighRidge_Crest", u0, peak_u0 + 0.20, DATUMS["range_ridge_n"] - 0.14, DATUMS["range_ridge_n"] + 0.14, z_ridge - 0.06, z_ridge + 0.10, MAT_TRIM, GROUP)

    # Left roof span (behind cone and distant peak)
    b.ggable("HighLeftRidge", peak_u1 - 0.20, u1 + 0.30, n_back + 0.60, n_front - 0.60, z_eave, z_ridge, MAT_SLATE, GROUP)
    b.gbox("HighLeftRidge_Crest", peak_u1 - 0.20, u1 + 0.30, DATUMS["range_ridge_n"] - 0.14, DATUMS["range_ridge_n"] + 0.14, z_ridge - 0.06, z_ridge + 0.10, MAT_TRIM, GROUP)
