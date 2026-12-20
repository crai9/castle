"""Winter foreground picks projected onto RockHill in Rear A's S,D plane.

R7 (Meadow) & R8 (Meadow path):
- Path classification: four short runs of partly buried, contour-fitted
  weathered fieldstone steps (treads 0.30-0.42 m deep, risers <= 0.16 m,
  usable width ~1.5-1.8 m) interrupted by gently curved worn-earth/grass
  landings and terminating in a flat grassy landing around (4010,2805)-
  (4160,2810) that fades naturally into the meadow. No paved link to L3.
- Meadow: open diagonal clearing framed by a rhythmically broken mid-distance
  tree line, iconic foreground right branching tree cluster, deeply embedded
  boulder groups with secondary field stones, and half-embedded deadfall.
"""

import bpy
import numpy as np

from study.foliage import _Plant
from study.masonry import Block
from study import surfaces
from .mass import A, FRAME, xy
from .upper.common import MAT_CRAG, MAT_ROCK, MAT_RETAINING

# Four visible winter stone fragments and their intervening worn-ground landings:
#   F1: (2490,3250)..(2720,3210) -> S -17.27..-11.56, D 116.73..117.52
#   F2: (2930,3160)..(3030,3120) -> S  -6.28.. -3.77, D 118.04..118.83
#   F3: (3440,3040)..(3705,2905) -> S   6.74.. 14.21, D 120.49..126.78 (curved)
#   F4: (3850,2880)..(4010,2805) -> S  18.13.. 22.82, D 126.95..129.31
# Followed by a short levelled landing pad to S ~26.9, D ~129.1, fading into
# open meadow turf by S ~29.5 (27 m clear of the L3 lower bridge foot).
FRAGMENTS = (
    # (control points in S,D, step-band count, exposure scale)
    (np.array([(-17.27, 116.73), (-14.40, 117.18), (-11.56, 117.52)]), 10, 0.88),
    (np.array([(-6.28, 118.04), (-5.02, 118.40), (-3.77, 118.83)]), 8, 0.94),
    (np.array([(6.74, 120.49), (10.50, 124.07), (14.21, 126.78)]), 17, 1.00),
    (np.array([(18.13, 126.95), (20.50, 128.18), (22.82, 129.31)]), 10, 0.96),
)

# Curved worn-ground landings connecting fragments and fading organically at the end.
LANDINGS = (
    # (control points in S,D, wear strength, is_terminal_fade)
    (np.array([(-11.56, 117.52), (-8.95, 117.78), (-6.28, 118.04)]), 0.34, False),
    (np.array([(-3.77, 118.83), (1.45, 119.35), (6.74, 120.49)]), 0.28, False),
    (np.array([(14.21, 126.78), (16.20, 126.92), (18.13, 126.95)]), 0.36, False),
    (np.array([(22.82, 129.31), (26.40, 129.12), (29.50, 130.05)]), 0.42, True),
)


def _quad_bezier(ctrl, ts):
    """Evaluate a 3-point quadratic Bezier curve and its unit tangents."""
    p0, p1, p2 = ctrl[0], ctrl[1], ctrl[2]
    t = np.asarray(ts, dtype=float)[:, None]
    omt = 1.0 - t
    pts = omt * omt * p0 + 2.0 * omt * t * p1 + t * t * p2
    tan = 2.0 * omt * (p1 - p0) + 2.0 * t * (p2 - p1)
    tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-8)
    return pts, tan


def _build_trace():
    """Dense curved polyline along all four fragments and landings for verges/wear."""
    chain = [
        FRAGMENTS[0][0],
        LANDINGS[0][0],
        FRAGMENTS[1][0],
        LANDINGS[1][0],
        FRAGMENTS[2][0],
        LANDINGS[2][0],
        FRAGMENTS[3][0],
        LANDINGS[3][0],
    ]
    pts = []
    for k, ctrl in enumerate(chain):
        ts = np.linspace(0.0, 1.0, 7, endpoint=(k == len(chain) - 1))
        pts.append(_quad_bezier(ctrl, ts)[0])
    return np.vstack(pts)


TRACE = _build_trace()

# Primary winter boulder outcrops (3020,2970), (3290,2810), (3840,2780) plus
# secondary embedded right-fringe field stones near the foreground oak (4550,2860).
BOULDERS = (
    (-4.18, 124.15, 1.04),
    (3.13, 131.74, 1.56),
    (18.43, 131.37, 0.84),
    (36.40, 118.40, 0.68),
    (41.10, 122.00, 0.78),
)


