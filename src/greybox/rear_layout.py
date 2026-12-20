"""Lightweight structural portions of the accepted rear generators.

The same closed solids define wall positions, floor levels, landings, spans and
openings in the detailed study. Finishes and decorative parts are selected out
before merging the layout objects. Detailed assembly replaces these proxies.
"""
from __future__ import annotations

import re

from src.rear.foreground import descent
from src.rear.geometry import banks, curtain, enclosure, steps, traverse
from src.rear.upper import terrain
from src.rear.upper.common import MAT_DARK, MAT_PAVING, MAT_RETAINING, MAT_SLATE, MAT_TRIM, MAT_WALL, ShellBuilder


def _selected(source, keep):
    result = ShellBuilder()
    for name, (vertices, faces) in source.parts.items():
        material = source.materials[name]
        if keep(name, material):
            result.solid(name, vertices, faces, material, source.groups[name])
    return result


def _terrace_structure(name, material):
    # Retaining mass, deck, structurally shaped curb, and guarding at the
    # actual walking edge. Keep the coping on walk guards for clearance.
    if material in (MAT_WALL, MAT_RETAINING, MAT_PAVING):
        return True
    if material == MAT_TRIM:
        return bool(re.search(r"(?:Cap\d*$|Cap\d*_\d+$|Curb\d*$|Kerb|Postern(?:Thresh|Back)|Niche\d+_Back)", name))
    return False


def _enclosure_structure(name, material):
    if material in (MAT_WALL, MAT_RETAINING, MAT_PAVING, MAT_SLATE):
        return not re.search(r"(?:Finial|Shield|_Pot\d*$|_FlueBase\d*$|_EaveDrip|_Valley[LR]$)", name)
    if material == MAT_DARK:
        return name == "ShortReturn_Shadow"  # Closed oak entrance with stone backing.
    if material == MAT_TRIM:
        # Structural bearing and wall/deck edge geometry. Window tracery,
        # flue pots, finials, flashings and small dressings stay in the study.
        return bool(re.search(
            r"(?:CorbelLip|WalkBench|Soffit|ThroatCore|Corbel(?:Hi|Lo|Mid)_|"
            r"MerlonCapTop|SillCoping|_DeckCurb|_Gate(?:Jamb|Lintel|Threshold)|"
            r"_ChimneyCap|_Gable_Step|_Flank_Cap|_Ridge_Cap|_Cap\d*$|_Parapet|"
            r"_Apron(?:CurbBack|Stop[LR])|WallWalk|WalkCurb)", name
        ))
    return False


def crossing_parts():
    """Exact stair flag levels, independent lower bridge and hillside flight."""
    stair = ShellBuilder()
    steps.build(stair)
    stair = _selected(stair, lambda n, m: n.startswith("TerraceSteps_") and "Nose" not in n and "Verge" not in n)

    lower = ShellBuilder()
    traverse.build(lower)
    hillside = _selected(lower, lambda n, m: n.startswith("LowerSteps_Hill"))
    crossing = _selected(lower, lambda n, m: not n.startswith("LowerSteps_Hill"))
    return {
        "STR_RearCastleStair": stair,
        "STR_RearLowerBridge": crossing,
        "STR_RearHillsideSteps": hillside,
    }


def terrace_parts():
    """Retaining walls, real stair flights and independent platform volumes."""
    upper = ShellBuilder()
    terrain._court_and_landing(upper, "refined", landing_start=210.45)
    banks.build(upper)
    curtain.build(upper)
    banks.apron(upper)
    lower = ShellBuilder()
    descent._build_lower_descent_and_shelves(lower)
    for name, (verts, faces) in lower.parts.items():
        if name.startswith("MidSlopeRetaining_") and "Flag" not in name:
            upper.solid(name, verts, faces, lower.materials[name], lower.groups[name])
    return _selected(upper, _terrace_structure)


def enclosure_parts():
    source = ShellBuilder()
    enclosure.build(source)
    return _selected(source, _enclosure_structure)


def layout_parts():
    from . import rear_approach_layout, rear_high_layout

    return {
        **crossing_parts(),
        "STR_RearTerraces": terrace_parts(),
        "STR_RearEnclosure": enclosure_parts(),
        **rear_approach_layout.layout_parts(),
        **rear_high_layout.layout_parts(),
    }


def build(collection):
    from src.rear.upper.assemble import _create_merged_object

    objects = []
    for name, builder in layout_parts().items():
        if not builder.parts:
            raise ValueError(f"Empty rear layout group: {name}")
        items = [(vertices, faces, builder.materials[part]) for part, (vertices, faces) in builder.parts.items()]
        obj = _create_merged_object(name, items, collection)
        obj["rear_layout_proxy"] = True
        obj["layout_part_count"] = len(builder.parts)
        objects.append(obj)
    return objects
