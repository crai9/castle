"""Register garden-above-crop.png against native above.png, compute local drift map,
and generate 50px native-pixel grids + before-baseline diagnostics."""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'src/verify'))

from compare_plates import measure_edges
from gate2 import snapshot

OUT = ROOT / 'renders/phase1/garden_pass'
OUT.mkdir(parents=True, exist_ok=True)
CACHE_BEFORE = ROOT / 'build/garden_pass/before'

above = Image.open(ROOT / 'reference/above.png').convert('RGB')
crop = Image.open(ROOT / 'reference/enhanced_crops/garden-above-crop.png').convert('RGB')
below = Image.open(ROOT / 'reference/below.png').convert('RGB')

W, H = above.size
cw, ch = crop.size
print(f"above.png: {W}x{H}, garden-above-crop.png: {cw}x{ch}")

a_gray = np.asarray(above.convert('L'), dtype=np.float32)
c_gray = np.asarray(crop.convert('L'), dtype=np.float32)


def sample_bilinear(img, xs, ys):
    h, w = img.shape
    x0 = np.floor(xs).astype(np.int32)
    y0 = np.floor(ys).astype(np.int32)
    dx = xs - x0
    dy = ys - y0
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    x0 = np.clip(x0, 0, w - 1)
    y0 = np.clip(y0, 0, h - 1)
    return (
        img[y0, x0] * (1 - dx) * (1 - dy)
        + img[y0, x1] * dx * (1 - dy)
        + img[y1, x0] * (1 - dx) * dy
        + img[y1, x1] * dx * dy
    )


gy, gx = np.mgrid[20:ch-20:4, 20:cw-20:4]
c_sub = c_gray[gy, gx]
c_norm = (c_sub - c_sub.mean()) / (c_sub.std() + 1e-6)


def ncc(x0, y0, sx, sy):
    xs = x0 + gx * sx
    ys = y0 + gy * sy
    a_sub = sample_bilinear(a_gray, xs, ys)
    a_norm = (a_sub - a_sub.mean()) / (a_sub.std() + 1e-6)
    return float(np.mean(a_norm * c_norm))


best = (-1.0, 10.0, 648.0, 1.1236, 1.1236)
for sx in np.linspace(1.10, 1.15, 11):
    for x0 in np.linspace(0, 30, 16):
        for y0 in np.linspace(630, 670, 21):
            r = ncc(x0, y0, sx, sx)
            if r > best[0]:
                best = (r, x0, y0, sx, sx)

for step_xy, step_s in [(1.0, 0.002), (0.25, 0.0005), (0.05, 0.0001)]:
    _, bx, by, bsx, bsy = best
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            for dsx in (-2, -1, 0, 1, 2):
                for dsy in (-2, -1, 0, 1, 2):
                    x0 = bx + dx * step_xy
                    y0 = by + dy * step_xy
                    sx = bsx + dsx * step_s
                    sy = bsy + dsy * step_s
                    r = ncc(x0, y0, sx, sy)
                    if r > best[0]:
                        best = (r, x0, y0, sx, sy)

r_global, x0, y0, sx, sy = best
print(f"Global registration: r={r_global:.5f}, x0={x0:.3f}, y0={y0:.3f}, sx={sx:.6f} (1/sx={1/sx:.6f}), sy={sy:.6f} (1/sy={1/sy:.6f})")
x1 = x0 + cw * sx
y1 = y0 + ch * sy
print(f"Native above.png window: x=[{x0:.1f}, {x1:.1f}], y=[{y0:.1f}, {y1:.1f}]")

bx0, by0 = max(0, int(np.floor(x0))), max(0, int(np.floor(y0)))
bx1, by1 = min(W, int(np.ceil(x1))), min(H, int(np.ceil(y1)))
nw, nh = bx1 - bx0, by1 - by0

yy, xx = np.mgrid[by0:by1, bx0:bx1]
c_u = (xx - x0) / sx
c_v = (yy - y0) / sy
crop_rgb = np.asarray(crop, dtype=np.float32)
warped_rgb = np.zeros((nh, nw, 3), dtype=np.float32)
for ch_i in range(3):
    warped_rgb[:, :, ch_i] = sample_bilinear(crop_rgb[:, :, ch_i], c_u, c_v)
warped_img = Image.fromarray(np.clip(warped_rgb, 0, 255).astype(np.uint8))
warped_img.save(OUT / 'registered_crop_native.png')