def clearing(s, d):
    return (
        (d < 147 - 0.019 * (s - 9) ** 2 and -18 < s < 34)
        or (-52 < s < -35 and d < 137)
        or (36 < s < 61 and 132 < d < 149)
    )


def wear():
    """Tint actual terrain with organic tapered path wear and subtle rough pockets."""
    obj = bpy.data.objects["P3_RockHill"]
    mesh = obj.data
    verts = np.empty(3 * len(mesh.vertices), dtype="f")
    mesh.vertices.foreach_get("co", verts)
    pts = (verts.reshape(-1, 3)[:, :2] - A.origin[:2]) @ FRAME.T
    s, d = pts[:, 0], pts[:, 1]
    # Organic low-frequency edge wobble so worn margins never read as ruler lines.
    wobble = (
        0.24 * np.sin(0.63 * s + 0.41 * d)
        + 0.16 * np.cos(1.17 * s - 0.83 * d + 0.7)
    )
    mask = np.zeros(len(pts), dtype="f")

    def paint_curve(ctrl, strength, half_w, feather, fade_end=False):
        nonlocal mask
        samples, _ = _quad_bezier(ctrl, np.linspace(0.0, 1.0, 10))
        seg_count = len(samples) - 1
        for k, (a, b) in enumerate(zip(samples, samples[1:])):
            v = b - a
            t = np.clip((pts - a) @ v / (v @ v), 0.0, 1.0)
            dist = np.linalg.norm(pts - a - t[:, None] * v, axis=1) + wobble
            u_global = (k + t) / seg_count
            fade = np.clip(1.0 - np.maximum(0.0, (u_global - 0.35) / 0.65), 0.0, 1.0) if fade_end else 1.0
            local = strength * fade * np.clip((half_w + feather - dist) / feather, 0.0, 1.0)
            mask = np.maximum(mask, local)

    for ctrl, _, exp_scale in FRAGMENTS:
        paint_curve(ctrl, 0.56 * exp_scale, 0.62, 0.82, fade_end=False)
    for ctrl, strength, is_end in LANDINGS:
        paint_curve(ctrl, strength, 0.46 if not is_end else 0.72, 0.92, fade_end=is_end)

    # Restrained earthy rough pockets around boulders and subtle meadow hollows.
    rough_field = (
        0.5
        + 0.32 * np.sin(0.27 * s + 0.34 * d)
        + 0.24 * np.cos(0.49 * s - 0.39 * d + 1.1)
    )
    in_meadow = (s > -19) & (s < 46) & (d > 110) & (d < 148)
    hollow = np.where(in_meadow, np.clip((rough_field - 0.72) / 0.35, 0.0, 1.0) * 0.20, 0.0)
    mask = np.maximum(mask, hollow)
    for bs, bd, br in BOULDERS:
        bdist = np.hypot(s - bs, d - bd)
        skirt = np.clip((br * 1.9 + 0.8 - bdist) / (br * 1.1 + 0.6), 0.0, 1.0)
        mask = np.maximum(mask, skirt * 0.26)

    if "RearWear" in mesh.attributes:
        attr = mesh.attributes["RearWear"]
        attr.data.foreach_set("value", mask.astype("f"))
        return

    attr = mesh.attributes.new("RearWear", "FLOAT", "POINT")
    attr.data.foreach_set("value", mask.astype("f"))
    # Only the hill carries the attribute. Elsewhere the factor is zero.
    tree = mesh.materials[MAT_ROCK].node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    base = bsdf.inputs["Base Color"]
    weight = tree.nodes.new("ShaderNodeAttribute")
    weight.attribute_name = attr.name
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.location = (bsdf.location.x - 280, bsdf.location.y + 360)
    weight.location = (mix.location.x - 240, mix.location.y)
    mix.inputs[2].default_value = (0.31, 0.217, 0.116, 1)
    tree.links.new(weight.outputs["Fac"], mix.inputs[0])
    tree.links.new(base.links[0].from_socket, mix.inputs[1])
    tree.links.new(mix.outputs[0], base)


