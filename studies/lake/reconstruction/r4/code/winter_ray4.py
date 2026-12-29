"""High Lantern options for the R arcade. Use list(site(...)) as packet4 placement.

The existing lantern4.remap does the whole conversion from Q and deletes the
Watch. No support pieces, gallery cuts or post-transform are needed.
"""
import numpy as np
from site4 import pose, rays

# J's shaft axis & finial, before any compression into Q's old West Lantern.
J=np.array([6.58056377,129.91177,134.62])
EYE=pose('winter')[:3]
RANGE=float(np.linalg.norm(J-EYE))
DIRECTION=(J-EYE)/RANGE


def site(setback=43.5,rotation=0.,size=1.,foot=None,target=None):
    """Metres farther along J's winter sightline, degrees of yaw, extra XY scale.

    With size=1, rotation=0, foot=None, the J→candidate map is a uniform
    enlargement centred at the camera. Any point on the original roof therefore
    preserves its direction in three dimensions, as well as its pixel image.
    The foundation bottom moves down into the rock to retain this match.
    """
    scale=1.+setback/RANGE
    direction=DIRECTION if target is None else rays('winter',np.array(target))
    p=EYE+direction*(RANGE+setback)
    z=EYE[2]+(56.-EYE[2])*scale if foot is None else foot
    return tuple(float(x)for x in (*p,scale*size,np.deg2rad(rotation),z))


PLACEMENT=site()
