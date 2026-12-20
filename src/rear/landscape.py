"""Plant an isolated rear study on the existing relief. Coordinates in metres.

Implements:
- R4: Varied multi-scale valley woodland on sculpted TER_DistantValley extending
      past Rear A/B, wing, bridge and below frusta, retiring low-poly paired
      icosahedra (STUDY_Ground_ValleyCanopy) while preserving finish.signature.
- R5: Lowered, staggered approach woodland (x 0-1320, y 880-2020) opening real
      distance between road crest, broken rocky verge, lamp posts and woodland,
      separating road/drum spurs, and enforcing Z_top <= 79.6 m on east slope.
- R6: Winter-evidenced bastion, keep, gallery-relief and right-approach planting
      plus natural sparse thin trunks over part of the L3 crossing keeping
      slits, stairs, gallery ornament, bastion gate and L3 bridge edges clear.
"""

# ruff: noqa: E402
from collections import Counter
import json
from math import cos, pi, sin
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from study.foliage import _Plant, WOODLAND
from src.rear import finish, meadow, mountains, verges
from src.rear.approach.road import ROAD_CENTRELINE
from src.rear.foreground import assemble
from src.rear.foreground.descent import BRIDGE, HILLSIDE, LOWER_FLIGHT
from src.rear.geometry import curtain, steps
from src.rear.mass import sd, xy
from src.rear.upper.common import MAT_ROCK, MAT_CRAG

OUT = ROOT / "build/study/rear_landscape"
GROUP = "Study • Rear planting"
SOURCE = finish.OUT / "rear_finish.blend"
BLEND = OUT / "landscape.blend"

# S, D, half-spans, number of trees and maximum broadleaf radius.
# R5 lowers & shifts approach groves (0, 1, 10, 16) downhill from the road
# crest; R6 thins low broadleaf clutter blocking the bastion gate (5, 6).
GROVES = [
    (-110, 176, 28, 44, 28, 3.7),  # 0: R5 lower-left approach slope (staggered)
    (-88, 144, 18, 20, 11, 2.8),   # 1: R5 downhill road skirt
    (-58, 170, 9, 22, 9, 2.7),     # 2: Ravine cleft separating road & drum spurs
    (-47, 133, 12, 18, 9, 2.6),    # 3: Lower cleft mouth
    (-22, 138, 14, 12, 8, 2.5),    # 4: Below drum spur
    (0, 142, 12, 12, 6, 2.7),      # 5: R6b thinned (keeps bastion gate clear)
    (21, 165, 10, 13, 6, 2.8),     # 6: R6b thinned right of bastion return
    (35, 129, 20, 15, 11, 3.3),    # 7: Meadow-right fringe
    (48, 177, 12, 8, 5, 1.8),      # 8: Mid-terrace toe
    (87, 132, 22, 16, 16, 3.6),    # 9: Lower right valley bank
    (-117, 212, 14, 10, 10, 3.3),  # 10: R5 mid-upper east approach (lowered)
    (-34, 156, 10, 6, 6, 3.1),     # 11: Drum-spur flank
    (59, 189, 10, 9, 7, 2.4),      # 12: R6c below keep
    (108, 194, 25, 28, 24, 3.9),   # 13: Right ridge behind hillside steps
    (85, 215, 14, 20, 12, 3.3),    # 14: Behind outshot
    (71, 183, 14, 6, 7, 1.6),      # 15: Mid-right rock ledges
    (-124, 228, 22, 20, 22, 3.5),  # 16: R5 eastern hillside (strict Z <= 79.6 m)
    (101, 143, 25, 18, 28, 3.7),   # 17: Right lower foreground slope
]

# East-slope crown height ceiling (m) from W2-W3 below.png roofline constraint.
EAST_SLOPE_MAX_TOP_Z = 79.4


def geometry(objects):
    return assemble.evaluated_triangles(
        SimpleNamespace(objects=objects), bpy.context.evaluated_depsgraph_get()
    )


def surfaces(scene):
    """Split mixed stair/rock meshes by triangle. Keep paving in the exclusion tree."""
    objects = [
        o
        for o in scene.objects
        if not o.name.startswith(
            (
                "FOL_",
                "STUDY_Foliage_",
                "STUDY_Ground_ValleyCanopy",
                "STUDY_ValleyAir",
                "STUDY_Slate_",
                "STUDY_Ascent_FOL_",
            )
        )
    ]
    data = geometry(objects)
    soil = np.zeros(len(data["f"]), bool)
    for index, name in enumerate(data["names"]):
        # Terrain and outer ranges support woodland and must not count as built
        # obstructions. TER_DistantValley stays below P3_RockHill throughout the
        # campus interior while hosting the R4 replacement valley woodland.
        if name in ("TER_MainCliffCampus", "TER_DistantValley", mountains.RANGES):
            soil[data["ids"] == index] = True
            continue
        if not name.startswith(finish.PREFIX):
            continue
        mesh = scene.objects[name].data
        slots = [
            i for i, m in enumerate(mesh.materials) if m.name in (MAT_ROCK, MAT_CRAG)
        ]
        if slots:
            indices = np.empty(len(mesh.loop_triangles), dtype="i")
            mesh.loop_triangles.foreach_get("material_index", indices)
            soil[data["ids"] == index] = np.isin(indices, slots)

    def tree(mask):
        ids, faces = np.unique(data["f"][mask].ravel(), return_inverse=True)
        return BVHTree.FromPolygons(
            data["v"][ids].tolist(), faces.reshape(-1, 3).tolist(), all_triangles=True
        )

    return tree(soil), tree(~soil)


