"""Regression tests against actual visible pixels in the preserved study."""
import numpy as np

from .metrics import area, metric, number


# Each mask is defined in one immutable model at exactly the candidate camera.
ANCHOR = {"below": "J", "winter": "Q", "reverse": "Q"}


def region(view, scene, codes):
    if view == "below":
        return codes[:190] == scene.code("sky")
    return codes == scene.code("CB")


def sightline(view, scene, codes, anchor):
    """Use common pixels. A tower becoming visible elsewhere cannot cancel a loss."""
    sky = view == "below"
    expected = int(anchor.sum())
    if not expected:
        raise ValueError(f"Missing sightline control for {view}")
    target = region(view, scene, codes)
    if target.shape != anchor.shape:
        raise ValueError(f"Sightline changed resolution in {view}")
    blocked = anchor & ~target
    lost = int(blocked.sum())
    if sky:
        spec = metric("lawn", "occlusion", "Lawn sky lost vs J",
                      "Formerly open pixels now occupied in rows 0–189 of the J lawn view. A change "
                      "elsewhere in the skyline cannot cancel a blocked sightline.", "control", "px²")
    else:
        spec = metric("clock", "occlusion", "Clock pixels lost vs Q",
                      "Share of corrected Q’s visible Clock Tower pixels that no longer show the "
                      "Clock Tower here. Movement, removal and occlusion can all contribute.",
                      "control", "%")
    item = area(spec, lost, expected)
    if not sky:
        item["value"] = number(100 * lost / expected)
    if lost:
        y, x = np.nonzero(blocked)
        codes_here = codes[y, x]
        primary = int(np.bincount(codes_here).argmax())
        choices = np.flatnonzero(codes_here == primary)
        i = choices[len(choices) // 2]
        item["worst"] = dict(label=f"Now {scene.codes[primary]}", x=float(x[i] + .5),
                             y=float(y[i] + .5), error=item["value"])
    return item
