"""Pass 5 finishes for the revised enclosure and lower approach."""

from src.rear.upper.common import MAT_DARK, MAT_PAVING, MAT_TRIM

_GLASS_EXACT = {
    "Projection_FrontBackL",
    "Projection_FrontBackR",
    "Projection_LeftNiche",
    "ChimneyGable_Lancet0",
    "ChimneyGable_Lancet1",
}
_VOID_EXACT = {
    "ChimneyGable_Vent_Slit",
    "FrontWall_Outshot_Slit",
    "Projection_Rear_Slit",
    "RightBastion_Slit0",
    "ShortReturn_Gate_SlitTop",
    "ShortReturn_Gate_SlitL",
    "ShortReturn_Gate_SlitR",
    "ShortReturn_Slit0",
    "ShortReturn_Slit1",
}
_VOID_PREFIXES = (
    "Cluster0_Crown_Slit_",
    "Cluster1_Crown_Slit_",
    "Cluster1_Slit_",
    "Cluster2_Crown_Slit_",
    "Cluster3_Crown_Slit_",
    "Cluster3_Slit_",
    "DrumLeftBastion_Slit_",
    "Drum_Slit_",
    "Drum_Throat_Slit_",
    "FrontWall_Drain_Slit",
    "Projection_Apron_Slit",
    "RightLowDrum_Slit_",
    "ShortReturn_Rear_Slit",
    "ShortReturn_Throat_Slit",
    "ShortReturn_Up_Slit",
)


def role(name, original):
    """Resolve the builder's shared dark slot explicitly before merging."""
    if name.startswith(("LowerSteps_Flag", "LowerSteps_HillFlag", "LowerShelf_Flag")):
        return MAT_PAVING
    if original == MAT_DARK:
        if name == "ShortReturn_Shadow":
            # Inferred closed oak gate in the blind recess beneath the corbels.
            return "WOOD"
        if name in _GLASS_EXACT or name.startswith("LowRoof_Light"):
            return "GLASS"
        if name in _VOID_EXACT or name.startswith(_VOID_PREFIXES):
            return "VOID"
        if name == "Projection_Foundation" or (
            name.startswith(("ChimneyGable_", "LowRoof_Chimney")) and "Pot" in name
        ):
            return MAT_DARK
        raise ValueError(f"Unclassified MAT_DARK part in finish_lower: {name}")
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
