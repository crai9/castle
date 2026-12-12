# Castle exterior review · 12 December 2026

[Open the local viewer](../renders/study/index.html) · [Aerial](../renders/study/above.jpg) · [From the lawn](../renders/study/below.jpg) · [Checked measurements](../renders/study/metrics.json)

Open `renders/study/index.html` locally in the checkout. Choose **Greybox** to see the change, **Reference** to compare against the original painting, and **Structure** to inspect the depth-tested cyan lines. The divider accepts dragging and arrow keys. Home and End reveal each complete image. Select a crop for a closer look. The eight images below the divider show additional Cycles views.

Run [the build](../README.md#rebuild-the-study) to generate `build/study/campus/castle_study.blend`. Open it in Blender 5.3.1. It starts on the aerial camera in Solid view. Render with F12 for the actual surface and foliage appearance. Six extra cameras are in **Study • Inspection**. The original **CAM_PLAYER_EYE** still follows the waypoint frames. The script switches lighting, atmosphere and framing when rendering another view.

**Gate 2 remains open for visual review.** The authoritative campus is still [build/castle_greybox.blend](../build/castle_greybox.blend). It includes the formal garden revision used in these renders. The study is a derived scene. Rebuild it to try another combination of layers. Some layers replace geometry, hide proxies or change materials in the copy, so hiding a collection alone cannot restore the previous state.

## What changed

The earlier reviews were good at isolating individual dimensions. A near-perfect buttress pick still left the surrounding arcade, planting, stonework and light unresolved. The original socket check also began behind the projection on the west façade. A solid wall could pass that check. This pass measured both whole views and tested the outside approach.

The measured campus, protected rooms and locked cameras made it possible to divide the work by physical feature. The Hall, court and planting could change concurrently. One shared set of stone, roof, glazing and lighting choices then carried through the entire scene. Small isolated previews caught local mistakes cheaply. The combined render exposed gaps between those pieces. For example, the walk from the plaza is now tested at three lateral positions, starting in front of the projecting bay.

| Area | Built in this study | Evidence and limits |
| --- | --- | --- |
| Great Hall | Moulded lancets, iron saddle bars, rosettes, nine gallery heads, twin belfries, flying buttresses, pinnacles, weatherings, working west opening and open oak leaves | Three front lights and the return follow the aerial crop. The ground-level arch profile and doors are inferred from the socket below the crop. The interior is an empty reserved shell. |
| Courtyards and formal garden | Recessed window surrounds, crenellated turrets, gables, heraldic relief, parapets, paving, lanterns and planting | The enhanced garden crop informs the window rhythm and planted edges. The distant two-level arcade tests the visible elevation. Its depth is inferred and no rear floor plan is assumed. |
| Ascent | West meadow contour, cut lawn, wooded slopes, fractured outcrops, copings, ramp arches, watch pavilion and gatehouse | The camera, tree inventory and native lower plate fix the root picks. The 24 draped scale figures remain proxies. |
| Eastern skyline | Narrow tower lights, gallery windows, a bell and dial, stepped corbels, bridge mouldings and two pinnacles seen through the span | The lower painting controls this silhouette. The upper painting serves as a cross-check for these towers. |
| Shared appearance | Metre-based coursing, slate laps, paving, weathering, glass, branching trees, ivy, wisteria and fine grass | Three generated swatches and a leaf atlas are packed. Lighting uses Cycles on Metal, AgX, a procedural sky, mist and daylight fill inside the Hall. No reference painting is projected onto a mesh. |

## Results and limits

| Check | Reopened study |
| --- | --- |
| Mesh inspection | 629 meshes, 5,242,984 triangles, zero scale, closed-solid boundary or normal failures |
| Path | 27 waypoints, 825 capsule samples and three stair checks passed |
| Interiors | Nine sockets and seven protected volumes preserved |
| West entrance | 45 more capsule samples from the plaza into the Hall. All 7,755 floor samples at 64 m. Clear width 3.12 m at a height of 1.8 m. Minimum headroom 2.682 m across the central 2.7 m. |
| West meadow | T01 and T02 were 68.7 and 65.0 px too low. New root projections are (100.00, 677.99) and (195.01, 682.00) against (100, 678) and (195, 682). The other four tested meadow anchors remain within their bands. |
| Cameras | The original camera checks passed. Both new renders and their overlays use the original 4280 × 2148 and 1683 × 935 frames. |

The 1,797,613 leaf and grass quads are intentionally open. The audit recognises only tagged study leaf meshes with four upward-wound vertices per face, positive areas and independent quad counts. The existing wire and winding checks remain in force. Other study meshes, including valley trees and garden lights, use the solid checks. The route probes include planted geometry and exclude human scale markers. The structural overlays omit the dense planting layer for legibility.

| Mean absolute RGB difference against the painting | Greybox | Study | Change |
| --- | ---: | ---: | ---: |
| Aerial, native pixels | 54.88 | 47.62 | −13.2% |
| Aerial, 16 × 16 averages | 51.20 | 37.67 | −26.4% |
| Lawn, native pixels | 50.31 | 24.30 | −51.7% |
| Lawn, 16 × 16 averages | 48.55 | 18.04 | −62.8% |

These measurements use all 8-bit sRGB channels from the full PNGs, including sky and foliage. No exposure fitting or camera adjustment was applied. Averaging shows broad tone and colour. Fine edges, shadows and the position of a leaf can change the native comparison substantially. Neither measure is a completion percentage or a substitute for checking placement.

Use Metal for the saved scene and for the reference review. Direct CPU rendering in Blender 5.3.1 can produce black patches where greybox solids share a face. For a CPU preview use the render-only example below with `--cpu` and a separate output name. This mode separates touching block islands by at most 0.5 mm per axis in memory after saving. It leaves the blend, the measured scene and the Metal renders unchanged.

The study is heavy for real time. Close views can reveal detached leaf tips, opaque window backs and intersecting masonry. The far tree belt, right-hand crag, garden levels, gallery shadows and eastern roof contacts still need visual comparison. Modular seams, production openings, LODs, collision hulls, export UV density, bakes and Unreal import remain future work.

## Reference intake

Put PNGs anywhere under `reference/`. The person supplying images only needs to add the files. The agent handling the pass takes care of the following steps.

1. Run `make refs`. Read the originals, `build/study/references/report.json` and the labelled grids it names. The command returns a nonzero status for missing, unreadable, new or changed sources. A changed plate blocks its registered details. Inspect the new plate and remeasure those fits before updating the parent fingerprint.
2. Edit [the manifest](../specs/study/references.json). Use paths relative to `reference/`, size and SHA-256 from the report, and the governing full plate. Give each relevant layer a source-pixel box `[left, top, right, bottom)` or `null` for the full image. For an independent view, choose the governing plate for review and leave the grid in the new image's coordinates.
3. For a registered crop, add `native_bbox` in parent pixels and optionally `plate_xy_scale` as `[x0, y0, sx, sy]`. A source pixel at `(x,y)` maps to `(x0 + sx*x, y0 + sy*y)`. Record the fit uncertainty. The [garden crop](../reference/enhanced_crops/garden-above-crop.png) has 1.41 native pixels of drift at the 95th percentile.
4. Repeat `make refs`. Inspect `build/study/references/<layer>.json` and the named grids. Use `make plan SOURCE="reference/enhanced_crops/garden-above-crop.png"` to see the five affected layers for that example. Replace the path with the new file. Registration supplies evidence for modelling. Preview jobs render the geometry currently in code.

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

The combined build orders Hall, court, range, skyline, ascent, foliage and ground. Check screen-space alignment in both plates, then check joins at human height. `make draft` builds and reopens all layers without rendering. It writes only to `build/study/draft/` and the reference briefs.

**Next comparisons** are the west doorway and meadow changes, the distant arcade and eastern roof contacts, and the right-hand cliff and tree silhouettes. A side view of the stair and gateway or an oblique view through the bridge would resolve the most uncertainty.

## Inspection commands

[Build instructions](../README.md#rebuild-the-study) cover a complete run. For a quick look at another location in the saved model, use a separate output name. Waypoint names use the label, including lettered stops.

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
"$blender" -b build/study/campus/castle_study.blend --python-exit-code 1 -P src/study/build.py -- \
  --render-only --name detail --samples 6 --scale 0.5 --views wp7 wp16b wp22 bridge
```

`make base-check` regenerates the campus in a temporary folder, compares its meshes with the tracked scene, checks the layout and writes `build/qa/audit_report.json`. It also tests the Hall bay roof detector by removing the slate cap in a disposable copy and reopening it. `make verify` reopens the full study, checks mesh, route, portals, planting anchors, packed images, cameras and native frame sizes, and generates the structural overlays. Read `build/study/campus/checks.json` for individual probes. The seven images in `renders/phase1/` are the layout audit set. The viewer and colour measurements use the two greybox plate images there.

After visual inspection, `make review` checks the saved inputs and full-resolution PNGs before replacing the JPEGs and [metrics](../renders/study/metrics.json). The Blender-free `make check` checks those published fingerprints, references and links. A changed generator needs a new build. A changed verification script needs a new verification and review.

For the formal garden, run `"$blender" -b build/castle_greybox.blend --python-exit-code 1 -P src/verify/garden_views.py` for three eye-level approaches and a plan view under `build/qa/garden/`.

### Layout changes

The following command **replaces the tracked layout and its QA images**. Use it only to promote a reviewed layout revision after editing the generators. Check the diff, rerun `make study` and inspect the new results before updating the gallery.

```sh
"$blender" -b --factory-startup --python-exit-code 1 -P src/greybox/build_greybox.py -- --engine CYCLES
```
