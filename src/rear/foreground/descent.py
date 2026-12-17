"""Right-hand lower descent: LowerSteps, LowerShelf, LowerRetaining, RetainingArcade & rock shelves.

Replaces Pass 2's provisional Ctx_LowerSteps, Ctx_RockLowerFoot, Ctx_LowerShelf and
Ctx_LowerRetaining with coherent architectural masonry and sculpted stratified rock shelves:
- LowerSteps (Z=48.90 -> 43.72 m, 2 x 14 rises at 185 mm, 719 mm treads, 3.4 m width, 3.2 m landings)
  framed by continuous raked stone cheek parapets with coping stones and grounded into sculpted crags.
- LowerShelf & buttressed LowerRetaining (S=84.5..116.0, Z=48.90 m) matching winter's shadowed drop
  at x=5550..6250, terminating cleanly into natural hillside rock (no invented route to the lawn).
- RetainingArcade (x=4120..4310, v=1775..1890): 3-bay recessed blind pointed-arch retaining segment
  right beside Pass 3's upper stair foot (no invented doorway or tunnel).
- Sculpted mid-slope rock shelves & weathered retaining outcrop supporting the visible winter slopes
  while leaving the unresolved 7.54 m vertical drop between upper and lower stairs honestly open.
"""

import numpy as np

from .. import shelves
from .common import (
    MAT_CRAG,
    MAT_DARK,
    MAT_PAVING,
    MAT_RETAINING,
    MAT_ROCK,
    MAT_TRIM,
    MAT_WALL,
    P5_DATUMS,
    VIEW_ANGLE,
    rock_crag,
    sd_box,
    sd_pointed_arch_spandrel,
    xy,
)

GROUP = "LowerDescent"

# Preserve Pass 2's exact compliant lower stepped-path profile (28 rises at 185 mm, 719 mm treads, 3.4 m width)
LOWER_FLIGHT = shelves.LOWER  # (31, 3) in Camera A (S, D, Z)
LOWER_PROFILE = shelves.LOW_PROFILE


def _stair_solid(b, name, centres, spans, base_z, width=3.4, mat=MAT_PAVING):
    axis = centres[-1, :2] - centres[0, :2]
    axis /= np.linalg.norm(axis)
    side = np.array([-axis[1], axis[0]]) * width / 2.0
    origin = centres[0, :2] - axis * spans[0][0] / 2.0
    profile = [(spans[0][0], base_z)]
    for a, c, z in spans:
        if not np.isclose(profile[-1][1], z):
            profile.append((a, z))
        profile.append((c, z))
    profile.append((spans[-1][1], base_z))
    verts = [
        (*xy(*(origin + axis * p + sign * side)), z)
        for sign in (-1.0, 1.0)
        for p, z in profile
    ]
    n = len(profile)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    b.solid(name, verts, faces, mat=mat, group=GROUP)