def _polyline_min_dist(pt_sd, lines):
    """Minimum horizontal distance in metres from (s, d) to a list of S,D polylines."""
    p = np.asarray(pt_sd, dtype=float)
    best = 1e9
    for line in lines:
        arr = np.asarray(line, dtype=float)[:, :2]
        if len(arr) < 2:
            continue
        seg = arr[1:] - arr[:-1]
        denom = np.einsum("ij,ij->i", seg, seg)
        valid = denom > 1e-8
        if not valid.any():
            continue
        t = np.clip(
            np.einsum("ij,ij->i", p - arr[:-1][valid], seg[valid]) / denom[valid],
            0.0,
            1.0,
        )
        proj = arr[:-1][valid] + t[:, None] * seg[valid]
        dmin = float(np.linalg.norm(p - proj, axis=1).min())
        if dmin < best:
            best = dmin
    return best


def _walkway_lines():
    """All rear walkable corridors in S,D that must remain clear of overhanging trees."""
    enclosure_walk = np.array([(-25.0, 171.0), (-9.0, 170.5)])
    upper_apron = np.array([(31.32, 185.38), (30.15, 180.25)])
    return (
        ROAD_CENTRELINE,
        steps.EDGES,
        upper_apron,
        curtain.FLIGHT,
        LOWER_FLIGHT,
        BRIDGE,
        HILLSIDE,
        enclosure_walk,
    )


def _road_verge_excluded(s, d):
    """R5: Keep broken rock, posts, and real separation clear beside the approach road."""
    if d < 121.0 or d > 233.0 or s > -52.0:
        return False
    road_d = ROAD_CENTRELINE[:, 1]
    road_s = ROAD_CENTRELINE[:, 0]
    s_road = float(np.interp(d, road_d, road_s))
    # Left (downhill) rocky shoulder: wider clearance along the upper bend & crest
    # (x 650-1120, y 1480-2050) so road crest separates clearly from woodland.
    left_margin = 14.2 if 178.0 <= d <= 220.0 else (11.2 if d > 158.0 else 8.8)
    if s_road - left_margin < s <= s_road + 2.5:
        return True
    # Right side of road (road spur rock lip): keep clear so road spur separates
    # visually from the wooded ravine cleft and drum spur.
    if 132.0 <= d <= 192.0 and s_road < s < s_road + 7.4:
        return True
    return False


def _bastion_sightline_excluded(s, d):
    """R6b: Keep bastion face, slits, gate (3300,2170), and guard bay lights clear."""
    # Direct sightline fan in front of bastion gate (S ~-3.5..9.5, D ~142..172)
    if -4.5 < s < 10.2 and 142.0 < d < 173.5:
        return True
    # Upper stair approach & open slope between bastion and stair (x 3750-4050)
    if 24.5 < s < 39.5 and 164.0 < d < 208.0:
        return True
    return False


def _stone_clear(stone, x, y, z, r, center, depth, margin=1.45, pad=0.45):
    """Verify root stub, mid-trunk, crown centre, and upper crown clear all stone."""
    if stone.find_nearest((x, y, z - 0.78), 0.85)[0] is not None:
        return False
    if stone.find_nearest((x, y, center), r * margin + pad)[0] is not None:
        return False
    z_mid = z + 0.52 * (center - z)
    if stone.find_nearest((x, y, z_mid), r * 0.95 + 0.38)[0] is not None:
        return False
    z_hi = center + 0.65 * depth
    if stone.find_nearest((x, y, z_hi), r * 0.90 + 0.38)[0] is not None:
        return False
    return True


