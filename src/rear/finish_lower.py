"""Pass 5 finishes for the revised enclosure and lower approach."""

from src.rear.upper.common import MAT_DARK, MAT_PAVING, MAT_TRIM


def role(name, original):
    """Resolve the builder's shared dark slot before merging the enclosure."""
    if name.startswith(("LowerSteps_Flag", "LowerSteps_HillFlag", "LowerShelf_Flag")):
        return MAT_PAVING
    if original == MAT_DARK:
        # The little guard bay shows two lit front lights and a lit return
        # in winter. The smaller defensive slits read as open recesses.
        if (
            name.startswith(
                ("Projection_FrontBack", "ChimneyGable_Lancet", "LowRoof_Light")
            )
            or name == "Projection_LeftNiche"
        ):
            return "GLASS"
        if "_Slit" in name:
            return "VOID"
        if name == "ShortReturn_Shadow":
            # Inferred closed gate in the blind recess beneath the corbels.
            return "WOOD"
        # Keep soot-darkened pots and the guard bay footing in dark stone.
        return MAT_DARK
    if name.startswith(("Drum_Finial", "ChimneyGable_Pinnacle")):
        return "METAL"
    if name.startswith(
        (
            "Projection_Arch",
            "Projection_FrontPier",
            "MidSlopeRetaining_Pier",
        )
    ):
        return MAT_TRIM
    return original