w_gray = np.asarray(warped_img.convert('L'), dtype=np.float32)
a_win = a_gray[by0:by1, bx0:bx1]

half = 32
search = 12
step = 80
drifts = []
for py in range(half + search, nh - half - search, step):
    for px in range(half + search, nw - half - search, step):
        patch_w = w_gray[py-half:py+half, px-half:px+half]
        std_w = patch_w.std()
        if std_w < 8.0:
            continue
        pw = (patch_w - patch_w.mean()) / std_w
        best_r = -2.0
        best_d = (0, 0)
        for dy in range(-search, search + 1, 2):
            for dx in range(-search, search + 1, 2):
                pa = a_win[py+dy-half:py+dy+half, px+dx-half:px+dx+half]
                s_a = pa.std()
                if s_a < 1e-3:
                    continue
                r = float(np.mean(pw * (pa - pa.mean()) / s_a))
                if r > best_r:
                    best_r = r
                    best_d = (dx, dy)
        cdx, cdy = best_d
        for dy in range(cdy - 1, cdy + 2):
            for dx in range(cdx - 1, cdx + 2):
                if abs(dx) > search or abs(dy) > search:
                    continue
                pa = a_win[py+dy-half:py+dy+half, px+dx-half:px+dx+half]
                s_a = pa.std()
                if s_a < 1e-3:
                    continue
                r = float(np.mean(pw * (pa - pa.mean()) / s_a))
                if r > best_r:
                    best_r = r
                    best_d = (dx, dy)
        mag = float(np.hypot(best_d[0], best_d[1]))
        drifts.append(dict(native_xy=[int(bx0 + px), int(by0 + py)], dx=best_d[0], dy=best_d[1], mag_px=round(mag, 2), r=round(best_r, 3)))

mags = np.array([d['mag_px'] for d in drifts])
good_drifts = [d for d in drifts if d['r'] >= 0.7]
good_mags = np.array([d['mag_px'] for d in good_drifts]) if good_drifts else mags
print(f"Local drift ({len(drifts)} patches, {len(good_drifts)} with r>=0.7):")
print(f"  All patches:  median={np.median(mags):.2f}px, p95={np.percentile(mags,95):.2f}px, max={mags.max():.2f}px")
print(f"  r>=0.7 only:  median={np.median(good_mags):.2f}px, p95={np.percentile(good_mags,95):.2f}px, max={good_mags.max():.2f}px")

drift_vis = above.crop((bx0, by0, bx1, by1)).copy()
d_arr = np.asarray(drift_vis, dtype=np.float32) * 0.65
diff = np.abs(a_win - w_gray)
d_arr[:, :, 0] = np.clip(d_arr[:, :, 0] + diff * 0.9, 0, 255)
drift_vis = Image.fromarray(d_arr.astype(np.uint8))
dr = ImageDraw.Draw(drift_vis)
for d in drifts:
    px, py = d['native_xy'][0] - bx0, d['native_xy'][1] - by0
    dx, dy = d['dx'], d['dy']
    mag = d['mag_px']
    col = '#00ff66' if mag <= 2.0 else ('#ffdd00' if mag <= 5.0 else '#ff3344')
    dr.ellipse((px-3, py-3, px+3, py+3), fill=col)
    if mag > 0:
        dr.line((px, py, px + dx*4, py + dy*4), fill=col, width=2)
dr.text((10, 10), f"Crop->above.png drift (r={r_global:.4f}, scale={sx:.4f}x{sy:.4f}, median={np.median(good_mags):.1f}px, p95={np.percentile(good_mags,95):.1f}px) | Arrows 4x | Green<=2px Yellow<=5px Red>5px",
        fill='white', stroke_width=2, stroke_fill='black')
drift_vis.save(OUT / 'crop_registration_drift.png')

reg_info = dict(
    above_size=[W, H],
    crop_size=[cw, ch],
    global_ncc=round(r_global, 5),
    x0=round(x0, 3), y0=round(y0, 3),
    sx=round(sx, 6), sy=round(sy, 6),
    native_bbox=[bx0, by0, bx1, by1],
    local_drift_summary=dict(
        total_patches=len(drifts),
        high_corr_patches=len(good_drifts),
        median_px=round(float(np.median(good_mags)), 2),
        p95_px=round(float(np.percentile(good_mags, 95)), 2),
        max_px=round(float(good_mags.max()), 2),
    ),
    high_drift_patches=[d for d in drifts if d['mag_px'] > 5.0],
)
(OUT / 'crop_registration.json').write_text(json.dumps(reg_info, indent=2) + '\n')


