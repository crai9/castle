"""Uncut grass, irregular meadow sward, rough tussock collars and wildflower colonies."""

import bpy
import numpy as np

from study.foliage import _Plant
from .mass import sd, xy
from .meadow import BOULDERS, TRACE, clearing
from .approach.road import ROAD_CENTRELINE, ROAD_WIDTHS
from .foreground.descent import BRIDGE, HILLSIDE, LOWER_FLIGHT
from .geometry import curtain, steps


def _margins(rng, line, width, count, spread):
    """Scatter on both sides by path length, independent of the number of bends."""
    path = np.asarray(line)[:, :2]
    if len(path) < 2:
        return np.empty((0, 2), dtype=float)
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    if distance[-1] < 1e-6:
        return np.empty((0, 2), dtype=float)
    stations = rng.uniform(0, distance[-1], count)
    i = np.clip(np.searchsorted(distance, stations, side="right") - 1, 0, len(path) - 2)
    seg = np.maximum(distance[i + 1] - distance[i], 1e-6)
    tangent = (path[i + 1] - path[i]) / seg[:, None]
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    offset = np.interp(stations, distance, np.broadcast_to(width, distance.shape)) / 2
    offset += rng.uniform(0.09, spread, count)
    offset *= rng.choice([-1, 1], count)
    return (
        path[i] + tangent * (stations - distance[i])[:, None] + normal * offset[:, None]
    )


def _trace_distance(points_sd):
    """Minimum horizontal distance in metres from S,D points to the curved R8 trace."""
    distance = np.full(len(points_sd), np.inf)
    for a, b in zip(TRACE, TRACE[1:]):
        v = b - a
        denom = float(v @ v)
        if denom < 1e-8:
            continue
        t = np.clip((points_sd - a) @ v / denom, 0.0, 1.0)
        distance = np.minimum(
            distance, np.linalg.norm(points_sd - a - t[:, None] * v, axis=1)
        )
    return distance


def _rough_field(s, d):
    """Multi-octave meadow roughness in [0, 1] separating short turf from rough tussocks."""
    val = (
        0.48
        + 0.24 * np.sin(0.24 * s + 0.31 * d)
        + 0.19 * np.cos(0.47 * s - 0.38 * d + 0.9)
        + 0.12 * np.sin(0.89 * s + 0.73 * d - 1.4)
    )
    return np.clip(val, 0.0, 1.0)


