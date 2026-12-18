"""Lower approach, independent bridge, and blind arcade on the upper bank."""

import numpy as np

from ..geometry import traverse
from .common import (
    MAT_CRAG, MAT_DARK, MAT_RETAINING, MAT_ROCK, MAT_TRIM, MAT_WALL,
    rock_crag, sd_box, sd_pointed_arch_spandrel,
)

GROUP = "LowerDescent"

LOWER_FLIGHT = traverse.LOWER_FLIGHT
BRIDGE = traverse.BRIDGE
HILLSIDE = traverse.HILLSIDE
WALK = traverse.WALK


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
    traverse.build(b)

    # 3. Exposed mid-slope retaining terrace outcrop & rock shelves (winter x=4850..5080, v=1920..2010)
    sd_box(b, "MidSlopeRetaining_Wall", 57.5, 65.5, 179.0, 181.2, 36.0, 53.6, MAT_RETAINING, GROUP)
    sd_box(b, "MidSlopeRetaining_Coping", 57.3, 65.7, 178.8, 181.4, 53.5, 53.82, MAT_TRIM, GROUP)
    sd_box(b, "MidSlopeRetaining_Pier", 64.2, 66.2, 178.6, 181.4, 36.0, 54.4, MAT_WALL, GROUP)
    sd_box(b, "MidSlopeRetaining_PierCap", 64.0, 66.4, 178.4, 181.6, 54.35, 54.65, MAT_TRIM, GROUP)

    # Natural stratified crags softening the mid-slope rock shelf below RetainingArcade & RetainingSpur/Toe
    rock_crag(b, "DescentCrag_ArcadeToe", 42.0, 188.5, 7.6, 5.4, 36.0, 50.5, 55.2, -12.0, mat=MAT_CRAG, group=GROUP)
    rock_crag(b, "DescentCrag_MidShoulder", 55.5, 183.5, 8.4, 5.8, 36.0, 49.5, 53.8, 15.0, mat=MAT_ROCK, group=GROUP)
    rock_crag(b, "DescentCrag_MidEast", 71.5, 183.0, 6.8, 3.6, 34.0, 48.0, 52.5, -18.0, mat=MAT_CRAG, group=GROUP)


def build(b):
    """Build all Pass 5 Lower Descent masonry and sculpted rock shelves."""
    _build_retaining_arcade(b)
    _build_lower_descent_and_shelves(b)
