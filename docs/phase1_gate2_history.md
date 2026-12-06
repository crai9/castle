# Historical Gate 2 review at 33c38dd

This is the preceding campus-wide checkpoint. The [current Gate 2 review](phase1_gate2.md) uses a new before capture.

**Phase 1 remains incomplete. Gate 2 is open.** The December 6 visual review accepted the rebuild in `140cdef` as a progress checkpoint. All four automated checks passed. The Great Hall west window, ridge, retaining arches and central stair span now have corresponding visible edges close to the plates. The north turret outline, garden edges and sections of the crag remain outside the pre-fit tolerances and need further Phase 1 work.

[Aerial before and after](../renders/phase1/comparison/above_review.jpg) · [Lower view before and after](../renders/phase1/comparison/below_review.jpg) · [All 32 structures with signed errors and diagnoses](../renders/phase1/comparison/measurements.md)

## What the images measure

Both comparison sheets show original geometry above and rebuilt geometry below through the **same camera**. Cyan shows the foremost object boundaries, depth discontinuities and sharp surface creases. The independent trace set contains 52 aerial and 71 lower-plate polylines or point marks. Gold traces resolve a visible edge, coral marks occlusion, magenta marks inference and white marks cropping. The upper-left pixel is the origin. Every in-scope structure has an owning-plate entry. Terrain and overlaps have separate traces. Intersections of nearly parallel rays, partly hidden faces and nominal dimensions in the earlier masterplan were treated as uncertain.

[Aerial trace on its native grid](../renders/phase1/comparison/above_trace_grid.jpg) · [Lower trace on its native grid](../renders/phase1/comparison/below_trace_grid.jpg) · [Independent coordinates and overlap notes](../specs/phase1/plate_traces.json) · [Landmark correspondences](../specs/phase1/landmarks.json)

The tolerances set before fitting were **9 px clear / 24 px soft** at 4280 × 2148 and **4 px clear / 10 px soft** at 1683 × 935. The clear allowances cover picking a high-contrast corner or a slim ledge at plate resolution. The wider allowances cover a feathered crag break, crenellated outline or edge interrupted by vegetation. A measurable hard corner retains the clear limit even where another part of the same building is soft.

| Like-for-like measure | Aerial before | Aerial rebuilt | Lower before | Lower rebuilt |
|---|---:|---:|---:|---:|
| Median displacement of landmarks visible in both images | 193.6 px | 12.1 px | 17.4 px | 5.5 px |
| Median of per-trace p95 distances with an owner edge in both images | 71.6 px | 22.5 px | 17.6 px | 4.7 px |

The first row covers 12 aerial and 22 lower landmarks. The second covers 36 aerial and 47 lower owning-structure traces. Newly visible features and absent features are listed separately in the complete tables. A nearest-edge score can be deceptively small. For instance, the original Great Hall had no corresponding projecting bay cap, although a crease on the old facade lay only 13.7 px away at p95. The rebuilt front cap corner is within 4.2 px, while the eave and return taken together miss by 43.2 px at p95. The two measurements answer different questions.

## Camera test before geometry

The camera stations and dimensions in the earlier reference reconciliation describe the incoming layout. The existing Blender file was copied and rendered with its existing cameras first. The second capture changed only the cameras. The evaluated vertex, face, triangle-owner and object-name arrays from those two captures compare exactly. The final rebuilt projection matrices equal the recalibrated matrices in both views. The plate dimensions, square pixels and full image area apply throughout.

| Plate | Existing render | Original geometry through frozen camera | Rebuilt geometry |
|---|---|---|---|
| Aerial | [Existing](../renders/phase1/comparison/baseline/above.png) | [Frozen before](../renders/phase1/comparison/calibrated/above.png) | [Rebuilt](../renders/phase1/comparison/rebuilt/above.png) |
| Lower | [Existing](../renders/phase1/comparison/baseline/below.png) | [Frozen before](../renders/phase1/comparison/calibrated/below.png) | [Rebuilt](../renders/phase1/comparison/rebuilt/below.png) |

