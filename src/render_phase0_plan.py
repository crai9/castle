#!/usr/bin/env python3
"""Generate Phase 0 2D architectural schematic plan (2000x2000 SVG) from specs/masterplan.json."""

import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "specs" / "masterplan.json"
OUT_SVG = ROOT / "renders" / "phase0_plan.svg"

ZONE_COLORS = {
    "Z01_GreatHall_Courtyards": ("#d97706", "#fef3c7", "Hero #1 (above.png)"),
    "Z02_SunkenLawn_CragAscent": ("#15803d", "#dcfce7", "M2 (below.png)"),
    "Z03_TwinTowers_BellTower_Skyline": ("#1d4ed8", "#dbeafe", "M3 (below.png)"),
    "Z04_CurvedRotunda_NorthWing": ("#7c3aed", "#ede9fe", "M4 (above.png)"),
    "Z05_NightCitadel_Keep": ("#be123c", "#ffe4e6", "M5 (night.png)"),
    "Z06_EastWings_Perimeter": ("#475569", "#e2e8f0", "M6 (inferred)"),
}

SHORT_LABELS = {
    "STR_GreatHall": "Great Hall\n(6 bays, 44–80m)",
    "STR_MachicolatedKeep": "Machicolated\nKeep (76m)",
    "STR_SkylitCorridor": "Skylit Corridor",
    "STR_FormalGardens": "Formal\nGardens",
    "STR_HollowRoundTurret": "Hollow\nTurret",
    "STR_CourtyardStairs": "Stairs",
    "STR_LionShieldBastion": "Lion\nBastion",
    "STR_IvyOctagonalTurret": "Ivy\nTurret",
    "STR_WisteriaGateway": "Wisteria\nGate",
    "STR_SunkenLawn": "Sunken Lawn Court\n48×32m (Z=0m, 24 figures)",
    "STR_GrandStaircase": "Grand\nStaircase\n(0→14m)",
    "STR_RetainingArcade": "Crag Retaining Arcade (14→24m)",
    "STR_CragWatchPavilion": "Watch\nPavilion",
    "STR_HillsideGatehouse": "Hillside\nGate",
    "STR_HillsideDrumBastion": "Drum\nBastion",
    "STR_RoundGrandTower": "Round Grand\nTower (96m)",
    "STR_SkybridgeArch": "Skybridge\n(72m)",
    "STR_AstronomyTower": "Astronomy\nTower (104m)",
    "STR_ClockBellTower": "Clock/Bell\nTower (92m)",
    "STR_ArchedGalleryWing": "Arched Gallery Wing (62m)",
    "STR_EastGothicWing": "East Gothic\nWing (74m)",
    "STR_CurvedLibraryRotunda": "Curved Library Rotunda\n(3-Story Loggia, 68m)",
    "STR_ConicalCitadelKeep": "Conical Citadel\nKeep (108m)",
    "STR_RoseWindowHall": "Rose-Window\nHall (76m)",
    "STR_DomedChapterHouse": "Domed\nChapel",
    "STR_CitadelArchBridge": "Citadel\nArch",
    "STR_EastCloisterQuad": "East Cloister Quad\n(Inferred, 61m)",
    "STR_NorthCurtainWall": "North Curtain Wall (Inferred, 2m thick)",
}

# Custom pixel label offsets (dx, dy) to keep dense areas crisp and non-overlapping
LABEL_OFFSETS = {
    "STR_SkybridgeArch": (0, 28),
    "STR_AstronomyTower": (8, -14),
    "STR_RoundGrandTower": (-10, 0),
    "STR_CragWatchPavilion": (-34, -8),
    "STR_RetainingArcade": (0, 18),
    "STR_WisteriaGateway": (6, 20),
    "STR_CourtyardStairs": (-8, 2),
    "STR_HillsideGatehouse": (-4, 16),
    "STR_HillsideDrumBastion": (4, 0),
    "STR_CurvedLibraryRotunda": (0, -24),
}


