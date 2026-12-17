"""Surface choices for the approach, seven bays and revised middle ranges."""

from src.rear.pass3.common import MAT_DARK, MAT_RETAINING, MAT_TRIM, MAT_WALL


def role(name, original):
    """Resolve a ShellBuilder part before it loses its name in the merged mesh."""
    if original == MAT_DARK:
        if name.endswith("_Foundation"):
            return MAT_DARK
        if name == "LeftLantern_BelfryCore" or name.startswith("MiddleSpire_Vent"):
            return "VOID"
        # The other dark inserts include narrow lancets, dormers, the seven
        # recessed lights and the two window backs behind the shoulder arches.
        return "GLASS"

    # The spire ends in a thin spike above the actual octagonal slate deck.
    if name in {"MiddleSpire_Rib", "MiddleSpire_Neck", "MiddleSpireCap"}:
        return "METAL"
    if name in {"EastWingReturn_Plinth", "EndGable_PorchSkirt"}:
        return MAT_RETAINING

    if original == MAT_WALL:
        if name.startswith(
            ("Middle_Arch_", "LeftGable_WinArch_", "LeftShoulder_Arch_")
        ):
            return MAT_TRIM
        if name.startswith(("LeftLantern_Pier_", "EndGable_PorchPier")):
            return MAT_TRIM
        if name == "Middle_ForePier" or ("_Dormer" in name and "_Pier" in name):
            return MAT_TRIM
    return original
