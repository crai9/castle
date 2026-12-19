"""Surface choices for the approach, seven bays and revised middle ranges."""

from src.rear.upper.common import MAT_DARK, MAT_RETAINING, MAT_TRIM, MAT_WALL


def role(name, original):
    """Resolve a ShellBuilder part before it loses its name in the merged mesh."""
    if "_Yard" in name:
        if name in {
            "Middle_YardLow_4",
            "BackRoof_YardLow_1",
            "LeftGable_YardEnd1_1",
            "Middle_YardEnd_0",
        }:
            return "Rear_WarmGlass"
        if name.endswith("_Oak"):
            return "WOOD"
        if "_Strap" in name or name.endswith(("_Latch", "_YardChannel")):
            return "METAL"
    if "_Soot" in name and original == MAT_DARK:
        return "VOID"
    if name in {
        "Step_Dormer1_Glass",
        "Cross_ForeBay_Dormer2_Glass",
        "Middle_ForeEye_0",
        "Step_Lights_2",
    }:
        return "Rear_WarmGlass"
    if name == "EndGable_Gutter":
        return "METAL"
    if "_Lead" in name and name.startswith(
        ("Cross", "Step", "Middle_Fore", "Middle_Flank")
    ):
        return "METAL"
    if name.startswith(("Middle_Lit", "LeftLantern_Lit", "LeftGable_WinQuarry")):
        return "Rear_WarmGlass"
    if name.startswith(
        ("Middle_Lead", "BackRoof_Lead", "LeftLantern_Lead", "ApproachRoad_Iron")
    ):
        return "METAL"
    if name.startswith("ApproachRoad_Lamp"):
        return "STUDY_LanternGlass"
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
    if name in {
        "EastWingReturn_Plinth",
        "EastWingReturn_SouthPlinth",
        "EndGable_PorchSkirt",
    }:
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
