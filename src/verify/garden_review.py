"""Reusable native-pixel verification script for the Formal Gardens & NW Connecting Wing pass.

Outputs:
  - Depth-tested, owner-attributed native visible-edge overlays (above.png crops + below.png rim)
  - p95_px / max_px trace scores for every frozen garden and wing trace
  - Unchanged vertex-hash verification for untouched neighbor structures
  - Camera lock check
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'src/verify'))

from gate2 import snapshot
from greybox.plate_visibility import visible_edges

SPEC_PATH = ROOT / 'specs/phase1/garden_pass.json'
SPEC = json.loads(SPEC_PATH.read_text())
OUT = ROOT / 'renders/phase1/garden_pass'
CACHE = ROOT / 'build/garden_pass'
COLORS = {'clear': '#ffdf3a', 'soft': '#ff9933', 'soft_wide': '#ff9933'}


def sample_polyline(points, step_px=5.0):
    pts = np.asarray(points, dtype=float)
    samples = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(2, int(round(np.linalg.norm(b - a) / step_px)) + 1)
        samples.extend(np.linspace(a, b, n, endpoint=True)[1:])
    return np.asarray(samples)


def score_trace(points, edge_xy, band_px):
    if len(edge_xy) == 0:
        return {'status': 'no visible owner edge', 'inside': False, 'band_px': band_px}
    samples = sample_polyline(points, step_px=5.0)
    dists = []
    for pt in samples:
        diff = edge_xy - pt
        d2 = np.einsum('ij,ij->i', diff, diff)
        dists.append(float(np.sqrt(d2.min())))
    dists = np.asarray(dists)
    p95 = round(float(np.percentile(dists, 95)), 1)
    mx = round(float(dists.max()), 1)
    mean = round(float(dists.mean()), 1)
    return {
        'mean_px': mean,
        'p95_px': p95,
        'max_px': mx,
        'band_px': band_px,
        'inside_p95': p95 <= band_px,
        'inside_max': mx <= band_px,
    }


def draw_edges_on_plate(plate_img, edges):
    data = np.asarray(plate_img).copy()
    mask = Image.fromarray(edges)
    rim = np.asarray(mask.convert('L').filter(ImageFilter.MaxFilter(3))) > 0
    data[rim] = data[rim] // 3
    data[edges] = [0, 246, 255]
    return Image.fromarray(data)


def plot_targets():
    plate = Image.open(ROOT / SPEC['plate']).convert('RGB')
    for region, box in SPEC['crops'].items():
        x, y, r, b = box
        img = plate.crop(box).copy()
        draw = ImageDraw.Draw(img)
        for u in range((x + 49) // 50 * 50, r, 50):
            draw.line((u - x, 0, u - x, b - y), fill='#586474')
            draw.text((u - x + 2, 2), str(u), fill='white', stroke_width=1, stroke_fill='black')
        for v in range((y + 49) // 50 * 50, b, 50):
            draw.line((0, v - y, r - x, v - y), fill='#586474')
            draw.text((2, v - y + 1), str(v), fill='white', stroke_width=1, stroke_fill='black')
        for name, tr in SPEC['traces'].items():
            pts = tr['points']
            if not any(x <= px <= r and y <= py <= b for px, py in pts):
                continue
            local = [(px - x, py - y) for px, py in pts]
            col = COLORS[tr['band']]
            draw.line(local, fill=col, width=2)
            draw.text((local[0][0] + 4, local[0][1] - 12), name, fill=col, stroke_width=1, stroke_fill='black')
        img.save(OUT / f'{region}_targets.png')
    print(f"Saved target grids to {OUT}")


def review(stage):
    folder = CACHE / stage
    g = dict(np.load(folder / 'scene.npz'))
    names = g['names']
    w, h = SPEC['frame']

    # Above.png visibility & owner-attributed edge scoring
    m_above = np.array(json.loads((folder / 'above.json').read_text()))
    edges_a, ids_a, depth_a = visible_edges(g, m_above, w, h, with_depth=True)
    np.savez_compressed(folder / 'above_visibility.npz', ids=ids_a.astype(np.int16), inv_depth=depth_a)

    edge_y, edge_x = np.where(edges_a)
    owners = ids_a[edge_y, edge_x]

    scores = {}
    for name, tr in SPEC['traces'].items():
        owner = tr['owner']
        owner_ids = [i for i, s in enumerate(names) if s == owner or s.startswith(owner + '_')]
        keep = np.isin(owners, owner_ids)
        xy = np.column_stack((edge_x[keep], edge_y[keep])).astype(float) if keep.any() else np.empty((0, 2))
        scores[name] = {
            'owner': owner,
            'band': tr['band'],
            **score_trace(tr['points'], xy, SPEC['bands_px'][tr['band']]),
        }

    # Save native edge overlays for each crop
    plate_a = Image.open(ROOT / SPEC['plate']).convert('RGB')
    overlay_a = draw_edges_on_plate(plate_a, edges_a)
    clean_a = Image.open(folder / 'above.png').convert('RGB')
    for region, box in SPEC['crops'].items():
        x, y, r, b = box
        clean_a.crop(box).save(OUT / f'{region}_{stage}.png')
        crop_ov = overlay_a.crop(box).copy()
        draw = ImageDraw.Draw(crop_ov)
        for name, tr in SPEC['traces'].items():
            pts = tr['points']
            if not any(x <= px <= r and y <= py <= b for px, py in pts):
                continue
            local = [(px - x, py - y) for px, py in pts]
            draw.line(local, fill=COLORS[tr['band']], width=2)
        draw.text((8, 8), f'{stage} / {region} | cyan: visible edges | gold/orange: frozen targets',
                  fill='white', stroke_width=2, stroke_fill='black')
        crop_ov.save(OUT / f'{region}_{stage}_edges.png')

    # Below.png far-left rim check
    plate_b = Image.open(ROOT / 'reference/below.png').convert('RGB')
    wb, hb = plate_b.size
    m_below = np.array(json.loads((folder / 'below.json').read_text()))
    edges_b, ids_b, depth_b = visible_edges(g, m_below, wb, hb, with_depth=True)
    np.savez_compressed(folder / 'below_visibility.npz', ids=ids_b.astype(np.int16), inv_depth=depth_b)
    overlay_b = draw_edges_on_plate(plate_b, edges_b)
    rx0, ry0, rx1, ry1 = SPEC['below_rim_crop']
    rim_crop = overlay_b.crop((rx0, ry0, rx1, ry1))
    rim_crop = rim_crop.resize((rim_crop.width * 2, rim_crop.height * 2), Image.Resampling.NEAREST)
    ImageDraw.Draw(rim_crop).text((8, 8), f'{stage} / below.png far-left rim (2x)',
                                  fill='white', stroke_width=2, stroke_fill='black')
    rim_crop.save(OUT / f'below_rim_{stage}_edges.png')

    # Neighbor vertex hashes & camera lock
    hashes = snapshot(folder)
    neighbor_hashes = {k: hashes.get(k) for k in SPEC['locked_neighbors']}
    cameras = json.loads((folder / 'cameras.json').read_text())

    result = {
        'stage': stage,
        'picks_sha256': hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest(),
        'scores': scores,
        'neighbor_hashes': neighbor_hashes,
        'cameras': cameras,
    }

    if stage != 'before' and (OUT / 'before.json').exists():
        before = json.loads((OUT / 'before.json').read_text())
        result['camera_lock'] = (cameras == before['cameras'])
        changed_neighbors = [k for k in SPEC['locked_neighbors']
                             if neighbor_hashes.get(k) != before['neighbor_hashes'].get(k)]
        result['changed_locked_neighbors'] = changed_neighbors
        # Below.png pixel diff on far-left rim (compare resolved depth so new object IDs don't false-trigger)
        b_old = np.load(CACHE / 'before/below_visibility.npz')
        d_old = b_old['inv_depth'][ry0:ry1, rx0:rx1]
        d_new = depth_b[ry0:ry1, rx0:rx1]
        result['below_rim_changed_pixels'] = int((np.abs(d_old - d_new) > 1e-6).sum())

    (OUT / f'{stage}.json').write_text(json.dumps(result, indent=2) + '\n')

    # Print concise table
    print(f"\n=== Garden Pass Review: {stage} ===")
    print(f"{'Trace':26s} | {'Owner':22s} | {'Band':5s} | {'p95':6s} | {'max':6s} | {'OK?'}")
    print("-" * 82)
    for name, s in scores.items():
        if 'p95_px' in s:
            ok = 'PASS' if s['inside_p95'] else 'MISS'
            print(f"{name:26s} | {s['owner']:22s} | {s['band_px']:4d}  | {s['p95_px']:6.1f} | {s['max_px']:6.1f} | {ok}")
        else:
            print(f"{name:26s} | {s['owner']:22s} | {s['band_px']:4d}  |   N/A  |   N/A  | MISS ({s.get('status')})")
    if stage != 'before' and (OUT / 'before.json').exists():
        print(f"Camera lock: {result['camera_lock']}, Changed locked neighbors: {result['changed_locked_neighbors']}, Below rim changed px: {result['below_rim_changed_pixels']}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', help='targets, before, step1..step7, or after')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.stage == 'targets':
        plot_targets()
    else:
        review(args.stage)
