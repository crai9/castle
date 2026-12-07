"""Back-project native above.png picks through CAM_REF_ABOVE to solve:
1. Multi-level terrace elevations (upper terrace, mid walk, planter, lower curtain walk)
2. Ray-constrained relocation of STR_NWConnectingWing with collision checks
3. Visibility of phantom E-W wall and south stubs in CAM_REF_BELOW
"""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / 'build/garden_pass/before'
SPEC = json.loads((ROOT / 'specs/masterplan.json').read_text())

M_above = np.array(json.loads((CACHE / 'above.json').read_text()))
M_below = np.array(json.loads((CACHE / 'below.json').read_text()))
cams = json.loads((CACHE / 'cameras.json').read_text())
cam_above_pos = np.array(cams['above']['world'])[:3, 3]
cam_below_pos = np.array(cams['below']['world'])[:3, 3]

W_a, H_a = 4280, 2148
W_b, H_b = 1683, 935


def project(pts, M, W, H):
    pts = np.atleast_2d(pts)
    clip = pts @ M[:, :3].T + M[:, 3]
    u = (clip[:, 0] / clip[:, 3] + 1.0) * (W / 2.0)
    v = (1.0 - clip[:, 1] / clip[:, 3]) * (H / 2.0)
    return np.column_stack([u, v])


def ray_from_pixel(u, v, M, cam_pos, W, H):
    ndc_x = (u + 0.5) / (W / 2.0) - 1.0
    ndc_y = 1.0 - (v + 0.5) / (H / 2.0)
    axes = M[[0, 1, 3]]
    p1 = np.linalg.solve(axes[:, :3], 10.0 * np.array([ndc_x, ndc_y, 1.0]) - axes[:, 3])
    p2 = np.linalg.solve(axes[:, :3], 50.0 * np.array([ndc_x, ndc_y, 1.0]) - axes[:, 3])
    d = p2 - p1
    if np.dot(d, p1 - cam_pos) < 0:
        d = -d
    d = d / np.linalg.norm(d)
    return cam_pos, d


def intersect_plane_z(u, v, z_val):
    o, d = ray_from_pixel(u, v, M_above, cam_above_pos, W_a, H_a)
    t = (z_val - o[2]) / d[2]
    return o + t * d


def intersect_plane_x(u, v, x_val):
    o, d = ray_from_pixel(u, v, M_above, cam_above_pos, W_a, H_a)
    t = (x_val - o[0]) / d[0]
    return o + t * d


def solve_vertical_span(u_top, v_top, u_bot, v_bot, z_top=None, z_bot=None):
    """Given top and bottom pixels of a vertical wall edge, and one known Z,
    solve the other Z by intersecting the second ray with the vertical line (x, y)."""
    if z_top is not None:
        pt_top = intersect_plane_z(u_top, v_top, z_top)
        o, d = ray_from_pixel(u_bot, v_bot, M_above, cam_above_pos, W_a, H_a)
        # Closest t along ray to vertical line x=pt_top[0], y=pt_top[1]
        dx, dy = d[0], d[1]
        t = ((pt_top[0] - o[0]) * dx + (pt_top[1] - o[1]) * dy) / (dx * dx + dy * dy)
        pt_bot = o + t * d
        return pt_top, pt_bot, float(pt_top[2] - pt_bot[2])
    else:
        pt_bot = intersect_plane_z(u_bot, v_bot, z_bot)
        o, d = ray_from_pixel(u_top, v_top, M_above, cam_above_pos, W_a, H_a)
        dx, dy = d[0], d[1]
        t = ((pt_bot[0] - o[0]) * dx + (pt_bot[1] - o[1]) * dy) / (dx * dx + dy * dy)
        pt_top = o + t * d
        return pt_top, pt_bot, float(pt_top[2] - pt_bot[2])


print("=== 1. NEIGHBOR STRUCTURE BOUNDS (for collision safety) ===")
for z in SPEC['zones']:
    for s in z['structures']:
        if s['id'] in ('STR_GreatHall', 'STR_NorthRoundTurret', 'STR_MachicolatedKeep',
                       'STR_SkylitCorridor', 'STR_HollowRoundTurret', 'STR_NWConnectingWing', 'STR_FormalGardens'):
            print(f"  {s['id']:24s}: bounds={s.get('blender_bounds_xyz')}")

