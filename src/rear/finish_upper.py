"""Surface decisions for the upper revision, before Pass 3 loses part names."""

from src.rear.upper.common import MAT_DARK, MAT_PAVING, MAT_SLATE, MAT_TRIM, MAT_WALL


def role(name, original):
    """Resolve a ShellBuilder part name, including inset faces behind the arches."""
    if name in {
        "HighLantern_GreatWarm0",
        "HighLantern_GreatWarm1",
        "HighLantern_Loop0_1Glass",
        "HighBlock_Triple0Glass1",
        "HighBlock_Triple1FanGlass2",
    }:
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
    if name in {"HighLantern_StackPot", "HighBlock_CragTurret_Pot"}:
        return MAT_DARK

    if original == MAT_DARK:
        # Keep large open arcade bays distinct from the glazed storeys above.
        if name.endswith(
            ("Reveal", "Inset", "Slit", "Slot", "Niche")
        ) or name.startswith(
            (
                "GardenArcadeRear_Arch",
                "HighBlock_Outshot_Dark",
                "HighBlock_CragTurret_Slit",
            )
        ):
            return "VOID"
        if (
            "Glass" in name
            or "Light" in name
            or "_Rec" in name
            or "Rec_" in name
            or name.startswith(
                ("HighBlock_Return", "HighLantern_ForeHead", "HighNeedle_Loop")
            )
        ):
            return "GLASS"
        # Embedded foundation and the short flue pots remain soot-dark masonry.
        return original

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
