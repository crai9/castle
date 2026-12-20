"""Lightweight structural high-range proxies from the accepted rear builders.

The same closed solids generate the detailed range, towers and keep. Retain
members that set the mass, door/opening section, floor or guard envelope;
omit surface relief, glazing, tracery, finials and individual trim dressings.
"""

import re

from src.rear.geometry import block, landing, ranges, terraces, towers
from src.rear.upper.common import MAT_DARK, MAT_RETAINING, MAT_SLATE, MAT_TRIM, MAT_WALL, ShellBuilder


# Keep the original per-part names and coordinates so a proxy can be
# compared directly to the corresponding detailed merge after reopening.
_GROUPS = (
    ("GardenArcadeRear", "STR_RearHighGardenReturn"),
    ("HighRange", "STR_RearHighGallery"),
    ("HighRidge", "STR_RearHighGallery"),
    ("HighLantern", "STR_RearHighLantern"),
    ("HighCone", "STR_RearHighCone"),
    ("HighFarPeak", "STR_RearHighFarPeak"),
    ("HighBlock_Outshot", "STR_RearHighOutshot"),
    ("HighBlock_CragTurret", "STR_RearHighOutshot"),
    ("HighBlock", "STR_RearHighKeep"),
    ("HighNeedle", "STR_RearHighNeedle"),
    ("Retaining_Outshot", "STR_RearHighOutshot"),
    ("Retaining_Oriel", "STR_RearHighOutshot"),
    ("Retaining", "STR_RearHighRetaining"),
)


# Some members use the detailed trim material but have a structural function:
# deck/plinth bands, arch surrounds, corbel bearings and parapet caps. Keep
# these named members at their existing dimensions, rather than infilling
# upper galleries or other blind recesses.
_RANGE_TRIM = (
    "HighRange_Plinth",
    "HighRange_FloorBand",
    "HighRange_EaveCornice",
    "HighRange_MidCornice",
    "HighRange_NE_LowSill",
    "HighRange_NE_UpSill",
    "HighRange_SW_LowSill",
    "HighRange_SW_UpSill",
    "HighRange_NE_SubBand",
    "HighRange_SW_Band",
    "GardenArcadeRear_Plinth",
    "GardenArcadeRear_Eaves",
    "GardenArcadeRear_ReturnLip",
)
_LANTERN_TRIM = (
    "HighLantern_Eave",
    "HighLantern_Cupola",
    "HighLantern_IronCage",  # roof-bearing cage posts, retain daylight between them
    "HighLantern_Balcony",
    "HighLantern_Console",
    "HighLantern_Abacus",
    "HighLantern_Drop",
    "HighLantern_Knee",
    "HighLantern_RailLip",  # guard envelope around projecting balcony
    "HighLantern_RailPlinth",
    "HighLantern_RailPost",
    "HighLantern_Return",
    "HighLantern_ForeEave",
    "HighLantern_StackLip",
)
_KEEP_TRIM = (
    "HighBlock_DomeRim",
    "HighBlock_Merlon",
    "HighBlock_PavilionLip",
    "HighNeedle_Coping",
    "HighNeedle_Lip",
    "HighNeedle_Bracket",
    "HighNeedle_HeadLip",
    "HighBlock_Outshot_Band",
    "HighBlock_Outshot_Cornice",
    "HighBlock_Outshot_Impost",
    "HighBlock_CragTurret_CourtCap",
    "HighBlock_CragTurret_ChimneyCap",
)
_UPPER_RETAINING_TRIM = (
    "Retaining_UpperCoping",
    "Retaining_OutshotString",
    "Retaining_OrielSill",
    "Retaining_OrielEave",
    "Retaining_HeadwallCap",
    "Retaining_UpperWatchCrown",
    "Retaining_LowerBalconyCap",
    "Retaining_LowerPlinthCap",
    "Retaining_BalconyBracket",
    "Retaining_BalconyWatchHead",
    "Retaining_MiddleWatchHead",
    "Retaining_ScrollPlinth",
    "Retaining_ScrollBed",
    "Retaining_ScrollSaddle",
    "Retaining_BreakLip",
    "Retaining_BreakFlag",
)
_RETAINING_CAP = re.compile(
    r"^Retaining_(?:Turn\d+_Lip|Turn\d+_Cap\d+|Flank\d+_Lip|Flank\d+_Coping\d+|"
    r"OutshotPier\d+_\d+Cap|UpperSpur\d+_\d+Cap|Watch\d+_Head\d+|"
    r"UpperReturn\d+_Lip|UpperReturn\d+_Coping\d+)$"
)
_LIGHT_HOOD = re.compile(r"^HighBlock_(?:West|Triple|East|End)\d+Hood\d+_[LR]$")
_KEEP_CAP = re.compile(r"^HighBlock_(?:Bay\d+_(?:Back|Par)|PavilionPar|CragTurret_LowPar|Outshot_Bridge)_C\d+$")


def _keep_part(name, material):
    # Surface stones and pots are decorative, even though some share a wall
    # or roofing material with the main construction.
    if name.startswith(("HighLantern_Boss", "HighLantern_StackPot")):
        return False
    if material in (MAT_WALL, MAT_RETAINING):
        return True
    if material == MAT_SLATE:
        return not name.startswith(("HighCone_Roll", "HighFarPeak_Hip", "HighNeedle_Seam"))
    if material == MAT_DARK:
        # These are structural backing, not glazing.
        return name in {"HighRange_Foundation", "HighRange_RoofDeck"} or (
            name.startswith("HighRange_NE_Bay") and name.endswith("Reveal")
        )
    if material != MAT_TRIM:
        return False
    if name.startswith(("HighLantern_IronCageRail", "HighLantern_Return0Head", "HighLantern_Return1Head")):
        return False
    if name.startswith(_RANGE_TRIM + _LANTERN_TRIM + _KEEP_TRIM + _UPPER_RETAINING_TRIM):
        return True
    if name.startswith(("HighRange_NE_Mer", "HighRange_SW_Mer", "GardenArcadeRear_Head")):
        return name.endswith("_Cap")
    if name.startswith("HighFarPeak_Table"):
        return True
    if name.startswith("HighCone_Course"):
        return name.endswith("5")  # crown profile at the eave
    if re.fullmatch(r"HighBlock_Chimney\d+Cap", name):
        return True
    if re.fullmatch(r"HighBlock_Bay\d+_Lip", name):
        return True
    return bool(_LIGHT_HOOD.fullmatch(name) or _KEEP_CAP.fullmatch(name) or _RETAINING_CAP.fullmatch(name))


def layout_parts():
    """Build the promoted H-range from its shared deterministic sections."""
    originals = ShellBuilder()
    for module in (ranges, towers, block, terraces, landing):
        module.build(originals)
    proxies = {}
    for name, (vertices, faces) in originals.parts.items():
        material = originals.materials[name]
        if not _keep_part(name, material):
            continue
        proxy = next(obj for prefix, obj in _GROUPS if name.startswith(prefix))
        if proxy not in proxies:
            proxies[proxy] = ShellBuilder()
        target = proxies[proxy]
        target.solid(name, vertices, faces, material, originals.groups[name])
    return proxies