def arc_annulus_path(cx, cy, r_out, r_in, a0_deg, a1_deg, to_px):
    pts_out = []
    pts_in = []
    steps = 36
    for i in range(steps + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * (i / steps))
        pts_out.append(to_px(cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
        pts_in.append(to_px(cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
    pts_in.reverse()
    all_pts = pts_out + pts_in
    return (
        f"M {all_pts[0][0]:.1f},{all_pts[0][1]:.1f} "
        + " ".join(f"L {x:.1f},{y:.1f}" for x, y in all_pts[1:])
        + " Z"
    )


def render_svg():
    data = json.loads(SPEC_PATH.read_text())
    W, H = 2000, 2000

    # Top-left panel: Top-down campus plan (1180 x 1220)
    plan_x0, plan_y0, plan_w, plan_h = 40, 100, 1180, 1220
    wx_min, wx_max = -102.0, 102.0
    wy_min, wy_max = -152.0, 128.0
    scale = min((plan_w - 70) / (wx_max - wx_min), (plan_h - 90) / (wy_max - wy_min))
    ox = plan_x0 + 48 + ((plan_w - 70) - (wx_max - wx_min) * scale) / 2.0
    oy = plan_y0 + 48 + ((plan_h - 90) - (wy_max - wy_min) * scale) / 2.0

    def to_plan(wx, wy):
        return ox + (wx - wx_min) * scale, oy + (wy_max - wy) * scale

    # Top-right panel: Legend, Zone Ownership & Unreal Contract (715 x 1220)
    leg_x0, leg_y0, leg_w, leg_h = 1245, 100, 715, 1220

    # Bottom full-width panel: South Skyline Elevation Profile (1920 x 620)
    elev_x0, elev_y0, elev_w, elev_h = 40, 1345, 1920, 615
    ez_min, ez_max = -6.0, 118.0
    ex_min, ex_max = -96.0, 96.0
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
          .title { font: 700 28px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; }
          .subtitle { font: 400 15px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #475569; }
          .panel-title { font: 700 17px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; }
          .grid-lbl { font: 500 11px ui-monospace, SFMono-Regular, Menlo, monospace; fill: #64748b; }
          .struct-lbl { font: 600 11px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; text-anchor: middle; }
          .elev-lbl { font: 600 12px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; text-anchor: middle; }
          .cam-lbl { font: 700 11.5px ui-monospace, SFMono-Regular, Menlo, monospace; fill: #0f172a; }
          .legend-hd { font: 700 14px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #0f172a; }
          .legend-txt { font: 400 13px -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; fill: #334155; }
          .mono { font: 500 12px ui-monospace, SFMono-Regular, Menlo, monospace; fill: #1e293b; }
        </style>
        <marker id="arrow-path" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>
        </marker>
        </defs>"""
    )

    svg.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#f8fafc"/>')

    # Header
    svg.append(
        '<text x="40" y="48" class="title">PHASE 0 MASTERPLAN — GOTHIC HILLTOP CASTLE CAMPUS (1:1 UNREAL ENGINE 5 SCALE)</text>'
    )
    svg.append(
        '<text x="40" y="74" class="subtitle">Generated directly from specs/masterplan.json  |  Blender 5.2.1 LTS (Apple M3 Pro Metal)  |  1 unit = 1m = 100 UE cm  |  Datum Z=0m: Sunken Lawn</text>'
    )

    # ================= PANEL 1: TOP-DOWN CAMPUS PLAN =================
    svg.append(
        f'<rect x="{plan_x0}" y="{plan_y0}" width="{plan_w}" height="{plan_h}" rx="12" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>'
    )
    svg.append(
        f'<text x="{plan_x0 + 20}" y="{plan_y0 + 30}" class="panel-title">TOP-DOWN CAMPUS PLAN (NORTH = +Y, 20m METRIC GRID)</text>'
    )

    # Grid lines
    for gx in range(-100, 101, 20):
        x1, y1 = to_plan(gx, wy_min)
        x2, y2 = to_plan(gx, wy_max)
        sw = "1.2" if gx == 0 else "0.7"
        col = "#94a3b8" if gx == 0 else "#e2e8f0"
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{x1:.1f}" y="{y1 + 15:.1f}" class="grid-lbl" text-anchor="middle">{gx}m</text>')

    for gy in range(-140, 121, 20):
        x1, y1 = to_plan(wx_min, gy)
        x2, y2 = to_plan(wx_max, gy)
        sw = "1.2" if gy == 0 else "0.7"
        col = "#94a3b8" if gy == 0 else "#e2e8f0"
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{x1 - 6:.1f}" y="{y1 + 4:.1f}" class="grid-lbl" text-anchor="end">{gy}m</text>')

    # Subtle elevation tier footprints
    tier_fills = ["#f0fdf4", "#ecfccb", "#fef9c3", "#ffedd5", "#fef3c7", "#f1f5f9", "#fae8ff"]
    for idx, t in enumerate(data["terrain_tiers"]):
        bx0, by0, bx1, by1 = t["bounds_xy"]
        p0 = to_plan(bx0, by1)
        p1 = to_plan(bx1, by0)
        svg.append(
            f'<rect x="{p0[0]:.1f}" y="{p0[1]:.1f}" width="{p1[0]-p0[0]:.1f}" height="{p1[1]-p0[1]:.1f}" '
            f'rx="8" fill="{tier_fills[idx % len(tier_fills)]}" fill-opacity="0.28" stroke="#cbd5e1" stroke-dasharray="5,4" stroke-width="0.9"/>'
        )

    # Zone footprints + structures
    for z in data["zones"]:
        zid = z["id"]
        stroke, fill, _ = ZONE_COLORS[zid]
        bx0, by0, _, bx1, by1, _ = z["bounds_xyz"]
        zp0 = to_plan(bx0, by1)
        zp1 = to_plan(bx1, by0)
        dash = ' stroke-dasharray="8,4"' if zid != "Z01_GreatHall_Courtyards" else ""
        sw = "2.6" if zid == "Z01_GreatHall_Courtyards" else "1.6"
        svg.append(
            f'<rect x="{zp0[0]:.1f}" y="{zp0[1]:.1f}" width="{zp1[0]-zp0[0]:.1f}" height="{zp1[1]-zp0[1]:.1f}" '
            f'rx="8" fill="{fill}" fill-opacity="0.28" stroke="{stroke}" stroke-width="{sw}"{dash}/>'
        )
        # Zone tag in top-right corner of zone box
        svg.append(
            f'<text x="{zp1[0] - 6:.1f}" y="{zp0[1] + 14:.1f}" class="grid-lbl" text-anchor="end" style="fill:{stroke};font-weight:700">{zid.split("_")[0]} (Z={z["plateau_z_m"]:g}m)</text>'
        )

        for s in z["structures"]:
            sid = s["id"]
            shape = s["shape"]
            if shape == "rect":
                cx, cy = s["center_xy"]
                sx, sy = s["size_xy"]
                p0 = to_plan(cx - sx / 2, cy + sy / 2)
                p1 = to_plan(cx + sx / 2, cy - sy / 2)
                svg.append(
                    f'<rect x="{p0[0]:.1f}" y="{p0[1]:.1f}" width="{p1[0]-p0[0]:.1f}" height="{p1[1]-p0[1]:.1f}" '
                    f'fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
                )
                lx, ly = to_plan(cx, cy)
            elif shape == "circle":
                cx, cy = s["center_xy"]
                r_px = s["radius"] * scale
                lx, ly = to_plan(cx, cy)
                svg.append(
                    f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{r_px:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
                )
            elif shape == "arc":
                cx, cy = s["center_xy"]
                d = arc_annulus_path(
                    cx, cy, s["outer_radius"], s["inner_radius"],
                    s["start_angle_deg"], s["end_angle_deg"], to_plan
                )
                svg.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
                mid_a = math.radians((s["start_angle_deg"] + s["end_angle_deg"]) / 2.0)
                mid_r = (s["outer_radius"] + s["inner_radius"]) / 2.0
                lx, ly = to_plan(cx + mid_r * math.cos(mid_a), cy + mid_r * math.sin(mid_a))
            elif shape == "polyline":
                pts = [to_plan(px, py) for px, py in s["points_xy"]]
                pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
                svg.append(
                    f'<polyline points="{pstr}" fill="none" stroke="{stroke}" stroke-width="{max(4.0, s["thickness_m"]*scale):.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
                )
                lx, ly = (pts[0][0] + pts[1][0]) / 2.0 + 18, pts[0][1] - 10

            dx, dy = LABEL_OFFSETS.get(sid, (0, 0))
            lx += dx
            ly += dy
            label = SHORT_LABELS.get(sid, sid)
            lines = label.split("\n")
            y_start = ly - (len(lines) - 1) * 6.0 + 3.5
            for i, ln in enumerate(lines):
                svg.append(f'<text x="{lx:.1f}" y="{y_start + i * 12.5:.1f}" class="struct-lbl">{escape(ln)}</text>')

    # Playable 1:1 Player Walkthrough Route
    wp_pts = [to_plan(w["xyz"][0], w["xyz"][1]) for w in data["playable_walkthrough_path"]]
    pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in wp_pts)
    svg.append(
        f'<polyline points="{pstr}" fill="none" stroke="#059669" stroke-width="3.2" stroke-dasharray="8,5" marker-end="url(#arrow-path)"/>'
    )
    wp_tag_offsets = {0: (-42, -16), 6: (10, -14), 8: (12, -12), 11: (-46, -12)}
    for idx, (w, (px, py)) in enumerate(zip(data["playable_walkthrough_path"], wp_pts)):
        svg.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="#059669" stroke="#ffffff" stroke-width="1.5"/>')
        if idx in wp_tag_offsets:
            tdx, tdy = wp_tag_offsets[idx]
            svg.append(
                f'<text x="{px + tdx:.1f}" y="{py + tdy:.1f}" class="grid-lbl" style="fill:#047857;font-weight:700">Z={w["xyz"][2]:g}m</text>'
            )

    # Interior Portal Sockets (cyan diamonds)
    for sock in data["interior_sockets"]:
        sx, sy, _ = sock["position_xyz"]
        px, py = to_plan(sx, sy)
        r = 6.0
        svg.append(
            f'<polygon points="{px:.1f},{py-r:.1f} {px+r:.1f},{py:.1f} {px:.1f},{py+r:.1f} {px-r:.1f},{py:.1f}" '
            f'fill="#06b6d4" stroke="#0e7490" stroke-width="1.5"/>'
        )

    # Locked Reference Cameras + FOV Cones
    cam_colors = {"CAM_REF_ABOVE": "#d97706", "CAM_REF_BELOW": "#15803d", "CAM_REF_NIGHT": "#be123c"}
    cam_lbl_offsets = {
        "CAM_REF_ABOVE": (12, 18),
        "CAM_REF_BELOW": (-110, 22),
        "CAM_REF_NIGHT": (14, 4),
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
        half_fov = math.radians(22.0)
        x1 = cpx + cone_len * math.cos(ang - half_fov)
        y1 = cpy + cone_len * math.sin(ang - half_fov)
        x2 = cpx + cone_len * math.cos(ang + half_fov)
        y2 = cpy + cone_len * math.sin(ang + half_fov)
        svg.append(
            f'<polygon points="{cpx:.1f},{cpy:.1f} {x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f}" '
            f'fill="{ccol}" fill-opacity="0.14" stroke="{ccol}" stroke-width="1.4" stroke-dasharray="4,3"/>'
        )
        svg.append(f'<circle cx="{cpx:.1f}" cy="{cpy:.1f}" r="7" fill="{ccol}" stroke="#ffffff" stroke-width="2"/>')
        ldx, ldy = cam_lbl_offsets[cid]
        svg.append(
            f'<text x="{cpx + ldx:.1f}" y="{cpy + ldy:.1f}" class="cam-lbl" style="fill:{ccol}">{cid} (Z={cz:g}m)</text>'
        )

    # Compass Rose & Scale Bar (top-right clear space inside Plan)
    crx, cry = plan_x0 + plan_w - 60, plan_y0 + 78
    svg.append(f'<circle cx="{crx}" cy="{cry}" r="26" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2"/>')
    svg.append(f'<polygon points="{crx},{cry-20} {crx+7},{cry} {crx},{cry-5} {crx-7},{cry}" fill="#0f172a"/>')
    svg.append(f'<text x="{crx}" y="{cry-30}" class="cam-lbl" text-anchor="middle">N (+Y)</text>')

    sb_len = 50.0 * scale
    sbx, sby = plan_x0 + plan_w - sb_len - 28, plan_y0 + 148
    svg.append(f'<rect x="{sbx:.1f}" y="{sby:.1f}" width="{sb_len:.1f}" height="8" fill="#0f172a"/>')
    svg.append(f'<rect x="{sbx + sb_len/2:.1f}" y="{sby:.1f}" width="{sb_len/2:.1f}" height="8" fill="#ffffff" stroke="#0f172a" stroke-width="1"/>')
    svg.append(f'<text x="{sbx:.1f}" y="{sby - 5:.1f}" class="grid-lbl">0m</text>')
    svg.append(f'<text x="{sbx + sb_len/2:.1f}" y="{sby - 5:.1f}" class="grid-lbl" text-anchor="middle">25m</text>')
    svg.append(f'<text x="{sbx + sb_len:.1f}" y="{sby - 5:.1f}" class="grid-lbl" text-anchor="end">50m</text>')
    svg.append(f'<text x="{sbx + sb_len/2:.1f}" y="{sby + 22:.1f}" class="grid-lbl" text-anchor="middle">Scale (5,000 UE cm)</text>')

    # ================= PANEL 2: LEGEND, RECONCILIATION & UNREAL CONTRACT =================
    svg.append(
        f'<rect x="{leg_x0}" y="{leg_y0}" width="{leg_w}" height="{leg_h}" rx="12" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>'
    )
    svg.append(
        f'<text x="{leg_x0 + 22}" y="{leg_y0 + 32}" class="panel-title">ZONE OWNERSHIP &amp; INCREMENTAL BUILD ORDER</text>'
    )

    y_cur = leg_y0 + 66
    for z in data["zones"]:
        zid = z["id"]
        stroke, fill, tag = ZONE_COLORS[zid]
        svg.append(f'<rect x="{leg_x0 + 22}" y="{y_cur - 13}" width="18" height="18" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        svg.append(f'<text x="{leg_x0 + 50}" y="{y_cur}" class="legend-hd">{zid}  —  {tag}</text>')
        svg.append(
            f'<text x="{leg_x0 + 50}" y="{y_cur + 18}" class="legend-txt">{escape(z["name"])}</text>'
        )
        svg.append(
            f'<text x="{leg_x0 + 50}" y="{y_cur + 35}" class="grid-lbl">Plateau Z={z["plateau_z_m"]:g}m  |  LOD0 ≤ {z["budgets"]["lod0_max_tris"]:,} tris  |  Instancing ≥ {z["budgets"]["min_instancing_ratio"]}×</text>'
        )
        y_cur += 64

    # Map Symbols
    y_cur += 8
    svg.append(f'<line x1="{leg_x0 + 20}" y1="{y_cur - 10}" x2="{leg_x0 + leg_w - 20}" y2="{y_cur - 10}" stroke="#e2e8f0" stroke-width="1.2"/>')
    svg.append(f'<text x="{leg_x0 + 22}" y="{y_cur + 12}" class="panel-title">MAP SYMBOLS &amp; RECONCILIATION</text>')
    y_cur += 36
    svg.append(f'<line x1="{leg_x0 + 24}" y1="{y_cur}" x2="{leg_x0 + 64}" y2="{y_cur}" stroke="#059669" stroke-width="3.2" stroke-dasharray="6,4"/>')
    svg.append(f'<text x="{leg_x0 + 74}" y="{y_cur + 4}" class="legend-txt">1:1 Playable Walkthrough (Lawn 0m → Gate 30m → Great Hall 44m)</text>')
    y_cur += 28
    px, py = leg_x0 + 44, y_cur
    svg.append(f'<polygon points="{px},{py-6} {px+6},{py} {px},{py+6} {px-6},{py}" fill="#06b6d4" stroke="#0e7490" stroke-width="1.5"/>')
    svg.append(f'<text x="{leg_x0 + 74}" y="{y_cur + 4}" class="legend-txt">Reserved Portal / Interior Sockets ({len(data["interior_sockets"])} watertight openings)</text>')
    y_cur += 28
    svg.append(f'<circle cx="{leg_x0 + 44}" cy="{y_cur}" r="6" fill="#d97706" stroke="#ffffff" stroke-width="1.5"/>')
    svg.append(f'<text x="{leg_x0 + 74}" y="{y_cur + 4}" class="legend-txt">Locked Reference QA Cameras (above / below / night)</text>')

    # Key Reconciliations Summary
    y_cur += 30
    svg.append(f'<rect x="{leg_x0 + 22}" y="{y_cur}" width="{leg_w - 44}" height="248" rx="8" fill="#fffbeb" stroke="#fcd34d" stroke-width="1.2"/>')
    svg.append(f'<text x="{leg_x0 + 38}" y="{y_cur + 24}" class="legend-hd">KEY REFERENCE RECONCILIATIONS (LOCKED)</text>')
    rec_lines = [
        "R1  Night Plate (night.png) → Placed on NW high crag (Z05, Z=48m)",
        "    so CAM_REF_NIGHT frames Conical Keep + Rose Hall + Domed Chapel",
        "    with Z03 Astronomy Tower behind it — zero conflict with above/below.",
        "R2  Unified Limestone Albedo → Single warm buff/honey stone palette;",
        "    color differences come from calibrated 3-mood lighting rigs.",
        "R3  Great Hall Anchor → West-SW plateau (Z01, Z=44m) matching both",
        "    below.png upper-left silhouette and above.png SSW aerial angle.",
        "R4  Inferred Climb-Way → Vaulted ramp behind Hillside Gatehouse",
        "    (Z=30m → 40.6m) emerging through Wisteria Gateway to Great Hall.",
        "R5  360° Watertight Enclosure → Inferred East Cloister + 2m North",
        "    Curtain Wall (Z06) so there are zero flat movie-set backs.",
    ]
    for i, rl in enumerate(rec_lines):
        svg.append(f'<text x="{leg_x0 + 38}" y="{y_cur + 48 + i * 18.5}" class="mono">{escape(rl)}</text>')

    # Unreal Engine Contract Box
    y_cur += 268
    svg.append(f'<rect x="{leg_x0 + 22}" y="{y_cur}" width="{leg_w - 44}" height="284" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    svg.append(f'<text x="{leg_x0 + 38}" y="{y_cur + 26}" class="legend-hd">UNREAL ENGINE 5 &amp; BLENDER 5.2.1 CONTRACT</text>')
    ue_lines = [
        "• Units / Scale:  1 Blender unit = 1.0m = 100 UE cm (scale 1,1,1)",
        "• Human Capsule:  1.80m H × 0.34m R | Doors ≥ 2.60m × 1.40m",
        "• Stairs / Paths: Riser ≤ 0.19m | Tread ≥ 0.30m | Paths ≥ 3.0m W",
        "• Wall Thickness: 1.60m exterior / 2.00m fortress keeps (watertight)",
        "• Normal Maps:    DirectX (-Y green channel) baked to assets/textures/",
        "• ORM Maps:       R = AO | G = Roughness | B = Metallic (Linear)",
        "• Trim / Tile:    4K Gothic trim sheet + 2K ashlar/slate tileables",
        "• Texel Density:  10.24 px/cm walkable | 5.12 px/cm upper towers",
        "• Vertex Colors:  R = Moss | G = Grime Streaks | B = Mortar/Tone",
        "• Collision:      UCX_<Mesh>_XX convex hulls + smooth stair ramps",
        "• Exporters:      glTF 2.0 (.glb) / FBX / USD (instanced campus)",
        "• Render / Color: BLENDER_EEVEE & CYCLES (M3 Pro Metal) | AgX",
        "• Build Order:    Phase 1 Full Greybox → Phase 2-3 Hero Z01 First",
    ]
    for i, ul in enumerate(ue_lines):
        svg.append(f'<text x="{leg_x0 + 38}" y="{y_cur + 50 + i * 18.5}" class="mono">{escape(ul)}</text>')

    # ================= PANEL 3: FULL-WIDTH SOUTH SKYLINE ELEVATION =================
    svg.append(
        f'<rect x="{elev_x0}" y="{elev_y0}" width="{elev_w}" height="{elev_h}" rx="12" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>'
    )
    svg.append(
        f'<text x="{elev_x0 + 22}" y="{elev_y0 + 32}" class="panel-title">SOUTH SKYLINE ELEVATION PROFILE — LOOKING NORTH (+Y), WEST (-X) TO EAST (+X), Z = 0m TO 112m</text>'
    )

    # Z grid lines
    for gz in range(0, 120, 20):
        x1, y1 = to_elev(ex_min, gz)
        x2, y2 = to_elev(ex_max, gz)
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        svg.append(f'<text x="{x1 - 10:.1f}" y="{y1 + 4:.1f}" class="grid-lbl" text-anchor="end">{gz}m</text>')

    # X axis ticks
    for gx in range(-80, 81, 20):
        x1, y1 = to_elev(gx, ez_min)
        x2, y2 = to_elev(gx, ez_max)
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#f1f5f9" stroke-width="1"/>')
        svg.append(f'<text x="{x1:.1f}" y="{y1 + 18:.1f}" class="grid-lbl" text-anchor="middle">X={gx}m</text>')

    # Key elevation datum lines
    for dz, dlbl in [(0, "T0 Lawn 0m"), (14, "T1 Stair Top 14m"), (30, "T3 Gate 30m"), (44, "T5 Plateau 44m"), (48, "T6 Citadel 48m")]:
        x1, y1 = to_elev(ex_min, dz)
        x2, y2 = to_elev(ex_max, dz)
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#94a3b8" stroke-dasharray="4,4" stroke-width="0.9"/>')
        svg.append(f'<text x="{x2 + 6:.1f}" y="{y1 + 4:.1f}" class="grid-lbl">{dlbl}</text>')

    # Rocky hillside terrain profile
    hill_pts = [
        (-94, 0), (-82, 40.6), (-76, 44), (-22, 44), (-16, 48), (12, 48),
        (16, 44), (86, 44), (94, 16), (94, 0), (-94, 0)
    ]
    hstr = " ".join(f"{to_elev(x, z)[0]:.1f},{to_elev(x, z)[1]:.1f}" for x, z in hill_pts)
    svg.append(f'<polygon points="{hstr}" fill="#e2e8f0" fill-opacity="0.7" stroke="#94a3b8" stroke-width="1.4"/>')

    # Structures back-to-front (largest +Y first)
    elev_items = []
    for z in data["zones"]:
        zid = z["id"]
        stroke, fill, _ = ZONE_COLORS[zid]
        for s in z["structures"]:
            if s["shape"] == "polyline":
                continue
            cx, cy = s["center_xy"]
            if s["shape"] == "rect":
                hw = s["size_xy"][0] / 2.0
            elif s["shape"] == "circle":
                hw = s["radius"]
            elif s["shape"] == "arc":
                hw = s["outer_radius"]
            elev_items.append((cy, zid, stroke, fill, s, cx, hw))

    elev_items.sort(key=lambda it: -it[0])
    for cy, zid, stroke, fill, s, cx, hw in elev_items:
        base_z = s["base_z"]
        eave_z = s["eave_z"]
        peak_z = s["peak_z"]
        xL, yB = to_elev(cx - hw, base_z)
        xR, yE = to_elev(cx + hw, eave_z)
        xC, yP = to_elev(cx, peak_z)
        svg.append(
            f'<rect x="{xL:.1f}" y="{yE:.1f}" width="{xR-xL:.1f}" height="{yB-yE:.1f}" '
            f'fill="{fill}" fill-opacity="0.88" stroke="{stroke}" stroke-width="1.6"/>'
        )
        if peak_z > eave_z + 1.5:
            svg.append(
                f'<polygon points="{xL:.1f},{yE:.1f} {xC:.1f},{yP:.1f} {xR:.1f},{yE:.1f}" '
                f'fill="{stroke}" fill-opacity="0.22" stroke="{stroke}" stroke-width="1.4"/>'
            )

    # Clean non-overlapping elevation callouts
    elev_callouts = [
        (-67, 73, "Curved Rotunda\n68.5m (back)"),
        (-48, 84, "Great Hall\nTwin Spires / Flèche 80m"),
        (-24, 79, "Machicolated\nKeep 76m"),
        (-14, 111, "Conical Citadel Keep\n108m (Z05 back)"),
        (-2, 99, "Round Grand\nTower 96m"),
        (9.5, 79, "Skybridge\n72m"),
        (21, 107, "Astronomy\nTower 104m"),
        (40, 95, "Clock/Bell\nTower 92m"),
        (74, 77, "East Gothic\nWing 74m"),
        (0, 7, "Sunken Lawn Z=0m (24 figures @ 1.75m)"),
        (-14, 34, "Watch\nPavilion 31m"),
        (24, 46, "Hillside Gate 30m\n+ Drum Bastion 54m"),
    ]
    for wx, wz, txt in elev_callouts:
        px, py = to_elev(wx, wz)
        lines = txt.split("\n")
        for i, ln in enumerate(lines):
            svg.append(f'<text x="{px:.1f}" y="{py - (len(lines)-1-i)*14:.1f}" class="elev-lbl">{escape(ln)}</text>')

    svg.append("</svg>")
    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text("\n".join(svg))
    print(f"Wrote {OUT_SVG}")


if __name__ == "__main__":
    render_svg()