**Aerial.** On a 1420 × 713 measuring preview, the nave ridge ran from (777,206) to (937,155), and the eave from (661,429) to (1005,261). Their intersection maps to approximately (5298,−322) native. The original X vanishing point was (7950,107). The transverse gallery crown and sill, bay cap and sill gave a second independent direction. A common horizon and orthogonal horizontal directions set the focal estimate. The midpoint of the two spire tips and the eastern roof and eave endpoints anchored the camera station using the old dimensions as a starting estimate. The 36 mm sensor was retained and focal length increased from 33.30 to 37.88 mm. The station moved from (−87.50,−44.50,96.00) to (−99.67,−18.62,101.05) m. Extrapolating a projected model-axis line from one measured endpoint to the other reduced normal error on the ridge and eave from 109 / 294 to 0.1 / 0.2 native px. The transverse gallery lines fell from 162 / 98 to 9 / 14 px. An upright bay edge gave 1.0 px before and 2.1 px after. The new camera exposed placement errors that had been partly cancelled by the old one.

**Lower.** The two lawn side directions intersect near (1054,684) native. The original Y vanishing point was (906,639). The revised one is (906,674). The fit combined the horizon with the two rear lawn corners, pavilion tip, clock centre, east cone and Hall flèche, treating earlier world positions as approximate. The station moved from (4.00,−193.00,7.20) to (3.88,−202.43,6.18) m and the lens from 26.50 to 28.49 mm. At the observed side-wall endpoints the direction errors changed from 29 / 2 to 12 / 30 px. The back-wall direction changed from 3 to 5 px. The lower view consequently has a residual lawn skew. Forcing both lawn sides into a single exact rectangular perspective would move the skyline anchors. The 24 visible scale figures each measure 1.75 m in world space. On the near, far and gold figures the observed heights are 46 / 30 / 36 px. The original camera gave 55 / 36 / 43 px and the final scene gives 52 / 33 / 39 px. Their heights were reserved as checks. The front and rear comparisons use figures at corresponding depths, so pose and partial occlusion limit the precision.

## Geometry decisions and outstanding differences

- **Great Hall and court.** The 2.30 m projecting bay has a hipped cap and five recessed window openings. The sill endpoint went from 242.7 to 6.7 px. The nine-arch gallery has a 2.30 m return and its south sill went from 333.4 to 7.1 px. Twin-spire spacing changed from 15.60 to 9.39 m. South tip error fell from 277.3 to 7.7 px, and east ridge error from 144.4 to 1.1 px. The north tip still sits 18.9 px high, the window head misses by 20.1 px at p95, and the east eave endpoint is occluded. The stepped west parapet joins the hollow turret, and the Wisteria gateway has a raised west vault and a separate north–south socket. Its arch outline improved from 146.1 to 21.7 px p95. [West bay](../renders/phase1/comparison/west_bay_detail.jpg) · [Gallery](../renders/phase1/comparison/gallery_detail.jpg) · [Gateway](../renders/phase1/comparison/gateway_detail.jpg)
- **Ascent and crag.** Three laterally offset flights connect the lawn and crest. At native row 700 the two stair edges were x=1057 / 1188 before, and are now exactly at the traced 1070 / 1138. At row 756 the west cheek still projects 18 px left of the plate. The short flight turns behind the hedge. Two measured cliff sections and cutbacks in the foreground grade expose the retaining arcade. Its first crown went from 65.8 to 1.3 px, while the west coping still misses by 39.4 px p95. The left crag break improved from 75.7 to 32.0 px and the talus below the arcade worsened from 7.0 to 11.6 px. The plateau and wooded slopes remain coarse in the orthographic views. [Stair detail](../renders/phase1/comparison/stair_detail.jpg) · [Arcade and crag](../renders/phase1/comparison/rebuilt/ascent.jpg)
- **Skyline.** The main drum was narrowed, the tower shoulders stepped, the skybridge raised and the gallery placed across the tall shaft. The east wing’s cross-gable peak went from 42.4 to 0.3 px. The bridge crown went from 28.8 to 5.7 px. At y=165 the plate opening spans x=1000–1052 and the rebuilt background spans x=1000–1048. At y=220 the lower left shoulder still leaves 19 px too much sky. The retained opening can be inspected at five horizontal and three vertical sections. [Skybridge detail](../renders/phase1/comparison/bridge_detail.jpg) · [Section measurements](../renders/phase1/comparison/rebuilt/opening_sections.json)
- **Held-out features.** The aerial flying-pier edge misses by 12.1 px at the measured row. The north turret crown is only 12 px low at the chosen column, yet its full held-out outline misses by 117.6 px p95. The lower plate’s west lawn string is 36.3 px off and the east spire tip is 7.7 px off. The three bridge floor checks have signed vertical errors of +14, +3 and −2 px. These values remain in the result alongside the fitted features.

