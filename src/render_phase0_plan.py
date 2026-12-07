#!/usr/bin/env python3
"""Generate 2D architectural schematic plan (2000x2000 SVG) synced to build/castle_greybox.blend.

Reads specs/masterplan.json plus exact evaluated XY/XZ silhouettes extracted from
build/castle_greybox.blend (specs/phase1/blender_plan_geometry.json via
src/extract_blender_plan.py). Falls back to coarse masterplan.json primitives if
the extracted Blender geometry file is absent.
"""

import argparse
import json
import math
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "specs" / "masterplan.json"
BLENDER_GEOM_PATH = ROOT / "specs" / "phase1" / "blender_plan_geometry.json"
OUT_SVG = ROOT / "renders" / "phase0_plan.svg"

ZONE_COLORS = {
    "Z01_GreatHall_Courtyards": ("#d97706", "#fef3c7", "Hero #1 (above.png)"),
    "Z02_SunkenLawn_CragAscent": ("#15803d", "#dcfce7", "M2 (below.png)"),
    "Z03_GrandTowers_EastSkyline": ("#1d4ed8", "#dbeafe", "M3 (below.png)"),
}

SHORT_LABELS = {
    "STR_GreatHall": "Great Hall",
    "STR_IvyCourtyardWing": "Ivy\nWing",
    "STR_IvyOctagonalTurret": "Ivy\nOct",
    "STR_EastCourtTurret": "E.Court\nTurret",
    "STR_MachicolatedKeep": "Machicolated\nKeep",
    "STR_SkylitCorridor": "Skylit Corridor",
    "STR_NorthRoundTurret": "N.Rnd\nTurret",
    "STR_NWConnectingWing": "NW Gothic Wing",
    "STR_FormalGardens": "Formal\nGardens",
    "STR_HollowRoundTurret": "Hollow\nTurret",
    "STR_CourtyardStairs": "Court\nStairs",
    "STR_LionShieldBastion": "Lion\nBastion",
    "STR_WisteriaGateway": "Wisteria\nGate",
    "STR_SunkenLawn": "Sunken Lawn",
    "STR_SunkenLawnLeftSteps": "Left Steps",
    "STR_GrandStaircase": "Grand\nStaircase",
    "STR_RetainingArcade": "Retaining Arcade",
    "STR_CragWatchPavilion": "Watch\nPavilion",
    "STR_UpperCragSwitchbackWall": "Switchback Wall",
    "STR_HillsideGatehouse": "Hillside\nGate",
    "STR_HillsideDrumBastion": "Drum\nBastion 1",
    "STR_HillsideDrumBastionEast": "Drum 2",
    "STR_CliffsideArchedConnector": "Arched\nConn.",
    "STR_RoundGrandTower": "Round Grand\nTower",
    "STR_SkybridgeArch": "Skybridge",
    "STR_TallGrandTower": "Tall Grand\nTower",
    "STR_ArchedGalleryWing": "Arched Gallery",
    "STR_ClockBellTower": "Clock/Bell\nTower",
    "STR_BellTowerTurret": "Bell\nTurret",
    "STR_EastConicalTower": "E. Conical",
    "STR_EastGothicWing": "East Gothic\nWing",
    "STR_EastSpireTower": "East Spire",
}

# Custom pixel offsets (dx, dy) to keep dense clusters crisp and readable
LABEL_OFFSETS = {
    "STR_HollowRoundTurret": (-34, 14),
    "STR_FormalGardens": (-24, -14),
    "STR_NWConnectingWing": (28, -28),
    "STR_NorthRoundTurret": (-28, -22),
    "STR_SkylitCorridor": (12, -32),
    "STR_MachicolatedKeep": (0, -34),
    "STR_IvyCourtyardWing": (-24, 0),
    "STR_IvyOctagonalTurret": (-28, 12),
    "STR_EastCourtTurret": (26, -2),
    "STR_CourtyardStairs": (-32, 6),
    "STR_LionShieldBastion": (-10, 26),
    "STR_WisteriaGateway": (24, 24),
    "STR_CliffsideArchedConnector": (0, 34),
    "STR_RoundGrandTower": (2, -46),
    "STR_SkybridgeArch": (0, -26),
    "STR_TallGrandTower": (4, -40),
    "STR_ArchedGalleryWing": (8, -28),
    "STR_ClockBellTower": (24, 28),
    "STR_BellTowerTurret": (-24, 20),
    "STR_EastConicalTower": (-4, -30),
    "STR_EastGothicWing": (0, 0),
    "STR_EastSpireTower": (6, -32),
    "STR_SunkenLawn": (0, 2),
    "STR_SunkenLawnLeftSteps": (-28, -14),
    "STR_GrandStaircase": (38, 0),
    "STR_RetainingArcade": (-28, 22),
    "STR_CragWatchPavilion": (-36, -12),
    "STR_UpperCragSwitchbackWall": (0, -16),
    "STR_HillsideGatehouse": (-24, 30),
    "STR_HillsideDrumBastion": (-4, -26),
    "STR_HillsideDrumBastionEast": (30, 6),
}


