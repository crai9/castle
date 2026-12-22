"""Shared metre-scale layout parameters promoted from reviewed rear studies into the greybox.

Zero bpy dependency at import time so host unit tests, greybox generators,
original campus study layers, and rear study builders all consume one source
of truth for footprints, centre lines, heights, clear widths, openings,
landings, and terrain contacts (paired with `hall_layout.py`, `rear_layout.py`,
`rear_approach_layout.py`, and `rear_high_layout.py`).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------
# Rear camera A horizontal metre frame (S increases right, D increases away)
# ---------------------------------------------------------------------------

def _load_rear_frame() -> tuple[np.ndarray, np.ndarray]:
    cams = json.loads((ROOT / "specs/rear/cameras.json").read_text())
    cam_a = cams["A"]
    origin = np.asarray(cam_a["origin"], dtype=float)
    a = math.radians(float(cam_a["bearing"]))
    c, s = math.cos(a), math.sin(a)
    # Matches src/rear/calibrate.py axes(bearing, pitch) projected onto horizontal XY
    frame = np.array([[-c, s], [-s, -c]], dtype=float)
    return origin[:2], frame


REAR_ORIGIN_XY, REAR_FRAME = _load_rear_frame()
REAR_ANGLE_DEG = float(np.degrees(np.arctan2(*REAR_FRAME[0, ::-1])))


def rear_xy(s: float, d: float) -> tuple[float, float]:
    """Convert rear-A plan metres (S, D) to world (X, Y)."""
    p = REAR_ORIGIN_XY + np.array([s, d], dtype=float) @ REAR_FRAME
    return float(p[0]), float(p[1])


def rear_sd(x: float, y: float) -> tuple[float, float]:
    """Convert world (X, Y) to rear-A plan metres (S, D)."""
    p = (np.array([x, y], dtype=float) - REAR_ORIGIN_XY) @ REAR_FRAME.T
    return float(p[0]), float(p[1])


def ease(t: np.ndarray | float) -> np.ndarray | float:
    t_c = np.clip(t, 0.0, 1.0)
    return t_c * t_c * (3.0 - 2.0 * t_c)


# ---------------------------------------------------------------------------
# Batch U1-U4: Upper bridge, flanking towers, landings, curtain & stair reserve
# ---------------------------------------------------------------------------

UPPER_DRUM = (7.20, 26.00)
UPPER_SHAFT = (40.93, 35.60)
UPPER_LENGTH = math.hypot(UPPER_SHAFT[0] - UPPER_DRUM[0], UPPER_SHAFT[1] - UPPER_DRUM[1])
UPPER_ANGLE = math.atan2(UPPER_SHAFT[1] - UPPER_DRUM[1], UPPER_SHAFT[0] - UPPER_DRUM[0])
UPPER_AXIS = (math.cos(UPPER_ANGLE), math.sin(UPPER_ANGLE))

UPPER_DECK_Z = 110.04
UPPER_WALK = (0.0, UPPER_LENGTH - 3.0)
UPPER_LEFT = 9.67
UPPER_RIGHT = UPPER_LENGTH - 7.72
UPPER_CLEAR_SPAN = UPPER_RIGHT - UPPER_LEFT  # 17.68 m
UPPER_SPRING_Z = 103.27
UPPER_CROWN_Z = 108.48
UPPER_COURSES = (76.0, 87.0, 96.0, 104.65, 112.80, 121.86, 130.95, 140.5)

ROUND_TOWER_R_IN = 3.05
ROUND_TOWER_R_OUT = 5.05
ROUND_TOWER_EAVE_Z = 115.6
ROUND_TOWER_PEAK_Z = 141.0
ROUND_TOWER_BARTIZANS = (
    # (cx, cy, radius, base_z, eave_z, peak_z)
    (13.50, 22.74, 1.49, 64.0, 116.0, 120.74),
    (17.96, 36.00, 3.60, 64.0, 106.0, 112.00),
)

TALL_TOWER_R = 7.77
TALL_TOWER_EAVE_Z = 145.0
TALL_TOWER_PEAK_Z = 148.1

UPPER_CURTAIN_Y = (33.6, 35.6)
UPPER_CURTAIN_X0 = 18.0
UPPER_CURTAIN_BAY_W = 3.4
UPPER_CURTAIN_BAYS = 5
UPPER_CURTAIN_Z0 = 83.5
UPPER_CURTAIN_STEP = 0.46
UPPER_CURTAIN_TURRETS = (
    # (x, y, eave_z, peak_z, radius)
    (22.61, 34.6, 87.72, 93.48, 0.99),
    (25.34, 34.6, 87.36, 91.35, 0.61),
)


def upper_point(u: float, v: float, z: float) -> tuple[float, float, float]:
    c, s = UPPER_AXIS
    return UPPER_DRUM[0] + c * u - s * v, UPPER_DRUM[1] + s * u + c * v, z


# ---------------------------------------------------------------------------
# Batch W5: Clock & Bell Tower crown (narrow octagonal roof, parapet & piers)
# ---------------------------------------------------------------------------

BELFRY_XY = (65.0, 16.0)
BELFRY_TABLE_Z = 118.60
BELFRY_EAVE_Z = 119.72
BELFRY_TIP_Z = 132.29
BELFRY_APEX_Z = BELFRY_TIP_Z - 1.14  # 131.15 m slate peak under lead finial
BELFRY_RADIUS = 3.24
BELFRY_CURB_RADIUS = 3.01
BELFRY_PARAPET_R = 4.39
BELFRY_PIERS = tuple((x, y) for x in (61.94, 68.06) for y in (12.42, 19.58))
BELFRY_PIER_CAP_W = 2.21
BELFRY_PIER_CAP_Z = (120.77, 120.96)
BELFRY_PINNACLE_PROFILE = (
    (120.96, 0.54),
    (121.62, 0.57),
    (122.24, 0.49),
    (123.82, 0.045),
    (124.02, 0.012),
)


# ---------------------------------------------------------------------------
# Batch W2-W3: East wing 1:1 layout, connecting gallery, tucked return & hills
# ---------------------------------------------------------------------------

EAST_CONICAL_XY = (72.63, -21.82)
EAST_WING_XY = (86.80, -21.82)
EAST_SPIRE_XY = (98.82, -21.82)
EAST_WING_YAW_DEG = -17.0
EAST_WING_YAW_RAD = math.radians(EAST_WING_YAW_DEG)

EAST_FOOTING_Z = 30.0
EAST_PLINTH_MID_Z = 47.40
EAST_FLOOR_Z = 53.13

EAST_CONICAL_R_BASE = 3.15
EAST_CONICAL_R_TOP = 2.39
EAST_CONICAL_R_EAVE = 2.60
EAST_CONICAL_EAVE_Z = 82.36
EAST_CONICAL_PEAK_Z = 88.45

EAST_WING_HALF_L = 10.56
EAST_WING_HALF_W = 5.68
EAST_WING_EAVE_Z = 73.88
EAST_WING_RIDGE_Z = 78.33

EAST_CROSS_U = -9.64
EAST_CROSS_HALF_U = 3.45
EAST_CROSS_HALF_V = 6.17
EAST_CROSS_EAVE_Z = 71.40
EAST_CROSS_PEAK_Z = 79.97

EAST_SPIRE_R_BASE = 3.70
EAST_SPIRE_R_TOP = 2.64
EAST_SPIRE_R_LANTERN = 2.28
EAST_SPIRE_R_SPIRE = 2.48
EAST_SPIRE_SHAFT_TOP_Z = 82.95
EAST_SPIRE_EAVE_Z = 88.10
EAST_SPIRE_PEAK_Z = 94.54

EAST_LINK_LOWER = {
    "pa": (77.60, -16.80),
    "pb": (81.40, 5.20),
    "width": 5.60,
    "z_foot": 40.0,
    "z_plinth": EAST_FLOOR_Z,
    "z_eave": 66.80,
    "z_ridge": 69.50,
}
EAST_LINK_UPPER = {
    "pa": (81.40, 4.20),
    "pb": (88.00, 32.00),
    "width": 6.40,
    "z_foot": 48.0,
    "z_plinth": 64.0,
    "z_eave": 73.60,
    "z_ridge": 76.80,
}

EAST_PLATEAU_MAX_X = 85.0
T5_PLATEAU_Z = 64.0
T5_PLATEAU_BOTTOM_Z = 58.0
T5_SUBSLAB_MAX_Z = 63.82  # 0.18 m below T5 slab top (matches T4 60.42 vs 60.60 m)
T5_PLATEAU_SLAB_BOXES = (
    (-64.0, -50.0, 6.5, 35.0),
    (-50.0, -10.5, 6.5, 66.0),
    (-28.52, -23.0, 2.0, 6.5),
    (-10.5, -2.0, 7.6, 66.0),
    (-2.0, EAST_PLATEAU_MAX_X, 7.0, 66.0),
)

EAST_RETURN_S = (-93.5, -86.1)
EAST_RETURN_MAIN_D = (229.1, 237.9)
EAST_RETURN_SOUTH_S = (-93.1, -86.7)
EAST_RETURN_SOUTH_D = (237.2, 246.2)
EAST_RETURN_BASE_Z = 52.0
EAST_RETURN_MAIN_EAVE_Z = 84.85
EAST_RETURN_MAIN_PEAK_Z = 88.20
EAST_RETURN_SOUTH_EAVE_Z = 77.38
EAST_RETURN_SOUTH_PEAK_Z = 80.45

# Relocated eastern-slope Cluster C05 positions clear of the stepped gallery
EAST_C05_RELOCATED_XY = (
    (95.50, -2.50),
    (102.00, 23.00),
    (109.50, 9.50),
    (101.00, 0.50),
    (107.00, 1.50),
)


def eval_east_promontory_z(gx: np.ndarray, gy: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (promontory_z, blend_env) for the south bedrock promontory under the east wing."""
    ca, sa = math.cos(EAST_WING_YAW_RAD), math.sin(EAST_WING_YAW_RAD)
    dx = gx - EAST_WING_XY[0]
    dy = gy - EAST_WING_XY[1]
    u = dx * ca + dy * sa
    v = -dx * sa + dy * ca
    du = np.maximum(0.0, np.maximum(-15.5 - u, u - 14.5))
    dv = np.maximum(0.0, np.maximum(-6.8 - v, v - 6.8))
    dist_wing = np.hypot(du, dv)

    t_link = np.clip(((gx - 77.4) * 3.8 + (gy + 15.8) * 20.3) / (3.8**2 + 20.3**2), 0.0, 1.0)
    dist_link = np.hypot(gx - (77.4 + 3.8 * t_link), gy - (-15.8 + 20.3 * t_link))
    link_z = 49.5 + 11.5 * t_link - np.maximum(0.0, dist_link - 4.2) * 1.45

    rough = (
        1.15 * np.sin(0.24 * gx + 0.19 * gy)
        + 0.72 * np.cos(0.41 * gx - 0.33 * gy + 0.9)
        + 0.38 * np.sin(0.73 * gx + 0.58 * gy)
    )
    wing_z = (
        49.2
        - 1.35 * np.maximum(0.0, dist_wing - 1.5) ** 1.15
        - 0.38 * np.maximum(0.0, -25.0 - gy) * 1.4
        + rough
    )
    env = (
        ease((gx - 62.0) / 8.0)
        * ease((112.0 - gx) / 10.0)
        * ease((gy + 38.0) / 8.0)
        * ease((4.0 - gy) / 10.0)
    )
    sub_z = 16.0 - 1.2 * np.maximum(0.0, -24.0 - gy)
    z = sub_z + env * np.maximum(0.0, np.maximum(wing_z, link_z) - sub_z)
    z = np.minimum(z, np.where(gy < -6.0, 51.4, 60.5))
    return z, env


