"""Verify Pass 3 evidence and publish the dedicated local-file Pass 3 comparison viewer.

Published under renders/rear/pass3/, allowing instant switching between:
- Original references (rear-winter, above, below)
- Unchanged detailed exterior study (base)
- Pass 2 Alternative A (p2A)
- Pass 3 + Alt A provisional ground (groundA)
- Pass 3 + Alt B foundation/plateau cuts & sculpted terrain (refined — primary)
with depth-tested cyan structural overlays, full-resolution shaded renders,
dimensioned plan, 4 architectural/terrain sections, close comparisons, aerials,
and 7 eye-level 1.65 m inspections.
"""

import csv
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ..sections import ALERT, CLIFF, CUT, INK, MUTED, PAPER, SLAB, crossings, label, segment_sets
from .common import DEST, PUBLIC, ROOT, VIEWS
from .render_views import views

PASS2_PUBLIC = ROOT / "renders/rear/layout"
PASS2_BUILD = ROOT / "build/study/layout"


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


def survey(variant):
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
    for route_name in ("stairs", "courtyard", "third_arch", "road", "lower"):
        assert not probes[route_name]["misses"], (variant, route_name, probes[route_name]["misses"][:3])
        assert not probes[route_name]["centre_obstacles"], (variant, route_name)
    for fname, fstat in probes["foundations"].items():
        assert fstat["max_air"] <= 0.001, (variant, fname, fstat)
    assert probes["arcade_min_embed"] >= 7.0, (variant, probes["arcade_min_embed"])

    # Slab support verification at X=39.70
    data = dict(np.load(out / "scene.npz"))
    cut = segment_sets(data, 39.70)
    edge_y = float(cut[SLAB][:, :, 0].max())
    expected_y = 52.0 if variant == "refined" else 66.0
    assert abs(edge_y - expected_y) < 0.001, (variant, edge_y, expected_y)

    def rock_z(y_val):
        return max(
            z
            for n, segs in cut.items()
            if n.startswith(("P3_Rock", "P3_Ctx_Rock", "TER_"))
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
            np.testing.assert_allclose(row["gallery_x4250_projected"], [670, 777, 874], atol=2.0)
            assert row["far_peak_cap_pixels"] >= 9500
        report["views"][title] = row
    return report


def _build_sheets(public_dir):
    """Build two high-resolution Pass 3 comparison sheets: overview & junctions/eye-level."""
    winter = Image.open(ROOT / "reference/rear-winter.png").convert("RGB")

    # Sheet 1: Progression comparison (Reference / Pass 2 Alt A / Pass 3 Refined) across 3 rows
    page = Image.new("RGB", (3100, 2240), PAPER)
    d = ImageDraw.Draw(page)
    label(d, (65, 62), "Pass 3 high northern range  /  from Pass 2 blockout to architectural shells", 50, INK, bold=True)
    label(
        d,
        (67, 130),
        "Camera A native crops at identical scale  /  cyan depth-tested structural edges  /  2.70 m bay pitch & cardinal lantern",
        30,
        MUTED,
    )
    cols = [
        ("ref", "Winter reference"),
        ("p2A", "Pass 2  /  Alt A blockout"),
        ("refined", "Pass 3  /  Architectural shells"),
    ]
    rows = [
        (
            (3380, 0, 5420, 1140),
            (
                "Primary winter evidence: cone, peak, lantern, gallery, block & needle.",
                "Pass 2 Alt A: simple cylinders, 2.95 m pitch, flat block slab.",
                "Pass 3: corbelled lantern, 2.70 m gallery, stepped block & flared needle.",
            ),
        ),
        (
            (3440, 480, 4560, 1106),
            (
                "Gallery ridge 670, upper 777, lower 874; 62 px bays & grand lower arches.",
                "Flat blocks fit datums; lantern is 13.2 m octagon; peak narrow on left.",
                "Datums 670.9/777.5/874.6; 62.0 px bays; 10,248 px independent peak cap.",
            ),
        ),
        (
            (4410, 70, 5480, 670),
            (
                "Stepped crenellated right-hand block and flared needle spire (4989, 94).",
                "Single flat 26 × 13 m slab and plain octagonal needle cone.",
                "Five stepped bays, watch turret, recessed openings & flared needle (+0.3 px).",
            ),
        ),
    ]
    for ci, (k, cap) in enumerate(cols):
        x = 65 + 1000 * ci
        label(d, (x, 210), cap, 36, CUT, bold=True)
        for ri, (box, notes) in enumerate(rows):
            y = 252 + 644 * ri
            im = winter.crop(box)
            if k == "p2A":
                ov = Image.open(PASS2_PUBLIC / "A/A_edges.png").convert("RGBA").crop(box)
                im.paste(ov, mask=ov.getchannel("A"))
            elif k == "refined":
                ov = Image.open(public_dir / "refined/A_edges.png").convert("RGBA").crop(box)
                im.paste(ov, mask=ov.getchannel("A"))
            page.paste(im.resize((970, 544), Image.Resampling.LANCZOS), (x, y))
            label(d, (x, y + 582), notes[ci], 28, INK)
    label(
        d,
        (65, 2188),
        "All landmarks within 0.3–2.8 px of winter picks  /  Four aerial crowns unchanged  /  1,850/1,850 bridge sky pixels preserved.",
        29,
        ALERT,
    )
    page.save(public_dir / "comparison_sheet.jpg", quality=93, subsampling=0)

    # Sheet 2: Garden, aerial & eye-level spatial verification sheet (6 panels)
    page2 = Image.new("RGB", (3100, 1740), PAPER)
    d2 = ImageDraw.Draw(page2)
    label(d2, (65, 62), "Pass 3 spatial & human-scale verification  /  garden, courtyard, lantern & descent", 48, INK, bold=True)
    label(
        d2,
        (67, 130),
        "1.65 m eye-level checks and oblique aerials of the refined Alt A + Alt B foundation/terrain assembly",
        30,
        MUTED,
    )
    panels = [
        ("refined/up.jpg", "01  Upper garden looking up (1.65 m) — articulated backdrop behind arcade"),
        ("refined/between.jpg", "02  Inside 11.65 m intermediate court (1.65 m) — open ground, no invented link"),
        ("refined/climb.jpg", "03  Upper stair climbing to lantern terrace (2.17 m landing clearance)"),
        ("refined/aerial_ne.jpg", "04  Oblique NE aerial — high gallery, lantern, stepped block & sculpted crags"),
        ("refined/aerial_sw.jpg", "05  Oblique SW aerial — formal garden, arcade, 11.65 m court & high range"),
        ("refined/close_lantern.jpg", "06  Close tower & roof junctions — cone, distant peak, lantern & gallery"),
    ]
    for idx, (rel, cap) in enumerate(panels):
        col = idx % 3
        row = idx // 3
        x = 65 + 1000 * col
        y = 205 + 740 * row
        im = Image.open(public_dir / rel).convert("RGB")
        # Fit into 970 x 546 preserving aspect via center crop if needed
        target_r = 970 / 546
        src_r = im.width / im.height
        if src_r > target_r:
            nw = int(im.height * target_r)
            im = im.crop(((im.width - nw) // 2, 0, (im.width + nw) // 2, im.height))
        else:
            nh = int(im.width / target_r)
            im = im.crop((0, (im.height - nh) // 2, im.width, (im.height + nh) // 2))
        page2.paste(im.resize((970, 546), Image.Resampling.LANCZOS), (x, y))
        label(d2, (x, y + 585), cap, 26, INK)
    label(
        d2,
        (65, 1690),
        "All 27 waypoints, 825 walk samples, 3 stairs, 9 door sockets, 7 protected volumes & 7,755 west approach probes pass.",
        29,
        ALERT,
    )
    page2.save(public_dir / "spatial_sheet.jpg", quality=93, subsampling=0)


VIEWER_HTML = r"""<!doctype html>
<html lang="en-GB">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>High northern range · Rear study Pass 3</title>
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
<div><div class="eyebrow">Gothic Hilltop Castle &nbsp; / &nbsp; Rear study · Pass 3</div><h1>High northern range &amp; terrain</h1></div>
<div class="ctrl" id="layouts" role="group" aria-label="Right model">
<button data-k="base">Unchanged study</button>
<button data-k="p2A">Pass 2 · Alt A</button>
<button data-k="groundA">Pass 3 · Alt A ground</button>
<button data-k="refined">Pass 3 · Refined (Alt B cuts)</button>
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
<option value="aerial_sw">Oblique aerial · SW (garden side)</option>
<option value="close_lantern">Close · lantern, peak &amp; gallery junction</option>
<option value="close_block">Close · stepped block, needle &amp; outshot</option>
</optgroup>
<optgroup label="1.65 m eye-level inspections">
<option value="garden">Upper garden</option>
<option value="up">Upper garden · looking up</option>
<option value="arch">Through third garden arch</option>
<option value="between">Between arcade &amp; high range (11.65 m)</option>
<option value="lantern_eye">Upper terrace beside lantern</option>
<option value="descent">Upper stair · looking down</option>
<option value="climb">Upper stair · looking up</option>
</optgroup>
</select><select id="crop" aria-label="Detail crop"></select>
<button id="edges" aria-pressed="false">Structure</button></div>
<div class="row"><label for="compare">Left</label><select id="compare">
<option value="ref">Reference</option>
<option value="base">Unchanged study</option>
<option value="p2A">Pass 2 · Alt A</option>
<option value="groundA">Pass 3 · Alt A ground</option>
<option value="refined">Pass 3 · Refined</option>
</select><span id="resolution" class="sub"></span></div>
</nav>
<div id="frame" tabindex="0" role="slider" aria-label="Left image coverage" aria-valuemin="0" aria-valuemax="100">
<div class="panel" id="right"></div><div class="panel" id="left"></div><div id="divider"></div><span id="lt" class="flag"></span><span id="rt" class="flag"></span><span id="error" role="alert"></span>
</div>
<div class="bar"><div class="ctrl"><button data-s="100">Left only</button><button data-s="50">Split</button><button data-s="0">Right only</button></div>
<span class="sub">Drag or use ← → &nbsp; · &nbsp; Home / End reveal each side</span>
<div class="legend"><i style="background:#b8c7d6"></i>Existing campus<i style="background:#d8c4a8"></i>Pass 3 stone<i style="background:#5c6c7c"></i>Pass 3 slate<i style="background:#92a298"></i>Terrain / crags<i style="background:#e0bc94"></i>Pass 2 context</div>
<a id="full" target="_blank" rel="noopener">Open image ↗</a></div>
<p id="note" aria-live="polite"></p>
<aside>
<div><small>Pass 3 outcome</small><h2>Architectural shells established</h2><p>Alternative A's detached 11.65 m range now combines with Alternative B's foundation &amp; slab cuts (Y 52 m, arcade Z 56 m), sculpted crags, 2.70 m gallery bays, cardinal lantern (2.17 m stair clearance), stepped block and flared needle.</p></div>
<div><small>Inspection shortcuts</small><p>Jump straight to the key Pass 3 evidence comparisons.</p>
<div id="presets">
<button>High range overlay</button>
<button>Lantern &amp; peak</button>
<button>Right block &amp; needle</button>
<button>Garden backdrop</button>
<button>Foundation cuts (Alt B vs A)</button>
<button>Aerial crowns</button>
<button>Between buildings</button>
</div></div>
<div><small>Verification status</small><h2>All gates preserved</h2><p>Reopened scenes pass all 27 waypoints, 825 walk samples, 3 stairs, 9 door sockets, 7 interior volumes, 4 aerial crowns and 1,850 bridge daylight pixels. Gate 2 remains open; greybox untouched.</p></div>
</aside>
<footer>
<a href="comparison_sheet.jpg">Pass 2 → Pass 3 sheet</a>
<a href="spatial_sheet.jpg">Spatial &amp; eye-level sheet</a>
<a href="measurements.json">Measurements JSON</a>
<a href="projections.csv">Object projections CSV</a>
<a href="../layout/index.html">Pass 2 viewer</a>
<a href="../../../reference/rear-generated-spring.png">Spring interpretation ↗</a>
<a href="../../study/index.html">Detailed study</a>
</footer>
</main>
<script>
const $=id=>document.getElementById(id),frame=$('frame'),view=$('view'),crop=$('crop'),left=$('compare')
const names={ref:'Reference',base:'Unchanged study',p2A:'Pass 2 · Alt A',groundA:'Pass 3 · Alt A ground',refined:'Pass 3 · Refined'}
const winter={'High range & block':[3340,0,5520,1750],'Lantern, cone & peak':[3400,0,4250,1300],'Gallery piers & arches':[4050,550,4580,1320],'Right block & needle':[4400,50,5520,1450],'Retaining walls & stair':[3550,1050,5520,2150],'Gallery in camera B':[3970,0,6320,1650]}
const crops={A:winter,B:winter,above:{'Arcade crowns':[0,0,1320,1070],'Hall backdrop':[1210,0,3050,965]},below:{'Bridge & shaft':[851,0,1180,275],'Eastern skyline':[850,0,1683,380]}}
const p3Only=new Set(['aerial_ne','aerial_sw','close_lantern','close_block','between','lantern_eye'])
const notes={
 A:'Camera A (42° / 28 mm) controls construction. Datums at x4250 land at 670.9/777.5/874.6 vs 670/777/874; 2.70 m bays project to 62.0 px; all 4 tower tips within 0.3–2.8 px.',
 B:'Camera B (32° / 31 mm) remains an independent depth check. Unresolved camera/tower discrepancies are carried forward intentionally.',
 above:'Original locked aerial camera. All four 25 × 25 px garden arcade crowns remain pixel-identical; Great Hall and Formal Garden are untouched.',
 below:'Original locked lawn camera. All 1,850 sky pixels in the bridge opening survive and zero sky pixels above v=190 are lost.',
 plan:'Dimensioned Pass 3 plan in metres. Shows the 11.65 m intermediate courtyard, cardinal lantern, 5-bay stepped block, crag outshot and shortened Y 52 m eastern slab.',
 sections:'Compare Pass 3 Refined against Pass 3 Alt A ground: Cut 02 shows the arcade footing cut 65 m (Z −9 → 56); Cut 03 shows crags under the block; Cut 04 shows the 14 m eastern slab cut (Y 66 → 52).',
 aerial_ne:'Oblique NE aerial showing the articulated high gallery, projecting lantern, distant peak, flanking cone, stepped right block, crag outcrops and buttressed retaining bends.',
 aerial_sw:'Oblique SW aerial showing how the articulated SW elevation of the high range & block sits behind the existing garden arcade across the open 11.65 m courtyard.',
 close_lantern:'Close view of the cardinal projecting lantern (corbelled belfry, 4 dormers, bartizans, cupola), distant secondary peak (grounded through the roof) and left flanking cone.',
 close_block:'Close view of the 5-bay stepped crenellated right-hand block, projecting stone oriel, flared terminal needle and lower 3-arch crag outshot.',
 garden:'1.65 m eye in the upper formal garden. Compare Pass 2 Alt A blank block against Pass 3 articulated Gothic stonework and stepped battlements.',
 up:'1.65 m eye in the upper garden looking up over the balustrade. The high range reads as a cohesive continuation of the same castle.',
 arch:'1.65 m eye looking through the third open garden arch across the level Z 64.06 apron to the blind NW connecting wing wall.',
 between:'1.65 m eye standing inside the 11.65 m intermediate courtyard between the existing garden arcade (right) and the new high range SW wall (left).',
 lantern_eye:'1.65 m eye on the upper terrace beside the projecting lantern plinth looking toward the grand gallery arches and upper retaining walls.',
 descent:'1.65 m eye at the upper stair landing (Z 64.0) looking down the two 21-rise flights (180 mm rise, 344 mm tread, 3.4 m width) with stone cheek parapets.',
 climb:'1.65 m eye at the lower landing (Z 56.44) climbing toward the lantern terrace (2.17 m clear tread separation from the compact lantern shaft).'
}
let key='refined',edges=false,split=45,drag=false
function srcFor(k,v,isDrawing,isEdge){
 if(k==='ref')return '../../../reference/'+(v==='A'||v==='B'?'rear-winter':v)+'.png'
 const ext=isEdge?'_edges.png':(isDrawing?'.png':'.jpg')
 if(k==='base')return '../layout/base/'+v+ext
 if(k==='p2A')return '../layout/A/'+v+ext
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
 const v=view.value,items=Object.keys(crops[v]||{}),only3=p3Only.has(v)
 crop.replaceChildren(...['Full frame',...items].map(k=>new Option(k,k)))
 crop.hidden=!items.length
 left.options[0].disabled=crop.hidden
 left.options[1].disabled=only3
 left.options[2].disabled=only3
 if(crop.hidden&&left.value==='ref')left.value=only3?'groundA':'p2A'
 if(only3&&(left.value==='base'||left.value==='p2A'||left.value==='ref'))left.value='groundA'
 if(only3&&(key==='base'||key==='p2A'))key='refined'
 for(const b of document.querySelectorAll('[data-k]'))b.disabled=only3&&(b.dataset.k==='base'||b.dataset.k==='p2A')
}
function render(){
 const v=view.value,drawing=['plan','sections'].includes(v),isRear=v==='A'||v==='B',show=edges&&!crop.hidden
 const dims={A:[6356,3256],B:[6356,3256],above:[4280,2148],below:[1683,935],plan:[2870,2300],sections:[2870,2350],aerial_ne:[1800,1012],aerial_sw:[1800,1012],close_lantern:[1600,1000],close_block:[1600,1000]}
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
 ['A','High range & block','ref','refined',true],
 ['A','Lantern, cone & peak','p2A','refined',true],
 ['A','Right block & needle','p2A','refined',true],
 ['up','Full frame','p2A','refined',false],
 ['sections','Full frame','groundA','refined',false],
 ['above','Arcade crowns','base','refined',true],
 ['between','Full frame','groundA','refined',false],
]
Array.from($('presets').children).forEach((btn,i)=>btn.onclick=()=>{
 const [v,c,l,k,e]=presets[i];view.value=v;options();crop.value=c;left.value=l;key=k;edges=e;split=50;render()
 frame.focus({preventScroll:true});document.querySelector('nav').scrollIntoView({block:'start'})
})
options();render()
</script>
</html>
"""


def publish():
    variants = ("refined", "groundA")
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
    print("Verified and published Pass 3 viewer ->", PUBLIC)


if __name__ == "__main__":
    publish()
