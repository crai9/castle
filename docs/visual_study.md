# Castle exterior review · 12 December 2026

[Open the local viewer](../renders/study/index.html) · [Aerial](../renders/study/above.jpg) · [From the lawn](../renders/study/below.jpg) · [Checked measurements](../renders/study/metrics.json)

Open `renders/study/index.html` locally in the checkout. Choose **Greybox** to see the change, **Reference** to compare against the original painting, and **Structure** to inspect the depth-tested cyan lines. The divider accepts dragging and arrow keys. Home and End reveal each complete image. Select a crop for a closer look. The eight images below the divider show additional Cycles views.

The generated scene is [build/study/campus/castle_study.blend](../build/study/campus/castle_study.blend). Open it in Blender 5.3.1. It starts on the aerial camera in Solid view. Render with F12 for the actual surface and foliage appearance. Six extra cameras are in **Study • Inspection**. The original **CAM_PLAYER_EYE** still follows the waypoint frames. The script switches lighting, atmosphere and framing when rendering another view.

**Gate 2 remains open for visual review.** The authoritative campus is still [build/castle_greybox.blend](../build/castle_greybox.blend). The working garden revision and its specs were left in place. The study is a derived scene. Rebuild it to try another combination of layers. Some layers replace geometry, hide proxies or change materials in the copy, so hiding a collection alone cannot restore the previous state.

## What changed

The earlier reviews were good at isolating individual dimensions. A near-perfect buttress pick still left the surrounding arcade, planting, stonework and light unresolved. The original socket check also began behind the projection on the west façade. A solid wall could pass that check. This pass measured both whole views and tested the outside approach.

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

## Work in parallel on the next references

Drop PNGs anywhere in `reference/`. The person or agent doing the next pass owns intake, registration and assignment. The contributor supplying pictures only needs to supply the pictures. For an independent elevation or a crop of uncertain origin, keep coordinates local until a registration is defensible.

1. Run `build/qa-python src/study/references.py`. Read the original PNGs, [report](../build/study/references/report.json) and labelled grids. Unassigned or changed sources have local grids in the inbox. An altered plate invalidates its crop registrations. An unreadable, missing or unreviewed file returns a nonzero status.
2. Register each reviewed image in [specs/study/references.json](../specs/study/references.json). Use the file key relative to `reference/`, copy the size and SHA-256 from the report, and name its parent plate. Each route gets a source-pixel box `[left, top, right, bottom)` or `null` for the entire image. For a registered crop add `native_bbox` in parent pixels. An optional `plate_xy_scale` gives origin and scale on both axes. Repeat intake. Never silently replace a changed plate fingerprint.
3. Assign one writer per relevant module using `build/study/references/<layer>.json`. Use the actual blend, the original images and the labelled picks. Keep common profiles, materials, cameras and integration with one owner. Split work by physical feature, so two views of the same window never generate competing windows.

| Module under `src/study` | Owner's scope | Primary plate |
| --- | --- | --- |
| `hall.py` | Great Hall, west entrance and aisle | above |
| `court.py` | Court, keep, turrets, stair and garden wing | above |
| `range.py` | Distant visible arcade | above |
| `ascent.py` | Lawn, meadow, cliff, stair, ramp and gatehouse | below |
| `skyline.py` | Eastern towers, galleries and bridge | below |
| `foliage.py` | Tree envelopes, climbing and garden plants | by zone |
| `ground.py` | Scree planting, grass, distant cover and lamps | by zone |

4. Plan the affected views, then start the previews. The garden crop routes to five layers. The second example tests two layers in both views. Use the last example to render only the views affected by the crop.

```sh
build/qa-python src/study/jobs.py --source reference/enhanced_crops/garden-above-crop.png --plan
build/qa-python src/study/jobs.py --layers hall court
build/qa-python src/study/jobs.py --source reference/enhanced_crops/garden-above-crop.png
```

Each worker opens the same saved checkpoint and writes only its own `build/study/preview_<layer>/` images and log. Two Blender processes can run together. A worker that stalls for 75 seconds is retried once in isolation after the queue drains. Use `--workers 1` for less memory pressure. Each preview is one layer plus shared surfaces and lighting, at 26% resolution and three samples. Preview jobs render current code. A new photograph still needs interpretation and geometry work.

5. Integrate in a fixed order. Geometry precedes planted features. The final combined checks catch issues that a single preview cannot, such as branches over a stair. Review the affected crop, the other full plate and a nearby player view. Keep only accepted changes when transferring work to the authoritative generators after visual review.

**Next priorities** are confirming the west doorway and meadow changes, matching the rear arcade and eastern roof contacts, and checking the rock and tree silhouettes on the right-hand ascent. A close side view of the stair and gateway or an oblique view through the skybridge would resolve the most uncertainty at those seams. Keep Z01 proportions anchored to the aerial plate.

## Rebuild and verify

Use a host Python 3.11+ with NumPy and Pillow 10.1+ for intake, tests and review. `build/qa-python` is the local interpreter link. Substitute your host interpreter in another checkout. Blender needs only its bundled libraries. Run the following from the project root, with macOS Metal access and a C compiler for the existing edge rasteriser.

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
build/qa-python -m unittest src.study.test_references
build/qa-python src/study/references.py
"$blender" -b build/castle_greybox.blend --python-exit-code 1 -P src/study/build.py -- \
  --name campus --samples 40 --views above below wp2 court garden entry wp12 lancets flyers bridge wp7
"$blender" -b build/study/campus/castle_study.blend --python-exit-code 1 -P src/study/check.py
build/qa-python src/study/review.py
```

`check.py` reopens the saved scene, checks source hashes, image packing, mesh and route integrity, the entrance, tree anchors, cameras and native frames. `-- --geometry-only` skips the new image and overlay checks for iteration. The full report and PNGs stay in `build/study/campus/`. The local review command verifies the inputs and produces the JPEGs and compact [metrics](../renders/study/metrics.json). The input hashes identify the specific working garden revision. The previous Git checkpoint `d815a15` also builds and passed the geometry checks with its own garden. Its garden render will differ.

For a fast view of the saved study without regenerating the geometry, give the render a separate name. Waypoint names select the corresponding label even where a lettered waypoint shifts the frame index.

```sh
"$blender" -b build/study/campus/castle_study.blend --python-exit-code 1 -P src/study/build.py -- \
  --render-only --name detail --samples 6 --scale 0.5 --views wp7 wp16b wp22 bridge
```
