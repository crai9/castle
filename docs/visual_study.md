# Second castle exterior study · 12 December 2026

[Open the local viewer](../renders/study/index.html) · [Aerial](../renders/study/above.jpg) · [From the lawn](../renders/study/below.jpg) · [Checked measurements](../renders/study/metrics.json)

For the latest accepted scene and layout status see [current state](current_state.md). This page preserves the December 12 campus review and subsequent Hall approval.

> Paths under `build/` other than the tracked `build/castle_greybox.blend` are machine-local ignored artifacts (review viewers, intermediate scenes, and batch scripts).

Open `renders/study/index.html` locally in the checkout. The divider starts between **First study** and **Second study**. Drag it or use arrow keys. Home and End reveal each full image. Switch the left side to **Reference** or **Greybox** and use **Structure** to put depth-tested cyan edges over the painting on the right. Select a crop for a closer look.

The gallery has twelve perspectives. Open a view and use the arrows to move between them. The **B** key switches versions for the eight shared views. The last four show the approach from the [retaining arcade](../renders/study/wp3.jpg) to the [upper bend](../renders/study/wp5.jpg), [gatehouse](../renders/study/wp6.jpg) and [passage](../renders/study/wp7.jpg). These four have no first-study counterpart in the gallery.

Run [the build](../README.md#rebuild-the-study) to generate `build/study/campus/castle_study.blend`. Open it in Blender 5.3.1. It starts on the aerial camera in Solid view. Render with F12 for the actual surface and foliage appearance. Six extra cameras are in **Study • Inspection**. The original **CAM_PLAYER_EYE** still follows the waypoint frames. The script switches lighting, atmosphere and framing when rendering another view.

**Gate 2 remains open for visual review.** The [tracked greybox](../build/castle_greybox.blend) records the last promoted layout. Later accepted visual changes are tracked in the [rear checklist](rear_checklist.md#greybox-sync). It includes the formal garden revision used in these renders. The study is a derived scene. Rebuild it to try another combination of layers. Some layers replace geometry, hide proxies or change materials in the copy, so hiding a collection alone cannot restore the previous state.

## Great Hall approved study · 19 December 2026

**West front and recessed windows approved.** Open `build/hall2/GreatHall.blend` for the latest front view. The four circular windows now have stepped masonry reveals with glass 0.24 m behind the wall face. Their centres, diameters and pierced tracery are unchanged. The depth is inferred from the aerial shading. Compare `build/hall2/detail.png`, `face.png`, `compare-north.png` and `section.png` in the same folder. The seven-layer build is `build/study/hall_roses/castle_study.blend`. Reopened walk, sockets and west approach probes passed. This shallow recess is detail only.

**Previous symmetry pass.** The published viewer still describes the December 12 study. Open `build/hall1/index.html` locally for the matched front, north return, sections and native aerial comparisons. The working seven-layer scene is `build/study/hall_after/castle_study.blend`. Its predecessor is `build/study/hall_before/castle_study.blend`, with frozen sources under `build/hall1/start/`. Both start from the same promoted layout. The rear comparison swaps only Hall geometry into the M5–M9 structural assembly.

- The right (south) side of the west elevation supplies both sides. The west door, eleven gallery arches, belfries at Y = 15.40 and 24.60 m, hip and nave share Y = 20 m as their axis. Both nave pitches rise 6 m over 6.85 m to Z = 86.95 m. Moving the lantern from (−43.4, 17.38) to (−39.4, 20) keeps its cornice near column 2230 in `above.png`. Its cornice projects higher and the belfry crosses project about 60 px right of the painted crosses.
- The second glazed return, paired rosettes, matching north aisle and buttresses are inferred. The front downpipes and clips are gone. The existing north wall remains closed under the mirrored arch. The court turret, planting and outside walk retain their own positions.
- A centred 2000 × 2000 structural depth comparison found no differences greater than 1 cm across 1,085,900 visible Hall pixels, excluding the outside walk and individual slates. The earlier fit differed across 62% of its visible pixels. The reopened scene passed 825 walk samples, all nine sockets and the three west approach tracks. All 7,755 floor samples remain at 64 m. Clear width is 3.12 m at 1.8 m, with 2.682 m minimum headroom over the central 2.7 m.
- The lawn silhouette changes at the Hall. Above row 190 it covers 643 previously clear pixels and reveals 672 versus M5–M9. The bridge retains 1,850 clear pixels. Against the updated campus, the rear additions still cover five sky pixels at `Rear_BelfryCrown`. All four aerial crown checks are unchanged.
- **Promoted to greybox (`e5db0751e709e186`).** The west bay, portal opening, 11-bay gallery, paired belfry stations, paired aisles, flyer bearings/piers, centred nave section and lantern position are shared via `src/greybox/hall_layout.py`, preserving all three Hall sockets. Recessed roses (`hall2`), tracery, mouldings, flashing and pipe removal remain detail only in `src/study/hall.py`. Published studies await separate publication approval.

## What changed

The lower painting shows a pale line of stairs through broken woodland. The previous study nearly hid the climb. The new crowns open around the landing and the ramp arcade. A second change is most apparent above the garden. The earlier light reached the paving almost everywhere. The western grove now casts shadows across the lower path and the belfries cast shadows onto the actual slate courses.

| Area | Built in this study | Evidence and limits |
| --- | --- | --- |
| Great Hall | Eleven shallow arches between the west belfries, finer lancets and pierced rosettes, joined roofs, buttresses, pinnacles, saddle bars, spouts, lamps and open oak doors | Three front lights and the return follow the aerial crop. The ground-level arch and doors below the crop are inferred from the socket. The interior stays empty. |
| Courtyards and garden | Two open gallery levels, window surrounds, dressed terraces, steps, benches, lanterns, planting beds, topiary and a cutback at the stair where rock crossed the paving | The [enhanced crop](../reference/enhanced_crops/garden-above-crop.png) informs the wall and plant edges. The gallery depth of 5.25 m and concealed returns are inferred. The western grove is an interpretation of the cast shade. |
| Ascent | A clipped lawn, a broader range of tree ages, sparse crowns, undergrowth, exposed beds and scree, raking copings, retaining arcades, watch pavilion and gatehouse reveals | The right-hand diagonal below the gate is modelled as a retaining terrace. Its use as a stair is uncertain. The measured route turns west at the top of the grand stair. The 24 figures are scale proxies. |
| Eastern skyline | Tapered towers with layered lights, stepped corbels, bridge springings, bell, clock, connected gallery roofs and spire caps | The lawn painting controls the silhouettes. The aerial view checks the returns. Roof positions and projected edges are different measurements. |
| Shared surfaces | Irregular courses and mortar, finer carved dressings, worn stair edges, per-pane leaded glass, real overlapping slates and a six-part plant atlas | Four packed swatches supply surface detail. Contact and orientation affect staining and plant growth. Some windows retain solid backs. Glass and lamps approximate the light inside the reserved rooms. |

### Measured placement

Coordinates are native painting pixels from the top left. These are fits to modelling targets. Use the structural overlays and the walking views to judge the wider result.

- **Aerial arcade.** The four painted crowns are at (279,455), (509,470), (318,685) and (536,708). The first study projected to (369,461), (606,461), (397,702) and (631,702). The new projections are (279,462), (516,462), (308,694) and (541,694). Mean distance falls from about 91 to 12 pixels using the rounded picks.
- **West gallery.** The eleven horizontal centres run from x=1224 through x=1813. On the assumed plane X=−56.4 m, the mean horizontal miss is 1.2 pixels. This tests spacing only.

| Lawn landmark | Target v | First study v | Second study v |
| --- | ---: | ---: | ---: |
| Cone eave at centre | 122 | 144.7 | 123.7 |
| Lantern spire eave at centre | 80 | 117.8 | 81.1 |
| East range eave | 168 | 198.4 | 169.4 |
| East range ridge | 153 | 167.5 | 153.5 |
| Gatehouse gable apex | 353 | 334.2 | 352.6 |

Here v is the vertical pixel coordinate, increasing downwards. The gate apex still projects about eight pixels right of its target. The grand tower octagon at v=100 narrowed from about 105 to 99 pixels against a 93-pixel target. The upper left lawn stair meets its target level but remains roughly 50 pixels east of the painted axis. Moving that footprint is a layout decision.

## Results and limits

| Check | Reopened study |
| --- | --- |
| Mesh inspection | 1,173 meshes, 6,860,034 triangles including 74,000 slates, zero scale, closed-solid boundary or normal failures |
| Path | 27 waypoints, 825 capsule samples and three stair checks passed |
| Interiors | Nine sockets and seven protected volumes preserved |
| West entrance | 45 more capsule samples from the plaza into the Hall. All 7,755 floor samples at 64 m. Clear width 3.12 m at a height of 1.8 m. Minimum headroom 2.682 m across the central 2.7 m. |
| Exterior joins | The inside edge of the lower ramp at (13.801, −88.863) returns paving at the surface. South-facing probes at Z=96.8 and 103.4 m meet glass in both eastern towers. Earlier tests found rock and solid wall here. |
| West meadow | The first study’s T01 and T02 root projections remain (100.00, 677.99) and (195.01, 682.00) against (100, 678) and (195, 682). The other four tested meadow anchors remain within their bands. |
| Cameras | The original camera checks passed. Both new renders and their overlays use the original 4280 × 2148 and 1683 × 935 frames. |

The 2,040,072 leaf and grass quads are intentionally open. The audit recognises only tagged study leaf meshes with four upward-wound vertices per face, positive areas and independent quad counts. The existing wire and winding checks remain in force. Other study meshes, including valley trees and garden lights, use the solid checks. The route probes include planted geometry and exclude human scale markers. The structural overlays omit dense planting, the air boundary and individual slates for legibility. They retain the roof decks.

| Mean absolute RGB difference against the painting | Greybox | First study | Second study |
| --- | ---: | ---: | ---: |
| Aerial, native pixels | 54.884 | 47.621 | 48.102 |
| Aerial, 16 × 16 averages | 51.196 | 37.666 | 38.555 |
| Lawn, native pixels | 50.308 | 24.299 | 22.831 |
| Lawn, 16 × 16 averages | 48.554 | 18.042 | 16.528 |

These measurements use all 8-bit sRGB channels from the full PNGs, including sky and foliage. No exposure fitting or camera adjustment was applied. Lower values mean closer colour agreement. Averaging shows broad tone and colour. Fine edges, shadows and the position of a leaf can change the native comparison substantially. Neither measure is a completion percentage or a substitute for checking placement.

### Light and tone

The Hall uses a western sun at 268.48° azimuth and 18.75° elevation with a 0.93° disc and a cool broad fill. From the lawn, a 38° source at 227° azimuth and 51° elevation softens the shadows. Scattering through the same volume increases from 0.000145 to 0.00032 per metre in overcast light. Light bounces three times on diffuse surfaces. The model receives and casts the shadows. The sky comes from the procedural world.

Mean 8-bit RGB in fixed boxes illustrates local changes. Each box includes everything visible there. Bounds use [left, top, right, bottom) in the native PNGs.

| Region | Painting | First study | Second study |
| --- | --- | --- | --- |
| Lower garden [80, 1320, 513, 1812) | 55 / 58 / 44 | 115 / 104 / 73 | 59 / 55 / 39 |
| Upper path and hedge [620, 1290, 940, 1560) | 88 / 84 / 52 | 112 / 100 / 73 | 97 / 82 / 54 |
| Western roof [2050, 835, 2450, 1000) | 45 / 62 / 68 | 75 / 76 / 77 | 59 / 65 / 69 |
| Eastern roof [2605, 672, 2820, 840) | 109 / 104 / 95 | 87 / 86 / 85 | 88 / 86 / 81 |
| West front [1120, 1270, 1950, 2030) | 170 / 138 / 104 | 148 / 127 / 103 | 151 / 125 / 97 |
| Woods [200, 470, 625, 640) | 65 / 70 / 48 | 47 / 53 / 34 | 64 / 68 / 47 |
| Lawn [245, 800, 462, 837) | 114 / 128 / 72 | 86 / 96 / 64 | 102 / 112 / 66 |
| Hillside [675, 372, 980, 527) | 80 / 81 / 63 | 67 / 70 / 58 | 78 / 77 / 65 |

Use Metal for the saved scene and for the reference review. Direct CPU rendering in Blender 5.3.1 can produce black patches where greybox solids share a face. For a CPU preview use the render-only example below with `--cpu` and a separate output name. This mode separates touching block islands by at most 0.5 mm per axis in memory after saving. It leaves the blend, the measured scene and the Metal renders unchanged.

The study is heavy for real time. The Hall shadow cuts across the roof at a shallower angle than in the painting. The rear gallery receives more direct sun, and the right-hand cliff is angular near the gate. The distant woods are simplified. Near the path, individual sprays can still look flat. Close views expose some intersecting masonry and solid window backs. Modular seams, production openings, LODs, collision hulls, export UV density, bakes and Unreal import remain future work.

## Reference intake

Put PNGs anywhere under `reference/`. The person supplying images only needs to add the files. The agent handling the pass takes care of the following steps.

1. Run `make refs`. Read the originals, `build/study/references/report.json` and the labelled grids it names. The command returns a nonzero status for missing, unreadable, new or changed sources. A changed plate blocks its registered details. Inspect the new plate and remeasure those fits before updating the parent fingerprint.
2. Edit [the manifest](../specs/study/references.json). Use paths relative to `reference/`, size and SHA-256 from the report, and the governing full plate. Give each relevant layer a source-pixel box `[left, top, right, bottom)` or `null` for the full image. For an independent view, choose the governing plate for review and leave the grid in the new image's coordinates.
3. For a registered crop, add `native_bbox` in parent pixels and optionally `plate_xy_scale` as `[x0, y0, sx, sy]`. A source pixel at `(x,y)` maps to `(x0 + sx*x, y0 + sy*y)`. Record the fit uncertainty. The [garden crop](../reference/enhanced_crops/garden-above-crop.png) has 1.41 native pixels of drift at the 95th percentile.
4. Repeat `make refs`. Inspect `build/study/references/<layer>.json` and the named grids. Use `make plan SOURCE="reference/enhanced_crops/garden-above-crop.png"` to see the five affected layers for that example. Replace the path with the new file. Registration supplies evidence for modelling. Preview jobs render the geometry currently in code.

### Rear views

The [enhanced lantern crop](../reference/enhanced_crops/enhanced-winter-lantern-high.png) is routed to range, skyline and ascent. Its [fit to winter](../specs/rear/lantern.json) is specific to the isolated rear study. Its grid uses crop pixels because the original lawn plate has a different viewpoint.

[Winter](../reference/rear-winter.png) (6,356 × 3,256) is the primary evidence for visible rear forms and overlaps. [Generated spring](../reference/rear-generated-spring.png) (4,280 × 2,193) is an AI reconstruction from the same viewpoint. Use it to read through snow and suggest finishes. Its windows, stonework and concealed joins are conjectural. The earlier fit to 179 winter landmarks left a median difference of 6.6 spring pixels and a maximum of 25 at the small conical turret beside the left approach. That fit measures image agreement only.

Both use local pixel grids. The `below.png` routing selects the existing skyline preview. For the current rear buildings, open the [rear viewer](../renders/rear/index.html), check [frozen cameras and feature ownership](rear_study.md) and read the [ranked improvements](rear_priorities.md). Run `make rear` for the landscaped study and `make rear-preview REAR_VIEWS="stair road"` for selected inspections.

### Lake view

[Lake](../reference/lake.png) (7420 × 3392) is an independent low-elevation night view registered on 20 December 2026. The local pixel grids route the visible Hall, ranges, courts, towers, crag, vegetation and shoreline to all seven study layers. Use it as secondary evidence for massing, overlaps, cliff-to-water continuity and artificial lighting. The `below.png` parent selects the existing low-angle previews. Lake has no calibrated camera or crop transform, and the identities and depths of the low shoreline structures remain uncertain. The existing controlling plates retain their geometric authority.

### Measure a point on a known plane

[PlateCamera](../src/verify/plate_camera.py) uses the two locked camera poses and lenses. From the project root, these examples find the first meadow root on a known terrain section and project a garden point into the aerial view.

```sh
.venv/bin/python -m src.verify.plate_camera below --pixel 100 678 --y -112
.venv/bin/python -m src.verify.plate_camera above --world -40 65 65.4
```

The first result is approximately (−51.634, −112, 5.892) metres. The assumed plane fixes depth. Choose it from an independent measurement, then check the result in Blender. The second result is near (544, 1320) in native pixels. For a registered detail, convert the local pick to the parent frame first.

## Parallel work

Each writer receives the original images, a brief, a physical boundary and one inspection view. For example, the court writer owns a terrace edge, the planting writer owns the hedge above it and both agree on one ground level. One integrator handles shared code and checks the join.

| Module under `src/study` | Owner's scope | Primary plate |
| --- | --- | --- |
| `hall.py` | Great Hall, west entrance and aisle | above |
| `court.py` | Court, keep, turrets, stair and garden wing | above |
| `range.py` | Distant visible arcade | above |
| `ascent.py` | Lawn, meadow, cliff, stair, ramp and gatehouse | below |
| `skyline.py` | Eastern towers, galleries and bridge | below |
| `foliage.py` | Tree envelopes, climbing and garden plants | by zone |
| `ground.py` | Scree planting, grass, distant cover and lamps | by zone |

Run `make preview SOURCE="reference/enhanced_crops/garden-above-crop.png"` for affected views or `make preview LAYERS="hall court"` to see the selected layers from all their routed views. Each job opens the same saved campus, applies its layer with shared surfaces and lighting, and writes a log and three-sample renders at 26% resolution in `build/study/preview_<layer>/`. The queue retries a 75-second timeout once in isolation. Use `WORKERS=1` to limit memory use.

The combined build orders Hall, court, range, skyline, ascent, foliage and ground. The integrator then lays [the roof courses](../src/study/roofing.py) and assigns [shared surfaces](../src/study/surfaces.py). Check screen-space alignment in both plates, then check joins at human height. `make draft` builds and reopens all layers without rendering. It writes only to `build/study/draft/` and the reference briefs.

**Open comparisons from the December 12 review** include the spire shadow on the Hall, the rear arcade in raking light, the outer gatehouse return, the stair against the right-hand cliff and the leaf scale beside the walk. A side view of the ascent would help distinguish masonry terraces from traversable flights.

## Inspection commands

[Build instructions](../README.md#rebuild-the-study) cover a complete run. For a quick look at another location in the saved model, use a separate output name. Waypoint names use the label, including lettered stops.

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
"$blender" -b build/study/campus/castle_study.blend --python-exit-code 1 -P src/study/build.py -- \
  --render-only --name detail --samples 6 --scale 0.5 --views wp7 wp16b wp22 bridge
```

`make base-check` regenerates the campus in a temporary folder, compares its meshes with the tracked scene, checks the layout and writes `build/qa/audit_report.json`. It also tests the Hall bay roof detector by removing the slate cap in a disposable copy and reopening it. `make verify` reopens the full study, checks mesh, route, portals, ramp edge, tower glazing, planting anchors, packed images, cameras and native frame sizes, and generates the structural overlays. Read `build/study/campus/checks.json` for individual probes. The seven images in `renders/phase1/` are the layout audit set. The viewer and colour measurements use the two greybox plate images there.

The [first-study archive](../renders/study/previous/manifest.json) records the source commit, original colour measurements and hashes of ten unchanged gallery images. `make review` also writes matched pairs to `build/study/campus/comparisons/`. Each pair uses the full frames at equal scale with captions outside the images. The first study is above the second. Pairs use the gallery JPEGs. The same folder contains `details.jpg` with matching crops from the painting and both studies. Colour measurements use the original PNGs.

After visual inspection, `make review` checks the saved inputs and full-resolution PNGs before replacing the JPEGs and [metrics](../renders/study/metrics.json). The Blender-free `make check` checks those published fingerprints, references and links. A changed generator needs a new build. A changed verification script needs a new verification and review.

For the formal garden, run `"$blender" -b build/castle_greybox.blend --python-exit-code 1 -P src/verify/garden_views.py` for three eye-level approaches and a plan view under `build/qa/garden/`.

### Layout changes

Follow the [greybox workflow](../AGENTS.md#keep-the-greybox-current). Share dimensions between the lightweight layout and the detailed study. Compare both against the reviewed design before promotion.

The following command **replaces the tracked layout and its QA images**. Use it only to promote a reviewed layout revision after editing the generators. Check the diff, rerun `make study` and inspect the new results before updating the gallery.

```sh
"$blender" -b --factory-startup --python-exit-code 1 -P src/greybox/build_greybox.py -- --engine CYCLES
```
