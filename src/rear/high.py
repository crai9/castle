"""High range trials in the garden arcade's local metre frame.

The winter ridge is only measured between the lantern and block. The two
row boundaries leave the type of opening unresolved. Left and
right below are in the winter image. None of this modifies the old arcade.
"""

import numpy as np

ANGLE = -56.188
U = np.array([np.cos(np.deg2rad(ANGLE)), np.sin(np.deg2rad(ANGLE))])
N = np.array([-U[1], U[0]])
ORIGIN = np.array([-17.25, 106.73])
APOTHEM = np.cos(np.pi / 8)


def point(u, n):
    return ORIGIN + u * U + n * N


def build(m, variant):
    """A leaves an 11.65 m slot. B/C abut the 6.35 m backing directly."""
    separated = variant == "A"
    back = 18 if separated else 6.35
    face = back + 10
    levels = (97.9, 102.15, 104.7, 107.0) if separated else (98, 102.5, 105, 107.55)
    lower, upper, eave, ridge = levels

    def wall(name, u0, u1, n0, n1, base, top):
        xy = point((u0 + u1) / 2, (n0 + n1) / 2)
        dims = (*xy, u1 - u0, n1 - n0)
        m.box(name, *dims, base, top, ANGLE)

    def tower(name, u, n, radius, seat, shoulder, tip):
        m.tower(name, *point(u, n), radius, seat, shoulder, angle=ANGLE + 22.5, cap=tip)

    # Fit the tip and shoulder (3541,370), (3541,610). Meet the end of
    # the high wing on one flat facet without passing through the roof.
    if separated:
        cone = (15.0, 24.6, 3.6, 64, 110, 120.8)
        peak = (1.65, 24.8, 3.4, eave, 116.3, 128.5)
    else:
        cone = (16.4, 16, 3.8, 64, 110.5, 121.7)
        peak = (1.6, 8.9, 2.65, eave, 117.5, 130.5)
    tower("HighCone", *cone)
    tower("HighFarPeak", *peak)
    end = cone[0] - cone[2] * APOTHEM
    wall("HighRange", -26, end, back, face, 64, lower)
    wall("HighLowerRow", -26, end, back, face, lower, upper)
    wall("HighUpperRow", -26, end, back, face, upper, eave)

    # Flat seat under the distant peak. Avoid burying its foot in a gable.
    def roof(name, u0, u1):
        m.gable(name, *point((u0 + u1) / 2, back + 5), u1 - u0, 10, eave, ridge, ANGLE)

    half = peak[2] * APOTHEM
    roof("HighRidge", -26, peak[0] - half)
    roof("HighLeftRidge", peak[0] + half, end)

    # The projecting lantern must pass in front of the left ridge, and
    # its full shoulder must clear the open lawn sky beside the keep.
    radius = 6.6
    n = face + radius * APOTHEM if separated else 33
    tower("HighLantern", -6, n, radius, 64, 121, 134)
    if not separated:
        wall("HighLink", -8.45, -3.55, face, n - radius * APOTHEM, 64, 104)

    # Winter right block from x4450 to about 5060, shoulder near v560.
    # Seat the needle on the block.
    block_top = 111.4 if separated else 112.1
    wall("HighBlock", -52, -26, back - 1, face + 2, 64, block_top)
    if separated:
        tower("HighNeedle", -47.35, 26, 2.45, block_top, 118.3, 130.55)
    else:
        tower("HighNeedle", -48.45, 14, 2.55, block_top, 119.6, 132.3)