def _specimen_trees(group, ground, stone, mats, roots, walkways):
    """R6 winter-evidenced landmark specimens at drum, bastion, keep & right approach."""
    rng = np.random.default_rng(7919)
    # (label, S, D, r, d_mult, s_mult, color, sparse, density, is_ledge, max_top_z)
    specs = [
        # R6a: Tall branching broadleaf left of drum (x 1800-2040, y 1470-1830)
        ("DrumTall", -49.5, 194.5, 3.55, 1.62, 1.32, 0, True, 0.78, False, 76.0),
        # R6a: Dark cleft conifer below drum satellite turret (x 1880-2000, y 1820-2120)
        ("DrumCleft", -45.8, 179.5, 2.05, 2.52, 0.62, 1, False, 0.92, False, 67.0),
        # R6b: Crisp conifer beside guard bay skirt (x ~2940, clear of lit windows!)
        ("GuardBay", -7.8, 161.2, 1.78, 2.52, 0.56, 1, False, 0.94, False, 67.5),
        # R6b: Upper narrow conifer tucked right of bastion rear turret (x ~3580)
        ("BastionUpper", 15.8, 190.5, 1.82, 2.50, 0.60, 1, False, 0.92, False, 70.5),
        # R6c: Compact ledge cluster left of bend below gallery (x 4060-4240, y 1360-1700)
        ("GalleryLedgeA", 39.5, 197.5, 1.65, 1.48, 0.72, 4, False, 0.88, True, 76.2),
        ("GalleryLedgeB", 38.0, 199.0, 1.90, 1.48, 0.76, 0, False, 0.88, True, 75.5),
        ("GalleryLedgeC", 39.5, 190.0, 1.40, 1.42, 0.65, 2, False, 0.86, True, 71.5),
        # R6c: Varied multi-tree group on open mossy slope below keep (x 4680-4900)
        ("KeepLedgeA", 59.0, 190.0, 1.80, 1.50, 0.74, 0, False, 0.88, True, 82.0),
        ("KeepLedgeB", 63.0, 192.0, 2.20, 1.52, 0.78, 4, False, 0.90, True, 84.0),
        ("KeepLedgeC", 65.0, 194.0, 1.72, 2.35, 0.58, 1, False, 0.92, True, 84.2),
        ("KeepLedgeD", 61.0, 190.0, 1.65, 1.48, 0.68, 2, False, 0.86, True, 80.5),
        # R6c: Compact cliff foliage below outshot (x 5000-5160, >5 m clear of curtain.FLIGHT)
        ("OutshotLedgeA", 73.0, 194.0, 1.62, 1.48, 0.72, 4, False, 0.88, True, 81.8),
        ("OutshotLedgeB", 77.0, 196.0, 1.42, 1.50, 0.68, 0, False, 0.86, True, 81.5),
        # R6d: Iconic open-branched specimen beside right approach (5860,2040 -> x5720-5990)
        ("RightSpecimen", 102.5, 184.6, 3.05, 1.36, 0.88, 4, True, 0.76, False, 68.5),
        # R6d: Upper companion open-branched tree (5945,1715)
        ("RightUpper", 116.4, 205.1, 2.45, 1.38, 0.86, 0, True, 0.76, False, 74.0),
        # R6d: Right-ridge conifers & open broadleaves stepping into R4 valley
        ("RightRidgeYewA", 100.5, 206.0, 2.25, 2.55, 0.58, 1, False, 0.92, False, 82.0),
        ("RightRidgeYewB", 114.5, 210.0, 2.10, 2.50, 0.56, 1, False, 0.92, False, 80.0),
        ("RightRidgeOakA", 95.5, 205.0, 3.05, 1.36, 0.84, 0, True, 0.80, False, 82.5),
        ("RightRidgeOakB", 107.5, 207.0, 2.85, 1.38, 0.82, 4, True, 0.80, False, 81.0),
    ]
    for idx, (
        label,
        s0,
        d0,
        r_nom,
        d_mult,
        s_mult,
        color,
        sparse,
        density,
        is_ledge,
        max_top,
    ) in enumerate(specs):
        offsets = [(0.0, 0.0)]
        if is_ledge:
            # Prefer stepping slightly downslope (-D) away from masonry faces.
            offsets.extend(
                zip(rng.uniform(-2.2, 2.2, 24), rng.uniform(-3.6, 1.4, 24))
            )
        else:
            offsets.extend(zip(rng.uniform(-2.0, 2.0, 18), rng.uniform(-2.0, 2.0, 18)))
        for ds, dd in offsets:
            s, d = s0 + ds, d0 + dd
            if _polyline_min_dist((s, d), walkways) < r_nom + (1.8 if is_ledge else 2.5):
                continue
            x, y = xy(s, d)
            hit = ground(x, y)
            if not hit:
                continue
            z, up, gap = hit
            if up < (0.28 if is_ledge else 0.50):
                continue
            r = min(r_nom, (gap - 0.38) / (1.35 if is_ledge else 1.55))
            if r < (0.85 if is_ledge else r_nom * 0.65):
                continue
            if any(
                (x - a) ** 2 + (y - b) ** 2 < (0.68 * (r + c)) ** 2
                for a, b, _, c in roots
            ):
                continue
            depth = r * d_mult
            center = z + depth + r * s_mult
            if center + depth > max_top:
                avail = max(r * 1.5, max_top - z)
                depth = min(depth, avail * 0.44)
                center = z + depth + min(r * s_mult, avail * 0.14)
            if not _stone_clear(
                stone,
                x,
                y,
                z,
                r,
                center,
                depth,
                margin=1.28 if is_ledge else 1.45,
                pad=0.38 if is_ledge else 0.50,
            ):
                continue
            tree = _Plant(group, f"RearSpec_{label}", 8700 + idx, mats, [], twigs=True)
            tree.crown(
                (x, y, z),
                (x, y, center),
                (r, r * rng.uniform(0.88, 1.08), depth),
                color,
                max(760, int((150 if sparse else 190) * r * depth)),
                sparse=sparse,
                density=density,
            )
            tree.finish()
            roots.append((x, y, z, r))
            break


