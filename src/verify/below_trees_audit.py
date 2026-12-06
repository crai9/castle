"""Native-pixel tree inventory, occlusion-correct verification, and overlay suite for reference/below.png.

Zero external dependencies beyond stdlib + numpy + repo C rasterizer (plate_visibility.py).
Run with Blender's bundled Python or any Python 3.10+ with NumPy:
    /Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 \
        src/verify/below_trees_audit.py --inventory-crops --stage before
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import zlib
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from greybox.plate_visibility import visible_edges

SPEC_PATH = ROOT / "specs" / "phase1" / "below_trees.json"
REF_BELOW_PATH = ROOT / "reference" / "below.png"
OUT_DIR = ROOT / "renders" / "phase1" / "below_trees"


# ---------------------------------------------------------------------------
# Pure-Python + NumPy PNG I/O (8-bit RGB/RGBA, non-interlaced)
# ---------------------------------------------------------------------------

def read_png_rgb(path: Path) -> np.ndarray:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG signature: {path}"
    pos = 8
    idat = bytearray()
    w = h = bit_depth = color_type = 0
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            w, h, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
            assert bit_depth == 8 and interlace == 0 and color_type in (2, 6), (w, h, bit_depth, color_type)
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    bpp = 3 if color_type == 2 else 4
    raw = zlib.decompress(bytes(idat))
    stride = w * bpp
    out = np.zeros((h, stride), dtype=np.uint8)
    raw_u8 = np.frombuffer(raw, dtype=np.uint8).reshape((h, stride + 1))
    for y in range(h):
        ftype = int(raw_u8[y, 0])
        scan = raw_u8[y, 1:].astype(np.int32)
        prev = out[y - 1].astype(np.int32) if y > 0 else np.zeros(stride, dtype=np.int32)
        if ftype == 0:
            row = scan
        elif ftype == 1:
            row = scan.copy()
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:
            row = (scan + prev) & 0xFF
        elif ftype == 3:
            row = scan.copy()
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            row = scan.copy()
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 0xFF
        else:
            raise ValueError(f"Unsupported PNG filter {ftype}")
        out[y] = row.astype(np.uint8)
    return out.reshape((h, w, bpp))[:, :, :3].copy()


def write_png_rgb(arr: np.ndarray, path: Path) -> None:
    arr = np.ascontiguousarray(arr[:, :, :3], dtype=np.uint8)
    h, w, _ = arr.shape
    raw = np.empty((h, w * 3 + 1), dtype=np.uint8)
    raw[:, 0] = 0
    raw[:, 1:] = arr.reshape((h, w * 3))
    compressed = zlib.compress(raw.tobytes(), level=6)

    def chunk(ctype: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + ctype + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


# ---------------------------------------------------------------------------
# Compact Raster Drawing Primitives
# ---------------------------------------------------------------------------

FONT_5X7 = {
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    ",": ("00000", "00000", "00000", "00000", "00000", "01100", "01000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "/": ("00001", "00010", "00100", "00100", "01000", "10000", "00000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
}


def draw_text(img: np.ndarray, text: str, x: int, y: int, scale: int = 1, fg=(255, 255, 0), bg=(0, 0, 0)) -> None:
    text = text.upper()
    h, w, _ = img.shape
    cw, ch, gap = 5 * scale, 7 * scale, scale
    pad = max(1, scale)
    tw = len(text) * (cw + gap) - gap + 2 * pad
    th = ch + 2 * pad
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(w, x + tw), min(h, y + th)
    if x1 <= x0 or y1 <= y0:
        return
    if bg is not None:
        img[y0:y1, x0:x1] = (img[y0:y1, x0:x1].astype(np.int32) * 2 + np.array(bg, dtype=np.int32) * 8) // 10
    cx = x + pad
    cy = y + pad
    for ch_c in text:
        glyph = FONT_5X7.get(ch_c, FONT_5X7[" "])
        for r, row_s in enumerate(glyph):
            for c, bit in enumerate(row_s):
                if bit == "1":
                    px0, py0 = cx + c * scale, cy + r * scale
                    px1, py1 = min(w, px0 + scale), min(h, py0 + scale)
                    if px0 >= 0 and py0 >= 0 and px1 > px0 and py1 > py0:
                        img[py0:py1, px0:px1] = fg
        cx += cw + gap


def draw_line(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, color, thickness: int = 1, dashed: bool = False) -> None:
    h, w, _ = img.shape
    steps = max(1, int(math.hypot(x1 - x0, y1 - y0)))
    xs = np.rint(np.linspace(x0, x1, steps + 1)).astype(np.int32)
    ys = np.rint(np.linspace(y0, y1, steps + 1)).astype(np.int32)
    if dashed:
        keep = (np.arange(len(xs)) // 4) % 2 == 0
        xs, ys = xs[keep], ys[keep]
    r = max(0, thickness // 2)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            px, py = xs + dx, ys + dy
            ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
            img[py[ok], px[ok]] = color


def draw_rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, color, dashed: bool = False) -> None:
    draw_line(img, x0, y0, x1, y0, color, 1, dashed)
    draw_line(img, x1, y0, x1, y1, color, 1, dashed)
    draw_line(img, x1, y1, x0, y1, color, 1, dashed)
    draw_line(img, x0, y1, x0, y0, color, 1, dashed)


def draw_cross(img: np.ndarray, cx: int, cy: int, size: int, color) -> None:
    draw_line(img, cx - size, cy, cx + size, cy, color, 1)
    draw_line(img, cx, cy - size, cx, cy + size, color, 1)


# ---------------------------------------------------------------------------
# Labeled Native-Resolution Reference Inventory Crops
# ---------------------------------------------------------------------------

def generate_inventory_crops(spec: dict[str, Any], out_dir: Path) -> list[Path]:
    plate = read_png_rgb(REF_BELOW_PATH)
    out_dir.mkdir(parents=True, exist_ok=True)
    crops = [
        ("inventory_crop1_left_lower", 0, 320, 720, 800),
        ("inventory_crop2_center_lower", 600, 300, 1250, 780),
        ("inventory_crop3_right_lower", 1120, 260, 1683, 840),
        ("inventory_crop4_upper_cliff", 340, 90, 1683, 490),
    ]
    written: list[Path] = []
    for name, x0, y0, x1, y1 in crops:
        sub = plate[y0:y1, x0:x1].copy()
        ch, cw, _ = sub.shape
        # Subtle 50px/100px native coordinate grid
        for gx in range((x0 // 50 + 1) * 50, x1, 50):
            lx = gx - x0
            w_line = 0.35 if gx % 100 == 0 else 0.18
            col = np.array([255, 255, 180] if gx % 100 == 0 else [180, 240, 255])
            sub[:, lx] = (sub[:, lx] * (1.0 - w_line) + col * w_line).astype(np.uint8)
        for gy in range((y0 // 50 + 1) * 50, y1, 50):
            ly = gy - y0
            w_line = 0.35 if gy % 100 == 0 else 0.18
            col = np.array([255, 255, 180] if gy % 100 == 0 else [180, 240, 255])
            sub[ly, :] = (sub[ly, :] * (1.0 - w_line) + col * w_line).astype(np.uint8)
        for gx in range((x0 // 100 + 1) * 100, x1 - 24, 100):
            draw_text(sub, str(gx), gx - x0 + 2, 2, 1, (255, 255, 160))
        for gy in range((y0 // 100 + 1) * 100, y1 - 12, 100):
            draw_text(sub, str(gy), 2, gy - y0 + 2, 1, (255, 255, 160))

        # Clusters (magenta contour polyline + dashed bbox)
        for c in spec["clusters"]:
            bx0, bx1 = c["bbox_x_px"]
            by0, by1 = c["bbox_y_px"]
            if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
                continue
            pts = c["upper_contour_px"]
            for i in range(len(pts) - 1):
                draw_line(sub, pts[i][0] - x0, pts[i][1] - y0, pts[i + 1][0] - x0, pts[i + 1][1] - y0, (255, 60, 220), thickness=2)
            lx = max(6, min(cw - 70, (max(bx0, x0) + min(bx1, x1)) // 2 - x0 - 20))
            ly = max(14, min(ch - 20, max(by0, y0) - y0 + 4))
            draw_text(sub, f"{c['id']}(CLUST/H)", lx, ly, 1, (255, 120, 240))

        # Distinguishable trees (boxes + root markers)
        for t in spec["trees"]:
            tx0, tx1 = t["crown_x_px"]
            ty0, ty1 = t["crown_y_px"]
            if tx1 < x0 or tx0 > x1 or ty1 < y0 or ty0 > y1:
                continue
            col = (255, 165, 40) if t["is_autumn"] else (80, 255, 120)
            draw_rect(sub, tx0 - x0, ty0 - y0, tx1 - x0, ty1 - y0, col, dashed=(t["root_visibility"] == "hidden"))
            rtag = "" if t["root_visibility"] == "visible" else ("(PH)" if t["root_visibility"] == "partially_hidden" else "(H)")
            lx = max(4, min(cw - 45, tx0 - x0 + 2))
            ly = max(12, min(ch - 14, ty0 - y0 + 2))
            draw_text(sub, f"{t['id']}{rtag}", lx, ly, 1, col)
            if t["root_px"] is not None:
                rx, ry = t["root_px"]
                rcol = (0, 255, 255) if t["root_visibility"] == "visible" else (255, 255, 0)
                draw_cross(sub, rx - x0, ry - y0, 6, rcol)
                draw_rect(sub, rx - x0 - 3, ry - y0 - 3, rx - x0 + 3, ry - y0 + 3, rcol)

        draw_text(sub, f"{name} | SOLID=VIS ROOT, PH=PARTIAL, H=HIDDEN, MAGENTA=CLUSTER", 4, ch - 13, 1, (255, 255, 255))
        p = out_dir / f"{name}.png"
        write_png_rgb(sub, p)
        written.append(p)
    return written


# ---------------------------------------------------------------------------
# Occlusion-Correct Evaluation & Edge Overlays
# ---------------------------------------------------------------------------

def _foliage_mask_from_ids(ids: np.ndarray, names: np.ndarray) -> np.ndarray:
    fol_ids = [i for i, n in enumerate(names) if str(n).startswith("FOL_")]
    return np.isin(ids, fol_ids)


def evaluate_stage(stage_dir: Path, spec: dict[str, Any], tag: str) -> dict[str, Any]:
    scene = dict(np.load(stage_dir / "scene.npz"))
    mat = np.array(json.loads((stage_dir / "below.json").read_text()), dtype=np.float64)
    w, h = spec["resolution_px"]
    edges, ids, inv_depth = visible_edges(scene, mat, w, h, with_depth=True)
    np.savez_compressed(stage_dir / "below_visibility.npz", edges=edges, ids=ids, inv_depth=inv_depth)

    names = [str(n) for n in scene["names"]]
    name_to_idx = {n: i for i, n in enumerate(names)}
    fol_mask = _foliage_mask_from_ids(ids, scene["names"])

    # Check if scene uses per-ID foliage objects (FOL_Tree_T01, FOL_Cluster_C01) or legacy merged FOL_Hillside_*
    has_per_id = any(n.startswith("FOL_Tree_") for n in names)

    tree_results: list[dict[str, Any]] = []
    exact_count = 0
    for t in spec["trees"]:
        tid = t["id"]
        ref_cx = t["crown_x_px"]
        ref_cy = t["crown_y_px"]
        ref_root = t["root_px"]
        unc_c = t["crown_uncertainty_px"]
        unc_r = t["root_uncertainty_px"]

        if has_per_id:
            obj_name = f"FOL_Tree_{tid}"
            trunk_name = f"FOL_Tree_{tid}_Trunk"
            c_idx = name_to_idx.get(obj_name)
            tr_idx = name_to_idx.get(trunk_name)
            mask_c = (ids == c_idx) if c_idx is not None else np.zeros((h, w), bool)
            mask_tr = (ids == tr_idx) if tr_idx is not None else np.zeros((h, w), bool)
            mask_all = mask_c | mask_tr
            visible_px = int(mask_all.sum())
            crown_px = int(mask_c.sum())
            trunk_px = int(mask_tr.sum())
            if crown_px > 0:
                yy, xx = np.where(mask_c)
                mod_cx = [int(xx.min()), int(xx.max())]
                mod_cy = [int(yy.min()), int(yy.max())]
            else:
                mod_cx = None
                mod_cy = None
            if trunk_px > 0:
                tyy, txx = np.where(mask_tr)
                bot_y = int(tyy.max())
                bot_xs = txx[tyy >= bot_y - 2]
                mod_root = [int(round(float(np.median(bot_xs)))), bot_y]
            elif visible_px > 0:
                yy, xx = np.where(mask_all)
                bot_y = int(yy.max())
                bot_xs = xx[yy >= bot_y - 2]
                mod_root = [int(round(float(np.median(bot_xs)))), bot_y]
            else:
                mod_root = None

            # Compute pixel deltas
            dx_l = (mod_cx[0] - ref_cx[0]) if mod_cx else None
            dx_r = (mod_cx[1] - ref_cx[1]) if mod_cx else None
            dy_t = (mod_cy[0] - ref_cy[0]) if mod_cy else None
            dy_b = (mod_cy[1] - ref_cy[1]) if mod_cy else None
            dr_x = (mod_root[0] - ref_root[0]) if (mod_root and ref_root) else None
            dr_y = (mod_root[1] - ref_root[1]) if (mod_root and ref_root) else None

            # Exact match check: all visible bounds within recorded uncertainty!
            cropped = t.get("cropped_edge")
            checks = []
            if mod_cx is None or mod_cy is None:
                is_exact = False
            else:
                if cropped != "left":
                    checks.append(abs(dx_l) <= unc_c)
                if cropped != "right":
                    checks.append(abs(dx_r) <= unc_c)
                checks.append(abs(dy_t) <= unc_c)
                if t["root_visibility"] == "visible" and ref_root is not None and mod_root is not None:
                    checks.append(abs(dr_x) <= unc_r[0])
                    checks.append(abs(dr_y) <= unc_r[1])
                elif t["root_visibility"] == "partially_hidden" and ref_root is not None and mod_root is not None:
                    checks.append(abs(dr_x) <= unc_r[0])
                    checks.append(abs(dr_y) <= unc_r[1])
                is_exact = all(checks)
            if is_exact:
                exact_count += 1
            tree_results.append({
                "id": tid,
                "mode": "per_tree",
                "visible_px": visible_px,
                "crown_px": crown_px,
                "trunk_px": trunk_px,
                "root_visibility": t["root_visibility"],
                "ref_root_px": ref_root,
                "mod_root_px": mod_root,
                "delta_root_px": [dr_x, dr_y] if dr_x is not None else None,
                "ref_crown_x_px": ref_cx,
                "mod_crown_x_px": mod_cx,
                "delta_crown_x_px": [dx_l, dx_r] if mod_cx else None,
                "ref_crown_y_px": ref_cy,
                "mod_crown_y_px": mod_cy,
                "delta_crown_y_px": [dy_t, dy_b] if mod_cy else None,
                "crown_uncertainty_px": unc_c,
                "root_uncertainty_px": unc_r,
                "exact_within_uncertainty": is_exact,
            })
        else:
            # Legacy merged foliage evaluation: check foliage coverage inside the tree's reference crown box
            bx0, bx1 = max(0, ref_cx[0]), min(w, ref_cx[1] + 1)
            by0, by1 = max(0, ref_cy[0]), min(h, ref_cy[1] + 1)
            sub = fol_mask[by0:by1, bx0:bx1]
            cov = float(sub.mean()) if sub.size else 0.0
            tree_results.append({
                "id": tid,
                "mode": "merged_legacy",
                "box_foliage_coverage": round(cov, 3),
                "status": "missing" if cov < 0.15 else "overlapped_by_merged_foliage",
            })

    # Cluster upper-contour evaluation (visible foliage top y along every sampled contour x)
    cluster_results: list[dict[str, Any]] = []
    for c in spec["clusters"]:
        cid = c["id"]
        if has_per_id and f"FOL_Cluster_{cid}" in name_to_idx:
            # Allow any foliage in cluster (including foreground trees in front of cluster) for silhouette
            c_idx = name_to_idx[f"FOL_Cluster_{cid}"]
            c_mask = (ids == c_idx)
        else:
            c_mask = fol_mask
        # Measure cluster's own visible silhouette top along each contour point (or full foliage for legacy)
        errs = []
        samples = []
        for px, py in c["upper_contour_px"]:
            x_cl = max(0, min(w - 1, int(px)))
            # Look in a ±2px column band on c_mask (for per-ID clusters) or fol_mask (for legacy)
            col_mask = c_mask[:, max(0, x_cl - 2) : min(w, x_cl + 3)].any(axis=1)
            # Restrict vertically to cluster band so upper-cliff layers never alias lower-hillside clusters
            y_lo = max(0, c["bbox_y_px"][0] - 45)
            y_hi = min(h, c["bbox_y_px"][1] + 45)
            ys = np.flatnonzero(col_mask[y_lo:y_hi])
            if len(ys):
                mod_y = int(ys[0] + y_lo)
                dy = mod_y - py
                errs.append(abs(dy))
                samples.append({"x": px, "ref_y": py, "mod_y": mod_y, "dy": dy})
            else:
                errs.append(999)
                samples.append({"x": px, "ref_y": py, "mod_y": None, "dy": None})
        valid_errs = [e for e in errs if e < 999]
        miss_count = sum(1 for e in errs if e == 999)
        max_err = max(errs) if errs else 0
        within = (miss_count == 0 and max_err <= c["uncertainty_px"])
        cluster_results.append({
            "id": cid,
            "count_status": c["count_status"],
            "uncertainty_px": c["uncertainty_px"],
            "contour_points": len(samples),
            "missing_points": miss_count,
            "max_abs_dy_px": max(valid_errs) if valid_errs else None,
            "mean_abs_dy_px": round(float(np.mean(valid_errs)), 1) if valid_errs else None,
            "exact_within_uncertainty": within,
            "samples": samples,
        })

    # Clear gap leakage check (how much foliage encroaches on designated bare-rock / lawn / stair gaps)
    gap_results: list[dict[str, Any]] = []
    for g in spec["clear_gaps"]:
        gx0, gx1 = g["x_px"]
        gy0, gy1 = g["y_px"]
        sub = fol_mask[gy0:gy1, gx0:gx1]
        frac = float(sub.mean()) if sub.size else 0.0
        gap_results.append({
            "id": g["id"],
            "label": g["label"],
            "foliage_pixels": int(sub.sum()),
            "foliage_fraction": round(frac, 4),
        })

    # Also verify above.png has 0 unintended foliage regression
    above_fol_px = None
    if (stage_dir / "above.json").exists():
        mat_a = np.array(json.loads((stage_dir / "above.json").read_text()), dtype=np.float64)
        _, ids_a, _ = visible_edges(scene, mat_a, 4280, 2148, with_depth=True)
        above_fol_px = int(_foliage_mask_from_ids(ids_a, scene["names"]).sum())

    # Build high-contrast foliage-highlighted edge overlay on reference/below.png
    plate = read_png_rgb(REF_BELOW_PATH)
    ov = plate.copy()
    # Architecture/terrain edges in dim cyan, foliage edges in bright lime/orange!
    fol_edges = edges & fol_mask
    arch_edges = edges & (~fol_mask)
    ov[np.roll(arch_edges, 1, axis=1)] = (ov[np.roll(arch_edges, 1, axis=1)] * 0.3).astype(np.uint8)
    ov[arch_edges] = np.array([0, 215, 240], dtype=np.uint8)
    # Thicken foliage edges slightly (1px shadow + bright lime/yellow) for crisp inspection
    ov[np.roll(fol_edges, 1, axis=1)] = (ov[np.roll(fol_edges, 1, axis=1)] * 0.2).astype(np.uint8)
    ov[np.roll(fol_edges, 1, axis=0)] = (ov[np.roll(fol_edges, 1, axis=0)] * 0.2).astype(np.uint8)
    ov[fol_edges] = np.array([255, 240, 40], dtype=np.uint8)
    draw_text(ov, f"CAM_REF_BELOW | {tag.upper()} | CYAN=ARCH/TERRAIN, YELLOW=VISIBLE FOLIAGE EDGES", 12, h - 28, 2, (255, 255, 255))
    write_png_rgb(ov, OUT_DIR / f"overlay_below_{tag}.png")

    report = {
        "stage": tag,
        "has_per_tree_objects": has_per_id,
        "total_foliage_pixels_below": int(fol_mask.sum()),
        "total_foliage_pixels_above": above_fol_px,
        "trees_total": len(spec["trees"]),
        "trees_exact_within_uncertainty": exact_count if has_per_id else 0,
        "clusters_total": len(spec["clusters"]),
        "clusters_exact_within_uncertainty": sum(1 for c in cluster_results if c["exact_within_uncertainty"]),
        "trees": tree_results,
        "clusters": cluster_results,
        "clear_gaps": gap_results,
    }
    (OUT_DIR / f"metrics_{tag}.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory-crops", action="store_true")
    ap.add_argument("--stage", choices=("before", "after"), default=None)
    ap.add_argument("--stage-dir", type=Path, default=None)
    args = ap.parse_args()

    spec = json.loads(SPEC_PATH.read_text())
    if args.inventory_crops:
        written = generate_inventory_crops(spec, OUT_DIR)
        for p in written:
            print(f"[inventory] wrote {p}")
    if args.stage:
        sdir = args.stage_dir or (ROOT / "build" / "below_trees" / args.stage)
        rep = evaluate_stage(sdir, spec, args.stage)
        print(f"[{args.stage}] foliage_px_below={rep['total_foliage_pixels_below']} above={rep['total_foliage_pixels_above']}")
        if rep["has_per_tree_objects"]:
            print(f"[{args.stage}] trees exact={rep['trees_exact_within_uncertainty']}/{rep['trees_total']}, clusters exact={rep['clusters_exact_within_uncertainty']}/{rep['clusters_total']}")
            for tr in rep["trees"]:
                if not tr["exact_within_uncertainty"]:
                    print(f"  MISS {tr['id']}: root_d={tr['delta_root_px']} cx_d={tr['delta_crown_x_px']} cy_d={tr['delta_crown_y_px']} (unc c={tr['crown_uncertainty_px']} r={tr['root_uncertainty_px']})")
        else:
            missing = [t["id"] for t in rep["trees"] if t["status"] == "missing"]
            print(f"[{args.stage}] legacy merged foliage missing trees ({len(missing)}/{rep['trees_total']}): {missing}")
        for cr in rep["clusters"]:
            print(f"  CLUSTER {cr['id']}: exact={cr['exact_within_uncertainty']} max_dy={cr['max_abs_dy_px']} mean_dy={cr['mean_abs_dy_px']} miss={cr['missing_points']}")
        for gr in rep["clear_gaps"]:
            print(f"  GAP {gr['id']} ({gr['label']}): {gr['foliage_pixels']} px ({100*gr['foliage_fraction']:.1f}%)")


if __name__ == "__main__":
    main()