**Hidden continuations.** Z01 follows the aerial building proportions through the seam. Z02 sets the crest, and Z03 sets the lower-view skyline. The court turret was moved along its aerial line of sight to expose the connector in the lower view. The hidden terrace continues level behind the garden wall, the stair connects through two level landings, tower shafts continue vertically behind foreground masses, and the socket floors retain the playable datum. Rear elevations, deep roof returns, cropped tower tops and ground concealed by trees remain assumptions. The excluded upper-left rotunda leaves a visible difference in the aerial frame.

[Two views after each major group of changes](../renders/phase1/comparison/iterations.jpg) · [Top ortho](../renders/phase1/ortho_top.png) · [South ortho](../renders/phase1/ortho_south.png) · [Eye-level walkthrough](../renders/phase1/walkthrough_strip.png)

## Automated gates on the saved file

| Check | Measured result |
|---|---|
| Mesh hygiene | 79 mesh objects. Zero scale, nonmanifold-edge and normal errors. All 32 structures present. |
| Walkthrough and stairs | 15 waypoints and 668 samples. Zero ground, cliff, slope, headroom or lateral failures with the 1.80 m tall, 0.34 m radius capsule. |
| Stair geometry | Grand stair 60 risers, max 0.1867 m. Courtyard 18, max 0.1889 m. Lawn steps 7, max 0.1857 m. Minimum tread 0.320 m on each stair. |
| Shells and sockets | 9/9 clear openings into seven reserved interior volumes. All 27 jamb/lintel probes measured 1.600–2.000 m. These samples verify the socket sections. |
| Camera and render lock | Both reference poses, lenses, sensor settings and native render dimensions passed. The player eye is 1.65 m above all 15 stations. |

[Machine-readable reopened-file audit](../renders/phase1/audit_report.json) · [Assembler summary](../renders/phase1/assembler_summary.json)

## Reproduction

For this historical comparison, check out `33c38dd` and run from the repository root with Blender 5.2.1, a C compiler, and a host Python with NumPy and Pillow. The original scene supplied for this audit is versioned as the [baseline fixture](../fixtures/phase1/original_greybox.blend). The generator writes the rebuilt scene and standard QA images. The comparison commands use the preserved original to reproduce both before views.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" --background --factory-startup --python-exit-code 1 --python src/greybox/build_greybox.py -- --samples 8
"$BLENDER" --background build/castle_greybox.blend --python-exit-code 1 --python src/verify/audit_phase1.py
"$BLENDER" --background fixtures/phase1/original_greybox.blend --python-exit-code 1 --python src/verify/capture_phase1.py -- baseline
"$BLENDER" --background fixtures/phase1/original_greybox.blend --python-exit-code 1 --python src/verify/capture_phase1.py -- calibrated
"$BLENDER" --background build/castle_greybox.blend --python-exit-code 1 --python src/verify/capture_phase1.py -- rebuilt
python3 src/verify/plate_grids.py
python3 src/verify/compare_plates.py baseline calibrated rebuilt
python3 src/verify/measure_landmarks.py
python3 src/verify/phase1_report.py
```