def _bank_trees(group, ground, stone, mats, roots, walkways):
    """R6d: Sparse thin branching trunks over part of L3 span + low bank framing.

    Replaces bare 14 m telephone-pole trunks with natural branching trees whose
    crowns begin lower down while keeping >85% of L3 bridge coping & deck edges,
    both bridge bearings, and the central arch opening clearly legible.
    """
    specs = (
        # Two sparse thin foreground trunks: left crosses diagonal approach (x ~5390),
        # right crosses right third of span (x ~5995), leaving both bearings & arch clear.
        (67.5, 144.0, 2.20, 5.6, 3.8, 0, True, 0.56),
        (91.4, 154.0, 1.85, 5.4, 4.8, 4, True, 0.52),
        # Low bank shrubs & small conifers strictly below arch crown / deck (Z <= 45.8 m)
        (82.6, 146.8, 2.15, 3.4, 1.5, 2, False, 0.82),
        (94.6, 154.5, 1.15, 2.8, 1.0, 1, False, 0.86),
        (63.2, 136.0, 2.05, 3.1, 1.3, 3, False, 0.84),
        (98.2, 140.2, 2.35, 3.0, 1.2, 1, False, 0.84),
        (102.0, 146.2, 2.45, 3.4, 1.4, 4, False, 0.82),
        (103.2, 133.2, 1.95, 3.2, 1.2, 1, False, 0.84),
        (74.9, 135.2, 2.05, 3.1, 1.3, 0, False, 0.84),
        (77.4, 143.0, 2.10, 3.0, 1.2, 4, False, 0.84),
        (88.2, 146.8, 2.20, 3.3, 1.3, 1, False, 0.84),
        (81.5, 153.2, 1.85, 3.2, 1.3, 2, False, 0.82),
        (79.4, 149.2, 2.35, 3.6, 1.5, 0, False, 0.82),
    )
    for i, (s, d, radius, depth, stem, species, sparse, density) in enumerate(specs):
        if _polyline_min_dist((s, d), walkways) < radius + 2.2:
            continue
        x, y = xy(s, d)
        hit = ground(x, y)
        if not hit or hit[1] < 0.46 or hit[2] < radius * 1.55 + 0.5:
            continue
        z = hit[0]
        center = z + depth + stem
        # Keep lower bank clumps below the L3 bridge arch crown so arch opening reads clean.
        if not sparse and center + depth > 45.8:
            avail = max(radius * 1.4, 45.8 - z)
            depth = min(depth, avail * 0.45)
            center = z + depth + min(stem, avail * 0.14)
        if not _stone_clear(stone, x, y, z, radius, center, depth, margin=1.42, pad=0.45):
            continue
        tree = _Plant(group, f"RearBank{i}", 9300 + i, mats, [], twigs=True)
        tree.crown(
            (x, y, z),
            (x, y, center),
            (radius, radius * 0.86, depth),
            species,
            1100 if sparse else 820,
            sparse=sparse,
            density=density,
        )
        tree.finish()
        roots.append((x, y, z, radius))


