"""Surface choices for the approach, seven bays and revised middle ranges."""

from src.rear.upper.common import MAT_DARK, MAT_RETAINING, MAT_TRIM, MAT_WALL

_WARM_GLASS = {
    "Middle_YardLow_4",
    "BackRoof_YardLow_1",
    "LeftGable_YardEnd1_1",
    "Middle_YardEnd_0",
    "Step_Dormer1_Glass",
    "Cross_ForeBay_Dormer2_Glass",
    "Middle_ForeEye_0",
    "Step_Lights_2",
}
_DARK_FOUNDATIONS = {
    "EastWingReturn_Foundation",
    "EastWingReturn_South_Foundation",
    "LeftGable_Foundation",
    "LeftShoulder_Foundation",
    "Middle_Foundation",
}
_VOID_PREFIXES = (
    "WestCone_Slit_",
    "InnerCone_Slit_",
    "MiddleSpire_Slit",
    "MiddleSpire_Vent",
    "EastWingReturn_Slit",
    "EastWingReturn_UpSlit",
    "EastWingReturn_EastSlit",
    "EastWingReturn_SouthSlit",
    "BackRoof_Slit_",
    "Step_WestSlits_",
    "EndGable_LowSlit_",
    "Cross_Slits_",
)
_GLASS_EXACT = {
    "LeftGable_Win_Glass",
    "Middle_RightReturnWin",
    "BackRoof_RearLights_0",
    "Cross_Attic_0",
    "Cross_CheekLight_0",
    "Middle_FlankLight_0",
    "RightLink_Dormer_Glass",
    "RightLink_EastDormer_Glass",
    "RightLink_Lights_0",
    "EndGable_Dormer_Glass",
    "EndGable_Lights_0",
    "EndGable_Lower_0",
}
_GLASS_PREFIXES = (
    "LeftLantern_PaneStage",
    "LeftLantern_PaneTwin",
    "LeftGable_Return",
    "LeftGable_YardEnd",
    "LeftShoulder_Bay",
    "Middle_WinBack_",
    "Middle_ForeLight_",
    "Middle_ForeLower_",
    "Middle_YardLow_",
    "Middle_YardUpper_",
    "Middle_YardHigh_",
    "BackRoof_Lights_",
    "BackRoof_Dormer",
    "BackRoof_YardLow_",
    "BackRoof_YardTier",
    "BackRoof_YardSide",
    "Step_AtticLight_",
    "Step_Dormer",
    "Step_Lights_",
    "Step_Lower_",
    "Step_LinkLight_",
    "Step_YardSide",
    "Cross_Side_Dormer",
    "Cross_Flank_",
    "Cross_ForeBay_Dormer",
    "Cross_ForeLight_",
    "EndGable_PorchLight_",
)


def role(name, original):
    """Resolve a ShellBuilder part explicitly before it loses its name in merging."""
    if name in _WARM_GLASS or name.startswith(
        ("Middle_Lit", "LeftLantern_Lit", "LeftGable_WinQuarry")
    ):
        return "Rear_WarmGlass"
    if "_Yard" in name:
        if name.endswith("_Oak"):
            return "WOOD"
        if "_Strap" in name or name.endswith(("_Latch", "_YardChannel")):
            return "METAL"
    if name == "EndGable_Gutter":
        return "METAL"
    if "_Lead" in name and name.startswith(
        ("Cross", "Step", "Middle_Fore", "Middle_Flank", "Middle_Lead")
    ):
        return "METAL"
    if name.startswith(
        ("Middle_Lead", "BackRoof_Lead", "LeftLantern_Lead", "ApproachRoad_Iron")
    ):
        return "METAL"
    if name.startswith("ApproachRoad_Lamp"):
        return "STUDY_LanternGlass"
    if name in {"MiddleSpire_Rib", "MiddleSpire_Neck", "MiddleSpireCap"}:
        return "METAL"

    if original == MAT_DARK:
        if name in _DARK_FOUNDATIONS:
            return MAT_DARK
        # Blind recessed dormer gable tympana read as dark stone infill, not glass.
        if name.endswith("_Tympanum"):
            return MAT_DARK
        if "_Soot" in name:
            return "VOID"
        if name == "LeftLantern_BelfryCore" or name.startswith(_VOID_PREFIXES):
            return "VOID"
        if name in _GLASS_EXACT or name.startswith(_GLASS_PREFIXES):
            return "GLASS"
        raise ValueError(f"Unclassified MAT_DARK part in finish_middle: {name}")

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
