"""Left approach shells, in material recovery order."""

from . import gable, lantern
from .common import (
    MAT_DARK,
    MAT_RETAINING,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    P4_DATUMS,
    sd_box,
    sd_hip_roof,
)

GROUP = "LeftApproach"


def _build_east_wing_return(b):
    """Tucked pitched-roof terminal return behind WestCone & InnerCone.

    Keeps the entire return strictly inside WestCone's left shaft silhouette
    (S >= -93.4 vs WestCone left shaft at S = -94.81) so no flat parapet or
    wing-tie projects left of the twin cones in Rear A or Rear B, while
    stepping cleanly south onto the Z=64 upper courtyard to bond solidly with
    the stepped Gothic connecting wing of STR_EastGothicWing.
    """
    try:
        from greybox import promoted_layout as pl
    except ImportError:
        from src.greybox import promoted_layout as pl

    z_found = P4_DATUMS["foundation_z"]
    s0, s1 = pl.EAST_RETURN_S
    d0, d1 = pl.EAST_RETURN_MAIN_D
    # Upper terminal return tucked strictly behind WestCone (D >= 229.2) & InnerCone
    sd_box(b, "EastWingReturn_Foundation", s0, s1, d0, d1, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "EastWingReturn_Plinth", s0 + 0.10, s1 - 0.10, d0 + 0.10, d1 - 0.10, 64.0, 71.8, MAT_TRIM, GROUP)
    sd_box(b, "EastWingReturn_PlinthCap", s0 - 0.05, s1 + 0.05, d0 - 0.05, d1 + 0.05, 71.6, 72.05, MAT_TRIM, GROUP)
    sd_box(b, "EastWingReturn_Wall", s0 + 0.25, s1 - 0.25, d0 + 0.25, d1 - 0.25, 72.0, 84.6, MAT_WALL, GROUP)
    sd_box(b, "EastWingReturn_String", s0 + 0.12, s1 - 0.12, d0 + 0.15, d1 - 0.15, 78.2, 78.52, MAT_TRIM, GROUP)
    sd_box(b, "EastWingReturn_Cornice", s0 + 0.05, s1 - 0.05, d0 + 0.05, d1 - 0.05, 84.45, 84.95, MAT_TRIM, GROUP)
    # Clean hipped slate terminal roof tucked cleanly below WestCone & InnerCone eaves
    sd_hip_roof(
        b,
        "EastWingReturn_Roof",
        s0 + 0.02,
        s1 - 0.02,
        d0 + 0.02,
        d1 - 0.02,
        pl.EAST_RETURN_MAIN_EAVE_Z,
        pl.EAST_RETURN_MAIN_PEAK_Z,
        inset_s=1.85,
        inset_d=1.95,
        mat=MAT_SLATE,
        group=GROUP,
    )
    # Recessed lancets on road-facing flank (S=-86.35) and outer east return (S=-93.25)
    # Framed with trim jambs, sill and lintel (>=140 mm physical reveal, inside W3 tuck [-93.5, -86.1]).
    def _framed_slit(name, s_lo, s_hi, d_lo, d_hi, z_lo, z_hi, side):
        sd_box(b, name, s_lo, s_hi, d_lo, d_hi, z_lo, z_hi, MAT_DARK, GROUP)
        fs0, fs1 = (s_lo, s_hi + 0.14) if side > 0 else (s_lo - 0.14, s_hi)
        sd_box(b, name + "_Sill", fs0, fs1, d_lo - 0.14, d_hi + 0.14, z_lo - 0.14, z_lo + 0.01, MAT_TRIM, GROUP)
        sd_box(b, name + "_Head", fs0, fs1, d_lo - 0.14, d_hi + 0.14, z_hi - 0.01, z_hi + 0.14, MAT_TRIM, GROUP)
        sd_box(b, name + "_JambL", fs0, fs1, d_lo - 0.12, d_lo + 0.01, z_lo, z_hi, MAT_TRIM, GROUP)
        sd_box(b, name + "_JambR", fs0, fs1, d_hi - 0.01, d_hi + 0.12, z_lo, z_hi, MAT_TRIM, GROUP)

    for k, dk in enumerate((231.0, 234.4)):
        _framed_slit(f"EastWingReturn_Slit{k}", -86.45, -86.25, dk - 0.42, dk + 0.42, 74.8, 77.6, +1)
        _framed_slit(f"EastWingReturn_UpSlit{k}", -86.45, -86.25, dk - 0.42, dk + 0.42, 79.6, 82.6, +1)
        _framed_slit(f"EastWingReturn_EastSlit{k}", -93.35, -93.15, dk - 0.40, dk + 0.40, 79.8, 82.5, -1)

    # Stepped lower southern return arm descending onto the Z=64 courtyard to tie
    # solidly into STR_EastGothicWing's stepped connecting wing (hidden behind WestCone)
    ss0, ss1 = pl.EAST_RETURN_SOUTH_S
    sd0, sd1 = pl.EAST_RETURN_SOUTH_D
    sd_box(b, "EastWingReturn_South_Foundation", ss0, ss1, sd0, sd1, z_found, 64.5, MAT_DARK, GROUP)
    sd_box(b, "EastWingReturn_SouthPlinth", ss0 + 0.10, ss1 - 0.10, sd0 + 0.10, sd1 - 0.10, 64.0, 68.8, MAT_RETAINING, GROUP)
    sd_box(b, "EastWingReturn_SouthPlinthCap", ss0 - 0.02, ss1 + 0.02, sd0, sd1 + 0.02, 68.6, 68.98, MAT_TRIM, GROUP)
    sd_box(b, "EastWingReturn_SouthWall", ss0 + 0.25, ss1 - 0.25, sd0 + 0.20, sd1 - 0.25, 68.9, 77.2, MAT_WALL, GROUP)
    sd_box(b, "EastWingReturn_SouthCornice", ss0 + 0.05, ss1 - 0.05, sd0, sd1 - 0.05, 77.0, 77.45, MAT_TRIM, GROUP)
    sd_hip_roof(
        b,
        "EastWingReturn_SouthRoof",
        ss0 + 0.02,
        ss1 - 0.02,
        sd0 - 0.05,
        sd1 - 0.02,
        pl.EAST_RETURN_SOUTH_EAVE_Z,
        pl.EAST_RETURN_SOUTH_PEAK_Z,
        inset_s=1.65,
        inset_d=1.80,
        mat=MAT_SLATE,
        group=GROUP,
    )
    # Buttresses only on the clear south-east face (avoiding the connecting wing roof join)
    sd_box(b, "EastWingReturn_SouthButt0", -93.30, -92.75, 242.6, 243.3, 64.0, 73.2, MAT_WALL, GROUP)
    sd_box(b, "EastWingReturn_SouthButtCap0", -93.36, -92.72, 242.54, 243.36, 73.15, 73.45, MAT_TRIM, GROUP)
    for k, dk in enumerate((239.4, 243.0)):
        _framed_slit(f"EastWingReturn_SouthSlit{k}", -92.95, -92.75, dk + 0.85, dk + 1.60, 71.2, 74.6, -1)


def build(b):
    gable.build_cones(b)
    _build_east_wing_return(b)
    lantern.build(b)
    gable.build_gable_and_shoulder(b)
