"""Named skyline spans for native plate checks."""

import numpy as np

SHAFT = ("STR_TallGrandTower", "STUDY_Skyline_ButtressedTower")
SPAN = ("STR_SkybridgeArch", "STUDY_Skyline_Bridge", "STUDY_Skyline_Curtain")


def spans(data, mask, row, names):
    xs = np.where(np.isin(mask[row], np.flatnonzero(np.isin(data["names"], names))))[-1]
    return None if not len(xs) else [int(xs.min()), int(xs.max()), int(np.ptp(xs) + 1)]
