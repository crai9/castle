"""T10 trial. NumPy only, keyed world-space vertex callback for the Q/R/S southern ridge.

Use one of edit (paired night ridges and oriel shoulder), night or shoulder
in edit4.transform and on the raw packet vertices. All three start at the same
input and fail on stacked edits. J lacks this key and remains unchanged.
"""
import hashlib
import numpy as np

KEY = 'TER_R3_SouthRange'
SOURCE = '2fff7b032ad14ca255c054224145f20c1e93c9ee020ec33a78e6575637a4a282'

# Easting, half-width, crest adjustment, all in metres. These are smooth,
# finite changes to the current relief. X, Y, topology and the skirt stay fixed.
WEST = ((-1708, 89, -16), (-1549, 83, -13), (-1416, 105, 8),
        (-1000, 120, -5), (-814, 119, -17))
EAST = ((1742, 78, -12), (1946, 100, -15), (2055, 78, 9), (2190, 71, -29))
SHOULDER = ((523, 65, 20), (590, 54, 4), (664, 46, 10))


def _ramp(q, a, b):
    t = np.clip((q-a)/(b-a), 0., 1.)
    return t**3*(10.+t*(-15.+6.*t))


def _profile(x, rows):
    return sum(h*np.maximum(0., 1.-((x-c)/r)**2)**3 for c, r, h in rows)


def _move(key, v, peaks, foothill):
    if key != KEY:
        return v, None, key
    if v.shape != (81775, 3) or v.dtype.kind != 'f' or v.dtype.itemsize < 4:
        raise ValueError('Unexpected southern ridge dimensions or coordinate type')
    if hashlib.sha256(np.ascontiguousarray(v, dtype='<f4')).hexdigest() != SOURCE:
        raise ValueError('Ridge input has changed. Use the original Q, R or S world coordinates once.')
    x, y, z = v.T.astype(np.float64)
    dz = np.zeros_like(z)
    if peaks:
        dz += (_profile(x, WEST) * _ramp(y, -2780, -2610)
               * _ramp(y, -2240, -2310) * _ramp(z, 625, 670))
        dz += (_profile(x, EAST) * _ramp(y, -2870, -2670)
               * _ramp(y, -2250, -2500) * _ramp(z, 370, 565))
    if foothill:
        dz += (_profile(x, SHOULDER) * _ramp(y, -1880, -1650)
               * _ramp(y, -1515, -1600) * _ramp(z, 95, 200))
    w = v.copy()
    w[:, 2] += dz
    return w, None, key


def edit(key, v, grey=False):
    """Night ridges and the oriel shoulder together."""
    return _move(key, v, True, True)


def night(key, v, grey=False):
    """Only the southern high ridge on the two sides of the night views."""
    return _move(key, v, True, False)


def shoulder(key, v, grey=False):
    """Only the near spur in the left background of the two oriel views."""
    return _move(key, v, False, True)
