# Reference registration and campus workflow

## Reference intake

Put PNGs anywhere under `reference/`. The person supplying images only needs to add the files. In a [building session](parallel.md#close-up-references) work in the private checkout and propose additions only. The integrator owns shared registration. The agent handling intake follows these steps.

The source checkout includes seven PNGs. The higher lake image and the six inspection images are two local groups. A wholly absent group is listed as unavailable. A partial, changed or previously verified group must be restored. `make refs-complete` requires all fourteen originals. Keep the verified-group marker with the working study.

1. Run `make refs`. Read the originals, `build/study/references/report.json` and the labelled grids it names. The command returns a nonzero status for missing, unreadable, new or changed sources. A changed plate blocks its registered details. Inspect the new plate and remeasure those fits before updating the parent fingerprint.
2. Edit [the manifest](../specs/study/references.json). Use paths relative to `reference/`, size and SHA-256 from the report, and the governing full plate. Give each relevant layer a source-pixel box `[left, top, right, bottom)` or `null` for the full image. For an independent view, choose the governing plate for review and leave the grid in the new image's coordinates.
3. For a registered crop, add `native_bbox` in parent pixels and optionally `plate_xy_scale` as `[x0, y0, sx, sy]`. A source pixel at `(x,y)` maps to `(x0 + sx*x, y0 + sy*y)`. Record the fit uncertainty. The [garden crop](../reference/enhanced_crops/garden-above-crop.png) has 1.41 native pixels of drift at the 95th percentile.
4. Repeat `make refs`. Inspect `build/study/references/<layer>.json` and the named grids. Use `make plan SOURCE="reference/enhanced_crops/garden-above-crop.png"` to see the five affected layers for that example. Replace the path with the new file. Registration supplies evidence for modelling. Preview jobs render the geometry currently in code.

### Rear views

The [enhanced lantern crop](../reference/enhanced_crops/enhanced-winter-lantern-high.png) is routed to range, skyline and ascent. Its [fit to winter](../specs/rear/lantern.json) is specific to the isolated rear study. Its grid uses crop pixels because the original lawn plate has a different viewpoint.

[Winter](../reference/rear-winter.png) (6,356 × 3,256) is the primary evidence for visible rear forms and overlaps. [Generated spring](../reference/rear-generated-spring.png) (4,280 × 2,193) is an AI reconstruction from the same viewpoint. Use it to read through snow and suggest finishes. Its windows, stonework and concealed joins are conjectural. The earlier fit to 179 winter landmarks left a median difference of 6.6 spring pixels and a maximum of 25 at the small conical turret beside the left approach. That fit measures image agreement only.

Both use local pixel grids. The `below.png` routing selects the existing skyline preview. For the current rear buildings, open the [rear viewer](../renders/rear/index.html), check [frozen cameras and feature ownership](archive/rear_study.md) and read the [ranked improvements](archive/rear_priorities.md). Use the [accepted assembly](current_state.md#which-files-to-open) for working comparisons.

### Lake view

[Lake](../reference/lake.png) (7420 × 3392) is an independent low-elevation night view registered on 20 December 2026. The local pixel grids route the visible Hall, ranges, courts, towers, crag, vegetation and shoreline to all seven study layers. Use it as secondary evidence for massing, overlaps, cliff-to-water continuity and artificial lighting. The `below.png` parent selects the existing low-angle previews. Lake has no calibrated camera or crop transform, and the identities and depths of the low shoreline structures remain uncertain. The existing controlling plates retain their geometric authority.

Lake higher (`lake-higher.png`) (7196 × 3272) has its own grid and inspection camera. All seven layers use `below.png` for preview selection only. Compare the western turrets, the range beside the Hall, the waterfront facade, the lower eastern roofs and the bend in the shore across both views. A scale and offset fitted separately on each axis to 11 summit picks misses the western conical tower by about 358 higher-view pixels. Keep the images independent. The lake level, camera heights and building identities remain provisional.

### Inspection cameras

Use `make refs-complete`, then `make reference-cameras`. Open `build/reference-cameras/J-linked.blend` and use the scene selector for views 01–06. Each scene links the J castle and has its own camera and native resolution. Under **Camera Data → Background Images** toggle the original or adjust its 35% opacity. Keep viewport overlays enabled. The locked lawn, aerial and rear cameras remain available. The earlier portable file is `build/reference-cameras/cameras-2.blend`.

| Scene and original | Frame | Lens | Provisional fit |
| --- | --- | --- | --- |
| 01 Night towers wide (`night-towers-wide.png`) | 2986 × 1546 | 25 mm | Four landmarks, 22 px RMS. The model's lantern obscures part of the distant shaft and bridge. |
| 02 Ivy turret (`ivy-turret.png`) | 3414 × 1548 | 22.5 mm | Seven landmarks, 157 px RMS. Horizontal misses stay within 43 px. The belfry is high, the bridge low and the near turret identity uncertain. |
| 03 Night towers close (`night-towers-close.png`) | 2998 × 1550 | 25 mm | Four landmarks, 25 px RMS. The foreground apex is estimated 11 px above the frame. |
| 04 Lake autumn (`lake-autumn.png`) | 1914 × 1552 | 39.24 mm | Twelve landmarks, 31 px RMS across the Hall, keep, upper towers, bridge and belfry. Eye height is 0.78 m above J water. |
| 05 Towers low angle (`towers-low-angle.png`) | 2010 × 1550 | 31.15 mm | Roll −20.94°. The left skyline has no secure match. Eleven shared image points give 13 px RMS, with only one assumed connection to J. |
| 06 Ivy turret close (`ivy-turret-close.png`) | 2556 × 1160 | 23.76 mm | Measured against the Q oriel study. Median transfer error is 1.99 px over 334 withheld points. |

01–05 retain their original J poses. For depth measurements pair 06 with the **eight-bay fit** to 02 in the building atlas (`build/lake/recon4/index.html#view=ivyring&model=Q`). The eye moved about 3.30 m. The original 02 scene remains the earlier estimate. The 06 principal point is 22.17 px right and 34.55 px above frame centre. The two photographs give a depth check on the roof independently of the camera fit. See the fit and withheld points (`build/lake/recon4/measure/closer-stats.json`). The metre scale depends on the assumed size of the turret.

These are provisional perspectives on a 36 mm horizontal sensor. RMS measures the distance between picked and projected positions in native pixels. Scenes 01 and 03 use separate poses. Both fits include the tip of `P3_HighNeedle` as a proxy for the much broader right tower. That assumption also anchors 05. The inferred positions of the dome, roof tips and other shared points constrain the three views together. They do not establish building locations. Local picks and errors are in `build/reference-cameras/measure/picks.json` and `build/reference-cameras/residuals.json`.

The [manifest](../specs/study/references.json) stores poses and signed roll about local camera +Z. Each PNG has its own grid. The `below.png` parent selects layer previews. The [linked builder](linked_cameras.md) reopens the output, checks source and image hashes and verifies the projections. A matching repeat rechecks the existing pair. To inspect the promoted layout, use `make reference-cameras CAMERA_BASE=build/castle_greybox.blend CAMERA_OUTPUT=build/reference-cameras/greybox-linked.blend`. For a deliberate portable export, run `make reference-cameras-portable`.

### Measure a point on a known plane

[PlateCamera](../src/verify/plate_camera.py) accepts the two locked views and the six inspection filenames without their extensions. From the project root, these commands locate a meadow root, project a garden point into the aerial view and check the upper shaft in autumn.

```sh
.venv/bin/python -m src.verify.plate_camera below --pixel 100 678 --y -112
.venv/bin/python -m src.verify.plate_camera above --world -40 65 65.4
.venv/bin/python -m src.verify.plate_camera lake-autumn --world 40.93 35.6 148.1
```

The first result is approximately (−51.634, −112, 5.892) metres. The assumed plane fixes depth. Choose it from an independent measurement, then check the result in Blender. The second result is near (544, 1320) in native pixels. For a registered detail, convert the local pick to the parent frame first.

## Parallel work

Use [the session register](parallel.md#start-or-resume) to check current assignments against the table below. Each writer receives the original images, a brief, a physical boundary and one inspection view. For example, the court writer owns a terrace edge, the planting writer owns the hedge above it and both agree on one ground level. One integrator handles shared code and checks the join.

| Module under `src/study` | Owner's scope | Primary plate |
| --- | --- | --- |
| `hall.py` | Great Hall, west entrance and aisle | above |
| `court.py` | Court, keep, turrets, stair and garden wing | above |
| `range.py` | Distant visible arcade | above |
| `ascent.py` | Lawn, meadow, cliff, stair, ramp and gatehouse | below |
| `skyline.py` | Eastern towers, galleries and bridge | below |
| `foliage.py` | Tree envelopes, climbing and garden plants | by zone |
| `ground.py` | Scree planting, grass, distant cover and lamps | by zone |

Run `make preview SOURCE="reference/enhanced_crops/garden-above-crop.png"` for affected views or `make preview LAYERS="hall court"` to see the selected layers from all their routed views. Each job opens the same saved campus, applies its layer with shared surfaces and lighting, and writes a log and three-sample renders at 26% resolution in `build/study/preview_<layer>/`. The queue retries a 75-second timeout once in isolation. The shared queue enforces `WORKERS=1` for previews.

The combined build orders Hall, court, range, skyline, ascent, foliage and ground. The integrator then lays [the roof courses](../src/study/roofing.py) and assigns [shared surfaces](../src/study/surfaces.py). Check screen-space alignment in both plates, then check joins at human height. `make draft` builds and reopens all layers without rendering. It writes only to `build/study/draft/` and the reference briefs.

## Inspection commands

[Build instructions](../README.md#rebuild-the-study) cover a complete run. For a quick look at another location in the saved model, use a separate output name. Waypoint names use the label, including lettered stops.

```sh
python3 -m src.blender_queue -b build/study/campus/castle_study.blend --python-exit-code 1 -P src/study/build.py -- \
  --render-only --name detail --samples 6 --scale 0.5 --views wp7 wp16b wp22 bridge
```

`make base-check` regenerates the campus in a temporary folder, compares its meshes with the tracked scene, checks the layout and writes `build/qa/audit_report.json`. It also tests the Hall bay roof detector by removing the slate cap in a disposable copy and reopening it. `make verify` reopens the full study, checks mesh, route, portals, ramp edge, tower glazing, planting anchors, packed images, cameras and native frame sizes, and generates the structural overlays. Read `build/study/campus/checks.json` for individual probes. The seven images in `renders/phase1/` are the layout audit set. The viewer and colour measurements use the two greybox plate images there.

The [first-study archive](../renders/study/previous/manifest.json) records the source commit, original colour measurements and hashes of ten unchanged gallery images. `make review` also writes matched pairs to `build/study/campus/comparisons/`. Each pair uses the full frames at equal scale with captions outside the images. The first study is above the second. Pairs use the gallery JPEGs. The same folder contains `details.jpg` with matching crops from the painting and both studies. Colour measurements use the original PNGs.

After visual inspection, `make review` checks the saved inputs and full-resolution PNGs before replacing the JPEGs and [metrics](../renders/study/metrics.json). The Blender-free `make check` checks those published fingerprints, references and links. A changed generator needs a new build. A changed verification script needs a new verification and review.

For the formal garden, run `python3 -m src.blender_queue -b build/castle_greybox.blend --python-exit-code 1 -P src/verify/garden_views.py` for three eye-level approaches and a plan view under `build/qa/garden/`.

### Layout changes

Follow the [greybox workflow](../AGENTS.md#keep-the-greybox-current). Share dimensions between the lightweight layout and the detailed study. Compare both against the reviewed design before promotion.

The following command **replaces the tracked layout and its QA images**. Use it only to promote a reviewed layout revision after editing the generators. Check the diff, rerun `make study` and inspect the new results before updating the gallery.

```sh
python3 -m src.blender_queue -b --factory-startup --python-exit-code 1 -P src/greybox/build_greybox.py -- --engine CYCLES
```
