"""Structural layout of the reviewed W6–W8 and M1–M9 rear features.

Use the detailed builders as the shared dimensional definitions. Select their
load-bearing parts and simple opening surrounds, excluding glazing, flashing,
small dressings and planting. The road builder also supplies unjointed guard
masses in layout mode.
"""

import re

from src.rear.approach import left_approach, road
from src.rear.geometry import middle
from src.rear.upper.common import MAT_DARK, MAT_SLATE, MAT_TRIM, MAT_WALL, ShellBuilder


def _copy_parts(source, targets, prefixes, keep):
    for name, (vertices, faces) in source.parts.items():
        for prefix, target in prefixes:
            if name.startswith(prefix):
                if keep(name, source.materials[name]):
                    targets[target].solid(
                        name, vertices, faces, source.materials[name], source.groups[name]
                    )
                break


def _approach_structural(name, material):
    if material in (MAT_WALL, MAT_SLATE):
        return True
    if material == MAT_DARK:
        return name.endswith("_Foundation") or name == "LeftLantern_BelfryCore"
    if name.startswith(("WestCone_", "InnerCone_")):
        return "_Band_" in name or name.endswith("_Cornice")
    if name.startswith("LeftLantern_"):
        return (
            name in ("LeftLantern_Foot", "LeftLantern_String", "LeftLantern_Gallery", "LeftLantern_LeadCurb")
            or name.startswith(("LeftLantern_Ledge_", "LeftLantern_LeadSpandrel_",
                                "LeftLantern_Arch_", "LeftLantern_LeadPier_", "LeftLantern_LeadRespond_"))
            or bool(re.fullmatch(r"LeftLantern_(?:Stage\d+Sill|Twin\d+(?:Jamb\d+|Order))_\d+", name))
        )
    # Keep the lower plinth and eave courses where they bridge the main masses.
    return name in (
        "LeftGable_PlinthCornice", "LeftGable_EaveCornice",
        "LeftShoulder_CorniceLow", "LeftShoulder_EaveCornice",
        "LeftShoulder_Bed",
    )


def _middle_structural(name, material):
    if material == MAT_WALL:
        return not re.search(r"_Pot\d+$", name)
    if material == MAT_SLATE:
        return not re.search(r"_(?:Lead|Rake|Drip|Gutter)", name)
    if material == MAT_DARK:
        return (
            name.endswith(("_Foundation", "_Yard_Oak"))
            or name == "MiddleSpire_VentCore"
        )
    if material != MAT_TRIM:
        return False
    # The following are broad structural beds, support members, door
    # thresholds and the outer dormer wall. Small window trim is omitted.
    if name in (
        "Middle_SillBand", "MiddleSpire_Eave", "MiddleSpire_Neck",
        "MiddleSpire_Rib", "Cross_CheekBed", "Cross_CheekDrip",
        "BackRoof_LanternCurb", "EndGable_RightBayCap", "RightLink_Cornice",
    ):
        return True
    return bool(re.search(
        r"(?:_Eave|_Cornice|_\w*(?:Stack|Flue)\w*_Cap|"
        r"_Dormer\d*_(?:Sill|GableFront|Lintel)|_EastDormer_(?:Sill|GableFront)|"
        r"_LanternPost\d+|MiddleSpire_Pier\d+|"
        r"_Yard_(?:Threshold|Jamb\d+|Arch))$",
        name,
    ))


def layout_parts():
    """Return coarse closed-solid builders in stable greybox object groups."""
    groups = {
        "STR_RearApproachRoad": ShellBuilder(),
        "TER_RearApproachBench": ShellBuilder(),
        "STR_RearApproachLantern": ShellBuilder(),
        "STR_RearApproachCones": ShellBuilder(),
        "STR_RearApproachGable": ShellBuilder(),
        "STR_RearMiddleRange": ShellBuilder(),
        "STR_RearMiddleBackRange": ShellBuilder(),
        "STR_RearMiddleStep": ShellBuilder(),
        "STR_RearMiddleCross": ShellBuilder(),
        "STR_RearMiddleSpire": ShellBuilder(),
        "STR_RearMiddleEastReturn": ShellBuilder(),
    }

    roads = ShellBuilder()
    road.build(roads, layout=True)
    _copy_parts(
        roads, groups,
        (
            ("ApproachRoad_RockBench", "TER_RearApproachBench"),
            ("ApproachRoad_ArrivalSeat", "TER_RearApproachBench"),
            ("ApproachRoad_", "STR_RearApproachRoad"),
        ),
        lambda name, material: True,
    )

    approach = ShellBuilder()
    left_approach.build(approach)
    # The previously promoted east wing return remains STR_EastWingReturn.
    _copy_parts(
        approach, groups,
        (
            ("WestCone", "STR_RearApproachCones"),
            ("InnerCone", "STR_RearApproachCones"),
            ("LeftLantern", "STR_RearApproachLantern"),
            ("LeftGable", "STR_RearApproachGable"),
            ("LeftShoulder", "STR_RearApproachGable"),
        ),
        _approach_structural,
    )

    ranges = ShellBuilder()
    middle.build(ranges)
    _copy_parts(
        ranges, groups,
        (
            ("MiddleSpire", "STR_RearMiddleSpire"),
            ("Middle", "STR_RearMiddleRange"),
            ("BackRoof", "STR_RearMiddleBackRange"),
            ("Step", "STR_RearMiddleStep"),
            ("Cross", "STR_RearMiddleCross"),
            ("EndGable", "STR_RearMiddleEastReturn"),
            ("RightLink", "STR_RearMiddleEastReturn"),
        ),
        _middle_structural,
    )
    return groups
