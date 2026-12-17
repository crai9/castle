"""Verify Pass 4 evidence and publish the dedicated local-file Pass 4 comparison viewer.

Published under renders/rear/pass4/, allowing instant switching between:
- Original references (rear-winter, above, below)
- Unchanged detailed exterior study (base)
- Pass 3 Refined (p3 — high northern range + Pass 2 left/middle context)
- Pass 4 Refined (refined — left approach, road & middle roofs built as architectural shells)
with depth-tested cyan structural overlays, full-resolution shaded renders,
dimensioned plan, 4 architectural/terrain sections, close junction views, aerials,
and 1.65 m road-bend & middle-terrace inspections.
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
PASS3_PUBLIC = ROOT / "renders/rear/pass3"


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
    assert not probes["road_corridor_obstacles"], probes["road_corridor_obstacles"]
    assert probes["road_metrics"]["min_width_m"] >= 4.0, probes["road_metrics"]
    assert probes["road_metrics"]["max_grade_pct"] <= 15.5, probes["road_metrics"]
    assert probes["east_wing_return_overlap_tris"] > 0, probes["east_wing_return_overlap_tris"]

    for route_name in ("road", "middle_alley", "stairs", "courtyard", "third_arch", "lower"):
        assert not probes[route_name]["misses"], (variant, route_name, probes[route_name]["misses"][:3])
        assert not probes[route_name]["centre_obstacles"], (variant, route_name)
    for fname, fstat in probes["foundations"].items():
        assert fstat["max_air"] <= 0.001, (variant, fname, fstat)
    assert probes["arcade_min_embed"] >= 7.0, (variant, probes["arcade_min_embed"])
    assert probes["lantern_to_landing_tread_m"] >= 2.0, probes["lantern_to_landing_tread_m"]

    # Slab support verification at X=39.70 (Pass 3 Alt B cut preserved)
    data = dict(np.load(out / "scene.npz"))
    cut = segment_sets(data, 39.70)
    edge_y = float(cut[SLAB][:, :, 0].max())
    assert abs(edge_y - 52.0) < 0.001, (variant, edge_y)

    def rock_z(y_val):
        return max(
            z
            for n, segs in cut.items()
            if n.startswith(("P3_Rock", "P3_Ctx_Rock", "P4_ApproachRockBench", "TER_"))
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
    for title, cam, w, h, plate in views():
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
            # Pass 4 tight placement assertions
            for k in ("P4_WestConeCap", "P4_InnerConeCap", "P4_LeftLanternCap", "P4_MiddleSpireCap"):
                np.testing.assert_allclose(row["landmarks"][k]["delta"], [0.0, 0.0], atol=1.5)
            assert max(abs(x) for x in row["middle_pier_x_delta"]) <= 2.0, row["middle_pier_x_delta"]
            # Pass 3 regression guards
            np.testing.assert_allclose(row["gallery_x4250_projected"], [670, 777, 874], atol=2.0)
            assert row["far_peak_cap_pixels"] >= 9500
        report["views"][title] = row
    return report


def _build_sheets(public_dir):
    """Build two high-resolution Pass 4 comparison sheets: overview & junctions/eye-level."""
    winter = Image.open(ROOT / "reference/rear-winter.png").convert("RGB")

    # Sheet 1: Progression comparison (Reference / Pass 3 context blockout / Pass 4 architectural shells)
    page = Image.new("RGB", (3100, 2240), PAPER)
    d = ImageDraw.Draw(page)
    label(d, (65, 62), "Pass 4 left approach & middle roofs  /  from Pass 2/3 context blockout to architectural shells", 48, INK, bold=True)
    label(
        d,
        (67, 130),
        "Camera A native crops at identical scale  /  depth-tested cyan edges  /  3.40 m 7-bay middle, curved parapet road & spires",
        29,
        MUTED,
    )
    cols = [
        ("ref", "Winter reference"),
        ("p3", "Pass 3  /  Pass 2 context blockout"),
        ("refined", "Pass 4  /  Architectural shells"),
    ]
    rows = [
        (
            (720, 540, 1940, 1860),
            (
                "Winter left approach: curved road, WestCone, InnerCone, LeftLantern & stepped gable.",
                "Pass 3 context: faceted road, WestCone −63 px off, plain octagonal lantern & boxes.",
                "Pass 4: parapet road, 0 px cones & lantern, 3-light stepped gable & East Wing return.",
            ),
        ),
        (
            (1720, 740, 2680, 1460),
            (
                "7-bay windowed frontage (1950–2480), snow lip 1202, eave 1232 & rear roof v838.",
                "Pass 3 context: plain solid prisms with flat roofs and no window bays or dormers.",
                "Pass 4: 3.40 m Gothic bays (≤1.3 px), crow-stepped gables & 3 BackRoof dormers.",
            ),
        ),
        (
            (2520, 520, 3580, 1440),
            (
                "Step wing, forward cross-gable, central spire (3087, 566) & cross-gable to HighCone.",
                "Pass 3 context: plain spire cone, low EndGable (v1085) & open gap before HighCone.",
                "Pass 4: lucarne spire (0 px), stepped Cross/EndGable (v925) & RightLink into HighCone.",
            ),
        ),
    ]
    for ci, (k, cap) in enumerate(cols):
        x = 65 + 1000 * ci
        label(d, (x, 210), cap, 36, CUT, bold=True)
        for ri, (box, notes) in enumerate(rows):
            y = 252 + 644 * ri
            im = winter.crop(box)
            if k == "p3":
                ov = Image.open(PASS3_PUBLIC / "refined/A_edges.png").convert("RGBA").crop(box)
                im.paste(ov, mask=ov.getchannel("A"))
            elif k == "refined":
                ov = Image.open(public_dir / "refined/A_edges.png").convert("RGBA").crop(box)
                im.paste(ov, mask=ov.getchannel("A"))
            # Fit cleanly into 970 x 544 preserving full height/width via letterbox-free crop/resize
            im_fit = im.resize((970, 544), Image.Resampling.LANCZOS)
            page.paste(im_fit, (x, y))
            label(d, (x, y + 582), notes[ci], 25, INK)
    label(
        d,
        (65, 2188),
        "All 4 Pass 4 tips at 0.0 px  /  7-bay piers ≤1.3 px  /  1,850/1,850 bridge sky px & 0 sky loss > v190  /  4 aerial crowns identical.",
        28,
        ALERT,
    )
    page.save(public_dir / "comparison_sheet.jpg", quality=93, subsampling=0)

    # Sheet 2: Spatial, junction & 1.65 m human-scale verification sheet (6 panels)
    page2 = Image.new("RGB", (3100, 1740), PAPER)
    d2 = ImageDraw.Draw(page2)
    label(d2, (65, 62), "Pass 4 spatial & human-scale verification  /  road bend, East Wing return & middle roofs", 46, INK, bold=True)
    label(
        d2,
        (67, 130),
        "1.65 m eye-level checks, close architectural junctions and oblique aerial over Pass 3 Refined",
        30,
        MUTED,
    )
    panels = [
        ("refined/road_climb.jpg", "01  Approach road climb (1.65 m) — curved stone embankments & parapets"),
        ("refined/road_bend.jpg", "02  Road bend at (1200,1460) (1.65 m) — open concealed arrival, ≥4.0 m width"),
        ("refined/close_left_return.jpg", "03  Close — WestCone, InnerCone & EastWingReturn join to East Gothic Wing"),
        ("refined/close_middle.jpg", "04  Close — 7-bay Middle frontage, LeftShoulder & 3-dormer BackRoof"),
        ("refined/close_spire.jpg", "05  Close — MiddleSpire lucarnes, EndGable & RightLink into HighCone"),
        ("refined/aerial_ne.jpg", "06  Oblique NE aerial — unified left approach, middle roofs & Pass 3 high range"),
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
        label(d2, (x, y + 585), cap, 25, INK)
    label(
        d2,
        (65, 1690),
        "All 9 study gates pass (27 waypoints, 825 walk samples, 9 door sockets, 7,755 west probes)  /  25 foundation groups 0.000 m air.",
        28,
        ALERT,
    )
    page2.save(public_dir / "spatial_sheet.jpg", quality=93, subsampling=0)


VIEWER_HTML = r"""<!doctype html>
<html lang="en-GB">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Left approach &amp; middle roofs · Rear study Pass 4</title>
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
<div><div class="eyebrow">Gothic Hilltop Castle &nbsp; / &nbsp; Rear study · Pass 4</div><h1>Left approach &amp; middle roofs</h1></div>
<div class="ctrl" id="layouts" role="group" aria-label="Right model">
<button data-k="base">Unchanged study</button>
<button data-k="p3">Pass 3 · Refined</button>
<button data-k="refined">Pass 4 · Refined</button>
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
<option value="aerial_ne">Oblique aerial · NE (rear)</option>
<option value="aerial_sw">Oblique aerial · SW (campus side)</option>
<option value="close_left_return">Close · cones, East Wing return &amp; road entry</option>
<option value="close_left_lantern">Close · LeftLantern, crow-stepped LeftGable &amp; LeftShoulder</option>
<option value="close_middle">Close · 7-bay Middle, BackRoof &amp; tall shaft gap</option>
<option value="close_spire">Close · MiddleSpire, EndGable &amp; HighCone link</option>
</optgroup>
<optgroup label="1.65 m eye-level inspections">
<option value="road_climb">Approach road · mid climb</option>
<option value="road_bend">Approach road · upper bend (1200,1460)</option>
<option value="middle_terrace">Middle 4 m alley (between Middle &amp; BackRoof)</option>
<option value="middle_front_eye">Middle terrace · along 7-bay frontage</option>
<option value="up">Upper garden · looking up (Pass 3 regression)</option>
<option value="between">Between arcade &amp; high range (Pass 3 regression)</option>
</optgroup>
</select><select id="crop" aria-label="Detail crop"></select>
<button id="edges" aria-pressed="false">Structure</button></div>
<div class="row"><label for="compare">Left</label><select id="compare">
<option value="ref">Reference</option>
<option value="base">Unchanged study</option>
<option value="p3">Pass 3 · Refined</option>
<option value="refined">Pass 4 · Refined</option>
</select><span id="resolution" class="sub"></span></div>
</nav>
<div id="frame" tabindex="0" role="slider" aria-label="Left image coverage" aria-valuemin="0" aria-valuemax="100">
<div class="panel" id="right"></div><div class="panel" id="left"></div><div id="divider"></div><span id="lt" class="flag"></span><span id="rt" class="flag"></span><span id="error" role="alert"></span>
</div>
<div class="bar"><div class="ctrl"><button data-s="100">Left only</button><button data-s="50">Split</button><button data-s="0">Right only</button></div>
<span class="sub">Drag or use ← → &nbsp; · &nbsp; Home / End reveal each side</span>
<div class="legend"><i style="background:#b8c7d6"></i>Existing campus<i style="background:#d8c4a8"></i>Pass 3/4 stone<i style="background:#5c6c7c"></i>Pass 3/4 slate<i style="background:#92a298"></i>Terrain / bench<i style="background:#e2be96"></i>Pass 5 context</div>
<a id="full" target="_blank" rel="noopener">Open image ↗</a></div>
<p id="note" aria-live="polite"></p>
<aside>
<div><small>Pass 4 outcome</small><h2>Left approach &amp; middle roofs built</h2><p>Replaced Pass 2 context blockouts with curved stone-parapet approach road, twin conical turrets tied into East Gothic Wing, 3-story LeftLantern, crow-stepped LeftGable, 7-bay 3.40 m Middle frontage, 3-dormer BackRoof, Step, Cross, lucarne MiddleSpire, EndGable &amp; RightLink to HighCone.</p></div>
<div><small>Inspection shortcuts</small><p>Jump straight to the key Pass 4 evidence comparisons.</p>
<div id="presets">
<button>Left approach overlay</button>
<button>Approach road bend</button>
<button>7-bay Middle &amp; BackRoof</button>
<button>MiddleSpire &amp; HighCone link</button>
<button>Road bend (1.65 m)</button>
<button>Lawn skyline check</button>
<button>Aerial crowns check</button>
</div></div>
<div><small>Verification status</small><h2>All gates preserved</h2><p>Reopened pass4.blend passes all 9 study gates (27 waypoints, 825 walk samples, 3 stairs, 9 door sockets, 7 volumes, 7,755 west probes), 25 foundations (0.000 m air), 1,850/1,850 bridge sky px, 0 sky loss above v190 and 4 pixel-identical aerial crowns. Foreground enclosure retained for Pass 5.</p></div>
</aside>
<footer>
<a href="comparison_sheet.jpg">Pass 3 → Pass 4 sheet</a>
<a href="spatial_sheet.jpg">Spatial &amp; eye-level sheet</a>
<a href="measurements.json">Measurements JSON</a>
<a href="projections.csv">Object projections CSV</a>
<a href="../pass3/index.html">Pass 3 viewer</a>
<a href="../layout/index.html">Pass 2 viewer</a>
<a href="../../../reference/rear-generated-spring.png">Spring interpretation ↗</a>
<a href="../../study/index.html">Detailed study</a>
</footer>
</main>
<script>
const $=id=>document.getElementById(id),frame=$('frame'),view=$('view'),crop=$('crop'),left=$('compare')
const names={ref:'Reference',base:'Unchanged study',p3:'Pass 3 · Refined',refined:'Pass 4 · Refined'}
const winter={'Left approach & road':[650,520,1960,2560],'Left cones, lantern & gable':[850,520,1960,1750],'7-bay Middle & BackRoof':[1700,660,2680,1520],'Step, Cross, Spire & HighCone':[2450,480,3620,1540],'Full rear elevation':[400,0,5600,2600]}
const crops={A:winter,B:winter,above:{'Arcade crowns':[0,0,1320,1070],'Hall & corridor':[1210,0,3050,965]},below:{'Bridge & shaft':[851,0,1180,275],'Eastern skyline':[850,0,1683,380]}}
const p4Only=new Set(['aerial_ne','aerial_sw','close_left_return','close_left_lantern','close_middle','close_spire','road_climb','road_bend','middle_terrace','middle_front_eye'])
const p3Shared=new Set(['A','B','above','below','plan','sections','up','between'])
const notes={
 A:'Camera A (42° / 28 mm) controls construction. WestCone (1150,910), InnerCone (1239,910), LeftLantern (1346,595) & MiddleSpire (3087,566) land within 0.0 px; 7-bay Middle piers within ≤1.3 px; Pass 3 high range & foreground context preserved.',
 B:'Camera B (32° / 31 mm) independent depth check. Confirms overlap order while retaining intentional Pass 2 camera/tower discrepancies.',
 above:'Original locked aerial camera. All four 25 × 25 px garden arcade crowns are pixel-identical; Great Hall roof, skylit corridor and Formal Garden are untouched.',
 below:'Original locked lawn camera. All 1,850 sky pixels in the skybridge opening survive and strictly 0 sky pixels above v=190 are lost (InnerCone at D=226 m, LeftLantern at D=204.5 m).',
 plan:'Dimensioned Pass 4 plan in metres. Shows the smooth approach road, twin-cone East Wing return, LeftLantern/LeftGable, 7-bay Middle, 4 m alley, BackRoof, Step/Cross, MiddleSpire & RightLink joining HighCone.',
 sections:'Four 1:1 sections: Cut 01 Left approach & East Wing return; Cut 02 LeftLantern & LeftGable; Cut 03 7-bay Middle, 4 m alley, BackRoof & 19 m Tall Shaft gap; Cut 04 longitudinal D=234 m cut from East Wing to HighCone.',
 aerial_ne:'Oblique NE aerial showing Pass 4 left approach and middle roofs unified with Pass 3 high northern range and retained Pass 5 foreground context (warm ochre).',
 aerial_sw:'Oblique SW aerial from above the campus showing the clear 19 m gap behind BackRoof to the Tall Grand Tower and the open 11.65 m formal garden courtyard.',
 close_left_return:'Close view of WestCone, InnerCone and EastWingReturn embedding solidly into the blind northern shoulder of STR_EastGothicWing while keeping the 4.0 m road passage clear.',
 close_left_lantern:'Close view of octagonal 3-story LeftLantern (cornice ledges, corbelled gallery, 8 lucarne gablets), crow-stepped LeftGable with 3-light Gothic window, and LeftShoulder into Middle.',
 close_middle:'Close view of the 7-bay windowed Middle frontage (3.40 m pitch, pointed arches, crow-stepped end gables), 3-dormer BackRoof and clear separation from the Tall Grand Tower.',
 close_spire:'Close view of MiddleSpire (belfry, 4 spire lucarnes, left stair shoulder), crow-stepped Cross & EndGable, and RightLink bridging cleanly into Pass 3 HighCone.',
 road_climb:'1.65 m eye climbing the curved approach road (4.0–5.8 m width, max grade ≤14.8%) bordered by battered stone retaining embankments and coping parapets.',
 road_bend:'1.65 m eye at the upper road bend (1200,1460) rounding InnerCone and LeftLantern into the open Z 71.0 m arrival terrace — concealed destination left intentionally open.',
 middle_terrace:'1.65 m eye inside the open 4.0 m service alley between 7-bay Middle (left) and BackRoof (right) at terrace datum Z 64.0 m.',
 middle_front_eye:'1.65 m eye on the front rock shelf looking across the 7-bay Gothic arcade of Middle toward LeftShoulder and LeftLantern.',
 up:'Pass 3 regression check: 1.65 m eye in the upper formal garden looking up over the balustrade — completely unchanged from Pass 3 Refined.',
 between:'Pass 3 regression check: 1.65 m eye inside the 11.65 m courtyard between Garden Arcade and High Range — RightLink stays at U ≥ 16.2, N ≥ 22.6 with zero encroachment.'
}
let key='refined',edges=false,split=45,drag=false
function srcFor(k,v,isDrawing,isEdge){
 if(k==='ref')return '../../../reference/'+(v==='A'||v==='B'?'rear-winter':v)+'.png'
 const ext=isEdge?'_edges.png':(isDrawing?'.png':'.jpg')
 if(k==='base')return '../layout/base/'+v+ext
 if(k==='p3')return '../pass3/refined/'+v+ext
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
 const v=view.value,items=Object.keys(crops[v]||{}),only4=p4Only.has(v),hasP3=p3Shared.has(v),hasBase=['A','B','above','below','plan','sections','up'].includes(v)
 crop.replaceChildren(...['Full frame',...items].map(k=>new Option(k,k)))
 crop.hidden=!items.length
 left.options[0].disabled=crop.hidden
 left.options[1].disabled=!hasBase
 left.options[2].disabled=!hasP3
 if(crop.hidden&&left.value==='ref')left.value=hasP3?'p3':'refined'
 if(!hasBase&&left.value==='base')left.value=hasP3?'p3':'refined'
 if(!hasP3&&left.value==='p3')left.value='refined'
 if(only4&&key!=='refined')key='refined'
 if(!hasBase&&key==='base')key='refined'
 for(const b of document.querySelectorAll('[data-k]')){
  const dk=b.dataset.k
  b.disabled=(dk==='base'&&!hasBase)||(dk==='p3'&&!hasP3)
 }
}
function render(){
 const v=view.value,drawing=['plan','sections'].includes(v),show=edges&&!crop.hidden
 const dims={A:[6356,3256],B:[6356,3256],above:[4280,2148],below:[1683,935],plan:[2870,2300],sections:[2870,2350],aerial_ne:[1800,1012],aerial_sw:[1800,1012],close_left_return:[1600,1000],close_left_lantern:[1600,1000],close_middle:[1600,1000],close_spire:[1600,1000]}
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
 ['A','Left cones, lantern & gable','p3','refined',true],
 ['A','Left approach & road','ref','refined',true],
 ['A','7-bay Middle & BackRoof','p3','refined',true],
 ['A','Step, Cross, Spire & HighCone','p3','refined',true],
 ['road_bend','Full frame','refined','refined',false],
 ['below','Eastern skyline','base','refined',true],
 ['above','Arcade crowns','base','refined',true],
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
            for title, _, w, h, plate in views():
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
        count_order=[
            "waypoints",
            "walk samples",
            "stairs",
            "sockets",
            "volumes",
            "west floor probes",
        ],
        crown_centres_checked=[[279, 462], [516, 462], [308, 694], [541, 694]],
        variants=records,
    )
    (PUBLIC / "measurements.json").write_text(
        json.dumps(evidence, indent=2, default=lambda a: np.asarray(a).round(5).tolist()) + "\n"
    )
    (PUBLIC / "index.html").write_text(VIEWER_HTML)
    _build_sheets(PUBLIC)
    print("Verified and published Pass 4 viewer ->", PUBLIC)


if __name__ == "__main__":
    publish()