def _lower_stair_cheeks(b, centres, spans, base_z, width=3.4, cheek_w=0.52, parapet_h=0.78):
    """Build raked stone cheek parapets & coping caps along both sides of LowerSteps."""
    axis = centres[-1, :2] - centres[0, :2]
    axis /= np.linalg.norm(axis)
    normal = np.array([-axis[1], axis[0]])
    origin = centres[0, :2] - axis * spans[0][0] / 2.0

    # Key profile stations: upper landing, flight 1 (14 rises), mid landing (index 15), flight 2 (14 rises), foot
    s_top = spans[0][0]
    s_f1_start = spans[1][0]
    s_mid_a = spans[15][0]
    s_mid_b = spans[15][1]
    s_f2_end = spans[-2][1]
    s_foot = spans[-1][1]
    z_top = spans[0][2]
    z_mid = spans[15][2]
    z_bot = spans[-1][2]

    # On the front/LowerShelf-facing side (side_name="R", sign=+1.0 -> +S/-D),
    # start the cheek parapet cleanly at s_f1_start so it meets LowerRetaining at (85.0, 171.3)
    # while leaving the entire upper landing threshold unobstructed onto LowerShelf (D=171.2..175.2)!
    for side_name, sign in (("L", -1.0), ("R", 1.0)):
        if side_name == "R":
            pts_pz = [
                (s_f1_start, base_z),
                (s_f1_start, z_top + parapet_h),
                (s_mid_a, z_mid + parapet_h),
                (s_mid_b, z_mid + parapet_h),
                (s_f2_end, z_bot + parapet_h),
                (s_foot, z_bot + parapet_h),
                (s_foot, base_z),
            ]
            coping_pz = [
                (s_f1_start - 0.04, z_top + parapet_h - 0.02),
                (s_f1_start - 0.04, z_top + parapet_h + 0.16),
                (s_mid_a, z_mid + parapet_h + 0.16),
                (s_mid_b, z_mid + parapet_h + 0.16),
                (s_f2_end, z_bot + parapet_h + 0.16),
                (s_foot + 0.08, z_bot + parapet_h + 0.16),
                (s_foot + 0.08, z_bot + parapet_h - 0.02),
                (s_f2_end, z_bot + parapet_h - 0.02),
                (s_mid_b, z_mid + parapet_h - 0.02),
                (s_mid_a, z_mid + parapet_h - 0.02),
            ]
        else:
            pts_pz = [
                (s_top, base_z),
                (s_top, z_top + parapet_h),
                (s_f1_start, z_top + parapet_h),
                (s_mid_a, z_mid + parapet_h),
                (s_mid_b, z_mid + parapet_h),
                (s_f2_end, z_bot + parapet_h),
                (s_foot, z_bot + parapet_h),
                (s_foot, base_z),
            ]
            coping_pz = [
                (s_top - 0.08, z_top + parapet_h - 0.02),
                (s_top - 0.08, z_top + parapet_h + 0.16),
                (s_f1_start, z_top + parapet_h + 0.16),
                (s_mid_a, z_mid + parapet_h + 0.16),
                (s_mid_b, z_mid + parapet_h + 0.16),
                (s_f2_end, z_bot + parapet_h + 0.16),
                (s_foot + 0.08, z_bot + parapet_h + 0.16),
                (s_foot + 0.08, z_bot + parapet_h - 0.02),
                (s_f2_end, z_bot + parapet_h - 0.02),
                (s_mid_b, z_mid + parapet_h - 0.02),
                (s_mid_a, z_mid + parapet_h - 0.02),
                (s_f1_start, z_top + parapet_h - 0.02),
            ]
        for suffix, prof, pad, mat in [
            ("Wall", pts_pz, 0.0, MAT_RETAINING),
            ("Cap", coping_pz, 0.06, MAT_TRIM),
        ]:
            in_off = sign * (width / 2.0 - pad)
            out_off = sign * (width / 2.0 + cheek_w + pad)
            verts = [
                (*xy(*(origin + axis * p + normal * off)), z)
                for off in (in_off, out_off)
                for p, z in prof
            ]
            n = len(prof)
            faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
            for i in range(n):
                j = (i + 1) % n
                faces.append((i, j, j + n, i + n))
            b.solid(f"LowerSteps_Cheek_{side_name}_{suffix}", verts, faces, mat=mat, group=GROUP)