print("\n=== 2. TERRACE ELEVATION SOLVE FROM VERTICAL WALL SPANS ===")
# Anchor 1: Great Hall west plaza is at Z = 64.0m (verified Hall floor = 64.0m).
# Check where Hall NW turret base / west plaza projects in above.png:
for pt_name, xyz in [
    ("Hall SW plaza (-60, 12, 64)", [-60, 12, 64.0]),
    ("Hall NW corner (-57, 29, 64)", [-57, 29, 64.0]),
    ("Hollow turret rim (-63.8, 30.7, 71.0)", [-63.8, 30.7, 71.0]),
    ("Hollow turret walkway (-63.8, 30.7, 68.7)", [-63.8, 30.7, 68.7]),
    ("West parapet top (-65.7, 52.0, 70.25)", [-65.7, 52.0, 70.25]),
    ("Old front_walk_z (-49.93, 52.84, 65.4)", [-49.93, 52.84, 65.4]),
    ("Old rear wall foot (-34.6, 84.65, 64.0)", [-34.6, 84.65, 64.0]),
    ("Old rear wall top (-34.6, 84.65, 66.4)", [-34.6, 84.65, 66.4]),
]:
    uv = project(xyz, M_above, W_a, H_a)[0]
    print(f"  {pt_name:44s} -> above px ({uv[0]:.1f}, {uv[1]:.1f})")

# Now solve vertical wall spans!
# A. West parapet inner wall: top is at Z = 70.25 (locked west_parapet_z).
#    In above.png, west parapet inner top edge at u=250 is y=1815; inner foot meeting lower walk is at (250, 1730)?
#    Wait: look at grid_lower_terrace_hedge.png:
#    West parapet inner walkway floor is at y~1870 (behind outer parapet y~1925),
#    and the INNER wall (the garden-side parapet of the curtain walk) has top at (0, 1738) -> (464, 1880),
#    and its garden-side (north/east) face drops down? No, the curtain walk itself is at Z ~ 67.5-68.0,
#    and the lower garden walk at (350, 1730) is BELOW the inner parapet top (300, 1830).
# Let's check: from Hall NW corner (-57, 29, 64.0) which is at (1048, 1750)? Let's see what projects there!
print("\n-- Solving terrace levels anchored to Z_mid_walk and Z_upper_terrace --")
# Mid diagonal promenade meets the Hall west plaza around native (1040, 1390):
for z_try in (64.0, 64.5, 65.0, 65.4, 66.0, 66.5):
    p = intersect_plane_z(1040, 1390, z_try)
    p2 = intersect_plane_z(555, 1605, z_try)
    print(f"  If mid_walk Z={z_try:.1f}: Hall-side (1040,1390)={p.round(2)}, stair-head (555,1605)={p2.round(2)}")

# Front retaining wall vertical face at stair cheek: top=(485, 1572), foot=(470, 1660)
for z_top in (65.0, 65.4, 65.8, 66.2):
    pt_t, pt_b, h = solve_vertical_span(485, 1572, 470, 1660, z_top=z_top)
    print(f"  Front retaining wall (top Z={z_top:.1f}): top={pt_t.round(2)}, bot={pt_b.round(2)}, height={h:.2f}m -> lower_walk Z={pt_b[2]:.2f}m")

# L-planter retaining wall vertical face at corner (865, 1510) -> foot (865, 1575)
for z_top in (64.5, 65.0, 65.4):
    pt_t, pt_b, h = solve_vertical_span(865, 1510, 865, 1575, z_top=z_top)
    print(f"  L-planter NW wall (top Z={z_top:.1f}): top={pt_t.round(2)}, bot={pt_b.round(2)}, height={h:.2f}m -> sunken_court Z={pt_b[2]:.2f}m")

# Rear garden wall vertical face at (405, 1065) -> foot (405, 1152)
for z_bot in (64.5, 65.0, 65.4, 66.0):
    pt_t, pt_b, h = solve_vertical_span(405, 1065, 405, 1152, z_bot=z_bot)
    print(f"  Rear wall (foot Z={z_bot:.1f}): top={pt_t.round(2)}, bot={pt_b.round(2)}, height={h:.2f}m -> top Z={pt_t[2]:.2f}m")

