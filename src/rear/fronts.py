"""Visible roof groups, no assigned functions or invented rear perimeter.

Additional winter grid picks (u,v ± roughly 15 px). Left gable 1540,997,
eave 1630,1112. Back ridge 1800…2270,838. Middle return 2650…2900,840.
Lower long ridge 2660…3180,1440, eave 3200,1590. Chimney cap 2688,1530.
Short wall top 2460,1845 to 2960,1800. See also specs/rear/winter.json.
"""

from .mass import ANGLE, xy
import numpy as np


def build(m, variant):
    def roof(name, s, d, w, t, eave, ridge, base=64, cross=False, yaw=0):
        a = ANGLE + yaw + 90 * cross
        m.box(name, *xy(s, d), w, t, base, eave, a)
        m.gable(name + "Roof", *xy(s, d), w, t, eave, ridge, a)

    # The bell is unchanged below the crown. Winter's cropped shaft has no tip pick.
    m.tower("BellPeak", 65, 16, 4.25, 118, 120, 4, 45, 132.25)
    # Keep a road slot. The smaller cones bracket it at different depths.
    m.tower("WestCone", *xy(-96.8, 231.25), 2.55, 64, 88.8, 10, ANGLE, 96.3)
    m.tower("InnerCone", *xy(-87.2, 225), 2.1, 64, 89, 8, ANGLE, 96.3)
    m.tower("LeftLantern", *xy(-74.5, 205), 3.45, 64, 101.6, 8, ANGLE, 109.1)
    roof("LeftGable", -75.5, 235, 15, 10, 87.2, 92.4, cross=True)
    # Elongate the near roof towards the lantern without running across the road.
    roof("LeftShoulder", -74, 217.8, 19.4, 7, 81.8, 84.1, cross=True)
    roof("BackRoof", -54, 240.5, 23, 9, 92.5, 99.6)
    roof("Middle", -44.75, 226.5, 24.7, 11, 82.05, 89.9)
    roof("Step", -22, 239, 13, 9, 92.7, 99.5)
    roof("Cross", -17, 229, 11, 10, 80, 86.5, cross=True)
    m.tower("MiddleSpire", *xy(-4.35, 240), 3.6, 64, 100.4, 8, ANGLE, 112.45)
    roof("EndGable", 4, 232, 13, 9, 83, 88.3, cross=True)
    # Set out only what projects in front of the middle group. Leave the back open.
    roof("LowRoof", -12, 186, 26, 9.6, 71.6, 77, 50, yaw=-5)
    roof("ChimneyGable", -17.3, 175, 11, 10, 66.9, 72.3, 50, cross=True)
    m.box("Chimney", *xy(-17.3, 171), 2.6, 1.6, 71, 75.4, ANGLE)
    m.tower("Drum", *xy(-33.6, 173), 5.15, 50, 70.4, 20)
    m.box("FrontWall", *xy(-19, 167.8), 25, 1.65, 50, 65.95, ANGLE + 7)
    m.tower("Projection", *xy(-7.5, 169.3), 2.6, 50, 65.6, 4, ANGLE + 45, 68)
    m.box("ShortReturn", *xy(2, 171), 15, 2.1, 50, 68.2, ANGLE)
    for i, (s, d, z) in enumerate(
        [(-3.55, 173, 70.9), (0, 169, 69.5), (4, 174, 72), (8.2, 171, 70.7)]
    ):
        m.tower(f"Cluster{i}", *xy(s, d), 2.1, 50, z, 10, ANGLE)
    if variant != "A":
        # A shallow return at the blind northern shoulder of the existing east range.
        m.box("EastReturn", *xy(-99.7, 232), 3.5, 3.5, 64, 85, ANGLE)
        # Level outdoor landing through the third arch. No hole in the NW wall.
        a = np.deg2rad(-56.188)
        normal = np.array([-np.sin(a), np.cos(a)])
        centre = [-17.25, 106.73] + 15.795 * np.array([np.cos(a), np.sin(a)])
        m.box("NWLanding", *(centre - 5.7 * normal), 3.6, 12, 61.5, 64.06, 33.812)
        m.box("NWApron", -17.7, 86.7, 4.6, 4.4, 61.5, 64.06)
