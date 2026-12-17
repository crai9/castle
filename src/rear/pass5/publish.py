"""Verify Pass 5 evidence and publish the dedicated local-file Pass 5 comparison viewer.

Published under renders/rear/pass5/, allowing instant switching between:
- Original references (rear-winter, above, below)
- Unchanged detailed exterior study (base)
- Pass 4 Refined (p4 — Pass 3 high range + Pass 4 left/middle + Pass 2 foreground/descent context)
- Pass 5 Refined (refined — complete rear massing shells across Pass 3, Pass 4 and Pass 5)
with depth-tested cyan overlays, full-resolution shaded renders, dimensioned plan & sections,
close enclosure & descent junction views, and 1.65 m eye-level inspections from both stair directions.
"""

import csv
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ..sections import ALERT, CLIFF, CUT, INK, MUTED, PAPER, SLAB, crossings, label, segment_sets
from .common import DEST, PUBLIC, ROOT
from .render_views import views

PASS2_BUILD = ROOT / "build/study/layout"
PASS4_PUBLIC = ROOT / "renders/rear/pass4"


def _loads(p):
    return json.loads(p.read_text())


def overlay(source, target):
    """Build transparent indexed cyan edge layer so all variants share the original PNG."""
    mask = Image.open(source)
    wide = mask.width > 2000
    edge = mask.filter(ImageFilter.MaxFilter(3)) if wide else mask
    halo = mask.filter(ImageFilter.MaxFilter(5 if wide else 3))
    layer = Image.new("P", mask.size)
    layer.putpalette([0, 0, 0, 6, 32, 45, 0, 245, 255])
    layer.paste(1, mask=halo)
    layer.paste(2, mask=edge)
    layer.save(target, transparency=bytes([0, 140, 224]), bits=2)


def survey(variant="refined"):
    out = DEST / variant
    qa = _loads(out / "checks.json")
    g = qa["gates"]
    assert qa["overall_pass"] and all(v["passed"] for v in g.values()), (variant, qa)
    counts = [
        g["route"]["waypoints_checked"],
        g["route"]["samples_checked"],
        len(g["route"]["stairs"]["details"]),
        g["sockets"]["sockets_passed"],
        g["sockets"]["interior_volumes_count"],
        g["west_approach"]["floor_samples_supported"],
    ]
    assert counts == [27, 825, 3, 9, 7, 7755], counts

    probes = _loads(out / "probes.json")
    assert not any(probes["door_blockers"].values()), probes["door_blockers"]

    # Resolved Pass 2 enclosure joints assertions
    ej = probes["enclosure_joints"]
    assert ej["drum_to_front_wall_overlap_tris"] > 0, ej
    assert ej["front_wall_to_projection_overlap_tris"] > 0, ej
    assert ej["projection_to_short_return_overlap_tris"] > 0, ej
    assert ej["chimney_gable_to_low_roof_overlap_tris"] > 0, ej
    assert ej["front_wall_to_chimney_gable_gap_m"] >= 1.2, ej

    # Pass 4 & 3 regression guards
    assert probes["road_metrics"]["min_width_m"] >= 4.0, probes["road_metrics"]
    assert probes["road_metrics"]["max_grade_pct"] <= 15.5, probes["road_metrics"]
    assert probes["east_wing_return_overlap_tris"] > 0
    assert probes["lantern_to_landing_tread_m"] >= 2.0
    assert probes["arcade_min_embed"] >= 7.0

    for route_name in ("enclosure_walk", "lower", "lower_shelf", "road", "middle_alley", "stairs", "courtyard", "third_arch"):
        assert not probes[route_name]["misses"], (variant, route_name, probes[route_name]["misses"][:3])
        assert not probes[route_name]["centre_obstacles"], (variant, route_name)
    for fname, fstat in probes["foundations"].items():
        assert fstat["max_air"] <= 0.001, (variant, fname, fstat)

    data = dict(np.load(out / "scene.npz"))
    cut = segment_sets(data, 39.70)
    edge_y = float(cut[SLAB][:, :, 0].max())
    assert abs(edge_y - 52.0) < 0.001, (variant, edge_y)

    def rock_z(y_val):
        return max(
            z
            for n, segs in cut.items()
            if n.startswith(("P3_Rock", "P4_ApproachRockBench", "P5_Rock", "TER_"))
            for z in crossings(segs, y_val)
        )

    support = dict(
        edge_y=edge_y,
        rock_z_at_edge=rock_z(edge_y - 0.001),
        old_cliff_z_at_66=max(crossings(cut[CLIFF], 66.0)),
        rock_z_at_66=rock_z(66.0),
        soffit=58.0,
    )
    assert support["rock_z_at_edge"] >= 57.999, support

    report = dict(
        meshes=g["mesh"]["mesh_object_count"],
        checks={k: v["passed"] for k, v in g.items()},
        counts=counts,
        west=g["west_approach"],
        probes=probes,
        slab=support,
        views={},
    )
    for title, cam, w, h, plate in views(variant):
        row = _loads(out / f"{title}.json")
        assert row["size"] == [w, h], (variant, title, row["size"], [w, h])
        np.testing.assert_allclose(row["axes"], cam.axes, atol=1e-4)
        np.testing.assert_allclose(row["origin"], cam.origin, atol=1e-4)
        if title == "above":
            assert row.get("four_aerial_crowns_identical", False)
            old = Image.open(PASS2_BUILD / "base/above_mask.png")
            now = Image.open(out / "above_mask.png")
            for x, y in [(279, 462), (516, 462), (308, 694), (541, 694)]:
                box = (x - 12, y - 12, x + 13, y + 13)
                assert old.crop(box).tobytes() == now.crop(box).tobytes()
            assert not any(
                "GreatHall" in n or "FormalGardens" in n or "STUDY_Hall_" in n
                for n in row.get("replaced_by_additions", {})
            )
        if title == "below":
            assert row["bridge_daylight"] == 1850
            assert row["new_sky_loss_above_v190"] == 0
        if title == "A":
            # Pass 5 enclosure landmark checks
            np.testing.assert_allclose(row["landmarks"]["drum_crown"]["delta"], [0.0, 0.0], atol=4.0)
            np.testing.assert_allclose(row["landmarks"]["P5_ProjectionCap"]["delta"], [0.0, 0.0], atol=4.0)
            np.testing.assert_allclose(row["landmarks"]["chimney_cap"]["delta"], [0.0, 0.0], atol=4.0)
            # Pass 4 & 3 regression guards
            for k in ("P4_WestConeCap", "P4_InnerConeCap", "P4_LeftLanternCap", "P4_MiddleSpireCap"):
                np.testing.assert_allclose(row["landmarks"][k]["delta"], [0.0, 0.0], atol=1.5)
            assert max(abs(x) for x in row["middle_pier_x_delta"]) <= 2.0
            np.testing.assert_allclose(row["gallery_x4250_projected"], [670, 777, 874], atol=2.0)
            assert row["far_peak_cap_pixels"] >= 9500
        report["views"][title] = row
    return report


