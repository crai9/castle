"""Rear landscape beyond the existing valley. All distances are inferred."""

import bpy
import numpy as np

from study.foliage import _Plant
from study.surfaces import Graph
from .mass import A, FRAME, hit
from .upper.common import ShellBuilder

RANGES = "Rear mountain ranges"

# Native winter pixels. The near profile is ground below the irregular canopy.
# Sample the far saddle separately from the tree line falling away below it.
PROFILES = (
    [(0, 635), (790, 846), (1800, 915), (3200, 780), (5200, 747), (6250, 1010)],
    [(0, 455), (1520, 690), (2980, 540), (4050, 215), (5300, 510), (6356, 741)],
    [
        (0, -130),
        (520, -15),
        (1160, 310),
        (1440, 345),
        (2470, 236),
        (2970, -65),
        (4820, -50),
        (5250, 63),
        (5400, 114),
        (5540, 150),
        (5640, 177),
        (5900, 264),
        (6040, 299),
        (6140, 311),
        (6240, 319),
        (6356, 306),
    ],
)


def _relief():
    rng = np.random.default_rng(4608)
    angle = np.linspace(-1.11, 1.93, 961)
    radius = np.linspace(970, 1810, 85)[:, None]
    plane = A.origin[:2] + radius[..., None] * (
        np.column_stack((np.sin(angle), np.cos(angle))) @ FRAME
    )
    z = np.full(plane.shape[:2], -18.0)
    for profile, distance, rough in zip(PROFILES, (1100, 1360, 1650), (1, 0.64, 0.16)):
        bearings, heights = [], []
        for u, v in profile:
            s, d, h = hit(u, v, distance)
            bearings.append(np.arctan2(s, d))
            heights.append((h - A.origin[2]) * np.cos(bearings[-1]) / distance)
        # Interpolate rise per horizontal metre. Bending the watershed
        # in plan should not lift or lower the measured skyline.
        divide = distance + 31 * np.sin(angle * 11 + distance) + 12 * np.cos(angle * 37)
        peak = A.origin[2] + divide * np.interp(angle, bearings, heights)
        peak += np.clip((angle - 0.58) * 3, 0, 1) * (
            94 + 48 * np.sin(9 * angle + distance)
        )
        for count, scale in ((48, 9), (136, 4), (380, 1.7)):
            peak += rough * np.interp(
                angle,
                np.linspace(angle[0], angle[-1], count),
                rng.uniform(-scale, scale, count),
            )
        # Round the crest over several grid cells. Keep gullies on the
        # lower flanks without carrying their facets up to the skyline.
        run = (radius - divide) / 150
        flank = np.sqrt(run**2 + 0.025) - np.sqrt(0.025)
        relief = rng.normal(0, 2.0, run.shape) * np.minimum(1, 5 * flank)
        z = np.maximum(z, peak - flank * (peak + 25) + relief)
    return np.dstack((plane, z))


def _hillside(leaves=False):
    # The study air volume stops before these slopes. Blend toward the
    # overcast sky for camera rays only, preserving illumination elsewhere.
    mat = bpy.data.materials.new(
        "Study • Outer woodland" if leaves else "Study • Outer valley"
    )
    g = Graph(mat)
    geo = g.node("NewGeometry", -5)
    pos = geo.outputs["Position"]
    stand = g.noise(pos, 0.025)
    tint = g.mix(
        g.spread(stand, 0.30, 0.7), (0.041, 0.079, 0.062, 1), (0.18, 0.235, 0.16, 1)
    )
    if leaves:
        source = bpy.data.materials["STUDY_Foliage_Evergreen_Spray"]
        atlas = next(n.image for n in source.node_tree.nodes if n.type == "TEX_IMAGE")
        tex = g.node("TexImage", -4, image=atlas)
        channels = g.node("SeparateColor", -3)
        g.link(channels, 0, tex.outputs[0])
        g.link(g.bsdf, "Alpha", channels.outputs[0])
        tint = g.mix(0.72, tint, channels.outputs[1], mode="MULTIPLY")
    else:
        g.bump(g.noise(pos, 0.26), 1.7)
    g.finish(tint, 0.95)
    light = g.node("LightPath", -4)
    depth = g.spread(g.node("CameraData", -4).outputs["View Distance"], 350, 1780)
    air = g.mix(depth, (0.19, 0.24, 0.27, 1), (0.64, 0.68, 0.72, 1))
    g.link(g.bsdf, "Emission Color", air)
    g.link(
        g.bsdf,
        "Emission Strength",
        g.scalar("MULTIPLY", depth, light.outputs["Is Camera Ray"]),
    )
    return mat