def _valley_woodland(group, scene, stone, mats):
    """R4: Replace low-poly paired icosahedra with varied multi-scale valley woodland.

    Hides STUDY_Ground_ValleyCanopy (preserving mesh data & finish.signature) and
    populates sculpted TER_DistantValley past Rear A/B, wing, bridge and below
    frusta with mixed conifers, multi-lobe broadleaves, and feathered clearings.
    """
    old_canopy = scene.objects.get("STUDY_Ground_ValleyCanopy")
    if old_canopy is not None:
        old_canopy.hide_render = old_canopy.hide_viewport = True

    valley_obj = scene.objects.get("TER_DistantValley")
    if valley_obj is None:
        return 0
    v_data = geometry([valley_obj])
    valley_bvh = BVHTree.FromPolygons(
        v_data["v"].tolist(), v_data["f"].tolist(), all_triangles=True
    )

    campus_objs = [
        scene.objects[n]
        for n in ("TER_MainCliffCampus", "P3_RockHill", "P3_RockCrags")
        if n in scene.objects
    ]
    c_data = geometry(campus_objs)
    campus_bvh = BVHTree.FromPolygons(
        c_data["v"].tolist(), c_data["f"].tolist(), all_triangles=True
    )

    rng = np.random.default_rng(44091)
    # 8 spatial chunks so BVH overlap checks in landscape.verify() stay fast.
    chunks = [
        _Plant(group, f"RearValley{k}", 44100 + k, mats, [], twigs=True)
        for k in range(8)
    ]

    # Jittered candidates across the entire distant valley extending well past
    # Rear A/B, wing, span, span2, low, and below frusta (zero rectangular box cut!).
    # Stratified into dense near/mid flanks + broad distant valley coverage.
    bands = (
        # (x0, x1, y0, y1, count, min_spacing_scale)
        (-370.0, -35.0, -40.0, 390.0, 5200, 0.94),   # West valley (A right, wing, span, below left)
        (-495.0, -355.0, -80.0, 415.0, 1800, 1.08),  # Far west continuation past frusta
        (-55.0, 290.0, 185.0, 415.0, 2400, 1.00),    # North valley behind campus (wing right, span2)
        (135.0, 420.0, -180.0, 210.0, 1450, 1.10),   # East distant skirt (wing far right, A left edge)
        (-360.0, -140.0, -210.0, -30.0, 900, 1.10),  # South-west continuation past below/wing
    )
    placed = []
    # Spatial hash cell (10 m) for fast O(1) Poisson spacing rejection.
    cell = 10.0
    grid = {}

    def too_close(x, y, rad, scale):
        cx, cy = int(x // cell), int(y // cell)
        search = (rad + 5.2) * 0.90 * scale
        r_cells = int(search // cell) + 1
        for ix in range(cx - r_cells, cx + r_cells + 1):
            for iy in range(cy - r_cells, cy + r_cells + 1):
                for px, py, pr in grid.get((ix, iy), ()):
                    lim = (rad + pr) * 0.90 * scale
                    if (x - px) ** 2 + (y - py) ** 2 < lim * lim:
                        return True
        return False

    def add_valley_tree(plant, x, y, z, r, h, species, near):
        """Build a grounded multi-lobe broadleaf or whorled conifer without floating cards."""
        conifer = species == 1
        girth = max(0.14, r * (0.055 if conifer else 0.068))
        # Grounded tapered trunk rooted 0.95 m into TER_DistantValley
        top_trunk = z + h * (0.86 if conifer else 0.68)
        mid_z = z + 0.42 * (top_trunk - z)
        lean_x = rng.uniform(-0.14, 0.14) * r
        lean_y = rng.uniform(-0.14, 0.14) * r
        plant.branch((x, y, z - 0.95), (x + 0.4 * lean_x, y + 0.4 * lean_y, mid_z), girth * 1.25, girth * 0.82, 5)
        plant.branch((x + 0.4 * lean_x, y + 0.4 * lean_y, mid_z), (x + lean_x, y + lean_y, top_trunk), girth * 0.85, girth * 0.25, 4)

        if conifer:
            # Layered dense whorls tapering cleanly to a soft leader tip
            tiers = 11 if near else 8
            per_tier = 4 if near else 3
            phase0 = rng.uniform(0, 2 * pi)
            centers, dirs, lengths = [], [], []
            for ti in range(tiers):
                t = (ti + 0.35) / tiers
                tz = z + h * (0.14 + 0.84 * t)
                tr = r * (1.06 - 0.84 * t) * rng.uniform(0.86, 1.14)
                for k in range(per_tier):
                    ang = phase0 + ti * 1.37 + k * (2 * pi / per_tier) + rng.uniform(-0.35, 0.35)
                    dx, dy = cos(ang), sin(ang)
                    # Anchor inner spray close to trunk so crown never breaks into floating bits
                    rad_off = tr * rng.uniform(0.18, 0.52)
                    centers.append((x + lean_x * t + dx * rad_off, y + lean_y * t + dy * rad_off, tz))
                    dirs.append((dx * 0.92, dy * 0.92, -0.14 + 0.42 * t))
                    lengths.append(max(0.75, tr * rng.uniform(1.15, 1.55)))
            # Leader tuft closing the apex
            centers.append((x + lean_x, y + lean_y, z + h * 0.94))
            dirs.append((0.0, 0.0, 1.0))
            lengths.append(max(0.7, r * 0.48))
            plant.spray(np.asarray(centers), np.asarray(lengths), species, width=0.96, direction=np.asarray(dirs))
        else:
            # Irregular multi-lobe broadleaf crown (2-3 offset overlapping lobes)
            n_lobes = 3 if (near and r > 2.6) else (2 if r > 2.0 else 1)
            n_sprays = (42 if near else 26) if r > 2.3 else (26 if near else 18)
            base_c = np.array([x + lean_x * 0.8, y + lean_y * 0.8, z + h * 0.58])
            lobe_centers = [base_c]
            lobe_radii = [np.array([r, r * rng.uniform(0.86, 1.12), h * 0.42])]
            for lb in range(1, n_lobes):
                ang = rng.uniform(0, 2 * pi)
                off_r = r * rng.uniform(0.32, 0.58)
                dz_l = h * rng.uniform(-0.10, 0.16)
                lc = base_c + np.array([cos(ang) * off_r, sin(ang) * off_r, dz_l])
                lr = lobe_radii[0] * rng.uniform(0.62, 0.84)
                lobe_centers.append(lc)
                lobe_radii.append(lr)
                if near:
                    plant.branch((x + 0.5 * lean_x, y + 0.5 * lean_y, z + h * 0.42), lc, girth * 0.52, girth * 0.18, 4)

            centers, dirs, lengths, tints = [], [], [], []
            for sp in range(n_sprays):
                li = sp % n_lobes
                lc, lr = lobe_centers[li], lobe_radii[li]
                # Sample inside ellipsoid biased to core+shell overlap (zero isolated cards!)
                vec = rng.normal(size=3)
                vec /= max(np.linalg.norm(vec), 1e-6)
                rad = rng.uniform(0.22, 0.82) ** 0.6
                pt = lc + vec * lr * rad
                pt[2] = max(pt[2], z + h * 0.22)
                d_out = vec + np.array([0.0, 0.0, 0.28])
                centers.append(pt)
                dirs.append(d_out)
                lengths.append(float(np.mean(lr[:2]) * rng.uniform(0.62, 1.05)))
                tints.append(species if rng.random() > 0.16 else (0 if species != 0 else 4))
            plant.spray(
                np.asarray(centers),
                np.asarray(lengths),
                np.asarray(tints),
                width=1.02,
                direction=np.asarray(dirs),
            )

    for x0, x1, y0, y1, count, sp_scale in bands:
        xs = rng.uniform(x0, x1, count)
        ys = rng.uniform(y0, y1, count)
        for x, y in zip(xs, ys):
            # Multi-octave glade/clearing field breaking uniform forest into
            # organic clearings, meadow tongues, and mixed species stands.
            glades = (
                sin(0.017 * x + 0.013 * y + 0.4)
                + 0.72 * cos(0.023 * y - 0.019 * x - 0.9)
                + 0.52 * sin(0.043 * x - 0.037 * y + 1.7)
                + 0.36 * cos(0.059 * x + 0.051 * y)
            )
            # Keep below.png's distant left forested hillside continuously clad
            # while opening realistic feathered clearings on the nearer/lower flanks.
            below_left_crest = x < -175.0 and 65.0 < y < 385.0
            if not below_left_crest and glades < -0.62 and rng.random() < 0.88:
                continue
            if below_left_crest and glades < -1.65 and rng.random() < 0.55:
                continue

            hit = valley_bvh.ray_cast((x, y, 180.0), (0, 0, -1))
            if hit[0] is None:
                continue
            p, n = hit[0], hit[1]
            z = float(p.z)
            if z < 13.0 or n.z < 0.36:
                continue

            # Skip anywhere covered by campus cliff/RockHill or inside L2/L3 gully.
            ch = campus_bvh.ray_cast((x, y, 180.0), (0, 0, -1))[0]
            if ch is not None and ch.z > z - 1.8:
                continue
            s_val, d_val = sd(x, y)
            if 52.0 < s_val < 126.0 and 112.0 < d_val < 194.0:
                continue
            if stone.ray_cast((x, y, 180.0), (0, 0, -1), 180.01 - z)[0] is not None:
                continue

            dist_castle = float(np.hypot(x, y - 50.0))
            near = dist_castle < 345.0

            # Feather tree scale smoothly down along clearing edges & low toes
            # so there is NEVER a hard cliff between tall forest and open meadow.
            edge_factor = np.clip((glades + 0.85) / 1.35, 0.38, 1.0) if not below_left_crest else 1.0
            elev_factor = 0.84 if z > 96.0 else (0.78 if z < 24.0 else 1.0)
            stand = sin(0.031 * x - 0.021 * y + 0.8) + 0.6 * cos(0.019 * x + 0.029 * y)
            if stand > 0.32:
                species = int(rng.choice([1, 1, 4, 0], p=[0.58, 0.14, 0.16, 0.12]))
            elif stand < -0.35:
                species = int(rng.choice([0, 2, 3, 4, 6], p=[0.30, 0.24, 0.20, 0.21, 0.05]))
            else:
                species = int(rng.choice([0, 1, 2, 3, 4, 5], p=[0.24, 0.28, 0.14, 0.11, 0.20, 0.03]))

            base_r = rng.uniform(2.0, 4.7) * edge_factor * elev_factor
            if species == 1:
                r = base_r * 0.72
                h = r * rng.uniform(3.9, 5.4)
            else:
                r = base_r
                h = r * rng.uniform(2.5, 3.6)
            h = float(np.clip(h, 4.2, 22.0))
            r = float(np.clip(r, 1.35, 5.2))
            if x > 95.0 and z + h > EAST_SLOPE_MAX_TOP_Z:
                h = max(4.2, EAST_SLOPE_MAX_TOP_Z - z)

            if too_close(x, y, r, sp_scale * (0.95 if near else 1.08)):
                continue
            if stone.find_nearest((x, y, z + 0.5 * h), max(r, 0.5 * h) + 2.8)[0] is not None:
                continue

            chunk_id = (0 if x < -220 else (1 if x < -50 else (2 if x < 140 else 3))) + (4 if y > 160 else 0)
            add_valley_tree(chunks[chunk_id], x, y, z, r, h, species, near)
            placed.append((x, y, r))
            grid.setdefault((int(x // cell), int(y // cell)), []).append((x, y, r))

    for ch in chunks:
        ch.finish()
    del valley_bvh, campus_bvh, v_data, c_data
    return len(placed)


def plant(scene, out=OUT):
    terrain, stone = surfaces(scene)

    def ground(x, y):
        origin = (x, y, 180.0)
        p, n, _, _ = terrain.ray_cast(origin, (0, 0, -1))
        if p is None or p.z < 8 or n.z < 0.14:
            return None
        if stone.ray_cast(origin, (0, 0, -1), 180.01 - p.z)[0] is not None:
            return None
        dist = stone.find_nearest(p, 12)[3]
        return p.z, n.z, 12 if dist is None else dist

    group = bpy.data.collections.new(GROUP)
    scene.collection.children.link(group)
    mats = [
        bpy.data.materials["STUDY_Foliage_" + name + "_Spray"]
        for name, _ in WOODLAND[:9]
    ]
    walkways = _walkway_lines()

    # Preserve the original grove starts (PCG64 draws from seed 76603).
    # A rejection in the new gully must not reseed the west approach.
    starts = (
        0,
        2644,
        3801,
        4670,
        5289,
        5845,
        6752,
        7482,
        8256,
        8625,
        9791,
        11230,
        11690,
        12082,
        14025,
        14991,
        15597,
        18293,
    )
    stats = Counter()
    roots = []

    # 1. Place curated R6 winter-evidenced landmark specimens first so random
    # grove scatter never crowds out signature trunks or sightlines.
    _specimen_trees(group, ground, stone, mats, roots, walkways)

    # 2. Scattered groves with R5 approach separation & R6 bastion sightlines.
    candidates = list(roots)
    for j, (s0, d0, w, h, target, scale) in enumerate(GROVES):
        rng = np.random.default_rng(76603)
        rng.bit_generator.advance(starts[j])
        growth = np.random.default_rng(2100 + j)
        count = 0
        for u, v in rng.uniform(-1, 1, (target * 28, 2)):
            if u * u + v * v > 1:
                continue
            s, d = s0 + w * u, d0 + h * v
            x, y = xy(s, d)
            # Leave the inclined beds open, retaining trees in the cleft.
            if (-75 < s < -49 and d < 145) or (-37 < s < -22 and 135 < d < 161):
                continue
            woodland = j == 16
            if woodland and not (99 < x < 140 and 4 < y < 40):
                continue
            # R5: Keep rocky approach shoulder, road crest & lamps separated from woodland.
            if j in (0, 1, 2, 10, 16) and _road_verge_excluded(s, d):
                continue
            if j in (0, 10, 16) and -103.5 < s < -91.0 and 212.0 < d < 233.0:
                continue
            # R6b: Keep bastion face, gate opening (3300,2170), and upper stair clear.
            if j in (4, 5, 6, 8) and _bastion_sightline_excluded(s, d):
                continue
            # R6d: Keep the open slope around the right-approach specimen & hillside steps clear.
            if j in (13, 14, 15, 17) and 95.0 < s < 120.0 and 170.0 < d < 197.0:
                continue
            hit = ground(x, y)
            if not hit:
                continue
            z, up, gap = hit
            if up < 0.62 or z < 19:
                continue
            color = int(
                rng.choice([0, 1, 2, 3, 4, 6], p=[0.26, 0.23, 0.13, 0.11, 0.24, 0.03])
            )
            r = scale * rng.uniform(0.49, 1) * (0.69 + 0.31 * up)
            if color == 1:
                r *= 0.66
            if gap < r * 1.65 + 0.45:
                continue
            if _polyline_min_dist((s, d), walkways) < r + 2.4:
                continue
            if any(
                (x - a) ** 2 + (y - b) ** 2 < (0.81 * (r + c)) ** 2
                for a, b, _, c in candidates
            ):
                continue
            depth = (
                r * rng.uniform(1.7, 2.25)
                if color == 1
                else r * rng.uniform(0.95, 1.33)
            )
            stem_off = r * rng.uniform(0.38, 0.96)
            if woodland:
                depth = r * (1.85 if color == 1 else rng.uniform(1.12, 1.42))
            center = z + depth + stem_off
            # R5/W2-W3 strict east-slope roofline guard: never exceed Z <= 79.6 m
            # on the eastern hillside so below.png stays 100% clean.
            if j in (0, 1, 10, 16) or x > 88.0:
                max_top = EAST_SLOPE_MAX_TOP_Z
                if j in (0, 10) and s > -110.0 and d > 175.0:
                    # Step crowns gently down toward the road crest in A
                    max_top = min(max_top, 71.5 + 0.32 * max(0.0, -102.0 - s))
                if center + depth + 0.45 > max_top:
                    avail = max_top - 0.45 - z
                    if avail < r * 1.6:
                        continue
                    depth = min(depth, avail * 0.43)
                    center = z + depth + min(stem_off, avail * 0.14)
            if not _stone_clear(stone, x, y, z, r, center, depth, margin=1.62, pad=0.55):
                continue
            candidates.append((x, y, z, r))
            # A local origin per tree keeps millimetre branch tips accurate
            # in Blender's single-precision signed volume tests.
            tree = _Plant(
                group, f"RearGrove{j:02}_{count:02}", growth, mats, [], twigs=True
            )
            tree.pale = j in (2, 7)
            tree.crown(
                (x, y, z),
                (x, y, center),
                (r, r * rng.uniform(0.85, 1.13), depth),
                color,
                max(760, int(165 * r * depth)),
                density=0.92,
            )
            # The lower gully widens into meadow. Keep scrub at the toe
            # and the mature wood on either flank, with sparse standards below.
            open_bank = (d < 170 and 55 < s < 109 and s > 0.37 * d - 3) or (
                d < 196 and 100 < s < 117
            )
            if not (meadow.clearing(s, d) or open_bank):
                tree.finish()
                roots.append(candidates[-1])
            count += 1
            if count == target:
                break

    _bank_trees(group, ground, stone, mats, roots, walkways)
    meadow.woodland(group, ground, mats, roots, stone=stone)
    stats["trees"] = len(roots)
    stats["valley_trees"] = _valley_woodland(group, scene, stone, mats)
    print("Canopy", stats, flush=True)

    # Seed islands of low understorey. Outliers cling to ledges where trees
    # cannot establish, avoiding a uniform green coating on steep faces.
    rng = np.random.default_rng(12887)
    for j in range(8):
        shrub = _Plant(group, f"RearScree{j}", 3901 + j, mats, [], twigs=True)
        for s, d in rng.uniform((-123 + j * 32, 107), (-91 + j * 32, 219), (800, 2)):
            x, y = xy(s, d)
            hit = ground(x, y)
            if not hit:
                continue
            z, up, gap = hit
            if gap < 0.47 or z < 14 or up < 0.23:
                continue
            patch = (
                sin(0.28 * s + 0.18 * d)
                + 0.67 * cos(0.46 * d - 0.08 * s)
                + 0.53 * sin(0.79 * s + 0.24 * d)
            )
            if patch < -0.27 and gap > 3.0 and rng.random() < 0.88:
                continue
            shade = int(rng.choice([0, 1, 2, 3, 4]))
            for a, b in rng.normal(0, 1.16, (rng.integers(2, 6), 2)):
                hit = ground(x + a, y + b)
                if not hit:
                    continue
                z, up, gap = hit
                reach = min(0.39 * gap, rng.uniform(0.32, 0.91) * (0.58 + 0.48 * up))
                if reach < 0.14:
                    continue
                n = shrub.rng.integers(13, 23)
                origin = np.tile((x + a, y + b, z - 0.028), (n, 1))
                direction = rng.normal(size=origin.shape)
                direction[:, 2] = rng.uniform(0.14, 1.8, n)
                shrub.spray(origin, reach, shade, 0.73, direction)
                stems = shrub.leaves[-1][rng.integers(n, size=n * 2)]
                tips = stems[:, 0] + (stems[:, 2] - stems[:, 0]) * rng.uniform(
                    0.34, 0.95, (2 * n, 1)
                )
                shrub.spray(
                    tips,
                    reach * 0.62,
                    shade,
                    0.72,
                    rng.normal(size=tips.shape) + (0, 0, 0.45),
                )
                if meadow.clearing(*sd(x + a, y + b)):
                    # Discard both orders together without reseeding neighbouring banks.
                    del shrub.leaves[-2:]
                    del shrub.tints[-2:]
                else:
                    stats["scrub"] += 1
        shrub.finish()
    print("Scrub", stats, flush=True)

    # The blind return overlooks the approach. Follow its plinth, drip
    # moulding and setback in the same S,D section as LeftGable.
    def return_wall(d, z):
        setback = np.interp(z, [72.04, 72.1, 73.1, 73.23], [0.25, 0.42, 0.42, 0.0])
        return (*xy(-79.28 - setback, d), z)

    leaves = {
        i: bpy.data.materials["STUDY_Foliage_" + WOODLAND[i][0]] for i in (0, 2, 8)
    }
    ivy = _Plant(group, "RearIvy", 521, leaves, [])
    for d, z in [
        (219.2, 76.7),
        (220.0, 75.1),
        (220.2, 79.1),
        (221.0, 76.2),
        (228.7, 77.0),
        (229.0, 74.6),
    ]:
        sway = rng.uniform(-0.9, 0.9)
        ivy.vine(
            return_wall,
            [(d, 69.8), (d + 0.2, 72.2), (d - 0.1, 73.5), (d + sway, z)],
            0.66,
            [8, 8, 0, 2],
        )
    ivy.finish()
    meadow.details(group, ground)
    verges.build(group, ground, roots)
    mountains.build(group)
    bpy.context.view_layer.update()
    stats["cards"] = sum(
        len(ob.data.polygons) for ob in group.objects if ob.get("foliage_cards")
    )
    stats["meshes"] = len(group.objects)
    print("Planting", stats, flush=True)
    (out / "roots.json").write_text(json.dumps(roots))
    (out / "planting.json").write_text(json.dumps(stats, indent=2) + "\n")


def verify(scene):
    group = bpy.data.collections[GROUP]
    original = [o for o in scene.objects if o.name not in group.objects]
    assert finish.signature(SimpleNamespace(objects=original)) == scene["rear_geometry"]
    assert scene.camera.name == "CAM_REAR_A"
    stats = json.loads((OUT / "planting.json").read_text())
    roots = json.loads((OUT / "roots.json").read_text())
    assert len(roots) == stats["trees"] and len(group.objects) == stats["meshes"]
    terrain, stone = surfaces(scene)
    for x, y, z, r in roots:
        p = terrain.ray_cast((x, y, 180), (0, 0, -1))[0]
        assert p and abs(p.z - z) < 0.002
    del terrain
    # Reuse the actual circulation strips. Keep the structure probes
    # independent and test the new leaf cards and wood at all three offsets.
    walks = []
    omit = (
        "FOL_",
        "STUDY_Foliage_",
        "STUDY_Ground_ValleyCanopy",
        "STUDY_ValleyAir",
        "STUDY_Slate_",
        "STUDY_Ascent_FOL_",
    )
    data = geometry([o for o in original if not o.name.startswith(omit)])
    report = assemble.probes(data, "revision", lambda p, w: walks.append((p, w)))
    del data
    assemble.p3_asm.write_json(OUT / "probes.json", report)
    assert json.loads((OUT / "probes.json").read_text()) == json.loads(
        (finish.OUT / "probes.json").read_text()
    )
    assert len(walks) == 11
    probes = []
    for path, width in walks:
        tangent = np.gradient(path[:, :2], axis=0)
        normal = tangent[:, ::-1] * [-1, 1] / np.linalg.norm(tangent, axis=1)[:, None]
        for k in (-width, 0, width):
            probes.extend(np.column_stack((path[:, :2] + normal * k, path[:, 2])))
    stats["walk_samples"] = len(probes)
    assert len(probes) >= 2244
    overlaps = {}
    for ob in group.objects:
        data = geometry([ob])
        tree = BVHTree.FromPolygons(
            data["v"].tolist(), data["f"].tolist(), all_triangles=True
        )
        if not ob.name.endswith("RearIvy"):
            count = len(tree.overlap(stone))
            if count:
                overlaps[ob.name] = count
        for x, y, z in probes:
            assert tree.ray_cast((x, y, z - 0.03), (0, 0, 1), 2.33)[0] is None, (
                ob.name,
                x,
                y,
                z,
            )
        del tree, data
    print("Architecture contacts outside intentional ivy", overlaps, flush=True)
    assert not overlaps
    stats["geometry"] = scene["rear_geometry"]
    stats["walks"] = len(walks)
    (OUT / "verification.json").write_text(json.dumps(stats, indent=2) + "\n")
    del stone
    sys.argv.append("--geometry-only")
    assemble.check.main()


def main(args):
    scene = bpy.context.scene
    OUT.mkdir(exist_ok=True)
    if args[0] == "build":
        assert Path(bpy.data.filepath) == SOURCE
        assert finish.signature(scene) == scene["rear_geometry"]
        plant(scene)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
        args = args[1:]
    if args:
        assert Path(bpy.data.filepath) == BLEND
        if args[0] == "verify":
            verify(scene)
        elif args[0] == "review":
            finish.render(scene, ["A", "B"], False, out=OUT, scale=0.5)
            finish.render(
                scene,
                ["road", "descent", "stair", "terraces", "middle", "below", "above"],
                False,
                out=OUT,
            )
        else:
            assert args[0] in ("preview", "render", "plates")
            finish.render(
                scene,
                args[1:],
                args[0] == "preview",
                out=OUT,
                scale=0.5 if args[0] == "plates" else 1,
            )


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :])