def woodland(group, ground, mats, roots, stone=None):
    """Ravine evergreens, broken mid-distance tree line, and foreground right cluster."""
    rng = np.random.default_rng(4091)
    # (S, D, radius, color, depth_mult, stem_mult, sparse, pale)
    # Preserves the open diagonal clearing while matching winter's broken
    # mid-distance line (y 2250-2650), gate conifers (x 3540/3860), and the
    # iconic foreground right branching oak + saplings (x 4350-4850).
    specs = [
        # Left ravine-edge conifers (varied radii & heights — no clone rows)
        (-39.4, 126.8, 2.35, 1, 2.55, 0.62, False, False),
        (-35.2, 129.4, 1.65, 1, 2.85, 0.58, False, False),
        (-38.0, 133.5, 2.05, 1, 2.45, 0.65, False, False),
        (-28.4, 128.2, 2.45, 1, 2.60, 0.60, False, False),
        (-24.2, 129.6, 1.55, 1, 2.75, 0.56, False, False),
        (-31.2, 132.4, 2.15, 4, 1.28, 0.72, False, False),
        # Broken mid-distance tree line framing the open meadow clearing
        (-11.4, 137.4, 1.85, 3, 1.24, 0.66, False, False),
        (-8.8, 140.6, 3.35, 0, 1.22, 0.80, False, False),
        (-0.4, 142.8, 3.05, 4, 1.18, 0.76, False, False),
        # Clear gap at S 2..8.5 keeps the bastion gate sightline (3300,2170) open!
        # R6b standalone crisp conifer right of gate (x ~3540, tip y ~2160)
        (11.1, 145.6, 2.10, 1, 2.05, 0.50, False, False),
        # R6b open branching oak behind/right of bastion return (x ~3685)
        (16.3, 153.5, 3.05, 4, 1.38, 0.92, True, False),
        # R6b lower-right small crisp conifer (x ~3860, tip y ~2270)
        (20.2, 141.3, 1.65, 1, 1.98, 0.48, False, False),
        # Mid-right mixed cluster (x ~3960-4240)
        (23.8, 146.5, 1.95, 1, 2.35, 0.55, False, False),
        (26.3, 138.6, 2.95, 2, 1.24, 0.74, False, False),
        (30.4, 143.2, 2.45, 0, 1.26, 0.78, False, False),
        # R7 iconic foreground right branching oak + companion saplings (x 4350-4850)
        (33.4, 114.2, 3.60, 4, 1.68, 1.38, True, False),
        (30.8, 120.8, 1.65, 3, 2.10, 1.25, True, True),
        (43.8, 125.6, 1.85, 0, 1.95, 1.15, True, False),
        (39.8, 124.2, 2.05, 1, 2.45, 0.55, False, False),
        # Far-right meadow backdrop below terraces (varied scale)
        (54.8, 150.6, 2.30, 1, 2.55, 0.58, False, False),
        (49.6, 151.4, 1.95, 1, 2.40, 0.55, False, False),
        (45.4, 154.0, 3.35, 4, 1.25, 0.76, False, False),
    ]
    for i, (s, d, r, color, d_mult, s_mult, sparse, pale) in enumerate(specs):
        for ds, dd in [(0, 0), *rng.uniform(-1.8, 1.8, (18, 2))]:
            x, y = xy(s + ds, d + dd)
            hit = ground(x, y)
            if not hit or hit[1] < 0.58 or hit[2] < 2.0 * r + 0.8:
                continue
            if any(
                (x - a) ** 2 + (y - b) ** 2 < (0.74 * (r + c)) ** 2
                for a, b, _, c in roots
            ):
                continue
            z = hit[0]
            depth = r * d_mult * rng.uniform(0.94, 1.07)
            center = z + depth + r * s_mult
            if stone is not None:
                if stone.find_nearest((x, y, center), r * 1.45 + 0.5)[0] is not None:
                    continue
                if stone.find_nearest((x, y, z - 0.75), 0.9)[0] is not None:
                    continue
            plant = _Plant(group, f"RearCopse{i:02}", 6200 + i, mats, [], twigs=True)
            plant.pale = pale
            plant.crown(
                (x, y, z),
                (x, y, center),
                (r, r * rng.uniform(0.88, 1.06), depth),
                color,
                max(820, int((155 if sparse else 205) * r * depth)),
                sparse=sparse,
                density=0.72 if sparse else 0.94,
            )
            plant.finish()
            roots.append((x, y, z, r))
            break


def _stone_slab(b, pts_top, depth_below, mat):
    """Closed weathered flagstone loft with slight top bevel and deep buried skirt."""
    center = np.mean(pts_top, axis=0)
    bevel = [center + 0.94 * (p - center) + (0.0, 0.0, 0.008) for p in pts_top]
    foot = [p - (0.0, 0.0, depth_below) for p in pts_top]
    b.loft_chain([foot, pts_top, bevel], mat)