def _build_retaining_arcade(b):
    """Build 3-bay recessed blind arched retaining segment proud of Pass 3 RetainingSpur (winter x=4120..4310)."""
    s0, s1 = 37.80, 45.80
    d0, d1 = 192.60, 195.00
    z_bot = 46.00
    z_sill = 56.20
    z_top = 61.30

    # Deep masonry backing core & battered stone plinth
    sd_box(b, "RetainingArcade_Core", s0, s1, d0 + 0.65, d1, z_bot, z_top, MAT_RETAINING, GROUP)
    sd_box(b, "RetainingArcade_Plinth", s0 - 0.25, s1 + 0.25, d0 - 0.25, d1 + 0.15, z_bot, z_sill, MAT_RETAINING, GROUP)
    sd_box(b, "RetainingArcade_Sill", s0 - 0.28, s1 + 0.28, d0 - 0.30, d1 + 0.15, z_sill - 0.25, z_sill + 0.12, MAT_TRIM, GROUP)

    # Three recessed blind Gothic arch vaults (no invented doorway or interior passage)
    bays = np.linspace(s0, s1, 4)
    for bi, (ba, bc) in enumerate(zip(bays, bays[1:])):
        sd_box(b, f"RetainingArcade_PierL_{bi}", ba, ba + 0.56, d0, d0 + 0.70, z_sill, z_top, MAT_WALL, GROUP)
        sd_box(b, f"RetainingArcade_PierR_{bi}", bc - 0.56, bc, d0, d0 + 0.70, z_sill, z_top, MAT_WALL, GROUP)
        sd_box(b, f"RetainingArcade_Butt_{bi}", ba - 0.18, ba + 0.32, d0 - 0.36, d0 + 0.08, z_bot, z_top - 0.30, MAT_RETAINING, GROUP)
        sd_box(b, f"RetainingArcade_Back_{bi}", ba + 0.52, bc - 0.52, d0 + 0.54, d0 + 0.70, z_sill + 0.08, z_top - 0.65, MAT_DARK, GROUP)
        sd_pointed_arch_spandrel(
            b,
            f"RetainingArcade_Arch_{bi}",
            ba + 0.56,
            bc - 0.56,
            d0,
            d0 + 0.70,
            z_spring=z_top - 1.95,
            z_head=z_top - 0.72,
            z_top=z_top,
            open_width=(bc - ba) - 1.18,
            segs=4,
            along_d=False,
            mat=MAT_WALL,
            group=GROUP,
        )
    sd_box(b, "RetainingArcade_Butt_3", s1 - 0.32, s1 + 0.18, d0 - 0.36, d0 + 0.08, z_bot, z_top - 0.30, MAT_RETAINING, GROUP)
    sd_box(b, "RetainingArcade_Coping", s0 - 0.32, s1 + 0.32, d0 - 0.34, d1 + 0.24, z_top - 0.05, z_top + 0.30, MAT_TRIM, GROUP)