def eval_east_hillside_shoulder_z(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (shoulder_z, east_mask) for the receding eastern hillside beyond X=85."""
    east_mask = (
        ease((x - 84.0) / 8.0)
        * ease((146.0 - x) / 14.0)
        * ease((y + 12.0) / 14.0)
        * ease((54.0 - y) / 10.0)
    )
    undul = (
        1.45 * np.sin(0.11 * x + 0.08 * y)
        + 0.95 * np.cos(0.19 * x - 0.14 * y + 0.7)
        + 0.45 * np.sin(0.37 * x + 0.29 * y)
    )
    shoulder_z = (
        65.8
        - 0.34 * np.maximum(0.0, x - 91.0)
        - 0.22 * np.maximum(0.0, 32.0 - y)
        - 0.35 * np.maximum(0.0, y - 40.0)
        + undul
    )
    shoulder_z += 2.6 * np.exp(-((x - 95.0) / 9.0) ** 2 - ((y - 36.0) / 9.0) ** 2)
    return shoulder_z, east_mask


# ---------------------------------------------------------------------------
# Batch L1-L3: Independent castle landing, lower open span & hillside steps
# ---------------------------------------------------------------------------

LOWER_DECK_Z = 48.90
LOWER_DEPTH = 172.5
LOWER_CENTRE = 96.5
LOWER_HALF_SPAN = 7.0
LOWER_SPRING_Z = 44.15
LOWER_RISE_Z = 3.35
LOWER_FOOT_SD = np.array([60.4, 152.0], dtype=float)
LOWER_BEND_SD = np.array([84.0, LOWER_DEPTH], dtype=float)
LOWER_END_SD = np.array([110.0, LOWER_DEPTH], dtype=float)
LOWER_RUN = float(np.linalg.norm(LOWER_BEND_SD - LOWER_FOOT_SD))
LOWER_UP = (LOWER_BEND_SD - LOWER_FOOT_SD) / LOWER_RUN
LOWER_LEFT = np.array([-LOWER_UP[1], LOWER_UP[0]], dtype=float)
LOWER_MITRE = np.array([-LOWER_UP[1] / (1.0 + LOWER_UP[0]), 1.0], dtype=float)
LOWER_BOTTOM_Z = 46.50
LOWER_GRADE = (LOWER_DECK_Z - LOWER_BOTTOM_Z) / (LOWER_RUN - 2.0)

HILL_HEAD_SD = np.array([110.2, 192.0], dtype=float)
_hill_down = np.array([0.138, -0.99043], dtype=float)
HILL_DOWN_SD = _hill_down / np.linalg.norm(_hill_down)
HILL_SIDE_SD = np.array([-HILL_DOWN_SD[1], HILL_DOWN_SD[0]], dtype=float)
HILL_TREAD = 0.48
HILL_RISER = 0.184
HILL_GROUPS = ((8, 1.95), (9, 2.05), (8, 3.3))

CASTLE_STAIR_WIDTH = 3.4
CASTLE_STAIR_TOP_Z = 64.0
CASTLE_STAIR_RISER = 0.18
CASTLE_STAIR_LANDING_M = 3.2
CASTLE_STAIR_UPPER_BEZIER = ((36.32, 208.9), (33.4, 206.65), (30.8, 204.4), (30.25, 200.8))
CASTLE_STAIR_LOWER_BEZIER = ((29.81, 197.92), (29.26, 194.32), (29.94, 191.36), (30.6, 188.5))

# ---------------------------------------------------------------------------
# Batch R3: Distant valley wedge sculpting (strictly outside below/above)
# ---------------------------------------------------------------------------

VALLEY_BELOW_ORIGIN_XY = (3.8805, -202.4307)
VALLEY_BELOW_LEFT_NORMAL = (-0.81579, -0.57834)


def eval_valley_wedge_z(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Lower TER_DistantValley's climbing right wedge outside below.png & above.png."""
    dist_outside_below = (
        (x - VALLEY_BELOW_ORIGIN_XY[0]) * VALLEY_BELOW_LEFT_NORMAL[0]
        + (y - VALLEY_BELOW_ORIGIN_XY[1]) * VALLEY_BELOW_LEFT_NORMAL[1]
    )
    mask = ease((-195.0 - x) / 32.0) * ease((dist_outside_below - 1.0) / 10.0)
    undul = 3.2 * np.sin(0.022 * x + 0.031 * y) + 2.0 * np.cos(0.041 * x - 0.027 * y + 0.8)
    valley_cap = (
        26.0
        + 10.0 * ease((y - 95.0) / 80.0)
        + 5.0 * ease((-370.0 - x) / 110.0)
        + undul
    )
    return np.where(z > valley_cap, z - mask * (z - valley_cap), z)


def valley_gully_weight(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    pts = np.stack((x, y), axis=-1) - REAR_ORIGIN_XY
    s = pts[..., 0] * REAR_FRAME[0, 0] + pts[..., 1] * REAR_FRAME[0, 1]
    d = pts[..., 0] * REAR_FRAME[1, 0] + pts[..., 1] * REAR_FRAME[1, 1]
    distance = np.maximum.reduce([54.0 - s, s - 123.0, 110.0 - d, d - 188.0, np.zeros_like(s)])
    return ease(distance / 19.0)


def eval_valley_gully_z(x, y, z):
    """One historic gully cut, for rebuilding from older camera inputs."""
    return np.where(z > 28.0, 28.0 + (z - 28.0) * valley_gully_weight(x, y), z)


def eval_valley_mound_z(x, y, z):
    """Western wooded shoulder added in the original campus study."""
    mound = np.exp(-(((x + 305.0) / 75.0) ** 2) - ((y - 205.0) / 140.0) ** 2)
    return z + np.where((x < -165.0) & (z > -25.0), mound * (44.2 + 1.38 * np.sin(x * 0.19 + y * 0.12)), 0.0)


def eval_valley_layout_z(x, y, z):
    """Accepted relief: the compounded gully profile, shoulder and one R3 wedge.

    The accepted predecessor already included a gully cut before rear assembly.
    Express its final grade in one shared construction (the western mound does
    not intersect the gully). The rear pass must not sculpt this again.
    """
    weight = valley_gully_weight(x, y)
    z = np.where(z > 28.0, 28.0 + (z - 28.0) * weight**2, z)
    z = eval_valley_mound_z(x, y, z)
    return eval_valley_wedge_z(x, y, z)


def compute_hill_profile() -> tuple[tuple[float, float, float], ...]:
    """Return (start_m, end_m, elevation_z) for each tread and landing on the L1 hillside stair."""
    out = []
    a = 0.0
    h = LOWER_DECK_Z + sum(c for c, _ in HILL_GROUPS) * HILL_RISER
    out.append((a, 1.9, h))
    a = 1.9
    for count, landing in HILL_GROUPS:
        for _ in range(count):
            h -= HILL_RISER
            out.append((a, a + HILL_TREAD, h))
            a += HILL_TREAD
        out.append((a, a + landing, h))
        a += landing
    return tuple(out)


def compute_castle_stair_flight() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (edges_sd, sides_sd, heights_z) for the L1 independent curved castle stair."""
    def curve(pts_ctrl):
        t = np.linspace(0.0, 1.0, 401)[:, None]
        pts = np.column_stack(
            ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3)
        ) @ np.array(pts_ctrl, dtype=float)
        arc = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        q = np.linspace(0.0, arc[-1], 22)
        return np.column_stack([np.interp(q, arc, col) for col in pts.T])

    upper = curve(CASTLE_STAIR_UPPER_BEZIER)
    lower = curve(CASTLE_STAIR_LOWER_BEZIER)
    vec = np.diff(np.vstack((upper, lower)), axis=0)
    unit = vec / np.linalg.norm(vec, axis=1)[:, None]
    edges = np.vstack(
        (
            upper[0] - unit[0] * CASTLE_STAIR_LANDING_M,
            upper,
            lower,
            lower[-1] + unit[-1] * CASTLE_STAIR_LANDING_M,
        )
    )
    tangent = np.vstack((unit[0], unit[0], unit[1:] + unit[:-1], unit[-1], unit[-1]))
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    sides = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    heights = CASTLE_STAIR_TOP_Z - CASTLE_STAIR_RISER * np.r_[0, np.arange(1, 22), 21, np.arange(22, 43), 42]
    return edges, sides, heights


def lower_ramp_sdz(t: float) -> tuple[float, float, float]:
    p = LOWER_FOOT_SD + t * LOWER_UP
    return float(p[0]), float(p[1]), float(min(LOWER_DECK_Z, LOWER_BOTTOM_Z + LOWER_GRADE * t))


# Greybox-promoted rear layout shells retired by detailed rear build_shells() so
# rear assembly never duplicates P3_/P4_/P5_ geometry when built from the synced greybox.
PROMOTED_REAR_PROXIES = (
    "STR_EastWingReturn",
    "STR_RearCastleStair",
    "STR_RearLowerBridge",
    "STR_RearHillsideSteps",
    "STR_RearTerraces",
    "STR_RearEnclosure",
    "TER_RearCrossingBank",
)