def make_grid_panel(box, name):
    x, y, r, b = box
    panel_a = above.crop(box).copy()
    panel_c = Image.new('RGB', (r - x, b - y), (24, 24, 28))
    ix0, iy0 = max(x, bx0), max(y, by0)
    ix1, iy1 = min(r, bx1), min(b, by1)
    if ix1 > ix0 and iy1 > iy0:
        sub = warped_img.crop((ix0 - bx0, iy0 - by0, ix1 - bx0, iy1 - by0))
        panel_c.paste(sub, (ix0 - x, iy0 - y))
    for img, title in [(panel_a, f'Native above.png ({x}:{r}, {y}:{b})'), (panel_c, 'Registered garden-above-crop.png (aid only)')]:
        draw = ImageDraw.Draw(img)
        for u in range((x + 49) // 50 * 50, r, 50):
            col = '#ff4444' if u % 200 == 0 else '#55ccff'
            draw.line((u - x, 0, u - x, b - y), fill=col, width=1)
            draw.text((u - x + 2, 2), str(u), fill='white', stroke_width=1, stroke_fill='black')
            draw.text((u - x + 2, b - y - 16), str(u), fill='white', stroke_width=1, stroke_fill='black')
        for v in range((y + 49) // 50 * 50, b, 50):
            col = '#ff4444' if v % 200 == 0 else '#55ccff'
            draw.line((0, v - y, r - x, v - y), fill=col, width=1)
            draw.text((2, v - y + 2), str(v), fill='white', stroke_width=1, stroke_fill='black')
            draw.text((r - x - 34, v - y + 2), str(v), fill='white', stroke_width=1, stroke_fill='black')
        draw.text((8, 20), title, fill='#ffff66', stroke_width=2, stroke_fill='black')
    combined = Image.new('RGB', ((r - x) * 2 + 8, b - y), (0, 0, 0))
    combined.paste(panel_a, (0, 0))
    combined.paste(panel_c, (r - x + 8, 0))
    combined.save(OUT / f'grid_{name}.png')


make_grid_panel((0, 350, 1360, 1300), 'upper_wing_rear')
make_grid_panel((0, 1000, 1360, 2148), 'lower_terrace_hedge')

g_before = dict(np.load(CACHE_BEFORE / 'scene.npz'))
measure_edges('before', 'above', g_before, above, CACHE_BEFORE, OUT)
measure_edges('before', 'below', g_before, below, CACHE_BEFORE, OUT)
hashes = snapshot(CACHE_BEFORE)
locked_neighbors = ['STR_GreatHall', 'STR_HollowRoundTurret', 'STR_NorthRoundTurret', 'STR_CourtyardStairs', 'STR_LionShieldBastion', 'STR_MachicolatedKeep']
baseline_record = dict(
    neighbor_hashes={k: hashes[k] for k in locked_neighbors if k in hashes},
    all_hashes=hashes,
    cameras=json.loads((CACHE_BEFORE / 'cameras.json').read_text()),
)
cov_above = json.loads((OUT / 'above_coverage.json').read_text())
cov_below = json.loads((OUT / 'below_coverage.json').read_text())
print("\n=== Baseline Locked Traces (above.png) ===")
for c in cov_above:
    if c['structure'] in ('STR_NWConnectingWing', 'STR_FormalGardens', 'STR_HollowRoundTurret'):
        print(f"  {c['structure']:24s} | {c['feature']:24s} | p95={c.get('p95_px')} | mean={c.get('mean_px')} | delta={c.get('p95_sample_delta_px')}")
print("\n=== Baseline Locked Traces (below.png) ===")
for c in cov_below:
    if c['structure'] in ('STR_NWConnectingWing', 'STR_FormalGardens', 'STR_HollowRoundTurret'):
        print(f"  {c['structure']:24s} | {c['feature']:24s} | p95={c.get('p95_px')} | mean={c.get('mean_px')}")
baseline_record['above_coverage'] = [c for c in cov_above if c['structure'] in ('STR_NWConnectingWing', 'STR_FormalGardens', 'STR_HollowRoundTurret')]
baseline_record['below_coverage'] = [c for c in cov_below if c['structure'] in ('STR_NWConnectingWing', 'STR_FormalGardens', 'STR_HollowRoundTurret')]
(OUT / 'baseline_record.json').write_text(json.dumps(baseline_record, indent=2) + '\n')
print("\nSaved calibration & baseline to", OUT)