def _build_lower_descent_and_shelves(b):
    """Build LowerSteps, LowerShelf, buttressed LowerRetaining, mid-slope retaining outcrop & sculpted crags."""
    z_found = P5_DATUMS["descent_found_z"]  # 34.0

    # 1. Lower detached stepped flight (Z=48.90 -> 43.72 m) with raked stone cheek parapets
    _stair_solid(b, "LowerSteps", LOWER_FLIGHT, LOWER_PROFILE, base_z=z_found, width=3.4, mat=MAT_PAVING)
    _lower_stair_cheeks(b, LOWER_FLIGHT, LOWER_PROFILE, base_z=z_found, width=3.4)

    # Stair-aligned paved landing apron at the foot of LowerSteps (Z=43.68 m) cradled by sculpted crags
    fx, fy = xy(62.2, 159.9)
    b.box("LowerSteps_FootApron", float(fx), float(fy), 6.2, 5.2, 30.0, 43.68, VIEW_ANGLE + 31.0, MAT_PAVING, GROUP)
    # Sculpted stratified rock crags replacing Pass 2's boxy Ctx_RockLowerFoot plinth
    rock_crag(b, "DescentCrag_LowerFootA", 59.5, 157.0, 7.6, 6.0, 26.0, 39.2, 43.4, 24.0, mat=MAT_ROCK, group=GROUP)
    rock_crag(b, "DescentCrag_LowerFootB", 65.2, 158.2, 6.8, 5.4, 26.0, 38.8, 43.2, -16.0, mat=MAT_CRAG, group=GROUP)

    # 2. Level LowerShelf terrace (Z=48.90 m) & battered buttressed LowerRetaining wall (winter x=5550..6250)
    sh_s0, sh_s1 = 84.8, 115.5
    sh_d0, sh_d1 = 171.2, 175.2
    z_sh = P5_DATUMS["lower_shelf_z"]  # 48.90

    sd_box(b, "LowerShelf_Deck", sh_s0, sh_s1, sh_d0, sh_d1, z_found, z_sh, MAT_PAVING, GROUP)
    # Outer buttressed retaining wall supporting the shelf drop
    sd_box(b, "LowerRetaining_Wall", sh_s0, sh_s1, sh_d0 - 1.05, sh_d0 + 0.15, z_found - 2.0, z_sh + 0.62, MAT_RETAINING, GROUP)
    sd_box(b, "LowerRetaining_Coping", sh_s0 - 0.10, sh_s1 + 0.10, sh_d0 - 1.18, sh_d0 + 0.25, z_sh + 0.60, z_sh + 0.84, MAT_TRIM, GROUP)
    for k in range(6):
        sk = sh_s0 + 2.4 + k * ((sh_s1 - sh_s0 - 4.8) / 5.0)
        sd_box(b, f"LowerRetaining_Butt_{k}", sk - 0.65, sk + 0.65, sh_d0 - 1.95, sh_d0 - 0.90, z_found - 2.0, z_sh + 0.35, MAT_WALL, GROUP)
        sd_box(b, f"LowerRetaining_ButtCap_{k}", sk - 0.72, sk + 0.72, sh_d0 - 2.02, sh_d0 - 0.85, z_sh + 0.32, z_sh + 0.52, MAT_TRIM, GROUP)

    # Sculpted rock ledges & scree shoulders below LowerShelf (natural hillside transition, no lawn link)
    rock_crag(b, "DescentCrag_LowerShelfL", 88.0, 167.5, 8.5, 5.2, 28.0, 41.5, 46.8, 10.0, mat=MAT_CRAG, group=GROUP)
    rock_crag(b, "DescentCrag_LowerShelfM", 101.0, 166.5, 9.2, 5.6, 28.0, 41.0, 46.4, -8.0, mat=MAT_ROCK, group=GROUP)
    rock_crag(b, "DescentCrag_LowerShelfR", 113.5, 167.0, 8.6, 5.4, 26.0, 40.0, 45.8, 14.0, mat=MAT_CRAG, group=GROUP)

    # 3. Exposed mid-slope retaining terrace outcrop & rock shelves (winter x=4850..5080, v=1920..2010)
    # Intentionally isolated rock/retaining shelf — leaves the 7.54 m drop to Pass 3 upper stair open!
    sd_box(b, "MidSlopeRetaining_Wall", 57.5, 65.5, 179.0, 181.2, 36.0, 53.6, MAT_RETAINING, GROUP)
    sd_box(b, "MidSlopeRetaining_Coping", 57.3, 65.7, 178.8, 181.4, 53.5, 53.82, MAT_TRIM, GROUP)
    sd_box(b, "MidSlopeRetaining_Pier", 64.2, 66.2, 178.6, 181.4, 36.0, 54.4, MAT_WALL, GROUP)
    sd_box(b, "MidSlopeRetaining_PierCap", 64.0, 66.4, 178.4, 181.6, 54.35, 54.65, MAT_TRIM, GROUP)

    # Natural stratified crags softening the mid-slope rock shelf below RetainingArcade & RetainingSpur/Toe
    rock_crag(b, "DescentCrag_ArcadeToe", 42.0, 188.5, 7.6, 5.4, 36.0, 50.5, 55.2, -12.0, mat=MAT_CRAG, group=GROUP)
    rock_crag(b, "DescentCrag_MidShoulder", 55.5, 183.5, 8.4, 5.8, 36.0, 49.5, 53.8, 15.0, mat=MAT_ROCK, group=GROUP)
    rock_crag(b, "DescentCrag_MidEast", 71.5, 181.0, 8.8, 5.8, 34.0, 48.0, 52.5, -18.0, mat=MAT_CRAG, group=GROUP)


def build(b):
    """Build all Pass 5 Lower Descent masonry and sculpted rock shelves."""
    _build_retaining_arcade(b)
    _build_lower_descent_and_shelves(b)