def _wood(group, name, points, height, mat, rng):
    """Layer irregular boughs around a leader. Use the packed oak and yew masks."""
    plant = _Plant(group, name, rng, {1: mat, 4: mat}, [], twigs=True)
    fir = rng.random(len(points)) < 0.56
    for step in range(16):
        t = (step + rng.random(len(points))) / 16
        phase = rng.uniform(0, 2 * np.pi, len(points))
        spread = np.where(fir, 0.42 - 0.32 * t, 0.42 * np.sin(np.pi * t) ** 0.6)
        start = points.copy()
        start[:, 2] += height * (0.72 * t - 0.03)
        axis = np.column_stack(
            (spread * np.cos(phase), spread * np.sin(phase), 0.11 + 0.24 * t)
        )
        plant.spray(
            start,
            height * np.linalg.norm(axis, axis=1),
            np.where(fir, 1, 4),
            1.13,
            axis,
        )
    plant.finish()


def build(group):
    rows = _relief()
    b = ShellBuilder()
    b.grid_solid("Ranges", rows, base_z=-65)
    vertices, faces = b.parts["Ranges"]
    mesh = bpy.data.meshes.new(RANGES)
    mesh.from_pydata(vertices.tolist(), [], faces)
    mesh.materials.append(_hillside())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.update()
    group.objects.link(bpy.data.objects.new(mesh.name, mesh))

    # Scatter over the actual triangulation of the two lower slopes.
    # Barycentric samples avoid the grid pattern along the old tree line.
    rng = np.random.default_rng(4286)
    mat = _hillside(leaves=True)
    for j, crest in enumerate((13, 39)):
        i = rng.integers(0, rows.shape[1] - 1, 15000)
        k = rng.integers(crest - 11, crest + 4, len(i))
        u, v = rng.random((2, len(i), 1))
        origin = rows[k, i]
        along = np.where(u > v, rows[k, i + 1], rows[k + 1, i])
        points = (
            origin
            + abs(u - v) * (along - origin)
            + np.minimum(u, v) * (rows[k + 1, i + 1] - origin)
        )
        x, y, z = points.T
        density = 0.66 + 0.27 * np.sin(x / 27 + y / 47) + 0.21 * np.cos(y / 13)
        keep = (z > 10) & (rng.random(len(i)) < density * (1 if j == 0 else 0.42))
        keep &= (i > 100) & (i < 620)
        points = points[keep]
        _wood(group, f"Mountain{j}", points, rng.uniform(5, 16, len(points)), mat, rng)

    # Break the silhouette of the nearer western grove where it crosses
    # the right of A. Its paired icosahedra remain the crown interiors.
    canopy = bpy.data.objects["STUDY_Ground_ValleyCanopy"].data
    coords = np.empty(len(canopy.vertices) * 3, dtype="f")
    canopy.vertices.foreach_get("co", coords)
    lobes = coords.reshape(-1, 12, 3)
    tops = lobes[np.arange(len(lobes)), lobes[:, :, 2].argmax(axis=1)]
    s, d = ((tops[:, :2] - A.origin[:2]) @ FRAME.T).T
    points = tops[(s > 0.33 * d) & (s < 0.71 * d) & (tops[:, 2] > 52)].astype(float)
    _wood(group, "ValleyEdge", points, rng.uniform(1.2, 3.7, len(points)), mat, rng)
