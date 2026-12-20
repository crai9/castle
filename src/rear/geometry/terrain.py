"""Rear relief in the horizontal S,D frame of A. Heights and runs in metres."""

import numpy as np

from . import banks, curtain, landing, steps, terraces, traverse
from ..mass import A, FRAME, xy
from ..upper import terrain
from ..upper.common import MAT_CRAG, MAT_ROCK
from ..approach.road import ROAD_CENTRELINE

# Cross sections at different distances down the hill. Compare specs/rear/relief.json.
# Left rock spur, cleft, drum spur, open fan, two right shelves. Past the skyline
# the old Z64 court and foundation contacts take priority over inferred relief.
# fmt: off
STATIONS = [-150, -126, -102, -84, -70, -60, -50, -43, -35, -24, -10, 5, 19, 31, 44, 55, 70, 84, 98, 118, 134, 148]
SECTIONS = {
     82: [-6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6, -6],
    105: [-5, 10, 25, 32, 32, 29, 29, 30, 31, 33, 34, 36, 37, 38, 38, 37, 36, 35, 35, 34, 17, -4],
    120: [-4, 25, 40, 47, 43, 39, 37, 38, 39, 40, 41, 42, 42, 43, 42, 41, 39, 40, 40, 38, 22, -3],
    132: [-4, 32, 47, 54, 52, 46, 41, 41, 42, 42, 44, 45, 46, 46, 45, 43, 41, 41, 42, 42, 32, -3],
    143: [-3, 37, 50, 56, 58, 55, 44, 43, 45, 47, 47, 48, 49, 49, 48, 45, 42, 43, 44, 46, 36, -2],
    152: [-3, 40, 52, 56, 59, 59, 47, 45, 48, 51, 51, 50, 51, 51, 50, 46, 42, 44, 45, 47, 39, -2],
    161: [-2, 43, 51, 56, 60, 57, 49, 47, 55, 56, 55, 52, 52, 52, 51, 49, 43, 44, 45, 48, 40, -1],
    166: [-2, 43, 51, 57, 60, 56, 50, 50, 56, 55, 56, 51, 52, 53, 52, 50, 45, 45, 46, 49, 41, -1],
    171: [-1, 44, 52, 58, 60, 55, 51, 52, 54, 50, 50, 50, 52, 53, 53, 51, 46, 47, 47, 50, 42, -1],
    178: [-1, 44, 54, 59, 60, 55, 52, 52, 52, 50, 50, 51, 53, 54, 54, 52, 50, 51, 51, 52, 44, -1],
    186: [0, 46, 56, 61, 61, 56, 54, 54, 53, 52, 52, 53, 54, 55, 54, 56, 55, 57, 57, 58, 46, 0],
    194: [1, 48, 59, 63, 63, 59, 56, 56, 55, 54, 55, 55, 56, 55, 55, 58, 59, 61, 61, 60, 48, 0],
    202: [2, 53, 61, 64, 64, 61, 59, 58, 58, 57, 57, 57, 58, 57, 61, 62, 65, 65, 64, 63, 50, 0],
    210: [5, 57, 64, 64, 64, 64, 62, 61, 61, 60, 61, 61, 62, 61, 64, 67, 69, 68, 66, 65, 52, 1],
    220: [9, 63, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 65, 66, 66, 65, 62, 50, 1],
    234: [15, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 63, 52, 32, 0],
    250: [11, 56, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 54, 31, 13, -3],
    264: [4, 40, 51, 56, 59, 61, 64, 64, 64, 64, 64, 64, 64, 64, 64, 59, 46, 38, 30, 14, 4, -4],
    277: [-1, 21, 32, 44, 50, 53, 57, 64, 64, 64, 64, 64, 64, 64, 56, 45, 31, 24, 12, 3, -3, -6],
    290: [-6, 1, 12, 25, 33, 42, 48, 51, 52, 55, 53, 50, 46, 43, 37, 26, 19, 11, 4, -4, -6, -8],
}
# fmt: on


