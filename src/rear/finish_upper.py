"""Surface decisions for the upper revision, before Pass 3 loses part names."""

from src.rear.upper.common import MAT_DARK, MAT_PAVING, MAT_SLATE, MAT_TRIM, MAT_WALL

_WARM_GLASS = {
    "HighLantern_GreatWarm0",
    "HighLantern_GreatWarm1",
    "HighLantern_Loop0_1Glass",
    "HighBlock_Triple0Glass1",
    "HighBlock_Triple1FanGlass2",
}
_DARK_STONE = {
    "HighRange_Foundation",
    "HighLantern_StackPot",
    "HighBlock_CragTurret_Pot",
}
_VOID_NAMES = {
    "Retaining_WatchSlit",
    "Retaining_MiddleWatchSlot",
    "Retaining_ScrollNiche",
}
_VOID_PREFIXES = (
    "HighRange_NE_Bay",  # *Reveal
    "HighBlock_Outshot_Dark",
    "HighBlock_CragTurret_Slit",
    "HighNeedle_Loop",
    "Retaining_Stop",  # *Slit
)
_GLASS_EXACT = {
    "HighLantern_GreatGlass",
    "HighBlock_PavilionGlass0",
    "HighBlock_WatchGlass0",
    "HighBlock_WatchSlitGlass0",
    "Retaining_OrielLightBack",
}
_GLASS_PREFIXES = (
    "GardenArcadeRear_Light",
    "HighLantern_Loop",
    "HighLantern_Chamber",
    "HighLantern_GableLight",
    "HighLantern_OrielLight",
    "HighLantern_ForeHead",
    "HighLantern_ForeLight",
    "HighCone_Light_",
    "HighFarPeak_Light",
    "HighRange_NE_LowRec_",
    "HighRange_NE_UpRec_",
    "HighRange_SW_LowRec_",
    "HighRange_SW_UpRec_",
    "HighBlock_SW_Bay",
    "HighBlock_West",
    "HighBlock_Triple",
    "HighBlock_East",
    "HighBlock_End",
    "HighBlock_Slot",
    "HighBlock_Drum",
    "HighBlock_Outshot_Rear",
    "HighBlock_CragTurret_Window",
    "HighBlock_CragTurret_Light",
    "HighBlock_Return",
    "HighNeedle_Light",
    "Retaining_OutshotLight",
    "Retaining_HeadLight",
    "Retaining_OrielSideGlass",
)


def role(name, original):
    """Resolve a ShellBuilder part name explicitly with zero silent fallthroughs."""
    if name in _WARM_GLASS:
        return "Rear_WarmGlass"
    if name.startswith(("Retaining_Lamp", "HighLantern_BalconyLamp")):
        return "STUDY_LanternGlass"
    if name.startswith(
        ("HighLantern_Finial", "HighLantern_Iron", "Retaining_PathPost")
    ) or name in {
        "HighBlock_DomeTip",
        "HighBlock_Mast",
        "HighNeedle_Rod",
        "HighNeedle_Hoop",
    }:
        return "METAL"

    # The flat decks within the parapets are walkable. The pitched HighRidge
    # above the range remains a separate slate solid.
    if name == "HighRange_RoofDeck" or (
        original == MAT_SLATE and name.endswith("_Deck")
    ):
        return MAT_PAVING
    if name in _DARK_STONE or (
        name.startswith("HighBlock_Chimney") and "Pot" in name
    ):
        return MAT_DARK

    if original == MAT_DARK:
        if name in _VOID_NAMES:
            return "VOID"
        if name.startswith(_VOID_PREFIXES) and (
            name.endswith(("Reveal", "Inset", "Slit", "Slot", "Niche"))
            or name.startswith(
                ("HighBlock_Outshot_Dark", "HighBlock_CragTurret_Slit", "HighNeedle_Loop")
            )
        ):
            return "VOID"
        if name in _GLASS_EXACT:
            return "GLASS"
        if name.startswith(_GLASS_PREFIXES) and (
            "Glass" in name
            or "Light" in name
            or "Rec" in name
            or name.startswith(("HighBlock_Return", "HighLantern_ForeHead"))
        ):
            return "GLASS"
        raise ValueError(f"Unclassified MAT_DARK part in finish_upper: {name}")

    if original == MAT_WALL and (
        "Arch" in name
        or "Jamb" in name
        or name.startswith(
            (
                "GardenArcadeRear_Light",
                "HighLantern_Quoin",
                "HighLantern_Rail",
                "HighRange_NE_Rib",
                "HighRange_SW_But",
                "HighBlock_SW_Pil",
                "HighBlock_Outshot_PL",
                "HighBlock_Outshot_PR",
                "Retaining_BreakCap",
            )
        )
        or (name.startswith("HighRange_NE_Bay") and "Leg" in name)
    ):
        return MAT_TRIM
    return original