def details(group, ground):
    wear()
    rng = np.random.default_rng(8206)
    b = Block("STUDY_Foliage_RearMeadowStone")

    # 1. R8: Contour-fitted, partly buried weathered stone step bands along the
    # four winter fragments. Each band is split into 2-3 abutting flagstones
    # whose outer ends submerge below local turf and whose uphill backs merge
    # flush into the slope — zero ruler-straight floating bars.
    for frag_idx, (ctrl, count, exp_scale) in enumerate(FRAGMENTS):
        ts = (np.arange(count) + 0.5) / count
        centres, tangents = _quad_bezier(ctrl, ts)
        for step_idx, (p, v) in enumerate(zip(centres, tangents)):
            normal = np.array([-v[1], v[0]])
            # Taper exposure at fragment starts and ends so steps emerge organically.
            u_pos = (step_idx + 0.5) / count
            end_fade = min(1.0, u_pos * 3.6, (1.0 - u_pos) * 3.6)
            exposure = (0.022 + 0.036 * end_fade) * exp_scale * rng.uniform(0.82, 1.18)
            half_w = rng.uniform(0.74, 0.94)
            # Split into 2 or 3 weathered fieldstone blocks across the path width.
            splits = 3 if half_w > 0.83 and rng.random() < 0.65 else 2
            u_edges = np.linspace(-half_w, half_w, splits + 1)
            if splits == 2:
                u_edges[1] += rng.uniform(-0.18, 0.18)
            else:
                u_edges[1] += rng.uniform(-0.11, 0.11)
                u_edges[2] += rng.uniform(-0.11, 0.11)
            tread_run = rng.uniform(0.30, 0.40)
            # Slight organic yaw perturbation along contour
            yaw = rng.uniform(-0.045, 0.045)
            v_loc = v * np.cos(yaw) + normal * np.sin(yaw)
            n_loc = np.array([-v_loc[1], v_loc[0]])
            for piece in range(splits):
                u0 = u_edges[piece] + (0.014 if piece > 0 else 0.0)
                u1 = u_edges[piece + 1] - (0.014 if piece < splits - 1 else 0.0)
                if u1 - u0 < 0.24:
                    continue
                piece_dz = rng.uniform(-0.008, 0.009)
                back_shift = rng.uniform(-0.025, 0.025)
                # Sample actual terrain at all four corners of this flagstone.
                corners_sd = (
                    p + u0 * n_loc + back_shift * v_loc,
                    p + u0 * n_loc + (tread_run + back_shift) * v_loc,
                    p + u1 * n_loc + (tread_run + back_shift) * v_loc,
                    p + u1 * n_loc + back_shift * v_loc,
                )
                pts_top = []
                valid = True
                for c_idx, (cs, cd) in enumerate(corners_sd):
                    x, y = xy(cs, cd)
                    hit = ground(x, y)
                    if hit is None or hit[2] < 1.5:
                        valid = False
                        break
                    # Outer ends sink below turf; front (downhill) edge catches
                    # light as a crisp step nosing while back edge merges flush.
                    is_outer_l = piece == 0 and c_idx in (0, 1)
                    is_outer_r = piece == splits - 1 and c_idx in (2, 3)
                    is_back = c_idx in (1, 2)
                    if is_outer_l or is_outer_r:
                        dz = -rng.uniform(0.032, 0.062)
                    elif is_back:
                        dz = exposure * 0.22 + piece_dz
                    else:
                        dz = exposure + piece_dz
                    pts_top.append(np.array([x, y, hit[0] + dz]))
                if valid:
                    _stone_slab(b, pts_top, 0.44, MAT_RETAINING)

    # Subtle nearly-flush weathered landing flagstones at the terminal landing
    # pad past fragment 4 ((4010,2805)-(4160,2810)) plus 2 buried stepping
    # flags in wide gap 2 — no paved link to L3.
    landing_stones = [
        # (S, D, half_w, half_run, yaw_deg, proud_z)
        (24.05, 129.24, 0.72, 0.46, -4.0, 0.018),
        (25.25, 129.18, 0.68, 0.44, 3.0, 0.014),
        (26.35, 129.12, 0.56, 0.36, -6.0, 0.008),
        (0.25, 119.18, 0.54, 0.26, 9.0, 0.014),
        (3.45, 119.72, 0.52, 0.28, 12.0, 0.012),
    ]
    for ls, ld, hw, hr, yaw_deg, proud in landing_stones:
        ang = np.deg2rad(yaw_deg)
        v_loc = np.array([np.cos(ang), np.sin(ang)])
        n_loc = np.array([-v_loc[1], v_loc[0]])
        corners_sd = (
            np.array([ls, ld]) - hw * n_loc - hr * v_loc,
            np.array([ls, ld]) - hw * n_loc + hr * v_loc,
            np.array([ls, ld]) + hw * n_loc + hr * v_loc,
            np.array([ls, ld]) + hw * n_loc - hr * v_loc,
        )
        pts_top = []
        valid = True
        for cs, cd in corners_sd:
            x, y = xy(cs, cd)
            hit = ground(x, y)
            if hit is None or hit[2] < 1.5:
                valid = False
                break
            pts_top.append(np.array([x, y, hit[0] + proud + rng.uniform(-0.016, 0.008)]))
        if valid:
            _stone_slab(b, pts_top, 0.40, MAT_RETAINING)

    # 2. R7: Deeply embedded primary winter boulder outcrops + secondary field
    # stones & half-buried cobbles (no isolated props sitting on smooth grass).
    for s, d, r in BOULDERS:
        count = 9 if r >= 1.0 else 6
        for j in range(count):
            angle = rng.uniform(0, 2 * np.pi)
            if j == 0:
                size = r
                a, c = s, d
            elif j < 5:
                size = r * rng.uniform(0.28, 0.64)
                a, c = (s, d) + r * rng.uniform(0.62, 1.24) * np.array(
                    [np.cos(angle), np.sin(angle)]
                )
            else:
                # Smaller partly-buried satellite cobbles feathering into turf
                size = r * rng.uniform(0.16, 0.34)
                a, c = (s, d) + r * rng.uniform(1.35, 2.35) * np.array(
                    [np.cos(angle), np.sin(angle)]
                )
            x, y = xy(a, c)
            hit = ground(x, y)
            if hit is None or hit[2] < 1.5:
                continue
            z = hit[0]
            theta = angle + np.arange(8) * 2 * np.pi / 8
            outline = np.c_[np.cos(theta), rng.uniform(0.68, 0.86) * np.sin(theta)]
            outline *= rng.uniform(0.78, 1.18, (8, 1))
            top_h = rng.uniform(0.46, 0.68) if j < 5 else rng.uniform(0.26, 0.42)
            tilt = rng.uniform(-0.18, 0.18)

            def rim(scale, h):
                return [
                    (
                        *xy(a + u * size * scale, c + v * size * scale),
                        z + size * (h + tilt * u + 0.08 * v),
                    )
                    for u, v in outline
                ]

            b.loft_chain(
                [rim(0.92, -0.95), rim(1.04, 0.16), rim(0.58, top_h)],
                MAT_CRAG,
            )

    surfaces.project(b.place(group))

    # 3. R7: Half-embedded weathered deadfall logs nestled near boulders & wood
    # margins (never floating above open mown turf).
    wood = _Plant(group, "RearDeadfall", 8207, [], [])
    for s, d, ds, dd, r_base in [
        (-5.6, 125.6, 2.4, 1.1, 0.13),
        (5.1, 132.4, 2.1, -0.9, 0.11),
        (25.2, 137.8, 2.7, -1.2, 0.12),
        (34.8, 116.2, 2.2, 1.6, 0.14),
    ]:
        last = None
        for idx, t in enumerate(np.linspace(0, 1, 7)):
            x, y = xy(s + t * ds, d + t * dd)
            hit = ground(x, y)
            if hit is None or hit[2] < 1.8:
                last = None
                continue
            # Half-embed log centreline right at/slightly below soil surface,
            # burying both ends cleanly into turf.
            embed = -0.055 if idx in (0, 6) else -0.008
            p = np.array([x, y, hit[0] + embed])
            if last is not None:
                r0 = r_base * (1.0 - 0.58 * t)
                r1 = r_base * (0.90 - 0.58 * t)
                wood.branch(last, p, r0, r1, 7)
                if 0.18 < t < 0.72 and idx % 2 == 1:
                    wood.branch(
                        p,
                        p + (-0.28 + 0.15 * idx, 0.22, 0.16),
                        0.36 * r0,
                        0.016,
                    )
            last = p
    wood.finish()

