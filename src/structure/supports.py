"""Local bearing courses. Both models receive the same physical seats."""

from src.greybox import promoted_layout as pl

from . import plan
from .mason3 import Store


def bridge():
    b = Store(False)
    b.tag = "STR_SkybridgeArch"
    middle = (plan.BED_START + plan.BED_END) / 2
    xy = pl.upper_point(middle, 0.0, 0.0)[:2]
    b.block(
        "LandingBed",
        "wall",
        xy,
        plan.BED_BOTTOM,
        plan.BED_TOP,
        plan.BED_END - plan.BED_START,
        plan.BED_WIDTH,
        pl.UPPER_ANGLE,
    )
    return b


def returns():
    # The detailed portal already carries the same two dressed jambs.
    b = Store(True)
    b.tag = "STR_SkybridgeArch"
    for sign in (-1.0, 1.0):
        layers = []
        for base, outer in [(109.92, 109.92), (110.905, 110.825)]:
            layers.append(
                [
                    pl.upper_point(u, sign * v, z)
                    for u, v, z in (
                        (2.565, 1.705, base),
                        (5.025, 1.705, base),
                        (5.025, 1.905, outer),
                        (2.565, 1.905, outer),
                    )
                ]
            )
        b.layers("PortalReturns", "wall", layers)
    return b


def keep():
    # Seat the south merlons on the common R4 deck.
    b = Store(False)
    b.tag = "STR_MachicolatedKeep"
    for i in range(-5, 6):
        b.block(
            "SouthCourse",
            "trim",
            (-11.56 + 1.56 * i, 12.503),
            plan.KEEP_BOTTOM,
            plan.KEEP_TOP,
            0.96,
            0.80,
        )
    return b
