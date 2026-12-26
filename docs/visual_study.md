# Reference registration and campus workflow

## Reference intake

Put PNGs anywhere under `reference/`. The person supplying images only needs to add the files. The agent handling the pass takes care of the following steps.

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