# Garden side wall vertical face at corner (865, 1185) -> foot (865, 1230)
for z_bot in (65.0, 65.4, 66.0):
    pt_t, pt_b, h = solve_vertical_span(865, 1185, 865, 1230, z_bot=z_bot)
    print(f"  Garden side wall (foot Z={z_bot:.1f}): top={pt_t.round(2)}, bot={pt_b.round(2)}, height={h:.2f}m -> top Z={pt_t[2]:.2f}m")

print("\n=== 3. RAY-CONSTRAINED RELOCATION OF STR_NWConnectingWing ===")
# Current wing in world space (campus_massing.py L1550-1564):
# Local box X in [-58, -44] + nw.location.x (= -33 + 51 = +18) => World X in [-40, -26]
# Main body: X in [-40, -26], Y in [53.5, 62.5], Z in [64, 80.9], gable peak Z=84.15 (ridge_axis=Y, so ridge along X=-33? Wait: ridge_axis='Y' means ridge runs along Y at X=-33)
# Apron: X in [-40, -36.5], Y in [43.4, 54.0], Z in [64, 79.25], merlons to 80.35
# Let's cast rays through the plate_traces.json points for STR_NWConnectingWing!
traces = json.loads((ROOT / 'specs/phase1/plate_traces.json').read_text())['above']['features']
nw_traces = {t['feature']: t['points'] for t in traces if t['structure'] == 'STR_NWConnectingWing'}
for fname, pts in nw_traces.items():
    print(f"\n  Trace '{fname}': {pts}")
    for x_plane in (-26.0, -22.0, -20.0, -18.0):
        solved = [intersect_plane_x(u, v, x_plane).round(2).tolist() for u, v in pts]
        print(f"    at X={x_plane:5.1f}: {solved}")

# Also check slate lean-to rays at X=-24..-20
print("\n  Slate lean-to roof picks:")
for label, (u, v) in [("ridge_N", (770, 910)), ("ridge_S", (945, 965)), ("eave_N", (745, 948)), ("eave_S", (905, 1005))]:
    for x_plane in (-26.0, -24.0, -22.0):
        p = intersect_plane_x(u, v, x_plane)
        print(f"    {label} ({u},{v}) at X={x_plane:.1f}: {p.round(2).tolist()}")

print("\n=== 4. CHECK PHANTOM E-W WALL & SOUTH STUBS IN CAM_REF_BELOW ===")
# Phantom E-W wall in world space: X in [-64.5, -41.0], Y in [69.0, 70.6], Z in [59.4, 68.0]
# South stubs in world space:
#   stub 1: X in [-64.5, -55.0], Y in [32.5, 34.0], Z in [57.4, 66.0]
#   stub 2: X in [-47.0, -41.0], Y in [32.5, 34.0], Z in [57.4, 66.0]
below_vis = np.load(CACHE / 'below_visibility.npz')
g_before = dict(np.load(CACHE / 'scene.npz'))
fg_id = int(np.where(g_before['names'] == 'STR_FormalGardens')[0][0])
fg_below_pixels = int((below_vis['ids'] == fg_id).sum())
ys_fg, xs_fg = np.where(below_vis['ids'] == fg_id)
print(f"  STR_FormalGardens visible pixels in below.png: {fg_below_pixels}")
if fg_below_pixels > 0:
    print(f"    below.png bbox: x=[{xs_fg.min()}, {xs_fg.max()}], y=[{ys_fg.min()}, {ys_fg.max()}]")
for label, pts in [
    ("Phantom E-W wall top", [[-64.5, 69.8, 68.0], [-52.0, 69.8, 68.0], [-41.0, 69.8, 68.0]]),
    ("South stub 1 top", [[-64.5, 33.25, 66.0], [-55.0, 33.25, 66.0]]),
    ("South stub 2 top", [[-47.0, 33.25, 66.0], [-41.0, 33.25, 66.0]]),
    ("West parapet top", [[-63.75, 33.6, 70.25], [-67.65, 70.5, 70.25]]),
    ("Rear wall corner turret est", [[-44.0, 92.0, 70.0]]),
]:
    uv = project(pts, M_below, W_b, H_b)
    print(f"  {label:28s} -> below px: {np.round(uv, 1).tolist()}")