def _build_sheets(public_dir):
    """Build two high-resolution Pass 5 comparison sheets: overview & junctions/eye-level."""
    winter = Image.open(ROOT / "reference/rear-winter.png").convert("RGB")

    # Sheet 1: Progression comparison (Reference / Pass 4 context blockout / Pass 5 architectural shells)
    page = Image.new("RGB", (3100, 2240), PAPER)
    d = ImageDraw.Draw(page)
    label(d, (65, 62), "Pass 5 foreground enclosure & lower descent  /  from Pass 2 context blockout to architectural shells", 46, INK, bold=True)
    label(
        d,
        (67, 130),
        "Camera A native crops at identical scale  /  depth-tested cyan edges  /  resolved enclosure joints & lower descent masonry",
        29,
        MUTED,
    )
    cols = [
        ("ref", "Winter reference"),
        ("p4", "Pass 4  /  Pass 2 foreground & descent context"),
        ("refined", "Pass 5  /  Architectural shells"),
    ]
    rows = [
        (
            (1940, 1400, 3140, 2070),
            (
                "Corbelled drum (2231,1668), sloped 7-merlon wall, stepped chimney gable & 4-stack roof.",
                "Pass 4 context: plain drum (1.16 m gap), 46 mm wall pinch, short LowRoof & plain block.",
                "Pass 5: joined Drum–Wall–Projection, 2.2 m walk, 8-step gable & full LowRoof.",
            ),
        ),
        (
            (2880, 1420, 3820, 2060),
            (
                "Hipped guard projection (3015,1755), 4 crenellated cluster turrets & machicolated return.",
                "Pass 4 context: plain cylinders, 0.16 m return gap & narrow pyramid projection.",
                "Pass 5: twin-arch Projection joined to corbelled ShortReturn, Clusters 0–3 & cliff drum.",
            ),
        ),
        (
            (3740, 1520, 6240, 2600),
            (
                "Upper stair, arched retaining openings, mid-slope outcrop, lower steps & shadowed shelf.",
                "Pass 4 context: plain stair ramps without parapets, blocky foot plinth & blank walls.",
                "Pass 5: 3-bay RetainingArcade, cheek-parapeted LowerSteps, buttressed shelf & crags.",
            ),
        ),
    ]
    for ci, (k, cap) in enumerate(cols):
        x = 65 + 1000 * ci
        label(d, (x, 210), cap, 34, CUT, bold=True)
        for ri, (box, notes) in enumerate(rows):
            y = 252 + 644 * ri
            im = winter.crop(box)
            if k == "p4":
                ov = Image.open(PASS4_PUBLIC / "refined/A_edges.png").convert("RGBA").crop(box)
                im.paste(ov, mask=ov.getchannel("A"))
            elif k == "refined":
                ov = Image.open(public_dir / "refined/A_edges.png").convert("RGBA").crop(box)
                im.paste(ov, mask=ov.getchannel("A"))
            page.paste(im.resize((970, 544), Image.Resampling.LANCZOS), (x, y))
            label(d, (x, y + 582), notes[ci], 24, INK)
    label(
        d,
        (65, 2188),
        "All 3 Pass 2 enclosure joints resolved  /  43 foundation groups 0.000 m air  /  1,850/1,850 bridge sky px & 0 sky loss >v190  /  4 aerial crowns identical.",
        27,
        ALERT,
    )
    page.save(public_dir / "comparison_sheet.jpg", quality=93, subsampling=0)

    # Sheet 2: Spatial, junction & 1.65 m eye-level verification sheet (6 panels)
    page2 = Image.new("RGB", (3100, 1740), PAPER)
    d2 = ImageDraw.Draw(page2)
    label(d2, (65, 62), "Pass 5 spatial & human-scale verification  /  enclosure joints, retaining arcade & lower descent", 46, INK, bold=True)
    label(
        d2,
        (67, 130),
        "Close architectural junctions, bidirectional 1.65 m lower stair checks and oblique aerial of the complete rear exterior",
        29,
        MUTED,
    )
    panels = [
        ("refined/close_drum_wall.jpg", "01  Close — Drum, crenellated FrontWall, raking terrace & stepped ChimneyGable"),
        ("refined/close_clusters.jpg", "02  Close — Projection, machicolated ShortReturn, Clusters 0–3 & RightLowDrum"),
        ("refined/close_retaining_arcade.jpg", "03  Close — 3-bay blind RetainingArcade proud of Pass 3 upper stair & spur"),
        ("refined/lower_descent_down.jpg", "04  LowerSteps top landing looking down (1.65 m) — open threshold from LowerShelf"),
        ("refined/lower_descent_up.jpg", "05  LowerSteps foot looking up (1.65 m) — 28 rises with stone cheek parapets"),
        ("refined/aerial_ne.jpg", "06  Oblique NE aerial — complete unified Pass 3 + Pass 4 + Pass 5 rear exterior"),
    ]
    for idx, (rel, cap) in enumerate(panels):
        col = idx % 3
        row = idx // 3
        x = 65 + 1000 * col
        y = 205 + 740 * row
        im = Image.open(public_dir / rel).convert("RGB")
        target_r = 970 / 546
        src_r = im.width / im.height
        if src_r > target_r:
            nw = int(im.height * target_r)
            im = im.crop(((im.width - nw) // 2, 0, (im.width + nw) // 2, im.height))
        else:
            nh = int(im.width / target_r)
            im = im.crop((0, (im.height - nh) // 2, im.width, (im.height + nh) // 2))
        page2.paste(im.resize((970, 546), Image.Resampling.LANCZOS), (x, y))
        label(d2, (x, y + 585), cap, 24, INK)
    label(
        d2,
        (65, 1690),
        "All 9 study gates pass (27 waypoints, 825 walk samples, 9 door sockets, 7,755 west probes)  /  Obscured lower routes left unresolved.",
        27,
        ALERT,
    )
    page2.save(public_dir / "spatial_sheet.jpg", quality=93, subsampling=0)


VIEWER_HTML = r"""<!doctype html>
<html lang="en-GB">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Foreground enclosure &amp; lower descent · Rear study Pass 5</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101619;color:#eef1ed;font:15px/1.5 system-ui,sans-serif;--gold:#ebc691;--muted:#a7b7ba;--line:#344145}
main{max-width:1660px;margin:auto;padding:24px clamp(15px,4vw,65px) 54px}
header,.row,nav,.ctrl,footer,.bar{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
header,nav,.bar{justify-content:space-between}
small,.eyebrow{color:var(--gold);font-weight:650;letter-spacing:.17em;font-size:11px;text-transform:uppercase}
h1,h2{margin:0;font:normal clamp(28px,3vw,43px)/1.32 Georgia,serif;letter-spacing:-.02em}h2{font-size:26px}
button,select{color:#d8e3e6;background:#192125;border:1px solid var(--line);border-radius:6px;font:inherit;font-size:14px;padding:8px 13px;cursor:pointer;min-height:38px}
button:hover,select:hover{border-color:var(--gold);color:white}button[aria-pressed=true]{background:var(--gold);color:#1c2224;border-color:var(--gold);font-weight:600}
#edges[aria-pressed=true]{background:#72e5e9;color:#112224;border-color:#72e5e9}
button:disabled{opacity:.38;cursor:default}
nav{border-top:1px solid var(--line);margin:16px 0 10px;padding-top:14px}label,.sub,.legend,.bar,footer{font-size:13px;color:var(--muted)}
select{padding:7px 8px;max-width:100%}a{color:var(--gold);text-underline-offset:4px}
#frame{position:relative;background:#263236;margin:12px auto;isolation:isolate;overflow:hidden;border-radius:5px;cursor:ew-resize;touch-action:pan-y;user-select:none;max-height:76vh;--split:42%}
#frame:focus-visible,button:focus-visible,a:focus-visible,select:focus-visible{outline:3px solid #78e0e2;outline-offset:3px}
.panel{position:absolute;inset:0;pointer-events:none;overflow:hidden}
#left{clip-path:inset(0 calc(100% - var(--split)) 0 0)}
.panel img{position:absolute;max-width:none;display:block}
#divider{position:absolute;top:0;bottom:0;left:var(--split);width:2px;background:white;box-shadow:0 0 3px #0008;pointer-events:none}
#divider:after{content:"‹  ›";font:bold 23px/40px system-ui;position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);color:white;background:#172228df;border:1px solid white;border-radius:30px;text-align:center;width:40px}
#frame.solo #divider,#frame.solo .flag,#frame.sheet .flag{display:none}
.flag{position:absolute;top:12px;left:12px;background:#0e191fe6;color:white;padding:5px 9px;font-size:12px;border-radius:4px;pointer-events:none}
#rt{left:auto;right:12px}#error{background:#852e20;text-align:center;position:absolute;bottom:0;left:0;right:0}
.bar button{min-height:30px;padding:4px 10px;font-size:13px}
.legend i{display:inline-block;height:11px;width:11px;border-radius:2px;margin:0 6px 0 13px;vertical-align:middle}
aside{margin:26px 0;border-block:1px solid var(--line);padding:22px 0;display:grid;grid-template-columns:1fr 1.45fr 1fr;gap:30px}
p{margin:.4em 0 .7em;color:#c2cfd2}aside button{margin:4px 3px 3px 0}footer{gap:18px}
#note{margin-top:14px}#crop[hidden],.legend[hidden]{display:none}#resolution{font-variant-numeric:tabular-nums}
@media(max-width:870px){aside{grid-template-columns:1fr;gap:12px}main{padding-top:14px}.ctrl,.row{gap:5px}button,select{font-size:13px;padding:6px 9px}.flag{font-size:10px;top:4px;left:4px}#rt{right:4px}.sub{display:none}}
</style>
<main>
<header>
<div><div class="eyebrow">Gothic Hilltop Castle &nbsp; / &nbsp; Rear study · Pass 5</div><h1>Foreground enclosure &amp; lower descent</h1></div>
<div class="ctrl" id="layouts" role="group" aria-label="Right model">
<button data-k="base">Unchanged study</button>
<button data-k="p4">Pass 4 · Refined</button>
<button data-k="refined">Pass 5 · Refined</button>
</div></header>
<nav aria-label="Comparison">
<div class="row"><label for="view">View</label>
<select id="view">
<optgroup label="Frozen &amp; locked projections">
<option value="A">Winter · camera A (42° / 28 mm)</option>
<option value="B">Winter · camera B (32° / 31 mm)</option>
<option value="above">Original aerial (above.png)</option>
<option value="below">Original lawn (below.png)</option>
</optgroup>
<optgroup label="Architectural drawings">
<option value="plan">Dimensioned plan</option>
<option value="sections">Four architectural &amp; terrain sections</option>
</optgroup>
<optgroup label="Aerials &amp; close junctions">
<option value="aerial_ne">Oblique aerial · complete rear exterior</option>
<option value="aerial_descent">Oblique aerial · right-hand descent &amp; shelves</option>
<option value="close_drum_wall">Close · Drum, FrontWall, ChimneyGable &amp; LowRoof</option>
<option value="close_clusters">Close · Projection, ShortReturn, Clusters 0–3 &amp; cliff drum</option>
<option value="close_retaining_arcade">Close · 3-bay RetainingArcade &amp; upper stair foot</option>
<option value="close_lower_steps">Close · LowerSteps, open threshold &amp; buttressed LowerShelf</option>
</optgroup>
<optgroup label="1.65 m eye-level inspections">
<option value="enclosure_front">Foreground enclosure · from outer approach</option>
<option value="enclosure_walk">Inside resolved walk between FrontWall &amp; ChimneyGable</option>
<option value="lower_descent_down">LowerSteps · top landing looking down</option>
<option value="lower_descent_up">LowerSteps · foot landing looking up</option>
<option value="lower_shelf_eye">LowerShelf · along buttressed terrace toward stairs</option>
<option value="road_bend">Approach road bend (Pass 4 regression)</option>
</optgroup>
</select><select id="crop" aria-label="Detail crop"></select>
<button id="edges" aria-pressed="false">Structure</button></div>
<div class="row"><label for="compare">Left</label><select id="compare">
<option value="ref">Reference</option>
<option value="base">Unchanged study</option>
<option value="p4">Pass 4 · Refined</option>
<option value="refined">Pass 5 · Refined</option>
</select><span id="resolution" class="sub"></span></div>
</nav>
<div id="frame" tabindex="0" role="slider" aria-label="Left image coverage" aria-valuemin="0" aria-valuemax="100">
<div class="panel" id="right"></div><div class="panel" id="left"></div><div id="divider"></div><span id="lt" class="flag"></span><span id="rt" class="flag"></span><span id="error" role="alert"></span>
</div>
<div class="bar"><div class="ctrl"><button data-s="100">Left only</button><button data-s="50">Split</button><button data-s="0">Right only</button></div>
<span class="sub">Drag or use ← → &nbsp; · &nbsp; Home / End reveal each side</span>
<div class="legend"><i style="background:#b8c7d6"></i>Existing campus<i style="background:#d8c4a8"></i>Pass 3/4/5 stone<i style="background:#5c6c7c"></i>Slate roofs<i style="background:#92a298"></i>Terrain / crags<i style="background:#c29876"></i>Provisional BellPeak</div>
<a id="full" target="_blank" rel="noopener">Open image ↗</a></div>
<p id="note" aria-live="polite"></p>
<aside>
<div><small>Pass 5 outcome</small><h2>Complete rear massing shells</h2><p>Replaced Pass 2's foreground enclosure and lower descent blockouts with corbelled Drum &amp; bastion, 7-merlon FrontWall, twin-arch Projection, 8-step ChimneyGable, 4-stack LowRoof, machicolated ShortReturn, Clusters 0–3, 3-bay RetainingArcade, stone-parapeted LowerSteps, buttressed LowerShelf and sculpted crags.</p></div>
<div><small>Inspection shortcuts</small><p>Jump straight to the key Pass 5 evidence comparisons.</p>
<div id="presets">
<button>Drum, wall &amp; chimney gable</button>
<button>Projection &amp; cluster turrets</button>
<button>Lower descent &amp; shelves</button>
<button>LowerSteps down (1.65 m)</button>
<button>LowerSteps up (1.65 m)</button>
<button>Full rear elevation</button>
<button>Lawn &amp; aerial checks</button>
</div></div>
<div><small>Verification status</small><h2>All gates preserved</h2><p>Reopened pass5.blend passes all 9 study gates, all 3 resolved enclosure joints, 43 foundations (0.000 m air), 8 bidirectional walk strips (0 misses/obstacles), 1,850/1,850 bridge sky px, 0 sky loss above v190 and 4 identical aerial crowns. Obscured lower routes left open for Pass 6.</p></div>
</aside>
<footer>
<a href="comparison_sheet.jpg">Pass 4 → Pass 5 sheet</a>
<a href="spatial_sheet.jpg">Spatial &amp; eye-level sheet</a>
<a href="measurements.json">Measurements JSON</a>
<a href="projections.csv">Object projections CSV</a>
<a href="../pass4/index.html">Pass 4 viewer</a>
<a href="../pass3/index.html">Pass 3 viewer</a>
<a href="../layout/index.html">Pass 2 viewer</a>
<a href="../../../reference/rear-generated-spring.png">Spring interpretation ↗</a>
<a href="../../study/index.html">Detailed study</a>
</footer>
</main>
<script>
const $=id=>document.getElementById(id),frame=$('frame'),view=$('view'),crop=$('crop'),left=$('compare')
const names={ref:'Reference',base:'Unchanged study',p4:'Pass 4 · Refined',refined:'Pass 5 · Refined'}
const winter={'Drum, wall & chimney gable':[1900,1360,3180,2180],'Projection & cluster turrets':[2840,1400,3820,2140],'Right descent & lower shelves':[3640,1440,6300,2640],'Full rear elevation':[200,0,6200,2650]}
const crops={A:winter,B:winter,above:{'Arcade crowns':[0,0,1320,1070],'Hall & corridor':[1210,0,3050,965]},below:{'Bridge & shaft':[851,0,1180,275],'Eastern skyline':[850,0,1683,380]}}
const p5Only=new Set(['aerial_ne','aerial_descent','close_drum_wall','close_clusters','close_retaining_arcade','close_lower_steps','enclosure_front','enclosure_walk','lower_descent_down','lower_descent_up','lower_shelf_eye'])
const p4Shared=new Set(['A','B','above','below','plan','sections','road_bend'])
const notes={
 A:'Camera A (42° / 28 mm) controls construction. Foreground Drum (2231,1668), sloped 7-merlon FrontWall, hipped Projection (3015,1755), 8-step ChimneyGable (2680,1599), 4-stack LowRoof, Clusters 0–3, 3-bay RetainingArcade, stone-parapeted LowerSteps and buttressed LowerShelf complete the rear massing.',
 B:'Camera B (32° / 31 mm) independent depth check confirming overlap order.',
 above:'Original locked aerial camera. All four 25 × 25 px garden arcade crowns remain pixel-identical; Great Hall and Formal Garden are untouched.',
 below:'Original locked lawn camera. All 1,850 skybridge sky pixels survive and strictly 0 sky pixels above v=190 are lost.',
 plan:'Dimensioned Pass 5 plan in metres showing the resolved enclosure joints (Drum–FrontWall–Projection–ShortReturn, 2.2 m ChimneyGable separation), RetainingArcade, isolated mid-slope outcrop, LowerSteps and buttressed LowerShelf.',
 sections:'Four 1:1 sections: Cut 01 Enclosure & Middle; Cut 02 Projection & Clusters; Cut 03 RetainingArcade & unresolved 7.54 m mid-slope drop; Cut 04 longitudinal D=171.5 m cut across Drum, Clusters, LowerSteps & LowerShelf.',
 aerial_ne:'Oblique NE aerial showing the unified Pass 3 high range, Pass 4 left approach & middle roofs, and Pass 5 foreground enclosure & lower descent.',
 aerial_descent:'Oblique aerial of the right-hand hillside showing Pass 3 upper stair, Pass 5 RetainingArcade, isolated mid-slope outcrop, stone-parapeted LowerSteps, buttressed LowerShelf and sculpted crags.',
 close_drum_wall:'Close view of the 20-sided corbelled Drum, stepped left bastion, sloped 7-merlon FrontWall joined solidly to Drum and Projection, raking lower terrace, 8-step ChimneyGable and extended 4-stack LowRoof.',
 close_clusters:'Close view of twin-arch Projection joined cleanly to machicolated ShortReturn, crenellated Clusters 0–3, RightBastion and cliff-edge RightLowDrum (hidden perimeter left open).',
 close_retaining_arcade:'Close view of the 3-bay recessed blind pointed-arch RetainingArcade seated proudly beside Pass 3 upper stair foot and RetainingSpur.',
 close_lower_steps:'Close view of LowerSteps (2 × 14 rises, 719/185 mm, stone cheek parapets with open top landing threshold onto LowerShelf), buttressed LowerRetaining and sculpted foot crags.',
 enclosure_front:'1.65 m eye from the outer rock slope looking up at the corbelled Drum, sloped 7-merlon FrontWall, raking terrace and crow-stepped ChimneyGable.',
 enclosure_walk:'1.65 m eye inside the resolved 2.2 m clear ground-level walk between FrontWall (left) and ChimneyGable (right) — replacing Pass 2’s 46 mm pinch.',
 lower_descent_down:'1.65 m eye at the top landing of LowerSteps (Z 48.90 m) looking down both 14-rise flights to the sculpted foot landing (Z 43.72 m).',
 lower_descent_up:'1.65 m eye at the foot landing of LowerSteps (Z 43.72 m) looking back up both flights toward LowerShelf and Pass 3 HighBlock.',
 lower_shelf_eye:'1.65 m eye along the level Z 48.90 m LowerShelf paved terrace approaching the unobstructed turn onto LowerSteps.',
 road_bend:'Pass 4 regression check: 1.65 m eye at the upper approach road bend (1200,1460) — unchanged from Pass 4 Refined.'
}
let key='refined',edges=false,split=45,drag=false
function srcFor(k,v,isDrawing,isEdge){
 if(k==='ref')return '../../../reference/'+(v==='A'||v==='B'?'rear-winter':v)+'.png'
 const ext=isEdge?'_edges.png':(isDrawing?'.png':'.jpg')
 if(k==='base')return '../layout/base/'+v+ext
 if(k==='p4')return '../pass4/refined/'+v+ext
 return k+'/'+v+ext
}
function coverage(v){
 split=Math.max(0,Math.min(100,v))
 frame.style.setProperty('--split',split+'%')
 frame.setAttribute('aria-valuenow',Math.round(split))
 frame.classList.toggle('solo',split===0||split===100)
 $('lt').hidden=split<20;$('rt').hidden=split>80
 for(const b of document.querySelectorAll('[data-s]'))b.setAttribute('aria-pressed',Number(b.dataset.s)===split)
}
function options(){
 const v=view.value,items=Object.keys(crops[v]||{}),only5=p5Only.has(v),hasP4=p4Shared.has(v),hasBase=['A','B','above','below','plan','sections'].includes(v)
 crop.replaceChildren(...['Full frame',...items].map(k=>new Option(k,k)))
 crop.hidden=!items.length
 left.options[0].disabled=crop.hidden
 left.options[1].disabled=!hasBase
 left.options[2].disabled=!hasP4
 if(crop.hidden&&left.value==='ref')left.value=hasP4?'p4':'refined'
 if(!hasBase&&left.value==='base')left.value=hasP4?'p4':'refined'
 if(!hasP4&&left.value==='p4')left.value='refined'
 if(only5&&key!=='refined')key='refined'
 if(!hasBase&&key==='base')key='refined'
 for(const b of document.querySelectorAll('[data-k]')){
  const dk=b.dataset.k
  b.disabled=(dk==='base'&&!hasBase)||(dk==='p4'&&!hasP4)
 }
}
function render(){
 const v=view.value,drawing=['plan','sections'].includes(v),show=edges&&!crop.hidden
 const dims={A:[6356,3256],B:[6356,3256],above:[4280,2148],below:[1683,935],plan:[2870,2300],sections:[2870,2350],aerial_ne:[1800,1012],aerial_descent:[1800,1012],close_drum_wall:[1600,1000],close_clusters:[1600,1000],close_retaining_arcade:[1600,1000],close_lower_steps:[1600,1000]}
 const [w,h]=dims[v]||[1589,814]
 const [x,y,r,b]=crops[v]?.[crop.value]||[0,0,w,h],ratio=(r-x)/(b-y)
 frame.classList.toggle('sheet',drawing)
 frame.style.aspectRatio=ratio;frame.style.width='min(100%, '+76*ratio+'vh)'
 $('resolution').textContent=(r-x)+' × '+(b-y)
 $('edges').disabled=crop.hidden;$('edges').setAttribute('aria-pressed',show)
 document.querySelector('.legend').hidden=show||drawing
 $('error').textContent=''
 for(const btn of document.querySelectorAll('[data-k]'))btn.setAttribute('aria-pressed',key===btn.dataset.k)
 function side(which,k){
   const el=$(which),ref=srcFor('ref',v,false,false),src=srcFor(k,v,drawing,false)
   const stack=show||k==='ref'?[ref]:[src]
   if(show&&k!=='ref')stack.push(srcFor(k,v,false,true))
   el.replaceChildren(...stack.map(url=>{
     const img=new Image()
     img.onerror=()=>{if(img.isConnected)$('error').textContent='Missing '+url+' · Open this viewer inside the project.'}
     img.alt='';img.draggable=false
     Object.assign(img.style,{width:100*w/(r-x)+'%',height:100*h/(b-y)+'%',left:-100*x/(r-x)+'%',top:-100*y/(b-y)+'%'})
     img.src=url;return img
   }))
   if(which==='right'){
     $('full').href=show?ref:src
     $('full').textContent=show?'Original plate ↗':'Open image ↗'
   }
   return names[k]+(show&&k!=='ref'?' · Edges':'')
 }
 $('lt').textContent=side('left',left.value);$('rt').textContent=side('right',key)
 $('note').textContent=notes[v]||''
 frame.setAttribute('aria-label',view.selectedOptions[0].text+' · '+names[left.value]+' against '+names[key])
 coverage(split)
}
view.onchange=()=>{options();render()}
crop.onchange=left.onchange=render
$('edges').onclick=()=>{edges=!edges;render()}
for(const b of document.querySelectorAll('[data-k]'))b.onclick=()=>{key=b.dataset.k;if(split===100)split=0;render()}
for(const b of document.querySelectorAll('[data-s]'))b.onclick=()=>coverage(+b.dataset.s)
function slide(e){const box=frame.getBoundingClientRect();coverage(100*(e.clientX-box.left)/box.width)}
frame.onpointerdown=e=>{drag=true;frame.setPointerCapture(e.pointerId);slide(e)}
frame.onpointermove=e=>{if(drag)slide(e)}
frame.onpointerup=frame.onlostpointercapture=()=>drag=false
frame.onkeydown=e=>{const moves={Home:0,End:100,ArrowLeft:split-2,ArrowRight:split+2};if(e.key in moves){e.preventDefault();coverage(moves[e.key])}}
const presets=[
 ['A','Drum, wall & chimney gable','p4','refined',true],
 ['A','Projection & cluster turrets','p4','refined',true],
 ['A','Right descent & lower shelves','p4','refined',true],
 ['lower_descent_down','Full frame','refined','refined',false],
 ['lower_descent_up','Full frame','refined','refined',false],
 ['A','Full rear elevation','ref','refined',true],
 ['below','Eastern skyline','base','refined',true],
]
Array.from($('presets').children).forEach((btn,i)=>btn.onclick=()=>{
 const [v,c,l,k,e]=presets[i];view.value=v;options();crop.value=c;left.value=l;key=k;edges=e;split=(l===k?0:50);render()
 frame.focus({preventScroll:true});document.querySelector('nav').scrollIntoView({block:'start'})
})
options();render()
</script>
</html>
"""


def publish():
    variants = ("refined",)
    records = {v: survey(v) for v in variants}
    PUBLIC.mkdir(parents=True, exist_ok=True)

    with (PUBLIC / "projections.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["variant", "camera", "object", "unoccluded_ltrb", "visible_ltrb", "visible_pixels", "note"]
        )
        for v, rec in records.items():
            out = PUBLIC / v
            out.mkdir(exist_ok=True)
            for title, _, w, h, plate in views(v):
                row = rec["views"][title]
                for name, b in row.pop("objects", {}).items():
                    writer.writerow(
                        [v, title, name, b.get("projected"), b.get("visible"), b["pixels"], b.get("frame", "")]
                    )
                src = DEST / v / f"{title}.jpg"
                assert Image.open(src).size == (w, h), (src, Image.open(src).size, (w, h))
                shutil.copyfile(src, out / src.name)
                if plate:
                    overlay(DEST / v / f"{title}_mask.png", out / f"{title}_edges.png")
            for name in ("plan.png", "sections.png"):
                shutil.copyfile(DEST / v / name, out / name)

    evidence = dict(
        count_order=["waypoints", "walk samples", "stairs", "sockets", "volumes", "west floor probes"],
        crown_centres_checked=[[279, 462], [516, 462], [308, 694], [541, 694]],
        variants=records,
    )
    (PUBLIC / "measurements.json").write_text(
        json.dumps(evidence, indent=2, default=lambda a: np.asarray(a).round(5).tolist()) + "\n"
    )
    (PUBLIC / "index.html").write_text(VIEWER_HTML)
    _build_sheets(PUBLIC)
    print("Verified and published Pass 5 viewer ->", PUBLIC)


if __name__ == "__main__":
    publish()