def ease(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def field(s, d):
    """Blend bedding planes around the spurs, cut the grade below paths."""

    def ridge(x, y, w, h):
        return np.exp(-(((s - x) / w) ** 2) - ((d - y) / h) ** 2)

    rng = np.random.default_rng(309)

    def variation(scale):
        x, y = (s + 200) / scale, d / scale
        i, j = x.astype(int), y.astype(int)
        a = rng.uniform(-1, 1, (j.max() + 2, i.max() + 2))
        u, v = ease(x - i), ease(y - j)
        return (1 - v) * ((1 - u) * a[j, i] + u * a[j, i + 1]) + v * (
            (1 - u) * a[j + 1, i] + u * a[j + 1, i + 1]
        )

    # Warp contours in plan, keeping the grade smooth on the open lower slope.
    exposed = ease((221 - d) / 13) * ease((d - 94) / 20)
    cliff = np.minimum(
        1,
        ridge(-54, 150, 32, 46)
        + ridge(-24, 157, 18, 14)
        + ridge(73, 196, 38, 24)
        + ridge(100, 160, 24, 11),
    )
    warp = exposed * (0.55 + cliff)
    u = s + warp * (3 * variation(12) + variation(4))
    v = d + warp * (3 * variation(10) + variation(5))
    rows = np.array(list(SECTIONS))
    i = np.searchsorted(rows, v).clip(1, len(rows) - 1)
    z = np.zeros_like(s)
    for j, (a, b) in enumerate(zip(rows, rows[1:]), 1):
        mask = i == j
        t = np.clip((v[mask] - a) / (b - a), 0, 1)
        z[mask] = (1 - t) * np.interp(u[mask], STATIONS, SECTIONS[a]) + t * np.interp(
            u[mask], STATIONS, SECTIONS[b]
        )
    z += warp * (1.15 * variation(8) + 0.68 * variation(3) + 0.32 * variation(1.4))
    z += cliff * exposed * 0.55 * np.tanh(3 * np.sin(z * 2.3 + s * 0.6 - d * 0.22))
    # Inferred gully under road returns, climbing to meet the house.
    # Deeper dark throat curving between distinct road spur and drum spur,
    # keeping a continuous rocky ravine floor visible in both A and B (R1).
    channel = -41.0 - 0.14 * (d - 130.0) - 1.35 * np.sin((d - 130.0) / 6.0)
    z -= 8.8 * ridge(channel, 150.0, 5.0, 21.0)
    z -= 3.8 * ridge(channel + 0.6, 136.0, 3.8, 17.0)
    z -= 2.4 * ridge(channel + 1.2, 122.0, 3.6, 11.0)
    # Step down the inflated mid-crag shoulder near road crag (1000,2680 -> S=-61.7, D=134)
    # so irregular crushed beds descend cleanly from road lip (1280,2190) across the frame edge.
    z -= 4.8 * ridge(-62.0, 130.0, 12.0, 12.0)

    # Distinct drum spur & wall-foot shoulders supporting drum foot (2150,2095),
    # gable outcrop (2450,2120), raking wall (2900,2000), and guard-bay flank (F8/R2).
    z += 2.35 * ridge(-33.5, 163.0, 6.5, 6.0)
    z += 2.35 * ridge(-23.5, 160.5, 11.0, 5.0)
    z += 2.85 * ridge(-10.5, 164.0, 7.5, 4.5)
    z += 1.45 * ridge(-2.0, 162.5, 3.6, 4.5)
    z += 1.65 * ridge(15.0, 145.0, 11.0, 7.0) - 1.4 * ridge(-3.0, 138.0, 9.0, 9.0)

    # Shoulder of the carriageway. The old ribbon alone exposed a near
    # vertical cut along the bend. Run grade out beyond both parapets.
    variation_road = variation(3) * 0.95
    for x, y, h in ROAD_CENTRELINE:
        run = np.hypot(s - x, d - y)
        z = np.maximum(
            z, h - 0.55 - np.maximum(run - 4, 0) ** 1.22 * 0.52 + warp * variation_road
        )
    # Replace the former flat Z=64 east plateau shelf with a natural receding
    # eastern hillside shoulder shared with the promoted greybox terrain.
    try:
        from greybox import promoted_layout as pl
    except ImportError:
        from src.greybox import promoted_layout as pl

    x, y = np.moveaxis(A.origin[:2] + np.stack((s, d), axis=-1) @ FRAME, -1, 0)
    shoulder_z, east_mask = pl.eval_east_hillside_shoulder_z(x, y)
    undul = (
        1.45 * np.sin(0.11 * x + 0.08 * y)
        + 0.95 * np.cos(0.19 * x - 0.14 * y + 0.7)
        + 0.45 * np.sin(0.37 * x + 0.29 * y)
    )
    z = np.where(east_mask > 1e-4, z + east_mask * np.maximum(0.0, shoulder_z - z), z)
    # Trim the former high plateau ridge strictly on the vacated eastern shelf (X > 92, Y < 44)
    # where SECTIONS alone still held a flat 64 m table, so the slope recedes naturally.
    vacated = (
        ease((x - 91.0) / 6.0)
        * ease((142.0 - x) / 10.0)
        * ease((46.0 - y) / 8.0)
        * ease((y + 6.0) / 10.0)
    )
    recede_cap = (
        64.6
        - 0.36 * np.maximum(0.0, x - 92.0)
        - 0.18 * np.maximum(0.0, 30.0 - y)
        + 0.9 * undul
    )
    z -= vacated * np.maximum(0.0, z - recede_cap)
    # Cross sections through the upper stair & terrace banks. Keep the high
    # retaining foundations bedded cleanly while shaping distinct sloping rock
    # benches between the T3 low-shelf tiers (S=33..88, D=166..192).
    stations = [11, 19, 26, 31, 36, 42, 48, 54, 61, 69, 76, 83, 91, 99, 106]
    sections = {
        162: [52, 52, 52, 52, 52, 51, 49, 48, 46, 44, 44, 44, 46, 46, 47],
        170: [55, 55, 54, 54, 54, 54, 54, 54, 52, 50, 49, 49, 49, 50, 50],
        176: [56, 57, 56, 55, 56, 57, 57, 57, 55, 54, 53, 52, 52, 52, 52],
        180: [57, 58, 57, 56, 58, 59, 60, 60, 59, 58, 57, 56, 55, 55, 55],
        184: [59, 60, 58, 56, 60, 62, 64, 65, 64, 62, 61, 60, 58, 58, 57],
        188: [60, 62, 60, 56, 62, 65, 68, 70, 69, 66, 65, 64, 61, 60, 59],
        192: [61, 63, 62, 57, 64, 69, 71, 73, 72, 69, 68, 65, 63, 61, 60],
        196: [62, 65, 64, 58, 65, 72, 74, 75, 75, 73, 71, 68, 64, 62, 61],
        200: [64, 66, 66, 60, 65, 74, 75, 75, 76, 75, 73, 70, 66, 64, 62],
        205: [64, 67, 67, 63, 64, 75, 76, 76, 76, 76, 74, 74, 70, 67, 65],
        210: [65, 68, 68, 65, 64, 73, 74, 76, 75, 74, 72, 72, 72, 70, 67],
        215: [64, 66, 66, 64, 64, 65, 66, 66, 67, 67, 66, 65, 65, 66, 66],
    }
    blend = (
        ease((s - 10) / 8)
        * ease((107 - s) / 12)
        * ease((d - 161) / 10)
        * ease((215 - d) / 5)
    )
    rough = ease((s - 35) / 12)
    u = s + (0.28 + rough * 0.55) * variation(5)
    v = d + (0.38 + rough * 0.55) * variation(4)
    relief = np.zeros_like(z)
    for (a, lo), (b, hi) in zip(sections.items(), list(sections.items())[1:]):
        mask = (v >= a) & (v < b)
        t = (v[mask] - a) / (b - a)
        relief[mask] = (
            np.interp(u[mask], stations, lo) * (1 - t)
            + np.interp(u[mask], stations, hi) * t
        )
    relief += (0.25 + 0.55 * rough) * (variation(3) + 0.35 * variation(1.6))
    z = np.maximum(z, z + blend * (relief - z))

    # T3 tiered sloping rock benches (S=33..89, D=166..191): explicitly separate
    # upper buttress/curtain toes (Bench 1), Tier 2 fore_shelf -> Tier 3 lower_return
    # (Bench 2), and Tier 3 toes -> small interrupted path near (5000,2100) (Bench 3)
    # so sloping ground reads clearly between tiers at x=4100, 4450, 4800, 5100.
    t2_s = [33.6, 37.2, 40.2, 43.5, 49.8, 57.6, 59.5, 64.0, 69.5, 75.5, 82.5, 88.0]
    t2_d = [186.0, 184.5, 181.5, 179.5, 180.2, 179.4, 179.6, 181.5, 183.0, 185.0, 187.5, 189.5]
    t2_toe = [62.3, 62.5, 61.7, 62.0, 61.8, 62.4, 62.2, 61.8, 61.4, 61.6, 61.8, 61.6]
    t2_b1_top = [65.0, 65.4, 65.3, 65.5, 66.8, 67.4, 67.2, 67.0, 66.8, 67.2, 67.4, 67.0]

    t3_s = [33.6, 37.2, 40.5, 43.2, 51.4, 58.9, 59.5, 64.0, 70.1, 75.3, 82.5, 88.0]
    t3_d = [180.5, 178.0, 175.5, 174.5, 176.0, 177.2, 177.0, 176.0, 177.5, 179.5, 182.0, 184.0]
    t3_back = [60.5, 60.6, 59.5, 59.3, 60.2, 61.5, 61.2, 59.8, 58.8, 59.2, 59.1, 58.8]
    t3_toe = [57.9, 58.1, 57.5, 57.3, 57.8, 59.1, 58.8, 57.4, 56.5, 56.8, 56.8, 56.4]

    d_t2 = np.interp(s, t2_s, t2_d)
    d_t3 = np.interp(s, t3_s, t3_d)
    z_t2_toe = np.interp(s, t2_s, t2_toe)
    z_b1_top = np.interp(s, t2_s, t2_b1_top)
    z_t3_back = np.interp(s, t3_s, t3_back)
    z_t3_toe = np.interp(s, t3_s, t3_toe)

    # Piecewise sloping profile across D: Bench 3 -> Bench 2 -> Bench 1
    # Bench 3 slopes from Tier 3 toe across small path (61.8,170.8)->(72.4,174.4)
    b3_apron = np.interp(
        s, [35.0, 48.0, 61.8, 65.8, 68.2, 72.4, 82.0], [54.2, 53.6, 53.75, 54.65, 55.25, 56.15, 54.0]
    )
    t_b3 = np.clip((d - (d_t3 - 6.0)) / 6.0, 0.0, 1.0)
    z_b3 = (1.0 - t_b3) * b3_apron + t_b3 * z_t3_toe
    t_b2 = np.clip((d - d_t3) / np.maximum(d_t2 - d_t3, 1.5), 0.0, 1.0)
    z_b2 = (1.0 - t_b2) * z_t3_back + t_b2 * z_t2_toe
    t_b1 = np.clip((d - d_t2) / 5.5, 0.0, 1.0)
    z_b1 = (1.0 - t_b1) * (z_t2_toe + 1.8) + t_b1 * z_b1_top

    bench_z = np.where(d < d_t3, z_b3, np.where(d < d_t2, z_b2, z_b1))
    bench_z += 0.28 * variation(3.5) + 0.12 * variation(1.7)
    bench_mask = (
        ease((s - 32.0) / 2.2)
        * ease((89.5 - s) / 4.5)
        * ease((d - (d_t3 - 7.5)) / 3.0)
        * ease((d_t2 + 6.5 - d) / 2.8)
    )
    z = z + bench_mask * (bench_z - z)

    # Defect #4b: Shape a gentle, contour-hugging local bench along T3's two
    # partly-buried interrupted flagstone bands PathA & PathB near W(5000,2100)
    # (strictly local to S=60..74, >7 m west of L3 and independent of L3).
    path_nodes = (
        (61.8, 170.8, 53.75),
        (65.8, 172.0, 54.65),
        (68.2, 172.8, 55.25),
        (72.4, 174.4, 56.15),
    )
    min_pd = np.full_like(s, np.inf)
    path_z = np.zeros_like(z)
    for (s0, d0, z0), (s1, d1, z1) in zip(path_nodes, path_nodes[1:]):
        ds_p, dd_p = s1 - s0, d1 - d0
        t_p = np.clip(((s - s0) * ds_p + (d - d0) * dd_p) / (ds_p * ds_p + dd_p * dd_p), 0.0, 1.0)
        dist_p = np.hypot(s - (s0 + t_p * ds_p), d - (d0 + t_p * dd_p))
        closer = dist_p < min_pd
        min_pd[closer] = dist_p[closer]
        path_z[closer] = z0 + t_p[closer] * (z1 - z0)
    # Keep a gentle downhill roll (0.28 m/m beyond 1.2 m) so bands sit 5-12 cm proud
    # with feathered ends tucked smoothly into natural sloping ground.
    path_fade = 1.0 - ease((min_pd - 1.35) / 3.4)
    z = z + path_fade * (path_z + 0.10 * variation(2.6) - z)

    # Defect #6: Lower and soften the sharp bare green cone clipping Rib4
    # (S=36..44, D=188..200) down to a terraced Z=63.5..65.5 m rock shoulder
    # meeting Rib4's extended plinth (65.6 m) and FORE_WEST behind.
    rib4_cone = (
        ease((s - 35.5) / 2.2)
        * ease((44.8 - s) / 2.6)
        * ease((d - 186.5) / 3.0)
        * ease((201.5 - d) / 3.2)
    )
    rib4_cap = 63.4 + 2.0 * ease((d - 188.0) / 9.0) + 0.35 * variation(3.0)
    z -= rib4_cone * np.maximum(0.0, z - rib4_cap)

    # Support upper rock shoulders behind the high bend & eastern curtain (D >= 191)
    # without creating vertical spikes or invading Tier 2/3 benches.
    z += (
        2.6 * ridge(83.0, 198.0, 7.0, 4.0)
        + 2.4 * ridge(64.0, 195.0, 6.0, 5.0)
        + 2.2 * ridge(75.0, 194.0, 6.0, 4.0)
        + 1.6 * ridge(90.0, 194.0, 5.0, 5.0)
        + 1.4 * ridge(68.0, 198.0, 8.0, 3.0)
    )
    # Gently grade the stair approach & landing apron
    z = steps.grade(s, d, z)

    # F8: Locally trim the green shoulder masking the bastion gate foot (3300,2170;
    # threshold Z=51.8 at S=2.84..4.94, D=168.57) while framing left & right rock ledges.
    gate_trim = (
        ease((s - 1.2) / 1.4)
        * ease((7.6 - s) / 1.8)
        * ease((d - 155.5) / 3.2)
        * ease((171.2 - d) / 1.6)
    )
    gate_floor = 49.4 + 1.55 * ease((d - 157.5) / 10.5) + 0.22 * variation(3.0)
    z -= gate_trim * np.maximum(0.0, z - gate_floor)

    # F8: Trim the shoulder burying RightBastion return (S=8.5..14.5, D=171.5..177.5)
    # and RightLowDrum (S=17.0, D=178.0, toe Z~55.6) to Z=52.0..55.5 m.
    rb_trim = (
        ease((s - 7.0) / 2.5)
        * ease((23.0 - s) / 3.5)
        * ease((d - 164.0) / 3.5)
        * ease((184.5 - d) / 3.5)
    )
    rb_cap = (
        51.6
        + 3.35 * ease((d - 166.5) / 12.5)
        + 0.45 * ease((s - 8.5) / 10.0)
        + 0.28 * variation(3.2)
    )
    z -= rb_trim * np.maximum(0.0, z - rb_cap)

    # R7: Subtle low meadow undulations across the open diagonal clearing
    # (S=-20..42, D=112..146), calmed along the R8 worn-path band and leaving
    # S>30 ungraded (no link to L3), with soft rises under winter boulder groups.
    meadow_undul_mask = (
        ease((s + 22.0) / 7.0)
        * ease((44.0 - s) / 7.0)
        * ease((d - 110.0) / 6.0)
        * ease((148.0 - d) / 7.0)
    )
    r8_d = 117.0 + 0.31 * np.clip(s + 17.0, 0.0, 45.0)
    r8_calm = 1.0 - 0.65 * np.exp(-(((d - r8_d) / 3.2) ** 2)) * ease((31.0 - s) / 4.0)
    undul_m = (
        0.30 * np.sin(0.42 * s + 0.34 * d)
        + 0.22 * np.cos(0.68 * s - 0.52 * d + 0.9)
        + 0.14 * np.sin(0.28 * s - 0.71 * d + 2.1)
    )
    boulder_rises = (
        0.34 * ridge(-4.2, 124.2, 3.8, 3.2)
        + 0.38 * ridge(3.1, 131.7, 4.4, 3.6)
        + 0.28 * ridge(18.4, 131.4, 3.4, 3.0)
    )
    z += meadow_undul_mask * (undul_m * r8_calm + boulder_rises)

    # Shallow ledges along the open apron below the bastion.
    for x, y, w, h in (
        (-29, 131, 7, 3),
        (-12, 129, 4, 2.6),
        (1, 136, 5, 2.5),
        (23, 143, 5, 2.5),
    ):
        z += 1.55 * ridge(x, y, w, h)

    # Retain the wooded shoulder only beyond the right bank.
    bank = ease((s - 110) / 18) * ease((146 - s) / 24)
    bank *= ease((d - 96) / 26) * ease((168 - d) / 12)
    z += bank * (13 + 5 * variation(11) + 1.8 * variation(4))

    def cut(mask, height):
        z[mask] = np.minimum(z[mask], np.broadcast_to(height, z.shape)[mask])

    for path, width in [
        (ROAD_CENTRELINE, 4.0),
        (curtain.FLIGHT, 2.9),
    ]:
        for x, y, h in path:
            cut((s - x) ** 2 + (d - y) ** 2 < width**2, h - 0.38)
    # Keep T5 east stair top & bottom landings clear of protruding ground.
    cut((s > 67.5) & (s < 73.5) & (d > 195.8) & (d < 202.2), 81.62)
    cut((s > 82.5) & (s < 91.5) & (d > 201.8) & (d < 208.2), 75.50)

    cut((s > 26) & (s < 40) & (d > 209.5) & (d < 216), 63.91)
    # Expose the west ledge, then let the bank climb smoothly behind its coping.
    west = ease((s - 10) / 6) * ease((29 - s) / 4) * ease((d - 182) / 8)
    apron = 62.4 + 1.7 * ease((d - 188) / 6) + 4.8 * ease((d - 194.6) / 5.5)
    z -= west * np.maximum(z - apron, 0)
    # Ease the open forebank down to the outer edge of the stair.
    meadow = ease((s - 10) / 6) * ease((30 - s) / 3) * ease((d - 180) / 6)
    meadow *= ease((199 - d) / 4)
    z -= meadow * np.maximum(z - (56.7 + 0.27 * (d - 187)), 0)
    # Keep the heel of the ridge under the paving inside the bend.
    cut((s > 40) & (s < 60) & (d > 184) & (d < 208), 75.22)
    # R6d: Gently soften the right-bank specimen pocket near (102.5, 184.6) so its
    # local slope normal stays >= 0.60 for natural tree rooting (clear of L3 bridge).
    r6d_mask = ridge(102.5, 184.6, 4.2, 3.8)
    z = z + 0.55 * r6d_mask * (55.2 - z)

    # F8: Advance the enclosure walk cut inside FrontWall's core ((-30.8,170.5)->(-6.6,168.0))
    # so 1 m grid triangles never jut onto FrontWall_InnerApron, while front wall & terrace
    # toes (d <= 167.2) remain solidly bedded in rock.
    d_fw = 170.5 - 2.5 * (s + 30.8) / 24.2
    cut((s > -30.2) & (s < -4.8) & (d >= d_fw - 0.72) & (d < 177.5), 49.96)
    cut((s >= -5.0) & (s < 0.5) & (d >= 169.25) & (d < 177.5), 49.96)
    return np.maximum(-8, _crossing(s, d, z, variation(4), variation(1.7)))


def _crossing(s, d, z, rough, seams):
    """Cut an oblique dry gully through both shoulders, down to the valley."""
    # A recessed bed under the vault. Separate rock shoulders turn
    # towards the camera and splay apart at the foot of the slope.
    centre = traverse.CENTRE + 0.5 * (d - traverse.DEPTH)
    centre += 1.4 * np.sin((d - 171) / 6) + rough * 1.2
    away = np.abs(s - centre)
    floor = np.interp(
        d, [107, 130, 147, 163, 174, 180, 186], [34, 36, 37, 38, 39.4, 42, 52]
    )
    toe = ease((away - 2.7) / 9.8)
    bed = floor + toe * (9.7 + 0.8 * rough) + 0.50 * rough + 0.36 * seams
    throat = ease((d - 103) / 20) * ease((188 - d) / 11)
    z += throat * ease((19 - away) / 7) * np.minimum(0, bed - z)

    # Low shoulders along the meadow rake and the two independent
    # landings. Flatten only the last metre or two beyond each threshold.
    def bench(a, c, ha, hc, settle, width, feather):
        nonlocal z
        x, y = c - a
        t = np.clip(((s - a[0]) * x + (d - a[1]) * y) / (x * x + y * y), 0, 1)
        dist = np.hypot(s - a[0] - x * t, d - a[1] - y * t)
        fade = ease((dist - width) / feather)
        lip = (1 - t) * ha + t * hc - settle
        z += (1 - fade) * (lip + fade * (1.25 * rough + seams * 0.4) - z)

    bench(traverse.FOOT, traverse.BEND, traverse.BOTTOM, traverse.DECK, 0.47, 2.35, 5)
    bench(
        traverse.FOOT - 1.5 * traverse.UP,
        traverse.FOOT,
        traverse.BOTTOM,
        traverse.BOTTOM,
        0.045,
        2.3,
        4.25,
    )
    for a, c in ((83.8, 85.3), (107.8, 111.8)):
        bench(
            np.array([a, traverse.DEPTH]),
            np.array([c, traverse.DEPTH]),
            traverse.DECK,
            traverse.DECK,
            0.1 if a > 100 else 0.53,
            2.35,
            3.6,
        )
    # The hillside flights follow the contours. The full landing lengths
    # are included so the last tread never projects over a vertical drop.
    start = traverse.HILL_HEAD
    u, v = traverse.DOWN
    station = (s - start[0]) * u + (d - start[1]) * v
    abscissa, grade = [], []
    for a, c, h in traverse.HILL_PROFILE:
        abscissa.extend((a, c))
        grade.extend((h, h))
    t = np.clip(station, 0, c)
    dist = np.hypot(s - start[0] - u * t, d - start[1] - v * t)
    fade = ease((dist - 2.25) / 6.5)
    height = np.interp(station, abscissa, grade)
    cut = 0.23 * ease(station / 2) * ease((c - station) / 2) + 0.055
    z += (1 - fade) * (height - cut + fade * rough - z)
    # The top landing opens onto a grassy shoulder instead of ending
    # against the steep uphill side of a trench. Keep the eastern spur
    # clear of masonry, with no assumed onward route.
    shoulder = ease((d - 190.8) / 1.8) * ease((207 - d) / 10)
    shoulder *= ease((s - 104) / 4.5) * ease((132 - s) / 10)
    bench_top = grade[0] - 0.055 + 0.12 * np.maximum(0, d - 193)
    bench_top += ease((s - 112) / 8) * (0.7 * rough + 0.35 * seams)
    z += shoulder * (bench_top - z)
    # Expose both skewbacks. Keep a low bench beyond the vault faces
    # so the opening exits onto actual ground, including at the imposts.
    y = np.abs(d - traverse.DEPTH)
    x = np.abs(s - traverse.CENTRE)
    skirt = (
        39.7
        + 0.43 * rough
        + 0.34 * seams
        + 8.35 * ease((x - 5.65) / 5.3)
        + 0.24 * np.maximum(y - 3.4, 0)
    )
    z += ease((8.6 - y) / 4) * np.minimum(0, skirt - z) * ease((14 - x) / 3)
    # Only the ground beyond the east threshold returns to sill height.
    lip = traverse.DECK - 0.38 + 0.30 * ease((s - 108.2) / 1.6)
    z += (
        ease((5.5 - y) / 2.5)
        * ease((112.5 - s) / 1.6)
        * ease((s - 100) / 3)
        * np.minimum(0, lip - z)
    )
    # Bring the far landing flush with the turf between it and the
    # hillside steps. Each end is independently accessible on foot.
    edge = ease((s - 107.7) / 1.35) * ease((115.3 - s) / 1.8) * ease((3.4 - y) / 1.1)
    z += edge * (traverse.DECK - 0.045 - z)

    # Retain the lantern stair's existing full landing. Ease the grass
    # against its last flag, with no new hard surface beyond the edge.
    a = steps.EDGES[-1]
    side = steps.SIDES[-1]
    x = (s - a[0]) * side[0] + (d - a[1]) * side[1]
    y = (s - a[0]) * side[1] - (d - a[1]) * side[0]
    verge = ease((3.6 - np.abs(x)) / 1.4) * ease((y + 1.5) / 1.2) * ease((4 - y) / 2.5)
    z += verge * (steps.HEIGHTS[-1] - 0.085 - z)
    return z


def _dry_banks(b, s, d, z):
    """Irregular tilted strata exposed where the bridge cuts into the banks."""
    rng = np.random.default_rng(14677)
    # S,D centre, strike length, visible height, dip, count.
    for i, (x, y, length, h, dip, n) in enumerate(
        (
            (84, 166, 3.3, 0.8, -0.21, 12),
            (87, 168, 2.5, 0.7, -0.42, 14),
            (89, 178, 3.8, 0.84, -0.46, 14),
            (93, 179, 3.4, 0.56, -0.39, 9),
            (99, 166, 4.2, 0.63, 0.34, 12),
            (104, 168, 3.9, 0.85, 0.38, 14),
            (103, 179, 4.2, 0.76, 0.31, 14),
            (79, 168, 3.5, 0.7, -0.20, 10),
            (95, 162, 3.5, 0.72, 0.31, 11),
            (96, 179, 4.2, 0.86, 0.16, 9),
            (83, 161, 4.2, 0.62, -0.18, 10),
            (105, 163, 4.8, 0.64, 0.19, 12),
        )
    ):
        for j in range(n):
            u, v = rng.integers((x - 2, y - 2), (x + 3, y + 3))
            row, col = v - 82, u + 150
            a, c, level = s[row, col], d[row, col], z[row, col]
            angle = np.arange(9) * 2 * np.pi / 9 + rng.uniform(0, 0.5)
            r = 0.5 * length * rng.uniform(0.42, 1.12)
            edge = np.column_stack((np.cos(angle), np.sin(angle)))
            edge *= rng.uniform(0.72, 1.16, (9, 1)) * [r, 0.62 * r]
            strike = dip + rng.uniform(-0.1, 0.1)
            lean = rng.uniform(-0.28, 0.28)
            edge[:, 1] += lean * edge[:, 0]
            height = level + rng.uniform(0.25, 1) * h
            if (
                169 < c < 176
                or np.linalg.norm(traverse.LOWER_FLIGHT[:, :2] - [a, c], axis=1).min()
                < 2.65 + r
                or np.linalg.norm(traverse.HILLSIDE[:, :2] - [a, c], axis=1).min()
                < 2.65 + r
            ):
                continue

            def bed(scale, shift, dz):
                pts = edge * scale * rng.uniform(0.92, 1.10, (9, 1))
                return [
                    (*xy(a + p, c + q + shift), height + dz + p * strike + 0.14 * q)
                    for p, q in pts
                ]

            b.loft_chain(
                f"RockCrag_Dry{i}_{j}",
                [
                    bed(0.78, -0.18, -4.25),
                    bed(1, -0.27, -0.65),
                    bed(1.04, -0.12, -0.25),
                    bed(0.78, 0, 0),
                ],
                MAT_CRAG if j % 4 else MAT_ROCK,
                "Terrain",
            )


def _sample_z(sv, dv, z_grid):
    """Bilinearly sample RockHill Z on the unjittered S in [-150..148], D in [82..290] grid."""
    fx = float(np.clip(sv + 150.0, 0.0, z_grid.shape[1] - 1.001))
    fy = float(np.clip(dv - 82.0, 0.0, z_grid.shape[0] - 1.001))
    ix, iy = int(fx), int(fy)
    tx, ty = fx - ix, fy - iy
    z00 = z_grid[iy, ix]
    z10 = z_grid[iy, ix + 1]
    z01 = z_grid[iy + 1, ix]
    z11 = z_grid[iy + 1, ix + 1]
    return float(
        (1.0 - ty) * ((1.0 - tx) * z00 + tx * z10)
        + ty * ((1.0 - tx) * z01 + tx * z11)
    )


def _clear_of_stairs(sv, dv, margin_upper=3.8, margin_east=3.6):
    """Return True if (sv, dv) clears the upper lantern stair, T1 apron, and T5 east stair."""
    if np.min(np.linalg.norm(steps.EDGES - [sv, dv], axis=1)) < margin_upper:
        return False
    # Extended T1 open apron (31.32,185.38) -> (30.15,180.25)
    if 26.8 < sv < 34.4 and 177.2 < dv < 188.0:
        return False
    if np.min(np.linalg.norm(curtain.FLIGHT[:, :2] - [sv, dv], axis=1)) < margin_east:
        return False
    # T5 east stair top & bottom landings
    if (66.5 < sv < 74.8 and 194.8 < dv < 203.2) or (
        81.5 < sv < 92.8 and 200.8 < dv < 209.5
    ):
        return False
    return True


def _terrace_outcrops(b, z_grid):
    """Broad, inclined overlapping rock outcrops bedded into the T3/T6 terrace benches.

    Replaces the former vertical fluted rock columns across x 4350-5480, y 1570-2180
    with shallow stratified ledges whose buried bases step inward (+D) into RockHill,
    preserving visible sloping ground between Tier 2 (fore_shelf) and Tier 3 (lower_return).
    """
    rng = np.random.default_rng(1419)
    # Tier 2 (fore_shelf) & Tier 3 (lower_return) approximate crests for height clamping
    t2_s = [33.6, 40.2, 43.5, 49.8, 57.6, 64.0, 69.5, 75.5, 82.5, 88.0]
    t2_d = [186.0, 181.5, 179.5, 180.5, 182.5, 181.5, 183.0, 185.0, 187.5, 189.5]
    t2_crest = [64.7, 64.3, 64.4, 64.2, 65.5, 64.5, 64.0, 64.3, 64.4, 64.2]
    t3_s = [33.6, 37.2, 40.5, 43.2, 51.4, 58.9, 64.0, 70.1, 75.3, 82.5, 88.0]
    t3_d = [180.5, 178.0, 175.5, 174.5, 176.0, 177.2, 176.0, 177.5, 179.5, 182.0, 184.0]
    t3_crest = [60.6, 60.8, 59.7, 59.6, 60.6, 62.1, 60.1, 59.0, 59.5, 59.4, 59.0]

    # (S, D, strike_half_w, inward_run, dip, count, max_lift)
    sites = [
        # Defect #6: Terraced bedrock shoulder grounding Rib4 (S=38..43, D=189..197)
        (39.4, 191.2, 3.6, 3.0, 0.28, 5, 0.90),
        (41.5, 195.0, 3.4, 3.0, 0.24, 5, 0.95),
        # Bench 1 — rocky shoulders stepping down from upper buttresses & east curtain toe
        (43.5, 186.5, 4.6, 3.2, 0.24, 5, 0.85),
        (49.0, 184.5, 5.0, 3.4, 0.20, 5, 0.90),
        (55.0, 185.5, 5.2, 3.4, -0.22, 5, 0.90),
        (62.5, 185.0, 5.5, 3.5, -0.26, 6, 0.95),
        (69.5, 186.5, 5.4, 3.5, -0.22, 5, 0.90),
        (77.0, 189.0, 5.5, 3.4, -0.28, 6, 0.95),
        (85.0, 191.5, 5.2, 3.5, -0.30, 5, 0.95),
        # Upper rock pockets between east curtain & upper retaining walls (clear of T5 stair)
        (61.0, 194.5, 4.8, 3.8, -0.34, 6, 1.35),
        (65.5, 193.0, 4.6, 3.6, -0.30, 5, 1.25),
        (76.5, 193.5, 4.8, 3.4, -0.26, 5, 1.15),
        (83.5, 195.5, 4.5, 3.4, -0.32, 5, 1.10),
        (91.5, 194.0, 5.0, 3.6, -0.28, 5, 1.10),
        (95.0, 204.0, 5.4, 4.0, -0.32, 5, 1.30),
        # Bench 2 — low fractured rock strips visible between Tier 2 (fore_shelf) & Tier 3
        (37.6, 182.2, 3.4, 2.4, 0.20, 4, 0.55),
        (44.5, 177.2, 4.4, 2.6, 0.18, 5, 0.60),
        (51.5, 178.2, 4.8, 2.7, -0.16, 5, 0.60),
        (57.5, 180.4, 4.4, 2.6, -0.20, 4, 0.60),
        (64.5, 178.8, 4.8, 2.8, -0.22, 5, 0.65),
        (71.5, 180.5, 4.8, 2.8, -0.24, 5, 0.65),
        (78.5, 182.8, 4.8, 2.9, -0.26, 5, 0.70),
        (85.0, 185.0, 4.6, 3.0, -0.28, 5, 0.75),
        # Bench 3 & terrace toe — inclined overlapping bedrock slabs below lower_return
        # leaving the small interrupted path near (61..74, 170..175) legible & clear.
        (37.5, 177.5, 4.2, 2.8, 0.24, 5, 0.65),
        (44.0, 171.8, 5.2, 3.2, 0.20, 6, 0.75),
        (50.5, 172.0, 5.4, 3.3, -0.18, 6, 0.80),
        (56.5, 173.8, 5.0, 3.1, -0.22, 6, 0.75),
        (62.5, 168.0, 4.8, 3.0, -0.20, 5, 0.65),
        (70.5, 169.5, 5.0, 3.0, -0.24, 5, 0.65),
        (78.5, 176.2, 5.4, 3.4, -0.28, 6, 0.85),
        (85.5, 179.5, 5.2, 3.4, -0.26, 6, 0.85),
        (49.5, 165.0, 5.0, 3.2, -0.19, 5, 0.70),
        # West terrace transition near lower lantern stair & bastion flank
        (18.5, 188.0, 4.6, 3.4, 0.26, 5, 0.85),
        (24.0, 191.0, 4.2, 3.2, 0.28, 4, 0.80),
    ]
    for k, (sc, dc, w, r, dip, count, max_lift) in enumerate(sites):
        for j in range(count):
            t = (j + 0.5) / count
            x = sc + w * rng.uniform(-0.78, 0.78)
            y = dc + r * (0.45 - 0.9 * t) + rng.uniform(-0.6, 0.6)
            if not _clear_of_stairs(x, y):
                continue
            # Keep the small interrupted path near (61..74, 170..175) unobstructed
            if 60.0 < x < 75.0 and 169.5 < y < 175.2:
                continue
            h_hill = _sample_z(x, y, z_grid)
            lift = rng.uniform(0.18, max_lift)
            z_top = h_hill + lift
            # Clamp strictly below adjacent Tier 2 / Tier 3 wall crests so benches stay subordinate
            d2 = float(np.interp(x, t2_s, t2_d))
            d3 = float(np.interp(x, t3_s, t3_d))
            if 33.0 <= x <= 89.0:
                if abs(y - d2) < 2.2:
                    z_top = min(z_top, float(np.interp(x, t2_s, t2_crest)) - 1.15)
                elif d3 - 0.5 <= y < d2 - 0.5:
                    z_top = min(z_top, float(np.interp(x, t2_s, t2_crest)) - 1.65)
                elif abs(y - d3) < 2.2:
                    z_top = min(z_top, float(np.interp(x, t3_s, t3_crest)) - 1.05)
            # Broad, inclined stratified slab dipping into the slope (NEVER a vertical pipe!)
            a = w * rng.uniform(0.36, 0.68)
            c = r * rng.uniform(0.42, 0.72)
            if not _clear_of_stairs(
                x, y, margin_upper=3.6 + 1.25 * max(a, c), margin_east=3.4 + 1.25 * max(a, c)
            ):
                continue
            local_dip = dip + rng.uniform(-0.10, 0.10)
            phase = rng.uniform(-0.32, 0.32)
            angles = np.arange(8) * (2.0 * np.pi / 8.0) + phase
            outline = np.column_stack((np.cos(angles) * a, np.sin(angles) * c))
            outline *= rng.uniform(0.76, 1.18, (8, 1))
            outline[:, 1] += rng.uniform(-0.28, 0.28) * outline[:, 0]
            thick = rng.uniform(0.65, 1.55)
            bury = rng.uniform(2.8, 4.4)
            inward = rng.uniform(2.0, 3.3)

            def ring(scale, d_shift, dz):
                pts = outline * scale * rng.uniform(0.92, 1.08, (8, 1))
                return [
                    (
                        *xy(x + u, y + v + d_shift),
                        z_top + dz + local_dip * u + 0.24 * v,
                    )
                    for u, v in pts
                ]

            b.loft_chain(
                f"RockCrag_Terrace{k}_{j}",
                [
                    ring(1.24, inward, -bury),
                    ring(1.12, 0.45 * inward, -thick - 0.55),
                    ring(1.00, -0.18, -0.42 * thick),
                    ring(0.74, 0.0, 0.0),
                ],
                MAT_CRAG if j % 3 else MAT_ROCK,
                "Terrain",
            )


def _enclosure_ledges(b, z_grid):
    """F8 wall-foot bedrock ledges & R2 scale-blending outcrops along the enclosure front.

    Cradles drum foot (2150,2095), gable outcrop (2450,2120), raking wall (2900,2000),
    right return (3310,2150), RightBastion and RightLowDrum while keeping the bastion
    gate sightline (3300,2170 -> S=2.5..5.5, D=158..169, threshold Z=51.8) and
    enclosure_walk (D >= d_fw - 0.15) completely clear.
    """
    rng = np.random.default_rng(2918)
    # (S, D, strike_w, depth_r, dip, count, lift, z_cap)
    sites = [
        # Drum spur & drum foot (2150,2095 -> S=-35.4, D=166, Z=56.2)
        (-36.5, 165.5, 4.2, 3.4, 0.36, 6, 1.15, 57.2),
        (-32.0, 163.0, 4.5, 3.6, 0.30, 6, 1.10, 56.8),
        (-28.5, 158.0, 4.8, 3.6, 0.24, 5, 0.95, 55.2),
        # Gable outcrop (2450,2120 -> S=-24.5, D=162, Z=56.3) under FrontWall_Outshot
        (-24.5, 161.8, 5.2, 3.4, 0.18, 6, 1.10, 56.8),
        (-19.5, 161.2, 4.8, 3.2, 0.12, 5, 0.95, 56.5),
        # Raking wall (2900,2000 -> S=-9.5, D=165, Z=59.8) & Projection plinth flank
        (-14.0, 162.8, 4.8, 3.0, 0.16, 6, 1.15, 58.6),
        (-9.5, 163.8, 4.6, 2.8, 0.12, 6, 1.25, 59.8),
        (-5.0, 162.8, 4.2, 2.8, -0.16, 5, 1.05, 56.8),
        # Left framing shoulder beside bastion gate (strictly S <= 1.2)
        (-1.4, 161.8, 2.5, 2.5, -0.20, 4, 0.85, 54.6),
        # Low dark bedrock threshold step directly below bastion gate (threshold Z=51.80)
        (3.8, 165.2, 2.2, 2.1, -0.06, 4, 0.40, 51.10),
        # Flanking right rock ledge cradling Cluster3 & right return (3310,2150 -> S=6..10.5)
        (8.8, 166.5, 3.0, 2.7, -0.18, 5, 0.90, 54.2),
        # RightBastion return & RightLowDrum bedrock shelves (S=10..20, D=169..179)
        (12.8, 171.2, 4.2, 3.0, -0.18, 5, 0.95, 55.2),
        (17.5, 175.0, 4.4, 3.2, -0.14, 5, 0.95, 55.6),
        # R2 scale-blending embedded lower outcrops softening transition to meadow slope
        (-26.0, 149.0, 5.2, 3.6, 0.24, 5, 0.80, 51.5),
        (-18.5, 149.5, 5.0, 3.4, 0.16, 5, 0.72, 51.0),
        (-10.5, 152.5, 4.6, 3.2, -0.14, 4, 0.68, 52.2),
        (-1.5, 151.0, 4.2, 3.0, -0.12, 4, 0.55, 50.8),
        (11.5, 157.0, 4.4, 3.0, -0.16, 4, 0.65, 51.8),
    ]
    for k, (sc, dc, w, r, dip, count, max_lift, z_cap) in enumerate(sites):
        for j in range(count):
            x = sc + w * rng.uniform(-0.72, 0.72)
            y = dc + r * rng.uniform(-0.62, 0.42)
            # Strict F8 walk protection: stay outside FrontWall's core (d_fw - 0.55)
            d_fw = 170.5 - 2.5 * (x + 30.8) / 24.2
            if -30.5 < x < -4.5 and y > d_fw - 2.2:
                y = d_fw - 2.4
            h_hill = _sample_z(x, y, z_grid)
            z_top = min(h_hill + rng.uniform(0.18, max_lift), z_cap)
            # Strict F8 gate sightline protection
            if 1.4 < x < 6.4 and 157.0 < y < 169.5:
                z_top = min(z_top, 51.15)
            a = w * rng.uniform(0.34, 0.62)
            c = r * rng.uniform(0.36, 0.65)
            # Clamp back radius so vertices never cross into FrontWall_InnerApron
            if -30.5 < x < -4.5:
                c = min(c, max(0.8, (d_fw - 0.65 - y) * 0.75))
            local_dip = dip + rng.uniform(-0.08, 0.08)
            angles = np.arange(8) * (2.0 * np.pi / 8.0) + rng.uniform(-0.3, 0.3)
            outline = np.column_stack((np.cos(angles) * a, np.sin(angles) * c))
            outline *= rng.uniform(0.78, 1.16, (8, 1))
            outline[:, 1] += rng.uniform(-0.24, 0.24) * outline[:, 0]
            thick = rng.uniform(0.65, 1.35)
            bury = rng.uniform(2.8, 4.5)
            inward = rng.uniform(1.2, 2.2)
            if -30.5 < x < -4.5:
                inward = min(inward, max(0.2, d_fw - 0.85 - (y + c)))

            def ring(scale, d_shift, dz):
                pts = outline * scale * rng.uniform(0.93, 1.07, (8, 1))
                out = []
                for u, v in pts:
                    sx, dy = x + u, y + v + d_shift
                    zz = z_top + dz + local_dip * u + 0.20 * v
                    if 1.7 < sx < 5.9 and 157.0 < dy < 169.5:
                        zz = min(zz, 51.18 + min(0.0, dz))
                    out.append((*xy(sx, dy), zz))
                return out

            b.loft_chain(
                f"RockCrag_Encl{k}_{j}",
                [
                    ring(1.22, inward, -bury),
                    ring(1.10, 0.45 * inward, -thick - 0.50),
                    ring(0.98, -0.15, -0.40 * thick),
                    ring(0.72, 0.0, 0.0),
                ],
                MAT_CRAG if j % 3 else MAT_ROCK,
                "Terrain",
            )


def ledges(b, s=None, d=None, z=None):
    """Fractured outcrops with inclined bedding planes: preserved W8 upper-road
    & L2 bridge-gully beds, plus grounded T3/T6 terrace & F8/R2 enclosure ledges."""
    if z is None:
        sg, dg = np.meshgrid(
            np.arange(-150, 149, dtype=float), np.arange(82, 291, dtype=float)
        )
        z = field(sg, dg)

    # Preserve upper-road-west (W8) and lower-bridge-gully (L2) outcrop clusters verbatim.
    rng = np.random.default_rng(1412)
    preserved_sites = [
        # Upper road west flank (W8)
        (-103, 205, 63, 7, 5, 11, 0.38),
        (-94, 187, 63, 6, 6, 12, 0.32),
        (-107, 191, 63, 8, 6, 9, 0.47),
        (-116, 193, 63, 7, 5, 9, 0.40),
        (-92, 194, 64, 5, 6, 12, 0.33),
        # Lower bridge gully banks (L2)
        (95, 164, 47, 7, 4, 8, 0.29),
        (110, 165, 48, 8, 4, 9, -0.27),
        (85, 160, 46, 6, 4, 8, 0.27),
    ]
    for k, (sc, dc, h, w, r, drop, dip) in enumerate(preserved_sites):
        for j in range(18):
            t = (j % 9) / 9.0
            x = sc + w * rng.uniform(-0.80, 0.80)
            y = dc - r * t + rng.uniform(-0.7, 0.7)
            hz = h + dip * (x - sc) * 0.6 - drop * t * 0.62 + rng.uniform(-0.5, 0.5)
            size = 1.0 if j < 9 else 0.52
            a = w * rng.uniform(0.24, 0.54) * size
            c = r * rng.uniform(0.34, 0.72) * size
            if j >= 9:
                y -= 1.3
                hz -= 0.8
            phase = rng.uniform(-0.28, 0.28)
            angles = np.arange(10) * np.pi / 5 + phase
            outline = np.column_stack((np.cos(angles) * a, np.sin(angles) * c))
            outline *= rng.uniform(0.75, 1.17, (10, 1))
            outline[:, 1] += rng.uniform(-0.40, 0.40) * outline[:, 0]
            thickness = rng.uniform(0.55, 1.40) * size
            if (sc, dc) in ((95, 164), (110, 165), (85, 160)):
                hz -= {(95, 164): 6.2, (110, 165): 1.7, (85, 160): 6.8}[sc, dc]

            def ring(scale, toe, height):
                pts = outline * scale * rng.uniform(0.90, 1.10, (10, 1))
                pts[:, 0] -= toe * dip
                pts[:, 1] -= 0.52 * toe
                return [(*xy(x + u, y + v), height + dip * u + 0.28 * v) for u, v in pts]

            b.loft_chain(
                f"RockCrag_Bed{k}_{j}",
                [
                    ring(1.16, 1.4 * size, min(hz - 14.0, 36.0)),
                    ring(1.13, 1.2 * size, hz - 4.2 * size),
                    ring(1.06, 0.52 * size, hz - 1.35 * thickness),
                    ring(0.94, 0.62 * size, hz - 0.74 * thickness),
                    ring(0.76, 0.12 * size, hz - 0.22 * thickness),
                    ring(0.45, 0.0, hz),
                ],
                MAT_CRAG if j % 4 else MAT_ROCK,
                "Terrain",
            )

    _enclosure_ledges(b, z)
    _terrace_outcrops(b, z)


def _outcrops(b, s, d, z):
    """Shallow split ledges bedded into the local grade on the T3 terrace benches."""
    rng = np.random.default_rng(38211)
    centres = [
        (43, 185),
        (48, 179),
        (53, 178),
        (58, 181),
        (63, 179),
        (68, 180),
        (73, 182),
        (79, 183),
        (85, 186),
        (90, 190),
        (64, 192),
        (75, 194),
        (85, 197),
        (45, 172),
        (54, 173),
        (78, 176),
        (86, 179),
        (17, 190),
        (20, 192),
    ]
    for i, (x, y) in enumerate(centres):
        for j in range(10):
            u, v = np.rint(rng.normal((x, y), (1.85, 1.25))).astype(int)
            if not _clear_of_stairs(u, v, margin_upper=4.8, margin_east=4.4):
                continue
            if 60 < u < 75 and 169 < v < 176:
                continue
            row, col = np.clip(v - 82, 0, z.shape[0] - 1), np.clip(
                u + 150, 0, z.shape[1] - 1
            )
            a, c, h = s[row, col], d[row, col], z[row, col]
            angles = np.arange(7) * (2 * np.pi / 7) + rng.uniform(-0.3, 0.3)
            shape = np.column_stack((np.cos(angles), np.sin(angles)))
            shape *= rng.uniform(0.74, 1.19, (7, 1)) * rng.uniform(
                (0.55, 0.42), (1.95, 1.15)
            )
            tilt = rng.uniform(-0.32, 0.28)

            def rim(scale, offset, height):
                return [
                    (*xy(a + p, c + q + offset), height + p * tilt + 0.22 * q)
                    for p, q in shape * scale
                ]

            top = h + rng.uniform(0.08, 0.62)
            b.loft_chain(
                f"RockCrag_Apron{i}_{j}",
                [
                    rim(1.12, 0.9, h - 3.2),
                    rim(1.04, -0.12, top - 0.52),
                    rim(0.92, -0.20, top - 0.18),
                    rim(0.68, 0.0, top),
                ],
                MAT_CRAG,
                "Terrain",
            )


def _east_promontory(b):
    """Natural rocky cliff promontory and fractured outcrops under the moved east wing.

    Extends the south-east cliff slope (TER_MainCliffCampus) organically beneath
    STR_EastConicalTower (72.63, -21.82), STR_EastGothicWing (86.80, -21.82) and
    STR_EastSpireTower (98.82, -21.82) up to Z~47..50.5 m so the fitted battered
    masonry plinths and buttresses seat directly into bedrock instead of dropping
    32 m to the valley floor.
    """
    try:
        from greybox import promoted_layout as pl
    except ImportError:
        from src.greybox import promoted_layout as pl

    rng = np.random.default_rng(77101)
    xs = np.linspace(62.0, 118.0, 29)
    ys = np.linspace(-38.0, 6.0, 23)
    gx, gy = np.meshgrid(xs, ys)
    z, _ = pl.eval_east_promontory_z(gx, gy)
    b.grid_solid("RockCrag_EastPromontory", np.dstack((gx, gy, z)), base_z=-6.0, mat=MAT_ROCK, group="Terrain")

    # Fractured inclined rock outcrops bedding into the south & east plinth toes
    outcrop_sites = [
        # Around EastConicalTower (72.6, -21.8)
        (69.5, -24.5, 48.0, 4.4, 3.8, -0.28),
        (72.5, -26.5, 47.2, 4.8, 4.0, -0.22),
        (76.0, -26.8, 47.6, 4.6, 3.8, -0.15),
        # Along EastGothicWing south cliff toe
        (80.5, -27.2, 47.0, 5.4, 4.2, -0.18),
        (86.2, -28.0, 46.6, 5.6, 4.4, -0.12),
        (91.8, -28.6, 46.4, 5.4, 4.2, 0.16),
        # Around EastSpireTower (98.8, -21.8) & east cliff drop
        (97.5, -27.2, 47.2, 5.0, 4.0, 0.24),
        (102.5, -24.0, 47.8, 5.0, 4.2, 0.32),
        (103.5, -19.0, 48.2, 4.8, 4.0, 0.28),
        (99.5, -15.0, 49.0, 4.6, 3.8, 0.18),
        # Along east flank of stepped connecting gallery
        (84.5, -11.5, 51.6, 4.4, 4.0, 0.25),
        (86.0, -4.5, 54.8, 4.6, 4.0, 0.22),
        (87.2, 2.0, 57.4, 4.4, 3.8, 0.18),
        # Lower cliff ledges beneath the south face flaring naturally into the lower slope
        (74.0, -30.5, 39.2, 6.2, 4.8, -0.20),
        (83.5, -31.8, 38.5, 6.6, 5.0, -0.14),
        (93.5, -31.5, 39.0, 6.4, 4.8, 0.22),
        (104.5, -27.5, 40.2, 5.8, 4.8, 0.30),
    ]
    for i, (cx, cy, top_z, rx, ry, dip) in enumerate(outcrop_sites):
        for j in range(3):
            ox = cx + rng.uniform(-1.6, 1.6)
            oy = cy + rng.uniform(-1.4, 1.4)
            hz = top_z + rng.uniform(-1.4, 0.8) - 1.3 * j
            a_rad = rx * rng.uniform(0.58, 0.96)
            b_rad = ry * rng.uniform(0.58, 0.96)
            ang = np.arange(8) * (2.0 * np.pi / 8.0) + rng.uniform(0, 0.4)
            shape = np.column_stack((np.cos(ang) * a_rad, np.sin(ang) * b_rad))
            shape *= rng.uniform(0.76, 1.18, (8, 1))

            def ring(sc, dy_off, dz):
                pts = shape * sc
                return [
                    (float(ox + px), float(oy + py + dy_off), float(hz + dz + dip * px + 0.16 * py))
                    for px, py in pts
                ]

            b.loft_chain(
                f"RockCrag_EastPromBed{i}_{j}",
                [
                    ring(1.42, -2.0, -12.5),
                    ring(1.22, -0.95, -4.6),
                    ring(0.98, -0.22, -1.2),
                    ring(0.66, 0.0, 0.0),
                ],
                MAT_CRAG if j % 2 else MAT_ROCK,
                "Terrain",
            )


def rock_hill(b):
    """The accepted continuous terrain grid, shared with the collision layout."""
    s, d = np.meshgrid(
        np.arange(-150, 149, dtype=float), np.arange(82, 291, dtype=float)
    )
    rng = np.random.default_rng(438)
    for axis in (s, d):
        axis += rng.uniform(-0.18, 0.18, s.shape) * ease((219 - d) / 8)
    z = field(s, d)
    plane = A.origin[:2] + np.stack((s, d), axis=-1) @ FRAME
    b.grid_solid("RockHill", np.dstack((plane, z)), base_z=-9)
    return s, d, z


def build(b):
    terrain._court_and_landing(b, "refined", landing_start=210.45)
    steps.build(b)
    banks.build(b)
    curtain.build(b)
    s, d, z = rock_hill(b)
    ledges(b, s, d, z)
    _outcrops(b, s, d, z)
    _dry_banks(b, s, d, z)
    _east_promontory(b)
    terraces.build(b)
    landing.build(b)
    _ravine(b, s, d, z)


def _ravine(b, s, d, z):
    """Irregular crushed bedrock beds, small catch shelves, dark cleft throat
    between distinct road & drum spurs, and plausible-catch angular talus (R1/R2)."""
    rng = np.random.default_rng(14201)
    fracture = np.random.default_rng(4150)
    road_xy = ROAD_CENTRELINE[:, :2]
    road_z = ROAD_CENTRELINE[:, 2]

    def road_cap(x, y, pad=0.0):
        dist = np.linalg.norm(road_xy - [x, y], axis=1)
        idx = int(dist.argmin())
        if dist[idx] < 5.4 + pad:
            return float(road_z[idx] - 0.55)
        return None

    def crushed_block(name, x, y, h, width, run, thickness, dip, rake, mat, steps_n=2):
        """Chunky angular bedrock block with buried heel extending into RockHill
        (+D) so Rear B shows solid 3D thickness and zero floating undersides."""
        n_pts = 8
        angles = np.arange(n_pts) * (2.0 * np.pi / n_pts) + fracture.uniform(-0.22, 0.22)
        radii = fracture.uniform(0.74, 1.16, (n_pts, 1))
        # Asymmetric faceted silhouette (breaks mechanical octagonal regularity)
        shape = np.column_stack((np.cos(angles) * width, np.sin(angles) * run)) * radii
        shape[:, 1] += rake * shape[:, 0]

        def rim(scale, dz, d_shift, s_shift=0.0, outline=shape):
            return [
                (
                    *xy(x + u + s_shift, y + v + d_shift),
                    h + dip * u + 0.19 * v + dz,
                )
                for u, v in outline * scale
            ]

        bury = max(3.6, thickness * 1.45)
        heel_d = max(1.8, run * 0.85)
        cap = rng.uniform(0.58, 0.82)
        if steps_n >= 3:
            # 2-to-3 chunky irregular rock ledges (replaces 8-slice card decks)
            mid_frac = fracture.uniform(0.42, 0.62)
            edge_mid = shape * fracture.uniform(0.84, 1.14, (n_pts, 1))
            edge_top = shape * fracture.uniform(0.76, 1.08, (n_pts, 1))
            s_off = fracture.uniform(-0.16, 0.16) * width
            rings = [
                rim(1.22, -bury, heel_d, 0.0),
                rim(1.12, -thickness, 0.35 * heel_d, 0.0),
                rim(1.04, -thickness * mid_frac - 0.25, -0.10 * run, s_off * 0.5, edge_mid),
                rim(0.92, -thickness * mid_frac, 0.12 * run, s_off * 0.5, edge_mid),
                rim(0.95, -0.22 * thickness, -0.06 * run, s_off, edge_top),
                rim(cap, 0.0, 0.08 * run, s_off, edge_top),
            ]
        elif steps_n == 2:
            edge_top = shape * fracture.uniform(0.82, 1.12, (n_pts, 1))
            rings = [
                rim(1.20, -bury, heel_d),
                rim(1.08, -thickness * 0.85, 0.22 * heel_d),
                rim(0.98, -thickness * 0.26, -0.10 * run, 0.0, edge_top),
                rim(cap, 0.0, 0.05 * run, 0.0, edge_top),
            ]
        else:
            # Angular talus / catch boulder embedded >= 0.35 m into steepest gully walls
            base_drop = max(thickness * 1.65, 0.55)
            rings = [
                rim(0.92, -base_drop, 0.24 * run),
                rim(1.04, -thickness * 0.48, -0.06 * run),
                rim(0.94, -thickness * 0.14, -0.04 * run),
                rim(cap, 0.0, 0.0),
            ]
        b.loft_chain(name, rings, mat, "Terrain")

    def place_group(tag, specs, steps_n, mat_ratio=4):
        for i, (sc, dc, w_tot, run_base, dip_base, thick_base, courses, z_off) in enumerate(specs):
            for j in range(courses):
                # Split each course into 2 or 3 staggered irregular blocks along strike
                n_seg = int(rng.choice([2, 2, 3])) if w_tot >= 4.5 else 2
                cuts = np.sort(rng.uniform(-0.72, 0.72, n_seg - 1))
                bounds = np.r_[-1.0, cuts, 1.0]
                for k, (a, c) in enumerate(zip(bounds, bounds[1:])):
                    u_mid = w_tot * 0.5 * (a + c)
                    seg_w = max(1.1, w_tot * 0.5 * (c - a) * rng.uniform(0.84, 1.12))
                    bx = sc + u_mid + rng.uniform(-0.45, 0.45)
                    by = dc - 2.6 * j + rng.uniform(-0.85, 0.85)
                    # Keep the deep central dark throat open & continuous
                    chan = -41.0 - 0.14 * (by - 130.0) - 1.35 * np.sin((by - 130.0) / 6.0)
                    if abs(bx - chan) < 2.35 and 112.0 < by < 166.0:
                        continue
                    seg_run = run_base * rng.uniform(0.75, 1.25)
                    seg_thick = thick_base * rng.uniform(0.78, 1.25)
                    seg_dip = dip_base + rng.uniform(-0.14, 0.14)
                    h_ground = _sample_z(bx, by, z)
                    bh = h_ground + z_off + rng.uniform(0.20, 1.35) - 0.25 * j
                    rc = road_cap(bx, by, pad=1.25 * (seg_w + seg_run))
                    if rc is not None:
                        bh = min(bh, rc - abs(seg_dip) * seg_w * 1.18 - 0.24 * seg_run)
                    crushed_block(
                        f"RockCrag_{tag}{i}_{j}_{k}",
                        bx,
                        by,
                        bh,
                        seg_w,
                        seg_run,
                        seg_thick,
                        seg_dip,
                        rng.uniform(-0.36, 0.36),
                        MAT_ROCK if (j + k) % mat_ratio == 0 else MAT_CRAG,
                        steps_n=steps_n,
                    )

    # Group 1: Road lip & upper verge bedrock shelves tracing (1280,2190) -> (-58.4,148)
    # and extending along the approach road outer shoulder & bend (preserving W8 contacts).
    place_group(
        "Lip",
        [
            (-96, 144, 6.0, 2.8, -0.22, 2.6, 2, 0.4),
            (-86, 138, 6.2, 2.9, -0.18, 2.8, 2, 0.4),
            (-76, 136, 5.8, 2.8, -0.14, 2.8, 2, 0.5),
            (-67, 139, 5.4, 2.7, -0.08, 2.6, 2, 0.5),
            (-59, 145, 5.2, 2.8, 0.12, 2.7, 2, 0.6),
            (-54, 151, 4.8, 2.7, 0.15, 2.6, 2, 0.5),
            (-56, 160, 4.6, 2.8, -0.24, 2.8, 2, 0.5),
            (-61, 171, 5.0, 3.0, -0.26, 2.9, 2, 0.5),
            (-68, 183, 5.2, 3.0, -0.22, 2.8, 2, 0.4),
        ],
        steps_n=2,
        mat_ratio=3,
    )

    # Group 2: Crushed road-spur crag beds tracing (1000,2680 -> -61.7,134) and crossing
    # both left (S=-96..-75) & bottom (D=104..115) Rear A frame edges organically.
    place_group(
        "Fault",
        [
            # Far-left crag beds crossing left & bottom frame edges
            (-102, 134, 6.5, 3.2, -0.52, 3.4, 3, 0.8),
            (-93, 126, 6.8, 3.4, -0.60, 3.6, 3, 0.9),
            (-85, 118, 6.4, 3.3, -0.66, 3.5, 3, 0.9),
            (-78, 110, 6.2, 3.2, -0.58, 3.2, 2, 0.8),
            # Central crushed road-crag ribs around (1000,2680)
            (-74, 127, 6.0, 3.1, -0.68, 3.6, 3, 0.9),
            (-66, 124, 5.8, 3.0, -0.78, 3.8, 3, 1.0),
            (-61, 132, 5.5, 3.0, -0.72, 3.6, 3, 0.9),
            (-57, 116, 5.6, 3.1, -0.64, 3.4, 3, 0.8),
            (-53, 125, 5.0, 2.9, -0.80, 3.6, 3, 0.9),
            (-50, 135, 4.6, 2.8, -0.76, 3.4, 2, 0.8),
            (-53, 144, 4.4, 2.8, -0.56, 3.2, 2, 0.7),
            # Bottom-edge continuation below road crag (crossing v=3256 naturally)
            (-66, 108, 6.0, 3.2, -0.55, 3.0, 2, 0.7),
            (-56, 108, 5.5, 3.0, -0.62, 2.9, 2, 0.7),
        ],
        steps_n=3,
        mat_ratio=4,
    )

    # Group 2b: Smaller horizontal / gently-opposing catch shelves breaking up the
    # steep road-spur diagonal ribs (prevents monotonous V-plates).
    place_group(
        "Shelf",
        [
            (-86, 128, 4.4, 2.6, 0.14, 2.0, 1, 0.9),
            (-71, 122, 4.2, 2.5, 0.18, 2.1, 1, 0.9),
            (-62, 129, 3.8, 2.4, 0.12, 2.0, 1, 0.8),
            (-55, 132, 3.8, 2.4, 0.16, 2.0, 1, 0.9),
            (-51, 139, 3.4, 2.3, 0.10, 1.9, 1, 0.8),
            (-65, 115, 4.0, 2.5, 0.08, 1.9, 1, 0.7),
        ],
        steps_n=2,
        mat_ratio=2,
    )

    # Group 3 & 4: Deep dark throat walls & separate drum spur (S=-41..-22, D=130..164)
    # Steep fractured beds facing the cleft, transitioning into broader lower-dip ledges
    # eastward to blend the approach crag scale into the opposite slope (R2).
    place_group(
        "DrumSpur",
        [
            # West/throat flank of drum spur (facing cleft across from road spur)
            (-47, 152, 3.6, 2.6, -0.68, 3.0, 2, 0.6),
            (-46, 138, 3.8, 2.6, -0.74, 3.1, 2, 0.6),
            (-36, 158, 3.8, 2.7, 0.54, 3.1, 2, 0.8),
            (-35, 148, 4.2, 2.8, 0.66, 3.3, 3, 0.9),
            (-34, 139, 4.0, 2.8, 0.62, 3.0, 2, 0.8),
            (-31, 144, 4.4, 2.9, 0.48, 2.9, 2, 0.8),
            # East shoulder of drum spur blending scale toward gable outcrop & meadow
            (-27, 152, 4.8, 3.0, 0.30, 2.5, 2, 0.7),
            (-24, 142, 4.6, 2.9, 0.24, 2.3, 2, 0.6),
            (-22, 134, 4.4, 2.8, 0.18, 2.0, 1, 0.5),
        ],
        steps_n=3,
        mat_ratio=3,
    )

    # Group 5: Smaller angular talus seated ONLY at four plausible catches
    # (gully throat toe, road-crag foot catch, drum-spur cleft toe, upper gully pocket).
    catches = [
        # (S, D, spread_s, spread_d, count)
        (-41.5, 122.0, 3.2, 5.5, 72),  # Gully throat toe catch (1700,2940)
        (-44.0, 142.0, 2.4, 4.8, 48),  # Upper gully throat pocket
        (-61.0, 113.0, 5.8, 3.8, 64),  # Road-crag foot catch shelf
        (-30.5, 131.0, 3.6, 3.2, 56),  # Drum-spur toe catch
    ]
    for i, (cx, cy, sx, sy, count) in enumerate(catches):
        for j in range(count):
            u = cx + rng.normal(0.0, sx)
            v = cy + rng.normal(0.0, sy)
            if v < 94.0 or v > 164.0 or u < -95.0 or u > -20.0:
                continue
            h_ground = _sample_z(u, v, z)
            size = rng.uniform(0.32, 1.15) if j < count // 5 else rng.uniform(0.14, 0.46)
            depth = size * fracture.uniform(0.55, 1.05)
            crushed_block(
                f"RockCrag_Talus{i}_{j}",
                u,
                v,
                h_ground + depth * rng.uniform(0.35, 0.58),
                size,
                size * rng.uniform(0.52, 0.96),
                depth,
                rng.uniform(-0.55, 0.55),
                rng.uniform(-0.50, 0.50),
                MAT_ROCK if j % 4 == 0 else MAT_CRAG,
                steps_n=1,
            )
