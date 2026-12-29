"""Night diagnostic for the native r4_roof lamp list. Units are m and W.

Use the same result for each member of the temporal pair. NorthTowers uses
chamber=False, NorthClose chamber=True. Only source 69 varies with time.
"""
from math import isfinite

# Indices throughout refer to the unmodified r4_roof list.
GAIN = {
    1: .25, 2: .38, 3: .24, 4: .27, 5: .46, 6: .34,
    16: .04, 17: .04,
    24: .64, 25: .87, 26: .79,
    42: .49, 43: .65, 51: .62, 71: .55,
}
# At each seat the sphere is tangent to X. Only these five positions move.
SEATED = {
    18: (-22.70924197209022, 170.91059761481404, 111.82162978623681, 2.40, .125),
    19: (-27.483635406030988, 168.89160737434221, 112.20367629379238, .75, .10),
    54: (4.71552259694484, 125.68299725269651, 76.64919087710513, 1.60, .110),
    55: (3.524952294216429, 123.92994951894231, 76.78084881424485, 2.75, .120),
    56: (-4.632070035724034, 129.67678179429421, 76.67802711024538, 10.65, .130),
}
EXPECTED = {1: 37.43502, 18: 142.494, 24: 40.5042, 42: 12988., 43: 19864.,
            51: 27026.5, 54: 332.5, 69: 4.3, 70: 4200., 71: 6200.}


def lamps(roof_lamps, *, chamber):
    """Return a fresh list with no added fixtures. Do not feed back a prior edit."""
    result = [list(map(float, row)) for row in roof_lamps]
    if len(result) != 72 or any(len(row) != 5 or not all(map(isfinite, row))
                               or min(row[3:]) <= 0 for row in result):
        raise ValueError('Expected 72 valid r4_roof rows of x y z W radius')
    if any(abs(result[i][3] - watts) > .00001 for i, watts in EXPECTED.items()):
        raise ValueError('Input is not the r4_roof light sequence')
    for i, gain in GAIN.items():
        result[i][3] = round(result[i][3] * gain, 7)
    for i, row in SEATED.items():
        result[i] = list(row)
    if not chamber:
        del result[69]
    return result
