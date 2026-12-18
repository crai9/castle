"""Uncut grass and small wildflower colonies along the rear approaches."""

import bpy
import numpy as np

from study.foliage import _Plant
from .mass import xy
from .meadow import TRACE, clearing
from .approach.road import ROAD_CENTRELINE, ROAD_WIDTHS
from .foreground.descent import BRIDGE, HILLSIDE, LOWER_FLIGHT
from .geometry import curtain, steps


def _margins(rng, line, width, count, spread):
    """Scatter on both sides by path length, independent of the number of bends."""
    path = np.asarray(line)[:, :2]
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    stations = rng.uniform(0, distance[-1], count)
    i = np.searchsorted(distance, stations, side="right") - 1
    tangent = (path[i + 1] - path[i]) / (distance[i + 1] - distance[i])[:, None]
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    offset = np.interp(stations, distance, np.broadcast_to(width, distance.shape)) / 2
    offset += rng.uniform(0.09, spread, count)
    offset *= rng.choice([-1, 1], count)
    return (
        path[i] + tangent * (stations - distance[i])[:, None] + normal * offset[:, None]
    )


def build(collection, ground):
    materials = bpy.data.materials
    sward = [materials[f"STUDY_Foliage_Sward{i}"] for i in range(5)]
    grass = _Plant(collection, "RearVerges", 17231, sward, (), grass=True)
    rng = grass.rng
    # Prefer the sheltered shoulders of the two stair runs. The wider road
    # ribbon includes its irregular rocky bench beyond the stone parapets.
    strips = [
        (HILLSIDE, 3.4, 3900, 2.6),
        (steps.EDGES, 3.48, 2800, 1.8),
        (LOWER_FLIGHT, 4.44, 2400, 2.1),
        (curtain.FLIGHT, 4.42, 1200, 1.9),
        (BRIDGE, 4.5, 1500, 2.6),
        (curtain.FRONT + curtain.LOW, 1.4, 950, 2.6),
        (ROAD_CENTRELINE, ROAD_WIDTHS, 5300, 2.7),
    ]
    candidates = np.concatenate([_margins(rng, *strip) for strip in strips])
    rng.shuffle(candidates)
    anchors, heights, tones, flowering = [], [], [], []
    for s, d in candidates:
        patch = 0.60 + 0.30 * np.sin(s * 1.3 + d) + 0.22 * np.cos(3 * d - s)
        if patch < 0.29:
            continue
        x, y = xy(s, d)
        hit = ground(x, y)
        if hit is None:
            continue
        z, up, gap = hit
        if up < 0.54 or gap < 0.10:
            continue
        # Fit the entire bent tuft, including the flower, inside its free sphere.
        height = min((gap - 0.055) / 1.6, patch * rng.uniform(0.12, 0.37))
        if height < 0.06:
            continue
        anchors.append((x, y, z - 0.018))
        heights.append(height)
        tones.append(rng.choice([0, 1, 1, 2, 2, 3, 4]))
        if height > 0.14 and np.sin(0.78 * s - 1.46 * d) > 0.58 and rng.random() < 0.22:
            flowering.append(len(anchors) - 1)
        if len(anchors) == 7500:
            break
    # Sparse, short meadow tufts between denser colonies on either path edge.
    field = rng.uniform((-16, 113), (35, 148), (18000, 2))
    field = field[[clearing(s, d) for s, d in field]]
    distance = np.full(len(field), np.inf)
    for a, b in zip(TRACE, TRACE[1:]):
        v = b - a
        t = np.clip((field - a) @ v / (v @ v), 0, 1)
        distance = np.minimum(
            distance, np.linalg.norm(field - a - t[:, None] * v, axis=1)
        )
    for (s, d), gap in zip(field, distance):
        if gap < 1 or (gap > 2 and rng.random() < 0.44):
            continue
        x, y = xy(s, d)
        hit = ground(x, y)
        if not hit or hit[1] < 0.76 or hit[2] < 0.8:
            continue
        anchors.append((x, y, hit[0] - 0.018))
        heights.append(rng.uniform(0.09, 0.22) * (1.38 if gap < 2 else 1))
        tones.append(rng.choice([1, 2, 2, 3, 4]))
        if np.sin(0.6 * s + d) * np.cos(s - 0.48 * d) > 0.71 and rng.random() < 0.36:
            flowering.append(len(anchors) - 1)
    if not anchors:
        return

    # Tapered, upward-wound grass cards as on the existing south scree.
    roots = np.repeat(anchors, 7, axis=0)
    angles = rng.uniform(0, 2 * np.pi, len(roots))
    bend = np.column_stack((np.cos(angles), np.sin(angles), np.zeros(len(roots))))
    width = np.column_stack((-bend[:, 1], bend[:, 0], bend[:, 2]))
    width *= rng.uniform(0.005, 0.011, (len(roots), 1))
    h = np.repeat(heights, 7) * rng.uniform(0.62, 1.1, len(roots))
    tips = roots + bend * (h * rng.uniform(0.28, 0.97, len(roots)))[:, None]
    tips[:, 2] += h
    grass.leaves.append(
        np.stack(
            (roots - width, tips - 0.09 * width, tips + 0.09 * width, roots + width),
            axis=1,
        )
    )
    grass.tints.append(np.repeat(tones, 7))
    grass.finish()

    if flowering:
        # Anchor heads to the most upright shoot in each flowering tuft.
        flowers = _Plant(
            collection, "RearDaisies", 17232, {13: materials["STUDY_Foliage_Daisy"]}, ()
        )
        heads = tips.reshape(-1, 7, 3)[flowering]
        upright = np.argmin(
            np.linalg.norm(
                heads[:, :, :2] - np.asarray(anchors)[flowering, None, :2], axis=2
            ),
            axis=1,
        )
        flowers.spray(heads[np.arange(len(heads)), upright], 0.052, 13, 1.02)
        flowers.finish()