def build(collection, ground, roots=()):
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
        (ROAD_CENTRELINE, ROAD_WIDTHS, 5300, 2.7),
    ]
    curtain_edges = list(getattr(curtain, "FRONT", ())) + list(getattr(curtain, "LOW", ()))
    if len(curtain_edges) >= 2:
        strips.append((curtain_edges, 1.4, 950, 2.6))
    candidates = np.concatenate([_margins(rng, *strip) for strip in strips])
    rng.shuffle(candidates)
    anchors, heights, widths, tones, flowering = [], [], [], [], []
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
        widths.append(rng.uniform(0.005, 0.011))
        tones.append(rng.choice([0, 1, 1, 2, 2, 3, 4]))
        if height > 0.14 and np.sin(0.78 * s - 1.46 * d) > 0.58 and rng.random() < 0.22:
            flowering.append(len(anchors) - 1)
        if len(anchors) == 7500:
            break

    # 1. R7 irregular meadow sward & restrained rough patches across clearing(s, d).
    field = rng.uniform((-18, 111), (46, 149), (26000, 2))
    field = field[[clearing(s, d) or (30 <= s <= 45 and 112 <= d <= 136) for s, d in field]]
    distance = _trace_distance(field)
    rough_vals = _rough_field(field[:, 0], field[:, 1])
    for (s, d), path_gap, rough in zip(field, distance, rough_vals):
        # Keep the central walkable R8 path clear; let fine short grass creep
        # gently over submerged stone ends and worn landing margins.
        if path_gap < 0.56:
            continue
        if path_gap < 1.12:
            if rng.random() < 0.62:
                continue
            x, y = xy(s, d)
            hit = ground(x, y)
            if not hit or hit[1] < 0.72 or hit[2] < 0.8:
                continue
            h_tuft = min((hit[2] - 0.06) / 1.6, rng.uniform(0.05, 0.115))
            if h_tuft < 0.045:
                continue
            anchors.append((x, y, hit[0] - 0.018))
            heights.append(h_tuft)
            widths.append(rng.uniform(0.0045, 0.0085))
            tones.append(rng.choice([0, 1, 2, 4]))
            continue

        # Vary density and grass height between short grazed turf, medium
        # waving meadow, and localized rough sedge hollows (never uniform!).
        if rough < 0.36 and rng.random() < 0.54:
            continue
        elif rough < 0.66 and rng.random() < 0.34:
            continue
        x, y = xy(s, d)
        hit = ground(x, y)
        if not hit or hit[1] < 0.68 or hit[2] < 0.8:
            continue
        if rough > 0.68:
            # Restrained rough tussock pocket (tall waving sedge & dry stalks)
            h_tuft = rng.uniform(0.24, 0.46)
            w_blade = rng.uniform(0.0085, 0.0145)
            tone = rng.choice([2, 2, 3, 3, 4, 4])
        elif path_gap < 2.2:
            # Slightly taller uncut path-verge fringe framing the worn landings
            h_tuft = rng.uniform(0.14, 0.31)
            w_blade = rng.uniform(0.006, 0.0115)
            tone = rng.choice([1, 2, 2, 3, 4])
        elif rough < 0.36:
            # Shorter cropped/open diagonal clearing sward
            h_tuft = rng.uniform(0.065, 0.145)
            w_blade = rng.uniform(0.005, 0.009)
            tone = rng.choice([0, 1, 1, 2])
        else:
            h_tuft = rng.uniform(0.11, 0.24)
            w_blade = rng.uniform(0.0055, 0.0105)
            tone = rng.choice([1, 1, 2, 2, 3, 4])
        h_tuft = min((hit[2] - 0.06) / 1.65, h_tuft)
        if h_tuft < 0.05:
            continue
        anchors.append((x, y, hit[0] - 0.018))
        heights.append(h_tuft)
        widths.append(w_blade)
        tones.append(tone)
        if (
            0.12 < h_tuft < 0.32
            and np.sin(0.55 * s + 0.92 * d) * np.cos(0.84 * s - 0.48 * d) > 0.68
            and rng.random() < 0.30
        ):
            flowering.append(len(anchors) - 1)

    # 2. R7 rough tussock collars hugging every embedded boulder outcrop so
    # stones grow organically out of rough meadow turf (zero isolated props).
    for bs, bd, br in BOULDERS:
        n_collar = int(110 + 75 * br)
        angles = rng.uniform(0, 2 * np.pi, n_collar)
        radii = br * rng.uniform(0.82, 1.85, n_collar) + rng.uniform(0.05, 0.75, n_collar)
        pts_sd = np.column_stack((bs + radii * np.cos(angles), bd + radii * np.sin(angles)))
        pdists = _trace_distance(pts_sd)
        for (s, d), pgap in zip(pts_sd, pdists):
            if pgap < 0.65:
                continue
            x, y = xy(s, d)
            hit = ground(x, y)
            if not hit or hit[1] < 0.56 or hit[2] < 0.65:
                continue
            h_tuft = min((hit[2] - 0.06) / 1.65, rng.uniform(0.22, 0.48))
            if h_tuft < 0.08:
                continue
            anchors.append((x, y, hit[0] - 0.02))
            heights.append(h_tuft)
            widths.append(rng.uniform(0.008, 0.014))
            tones.append(rng.choice([2, 3, 3, 4]))

    # 3. R7 basal rough-grass collars around foreground & meadow-fringe tree
    # trunks so trunks transition into rough ground at 1.65 m (no bare poles).
    for rx, ry, rz, rr in roots:
        rs, rd = sd(rx, ry)
        if not (-44 < rs < 64 and 108 < rd < 160):
            continue
        n_ring = int(20 + 8 * min(rr, 4.0))
        angles = rng.uniform(0, 2 * np.pi, n_ring)
        radii = rng.uniform(0.22, 0.95 + 0.35 * rr, n_ring)
        pts_sd = np.column_stack((rs + radii * np.cos(angles), rd + radii * np.sin(angles)))
        pdists = _trace_distance(pts_sd)
        for (s, d), pgap in zip(pts_sd, pdists):
            if pgap < 0.75:
                continue
            x, y = xy(s, d)
            hit = ground(x, y)
            if not hit or hit[1] < 0.55 or hit[2] < 0.55:
                continue
            h_tuft = min((hit[2] - 0.06) / 1.65, rng.uniform(0.18, 0.42))
            if h_tuft < 0.08:
                continue
            anchors.append((x, y, hit[0] - 0.02))
            heights.append(h_tuft)
            widths.append(rng.uniform(0.0075, 0.013))
            tones.append(rng.choice([1, 2, 3, 3, 4]))

    if not anchors:
        return

    # Tapered, upward-wound grass cards as on the existing south scree.
    roots_pts = np.repeat(anchors, 7, axis=0)
    angles = rng.uniform(0, 2 * np.pi, len(roots_pts))
    bend = np.column_stack((np.cos(angles), np.sin(angles), np.zeros(len(roots_pts))))
    width = np.column_stack((-bend[:, 1], bend[:, 0], bend[:, 2]))
    width *= (np.repeat(widths, 7) * rng.uniform(0.75, 1.15, len(roots_pts)))[:, None]
    h = np.repeat(heights, 7) * rng.uniform(0.60, 1.12, len(roots_pts))
    tips = roots_pts + bend * (h * rng.uniform(0.28, 0.97, len(roots_pts)))[:, None]
    tips[:, 2] += h
    grass.leaves.append(
        np.stack(
            (roots_pts - width, tips - 0.09 * width, tips + 0.09 * width, roots_pts + width),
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