def octagon_points(cx, cy, r, to_px):
    pts = []
    for i in range(8):
        a = math.radians(22.5 + i * 45.0)
        pts.append(to_px(cx + r * math.cos(a), cy + r * math.sin(a)))
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def loops_to_path_d(loops, to_px):
    parts = []
    for loop in loops:
        if len(loop) < 3:
            continue
        coords = [to_px(u, v) for u, v in loop]
        seg = f"M {coords[0][0]:.1f},{coords[0][1]:.1f}"
        seg += "".join(f" L {x:.1f},{y:.1f}" for x, y in coords[1:])
        parts.append(seg + " Z")
    return " ".join(parts)


def render_svg(output=OUT_SVG):
    data = json.loads(SPEC_PATH.read_text())
    geom = json.loads(BLENDER_GEOM_PATH.read_text()) if BLENDER_GEOM_PATH.is_file() else None
    structures = {s["id"]: s for z in data["zones"] for s in z["structures"]}
    W, H = 2000, 2000

    # Top-left panel: Top-down campus plan (1220 x 1220)
    plan_x0, plan_y0, plan_w, plan_h = 40, 100, 1220, 1220
    wx_min, wx_max = -100.0, 140.0
    wy_min, wy_max = -206.0, 96.0
    scale = min((plan_w - 76) / (wx_max - wx_min), (plan_h - 94) / (wy_max - wy_min))
    ox = plan_x0 + 50 + ((plan_w - 76) - (wx_max - wx_min) * scale) / 2.0
    oy = plan_y0 + 50 + ((plan_h - 94) - (wy_max - wy_min) * scale) / 2.0

    def to_plan(wx, wy):
        return ox + (wx - wx_min) * scale, oy + (wy_max - wy) * scale

    # Top-right panel: Legend, Zone Ownership & Unreal Contract (675 x 1220)
    leg_x0, leg_y0, leg_w, leg_h = 1285, 100, 675, 1220

    # Bottom full-width panel: South Skyline Elevation Profile (1920 x 615)
    elev_x0, elev_y0, elev_w, elev_h = 40, 1345, 1920, 615
    ez_min, ez_max = -8.0, 152.0
    ex_min, ex_max = -90.0, 136.0
    escale_x = (elev_w - 195) / (ex_max - ex_min)
    escale_z = (elev_h - 105) / (ez_max - ez_min)

    def to_elev(wx, wz):
        px = elev_x0 + 70 + (wx - ex_min) * escale_x
        py = elev_y0 + elev_h - 48 - (wz - ez_min) * escale_z
        return px, py

    svg = []
    svg.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    )
    svg.append(
        """<defs>
        <style>
          .title { font: 700 25px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; }
          .subtitle { font: 400 14px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #475569; }
          .warn-txt { font: 600 12.5px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #991b1b; }
          .panel-title { font: 700 16.5px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; }
          .grid-lbl { font: 500 11px ui-monospace, SFMono-Regular, Menlo, monospace; fill: #64748b; }
          .struct-lbl { font: 600 10.5px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; text-anchor: middle; stroke: #ffffff; stroke-width: 3px; paint-order: stroke; }
          .elev-lbl { font: 600 11.5px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; text-anchor: middle; stroke: #ffffff; stroke-width: 3px; paint-order: stroke; }
          .cam-lbl { font: 700 11.5px ui-monospace, SFMono-Regular, Menlo, monospace; fill: #0f172a; }
          .legend-hd { font: 700 14px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; }
          .legend-txt { font: 400 12.5px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #334155; }
          .mono { font: 500 11.5px ui-monospace, SFMono-Regular, Menlo, monospace; fill: #1e293b; }
        </style>
        <marker id="arrow-path" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>
        </marker>
        </defs>"""
    )

    svg.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#f8fafc"/>')

    # Header
    svg.append(
        '<text x="40" y="44" class="title">CAMPUS MASTERPLAN SCHEMATIC — SYNCED SNAPSHOT OF build/castle_greybox.blend</text>'
    )
    svg.append(
        '<text x="40" y="68" class="subtitle">Derived from build/castle_greybox.blend &amp; specs/masterplan.json  |  32 structures · Phase 1 in progress  |  Non-authoritative schematic (see warning panel)</text>'
    )

    # ================= PANEL 1: TOP-DOWN CAMPUS PLAN =================
    svg.append(
        f'<rect x="{plan_x0}" y="{plan_y0}" width="{plan_w}" height="{plan_h}" rx="12" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>'
    )
    svg.append(
        f'<text x="{plan_x0 + 20}" y="{plan_y0 + 30}" class="panel-title">TOP-DOWN CAMPUS PLAN — BLENDER FOOTPRINTS (NORTH = +Y, 20m GRID, 32 STRUCTURES)</text>'
    )

    # Grid lines
    for gx in range(-100, 141, 20):
        x1, y1 = to_plan(gx, wy_min)
        x2, y2 = to_plan(gx, wy_max)
        sw = "1.2" if gx == 0 else "0.7"
        col = "#94a3b8" if gx == 0 else "#e2e8f0"
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{x1:.1f}" y="{y1 + 15:.1f}" class="grid-lbl" text-anchor="middle">{gx}m</text>')

    for gy in range(-200, 81, 20):
        x1, y1 = to_plan(wx_min, gy)
        x2, y2 = to_plan(wx_max, gy)
        sw = "1.2" if gy == 0 else "0.7"
        col = "#94a3b8" if gy == 0 else "#e2e8f0"
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{x1 - 6:.1f}" y="{y1 + 4:.1f}" class="grid-lbl" text-anchor="end">{gy}m</text>')

    # Subtle elevation tier footprints
    tier_fills = ["#f0fdf4", "#ecfccb", "#fef9c3", "#ffedd5", "#fef3c7", "#eff6ff"]
    for idx, t in enumerate(data["terrain_tiers"]):
        bx0, by0, bx1, by1 = t["bounds_xy"]
        p0 = to_plan(bx0, by1)
        p1 = to_plan(bx1, by0)
        svg.append(
            f'<rect x="{p0[0]:.1f}" y="{p0[1]:.1f}" width="{p1[0]-p0[0]:.1f}" height="{p1[1]-p0[1]:.1f}" '
            f'rx="8" fill="{tier_fills[idx % len(tier_fills)]}" fill-opacity="0.25" stroke="#cbd5e1" stroke-dasharray="5,4" stroke-width="0.9"/>'
        )

    # Auxiliary Blender plateau slab & ascent walkways (drawn beneath buildings)
    if geom is not None:
        aux = geom.get("auxiliary", {})
        if "STR_CampusPlateauSlabs" in aux:
            d_str = loops_to_path_d(aux["STR_CampusPlateauSlabs"]["plan_xy"], to_plan)
            if d_str:
                svg.append(
                    f'<path d="{d_str}" fill="#f1f5f9" fill-opacity="0.72" stroke="#94a3b8" stroke-width="1.1" stroke-dasharray="4,3" fill-rule="evenodd"/>'
                )
        if "STR_AscentWalkway" in aux:
            d_str = loops_to_path_d(aux["STR_AscentWalkway"]["plan_xy"], to_plan)
            if d_str:
                svg.append(
                    f'<path d="{d_str}" fill="#e2e8f0" fill-opacity="0.88" stroke="#64748b" stroke-width="1.2" fill-rule="evenodd"/>'
                )
        if "STR_AscentParapets" in aux:
            d_str = loops_to_path_d(aux["STR_AscentParapets"]["plan_xy"], to_plan)
            if d_str:
                svg.append(
                    f'<path d="{d_str}" fill="#cbd5e1" fill-opacity="0.90" stroke="#475569" stroke-width="1.0" fill-rule="evenodd"/>'
                )

    # Zone bounding boxes + exact Blender structure footprints
    deferred_labels = []
    for z in data["zones"]:
        zid = z["id"]
        stroke, fill, _ = ZONE_COLORS[zid]
        bx0, by0, _, bx1, by1, _ = z["bounds_xyz"]
        zp0 = to_plan(bx0, by1)
        zp1 = to_plan(bx1, by0)
        dash = ' stroke-dasharray="8,4"' if zid != "Z01_GreatHall_Courtyards" else ""
        sw = "2.2" if zid == "Z01_GreatHall_Courtyards" else "1.5"
        svg.append(
            f'<rect x="{zp0[0]:.1f}" y="{zp0[1]:.1f}" width="{zp1[0]-zp0[0]:.1f}" height="{zp1[1]-zp0[1]:.1f}" '
            f'rx="8" fill="{fill}" fill-opacity="0.14" stroke="{stroke}" stroke-width="{sw}"{dash}/>'
        )
        svg.append(
            f'<text x="{zp1[0] - 6:.1f}" y="{zp0[1] + 14:.1f}" class="grid-lbl" text-anchor="end" style="fill:{stroke};font-weight:700">{zid.split("_")[0]} (Z={z["plateau_z_m"]:g}m)</text>'
        )

        for s in z["structures"]:
            sid = s["id"]
            g_entry = geom["structures"].get(sid) if geom is not None else None
            if g_entry is not None and g_entry.get("plan_xy"):
                d_str = loops_to_path_d(g_entry["plan_xy"], to_plan)
                opacity = "0.65" if sid == "STR_SunkenLawn" else "0.92"
                svg.append(
                    f'<path d="{d_str}" fill="{fill}" fill-opacity="{opacity}" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="round" fill-rule="evenodd"/>'
                )
                if sid == "STR_SunkenLawn" and geom is not None and "STR_SunkenLawn_Border" in geom.get("auxiliary", {}):
                    bd_str = loops_to_path_d(geom["auxiliary"]["STR_SunkenLawn_Border"]["plan_xy"], to_plan)
                    if bd_str:
                        svg.append(
                            f'<path d="{bd_str}" fill="#86efac" fill-opacity="0.75" stroke="{stroke}" stroke-width="1.3" fill-rule="evenodd"/>'
                        )
                # Anchor label to canonical spec center for readability (or Blender center for shifted enclosures)
                if sid in ("STR_FormalGardens", "STR_NWConnectingWing", "STR_WisteriaGateway", "STR_RetainingArcade", "STR_UpperCragSwitchbackWall"):
                    lx, ly = to_plan(g_entry["center_xyz"][0], g_entry["center_xyz"][1])
                else:
                    lx, ly = to_plan(s["center_xy"][0], s["center_xy"][1])
            else:
                shape = s["shape"]
                if shape == "rect":
                    cx, cy = s["center_xy"]
                    sx, sy = s["size_xy"]
                    p0 = to_plan(cx - sx / 2, cy + sy / 2)
                    p1 = to_plan(cx + sx / 2, cy - sy / 2)
                    lx, ly = to_plan(cx, cy)
                    yaw = -s.get("plan_yaw_deg", 0)
                    rotation = f' transform="rotate({yaw:g} {lx:.1f} {ly:.1f})"' if yaw else ""
                    svg.append(
                        f'<rect x="{p0[0]:.1f}" y="{p0[1]:.1f}" width="{p1[0]-p0[0]:.1f}" height="{p1[1]-p0[1]:.1f}" '
                        f'fill="{fill}" stroke="{stroke}" stroke-width="1.8"{rotation}/>'
                    )
                elif shape == "circle":
                    cx, cy = s["center_xy"]
                    r_px = s["radius"] * scale
                    lx, ly = to_plan(cx, cy)
                    svg.append(
                        f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{r_px:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>'
                    )
                elif shape == "octagon":
                    cx, cy = s["center_xy"]
                    pts = octagon_points(cx, cy, s["radius"], to_plan)
                    svg.append(
                        f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>'
                    )
                    lx, ly = to_plan(cx, cy)
                elif shape == "polyline":
                    pts = [to_plan(px, py) for px, py in s["points_xy"]]
                    pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
                    svg.append(
                        f'<polyline points="{pstr}" fill="none" stroke="{stroke}" stroke-width="{max(4.0, s["thickness_m"]*scale):.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
                    )
                    lx, ly = to_plan(s["center_xy"][0], s["center_xy"][1])

            dx, dy = LABEL_OFFSETS.get(sid, (0, 0))
            deferred_labels.append((sid, lx + dx, ly + dy))

    for sid, lx, ly in deferred_labels:
        label = SHORT_LABELS.get(sid, sid)
        lines = label.split("\n")
        y_start = ly - (len(lines) - 1) * 5.5 + 3.5
        for i, ln in enumerate(lines):
            svg.append(f'<text x="{lx:.1f}" y="{y_start + i * 11.5:.1f}" class="struct-lbl">{escape(ln)}</text>')

    # Playable walkthrough route
    wp_pts = [to_plan(w["xyz"][0], w["xyz"][1]) for w in data["playable_walkthrough_path"]]
    pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in wp_pts)
    svg.append(
        f'<polyline points="{pstr}" fill="none" stroke="#059669" stroke-width="2.6" stroke-dasharray="7,4" marker-end="url(#arrow-path)"/>'
    )
    wp_tag_offsets = {0: (-46, -14), 2: (10, -10), 6: (10, -14), 9: (10, -12), 14: (-38, 16)}
    for idx, (w, (px, py)) in enumerate(zip(data["playable_walkthrough_path"], wp_pts)):
        svg.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.6" fill="#059669" stroke="#ffffff" stroke-width="1.3"/>')
        if idx in wp_tag_offsets:
            tdx, tdy = wp_tag_offsets[idx]
            svg.append(
                f'<text x="{px + tdx:.1f}" y="{py + tdy:.1f}" class="grid-lbl" style="fill:#047857;font-weight:700">Z={w["xyz"][2]:g}m</text>'
            )

    # Interior Portal Sockets (cyan diamonds)
    for sock in data["interior_sockets"]:
        sx, sy, _ = sock["position_xyz"]
        px, py = to_plan(sx, sy)
        r = 5.2
        svg.append(
            f'<polygon points="{px:.1f},{py-r:.1f} {px+r:.1f},{py:.1f} {px:.1f},{py+r:.1f} {px-r:.1f},{py:.1f}" '
            f'fill="#06b6d4" stroke="#0e7490" stroke-width="1.3"/>'
        )

    # Locked Reference Cameras + FOV Cones (2 daylight cameras ONLY)
    cam_colors = {"CAM_REF_ABOVE": "#d97706", "CAM_REF_BELOW": "#15803d"}
    cam_lbl_offsets = {
        "CAM_REF_ABOVE": (12, 16),
        "CAM_REF_BELOW": (14, 4),
    }
    for cam in data["reference_cameras"]:
        cid = cam["id"]
        ccol = cam_colors[cid]
        cx, cy, cz = cam["location_xyz"]
        tx, ty, _ = cam["target_xyz"]
        cpx, cpy = to_plan(cx, cy)
        tpx, tpy = to_plan(tx, ty)
        ang = math.atan2(tpy - cpy, tpx - cpx)
        cone_len = 135.0
        half_fov = math.atan(cam["sensor_width_mm"] / (2 * cam["lens_mm"]))
        x1 = cpx + cone_len * math.cos(ang - half_fov)
        y1 = cpy + cone_len * math.sin(ang - half_fov)
        x2 = cpx + cone_len * math.cos(ang + half_fov)
        y2 = cpy + cone_len * math.sin(ang + half_fov)
        svg.append(
            f'<polygon points="{cpx:.1f},{cpy:.1f} {x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f}" '
            f'fill="{ccol}" fill-opacity="0.13" stroke="{ccol}" stroke-width="1.4" stroke-dasharray="4,3"/>'
        )
        svg.append(f'<circle cx="{cpx:.1f}" cy="{cpy:.1f}" r="6.5" fill="{ccol}" stroke="#ffffff" stroke-width="2"/>')
        ldx, ldy = cam_lbl_offsets[cid]
        svg.append(
            f'<text x="{cpx + ldx:.1f}" y="{cpy + ldy:.1f}" class="cam-lbl" style="fill:{ccol}">{cid} (Z={cz:g}m, {cam["lens_mm"]:g}mm)</text>'
        )

    # Compass Rose & Scale Bar (bottom-right clear space inside Plan)
    crx, cry = plan_x0 + plan_w - 64, plan_y0 + plan_h - 156
    svg.append(f'<circle cx="{crx}" cy="{cry}" r="26" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2"/>')
    svg.append(f'<polygon points="{crx},{cry-20} {crx+7},{cry} {crx},{cry-5} {crx-7},{cry}" fill="#0f172a"/>')
    svg.append(f'<text x="{crx}" y="{cry-30}" class="cam-lbl" text-anchor="middle">N (+Y)</text>')

    sb_len = 50.0 * scale
    sbx, sby = plan_x0 + plan_w - sb_len - 28, plan_y0 + plan_h - 90
    svg.append(f'<rect x="{sbx:.1f}" y="{sby:.1f}" width="{sb_len:.1f}" height="8" fill="#0f172a"/>')
    svg.append(f'<rect x="{sbx + sb_len/2:.1f}" y="{sby:.1f}" width="{sb_len/2:.1f}" height="8" fill="#ffffff" stroke="#0f172a" stroke-width="1"/>')
    svg.append(f'<text x="{sbx:.1f}" y="{sby - 5:.1f}" class="grid-lbl">0m</text>')
    svg.append(f'<text x="{sbx + sb_len/2:.1f}" y="{sby - 5:.1f}" class="grid-lbl" text-anchor="middle">25m</text>')
    svg.append(f'<text x="{sbx + sb_len:.1f}" y="{sby - 5:.1f}" class="grid-lbl" text-anchor="end">50m</text>')
    svg.append(f'<text x="{sbx + sb_len/2:.1f}" y="{sby + 22:.1f}" class="grid-lbl" text-anchor="middle">Scale (5,000 UE cm)</text>')

    # ================= PANEL 2: LEGEND, STALE NOTICE & UNREAL CONTRACT =================
    svg.append(
        f'<rect x="{leg_x0}" y="{leg_y0}" width="{leg_w}" height="{leg_h}" rx="12" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>'
    )

    # Prominent Non-Authoritative / Stale Reference Warning Box
    y_cur = leg_y0 + 18
    svg.append(f'<rect x="{leg_x0 + 20}" y="{y_cur}" width="{leg_w - 40}" height="106" rx="8" fill="#fef2f2" stroke="#ef4444" stroke-width="1.6"/>')
    svg.append(f'<text x="{leg_x0 + 36}" y="{y_cur + 24}" class="warn-txt">NON-AUTHORITATIVE SCHEMATIC — DO NOT RELY ON THIS PLAN ALONE</text>')
    warn_lines = [
        "Synced snapshot of build/castle_greybox.blend, but Phase 1 geometry",
        "iterates directly in src/greybox/ and this 2D diagram can go stale.",
        "Authoritative source of truth: build/castle_greybox.blend",
        "(see renders/phase1/ortho_top.png &amp; renders/phase1/ortho_south.png).",
    ]
    for i, wl in enumerate(warn_lines):
        svg.append(f'<text x="{leg_x0 + 36}" y="{y_cur + 44 + i * 16.5}" class="mono" style="fill:#7f1d1d">{wl}</text>')

    y_cur += 132
    svg.append(
        f'<text x="{leg_x0 + 22}" y="{y_cur}" class="panel-title">ZONE OWNERSHIP &amp; 3-MILESTONE BUILD ORDER</text>'
    )

    y_cur += 32
    for z in data["zones"]:
        zid = z["id"]
        stroke, fill, tag = ZONE_COLORS[zid]
        n_st = len(z["structures"])
        svg.append(f'<rect x="{leg_x0 + 22}" y="{y_cur - 13}" width="18" height="18" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        svg.append(f'<text x="{leg_x0 + 50}" y="{y_cur}" class="legend-hd">{zid}  ({n_st} structures)</text>')
        svg.append(f'<text x="{leg_x0 + 50}" y="{y_cur + 18}" class="legend-txt">{escape(z["name"])}</text>')
        svg.append(
            f'<text x="{leg_x0 + 50}" y="{y_cur + 35}" class="grid-lbl">{tag}  |  Base Z={z["plateau_z_m"]:g}m  |  LOD0 ≤ {z["budgets"]["lod0_max_tris"]:,} tris</text>'
        )
        y_cur += 64

    # Map Symbols
    y_cur += 8
    svg.append(f'<line x1="{leg_x0 + 20}" y1="{y_cur - 10}" x2="{leg_x0 + leg_w - 20}" y2="{y_cur - 10}" stroke="#e2e8f0" stroke-width="1.2"/>')
    svg.append(f'<text x="{leg_x0 + 22}" y="{y_cur + 12}" class="panel-title">MAP SYMBOLS &amp; DUAL-CAMERA LOCK</text>')
    y_cur += 34
    svg.append(f'<line x1="{leg_x0 + 24}" y1="{y_cur}" x2="{leg_x0 + 64}" y2="{y_cur}" stroke="#059669" stroke-width="3.0" stroke-dasharray="6,4"/>')
    svg.append(f'<text x="{leg_x0 + 74}" y="{y_cur + 4}" class="legend-txt">1:1 Walkable Path (Lawn 0m → Gate 24m → Great Hall 64m, 15 waypoints)</text>')
    y_cur += 25
    svg.append(f'<rect x="{leg_x0 + 28}" y="{y_cur - 6}" width="32" height="10" fill="#e2e8f0" stroke="#64748b" stroke-width="1.2"/>')
    svg.append(f'<text x="{leg_x0 + 74}" y="{y_cur + 4}" class="legend-txt">Built Blender Ascent Walkways &amp; Campus Plateau Slabs</text>')
    y_cur += 25
    px, py = leg_x0 + 44, y_cur
    svg.append(f'<polygon points="{px},{py-6} {px+6},{py} {px},{py+6} {px-6},{py}" fill="#06b6d4" stroke="#0e7490" stroke-width="1.4"/>')
    svg.append(f'<text x="{leg_x0 + 74}" y="{y_cur + 4}" class="legend-txt">Reserved Watertight Interior Sockets ({len(data["interior_sockets"])} portals)</text>')
    y_cur += 25
    svg.append(f'<circle cx="{leg_x0 + 44}" cy="{y_cur}" r="6" fill="#d97706" stroke="#ffffff" stroke-width="1.5"/>')
    svg.append(f'<text x="{leg_x0 + 74}" y="{y_cur + 4}" class="legend-txt">Locked Reference QA Cameras (CAM_REF_ABOVE &amp; CAM_REF_BELOW)</text>')

    # Dual-Camera Photogrammetry Verification Box
    y_cur += 26
    svg.append(f'<rect x="{leg_x0 + 22}" y="{y_cur}" width="{leg_w - 44}" height="248" rx="8" fill="#fffbeb" stroke="#fcd34d" stroke-width="1.2"/>')
    svg.append(f'<text x="{leg_x0 + 38}" y="{y_cur + 24}" class="legend-hd">PHASE 1 REFERENCE CAMERAS</text>')
    rec_lines = []
    for cam in data["reference_cameras"]:
        w, h = cam["resolution_px"]
        location = ", ".join(f"{v:.2f}" for v in cam["location_xyz"])
        target = ", ".join(f"{v:.2f}" for v in cam["target_xyz"])
        rec_lines.extend([
            f'{cam["id"]}    {w} × {h} px    {cam["lens_mm"]:.2f} mm',
            f"Station ({location}) m",
            f"Target  ({target}) m",
            "",
        ])
    rec_lines.extend([
        "Gate 2 remains open for visual approval.",
        "Z01 follows the aerial plate. Z02 and Z03 follow the lower plate.",
        "For measured residuals and held-out features see docs/phase1_gate2.md.",
    ])
    for i, rl in enumerate(rec_lines):
        svg.append(f'<text x="{leg_x0 + 38}" y="{y_cur + 46 + i * 16.5}" class="mono">{escape(rl)}</text>')

    # Unreal Engine Contract Box
    y_cur += 266
    svg.append(f'<rect x="{leg_x0 + 22}" y="{y_cur}" width="{leg_w - 44}" height="296" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    svg.append(f'<text x="{leg_x0 + 38}" y="{y_cur + 26}" class="legend-hd">UNREAL ENGINE 5 &amp; BLENDER 5.2.1 CONTRACT</text>')
    ue_lines = [
        "• Units / Scale:  1 Blender unit = 1.0m = 100 UE cm (scale 1,1,1)",
        "• Human Capsule:  1.80m H × 0.34m R | Doors ≥ 2.60m × 1.40m",
        "• Stairs / Paths: Riser ≤ 0.19m | Tread ≥ 0.30m | Max Slope ≤ 32°",
        "• Wall Thickness: 1.60m exterior / 2.00m fortress keeps (watertight)",
        "• Normal Maps:    DirectX (-Y green channel) baked to assets/textures/",
        "• ORM Maps:       R = AO | G = Roughness | B = Metallic (Linear)",
        "• Trim / Tile:    4K Gothic trim sheet + 2K ashlar/slate tileables",
        "• Texel Density:  10.24 px/cm walkable | 5.12 px/cm upper towers",
        "• Vertex Colors:  R = Moss | G = Grime Streaks | B = Mortar/Tone",
        "• Collision:      UCX_<Mesh>_XX convex hulls + smooth stair ramps",
        "• Exporters:      glTF 2.0 (.glb) / FBX / USD (instanced campus)",
        "• Render / Color: BLENDER_EEVEE & CYCLES (M3 Pro Metal) | AgX",
        "• Lighting Rigs:  LIGHT_GOLDEN_HOUR (above) & LIGHT_OVERCAST_DAY (below)",
        "• Build Order:    Phase 1 Full Greybox → Phase 2–3 Hero Z01 First",
    ]
    for i, ul in enumerate(ue_lines):
        svg.append(f'<text x="{leg_x0 + 38}" y="{y_cur + 50 + i * 17.5}" class="mono">{escape(ul)}</text>')

    # ================= PANEL 3: FULL-WIDTH SOUTH SKYLINE ELEVATION =================
    svg.append(
        f'<rect x="{elev_x0}" y="{elev_y0}" width="{elev_w}" height="{elev_h}" rx="12" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>'
    )
    svg.append(
        f'<text x="{elev_x0 + 22}" y="{elev_y0 + 32}" class="panel-title">SOUTH SKYLINE ELEVATION — BLENDER SILHOUETTES LOOKING NORTH (+Y), WEST (-X) TO EAST (+X), Z = 0m TO 145m</text>'
    )

    # Z grid lines
    for gz in range(0, 141, 20):
        x1, y1 = to_elev(ex_min, gz)
        x2, y2 = to_elev(ex_max, gz)
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        svg.append(f'<text x="{x1 - 10:.1f}" y="{y1 + 4:.1f}" class="grid-lbl" text-anchor="end">{gz}m</text>')

    # X axis ticks
    for gx in range(-80, 121, 20):
        x1, y1 = to_elev(gx, ez_min)
        x2, y2 = to_elev(gx, ez_max)
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#f1f5f9" stroke-width="1"/>')
        svg.append(f'<text x="{x1:.1f}" y="{y1 + 18:.1f}" class="grid-lbl" text-anchor="middle">X={gx}m</text>')

    # Key elevation datum lines
    for dz, dlbl in [(0, "T0 Lawn 0m"), (11.2, "T1 Stair 11.2m"), (24, "T2 Gate 24m"), (60.6, "T4 Court 60.6m"), (64, "T5 Plateau 64m")]:
        x1, y1 = to_elev(ex_min, dz)
        x2, y2 = to_elev(ex_max, dz)
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#94a3b8" stroke-dasharray="4,4" stroke-width="0.9"/>')
        svg.append(f'<text x="{x2 + 6:.1f}" y="{y1 + 4:.1f}" class="grid-lbl">{dlbl}</text>')

    # Rocky hillside terrain profile (from Blender terrain mesh when available)
    if geom is not None and geom.get("terrain_south_profile_xz"):
        prof = geom["terrain_south_profile_xz"]
        hill_pts = [(prof[0][0], 0.0), *[(p[0], p[1]) for p in prof], (prof[-1][0], 0.0)]
    else:
        hill_pts = [
            (-86, 0), (-78, 60.6), (-62, 64), (128, 64), (134, 24), (134, 0), (-86, 0)
        ]
    hstr = " ".join(f"{to_elev(x, z)[0]:.1f},{to_elev(x, z)[1]:.1f}" for x, z in hill_pts)
    svg.append(f'<polygon points="{hstr}" fill="#e2e8f0" fill-opacity="0.72" stroke="#94a3b8" stroke-width="1.3"/>')

    # Structures back-to-front (largest +Y first)
    elev_items = []
    for z in data["zones"]:
        zid = z["id"]
        stroke, fill, _ = ZONE_COLORS[zid]
        for s in z["structures"]:
            sid = s["id"]
            g_entry = geom["structures"].get(sid) if geom is not None else None
            cy = g_entry["center_xyz"][1] if g_entry is not None else s["center_xy"][1]
            elev_items.append((cy, zid, stroke, fill, s, g_entry))

    elev_items.sort(key=lambda it: -it[0])
    for cy, zid, stroke, fill, s, g_entry in elev_items:
        if g_entry is not None and g_entry.get("elev_xz"):
            d_str = loops_to_path_d(g_entry["elev_xz"], to_elev)
            svg.append(
                f'<path d="{d_str}" fill="{fill}" fill-opacity="0.88" stroke="{stroke}" stroke-width="1.4" stroke-linejoin="round" fill-rule="evenodd"/>'
            )
        else:
            cx = s["center_xy"][0]
            hw = s["size_xy"][0] / 2.0 if s["shape"] in ("rect", "polyline") else s["radius"]
            base_z, eave_z, peak_z = s["base_z"], s["eave_z"], s["peak_z"]
            xL, yB = to_elev(cx - hw, base_z)
            xR, yE = to_elev(cx + hw, eave_z)
            xC, yP = to_elev(cx, peak_z)
            svg.append(
                f'<rect x="{xL:.1f}" y="{yE:.1f}" width="{xR-xL:.1f}" height="{yB-yE:.1f}" '
                f'fill="{fill}" fill-opacity="0.88" stroke="{stroke}" stroke-width="1.5"/>'
            )
            if peak_z > eave_z + 1.5:
                svg.append(
                    f'<polygon points="{xL:.1f},{yE:.1f} {xC:.1f},{yP:.1f} {xR:.1f},{yE:.1f}" '
                    f'fill="{stroke}" fill-opacity="0.22" stroke="{stroke}" stroke-width="1.4"/>'
                )

    # Clean non-overlapping elevation callouts
    elevation_ids = (
        "HollowRoundTurret", "GreatHall", "MachicolatedKeep", "RoundGrandTower",
        "SkybridgeArch", "TallGrandTower", "ClockBellTower", "EastConicalTower",
        "EastGothicWing", "EastSpireTower", "SunkenLawn", "CragWatchPavilion",
        "HillsideDrumBastionEast",
    )
    elev_x_offsets = {
        "RoundGrandTower": -4.0,
        "HillsideDrumBastionEast": 4.0,
    }
    for name in elevation_ids:
        sid = "STR_" + name
        structure = structures[sid]
        g_entry = geom["structures"].get(sid) if geom is not None else None
        wx = structure["center_xy"][0] + elev_x_offsets.get(name, 0.0)
        peak = g_entry["bbox_xyz"][5] if g_entry is not None else structure["peak_z"]
        wz = peak + 4.0
        txt = f'{SHORT_LABELS[sid].replace(chr(10), " ")}\n{peak:g} m'
        if name == "SunkenLawn":
            txt = "Sunken Lawn 48 × 39 m (Z=0m)"
            wz = 6.0
        px, py = to_elev(wx, wz)
        lines = txt.split("\n")
        for i, ln in enumerate(lines):
            svg.append(f'<text x="{px:.1f}" y="{py - (len(lines)-1-i)*13.5:.1f}" class="elev-lbl">{escape(ln)}</text>')

    svg.append("</svg>")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(svg))
    print(f"Wrote {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--png", action="store_true", help="Also render the PNG with macOS Quick Look")
    args = parser.parse_args()
    render_svg()
    if args.png:
        with TemporaryDirectory(dir=OUT_SVG.parent) as tmp:
            subprocess.run(["qlmanage", "-t", "-s", "2000", "-o", tmp, str(OUT_SVG)], check=True)
            (Path(tmp) / (OUT_SVG.name + ".png")).replace(OUT_SVG.with_suffix(".png"))
