# Rear camera and building identities · Pass 1

**Use A for the first footprint tests and keep B beside it.** A preserves the bell's apparent scale and gives the closer independent shaft width. It misses the shaft axis by 204 px. B gives the best fit when both tower axes must agree, but enlarges both towers and puts more masonry in the sky to the right. Neither recovers a unique camera or an absolute rear plan. Both expose the same problem with the high gallery. The saved arcade is too low even if its hidden depth changes.

[Annotated A](../renders/rear/A.jpg) · [Annotated B](../renders/rear/B.jpg) · [Landmark comparisons](../renders/rear/details.jpg) · [Plan](../renders/rear/plan.png) · [Sections](../renders/rear/sections.png) · [Garden eye level](../renders/rear/eye.png) · [Pass 2 brief](rear_study.md#2--compare-layouts-in-plain-masses)

![Winter picks and depth-tested edges from both cameras at matched scales](../renders/rear/details.jpg)

## What the two cameras assume

[Winter](../reference/rear-winter.png) controls the entire 6356 × 3256 frame. All rear pixels here are native, from the top left. [Spring](../reference/rear-generated-spring.png) helps distinguish roofs, rock and growth. It is the same view. Its traceried gallery bays and foreground lancet supply no independent constraints. The [picks and their reading errors](../specs/rear/winter.json) stay outside the original two-camera helper.

| Frozen study camera | Origin XYZ in m | Back bearing | Down | Lens | Horizontal field | Distance to bell ledge |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A · local scale | 180.027, 270.267, 97.257 | 42° | 8.5° | 28 mm | 65.47° | 279.24 m |
| B · fixed spacing | 125.793, 229.162, 102.938 | 32° | 8.5° | 31 mm | 60.28° | 221.70 m |

Back bearing is the reverse optical axis east of +Y. Both look southwest. The off-centre bell sees the camera at 24.3° and 15.9° east of north respectively. Assumptions are a centred pinhole, horizontal 36 mm sensor, square pixels, no lens shift, distortion or roll. Lens values specify the field of view. They do not identify a physical camera. [Exact poses](../specs/rear/cameras.json) are fixed for subsequent tests.

### Independent perspective evidence

- The bell centre moves right 21.5 px from v455 to 880. The clean shaft centre moves about 4 px from v10 to 185. The left lantern leans right and the far needle left. A free vertical vanishing point fit gives (3571,40871). Leaving out the distant needle gives (2960,28329). The implied horizontal tilt changes sign (+0.57° to −0.47°), so keep roll zero.
- At x2325 the four bright courses lie at v229,408,587,747. At x2465 they drop by 15,11,7,3 px. Extrapolating the difference linearly to zero suggests a horizon near v883. This assumes the same two facets on successive levels. Relief, taper and painted drift make the extrapolation weak. The almost level bell ledges support a nearby horizon. A predicts v889, B v810.
- The bell lip runs from x1448 to 1708. The body at v755 runs from 1463 to 1698 with a corner near 1540 ±12, leaving about one third for the east face. The open chamber over a circular feature favours the clock. The saved north face has a stone disc, while the south has the detailed dial. Winter shows a pointed cap where the saved tower ends flat.
- The [lawn painting](../reference/below.png) supplies a separate check. The shaft width scales by 346/93 ≈ 3.72. Two comparable band intervals scale by 179/49 and 160/42, and the clock interval by 133/36. All are close to 3.7. This supports the identities even though the saved shaft courses disagree. On a representative south face at Y 20.5, Z 120, 106 and 92 project to lawn rows 23, 98 and 174. Painted bands near x1098 include rows 70, 119 and 161. Check spacing before using any one course to set tower height.

### Search and limits

The [sweep](../src/rear/calibrate.py) tests 16–140 mm at 1 mm steps and pitch 1–25° at 0.25° steps. For each lens it keeps the best pitch from vertical drift and horizon alone. It then tests bearings −60° through 110° at 1° steps. The bell ledge centre (65,16,107) is tied to (1578,703). Its translation varies with optical depth, sampled as focal pixels divided by depth from 10 to 42 px/m in 0.1 steps. Only poses showing the expected east and north faces in order qualify for the clock fit.

A scores the projected 10.4 m square lip, corner fraction, 7.1 m drop and shaft centre at v100. B solves the depth required by x2302 exactly and scores the other terms. The cropped shaft has no assigned top. Both include the perspective cost. The squared residual scales are 20 px, 0.05, 10 px, 85 px for A's soft centre, 120 px for the horizon and 3–7 px for vertical drift. These are judgement calls about model error. The 85 px allowance is about a quarter shaft width. Narrowing it would trade bell scale for axis agreement. Within four cost units of each conditional minimum the best lens profiles span 23–34 mm for A and 26–37 mm for B. These ranges describe sensitivity to the chosen cost. They have no statistical confidence level.

The bell anchor and B's shaft centre are imposed. **Width, empty sky, middle roof and gallery ridge were reserved for testing.** The shaft bands help estimate convergence, but no model course heights were fitted. Both native overlays use the existing triangle depth test with evaluated meshes, omitting vegetation, individual slates and the air volume. They include both terrain meshes and roof decks. Shaded images use normals and depth for legibility. No colour metric enters the fit.

| Test | Winter | A | B |
| --- | ---: | ---: | ---: |
| Bell ledge interval, near face | 133 | 138 | 191 |
| Bell trim span, rows 685–724 | ≈260 | 282 | 361 |
| Shaft axis x at row 100 | 2302 | 2098 | 2302 fixed |
| **Visible shaft at row 100** | **2129–2475, ≈346 wide** | 1940–2252, 313 wide | 2072–2527, 456 wide |
| Consecutive shaft band intervals | 179,179,160 | ≈267,263,259 | ≈375,367,360 |
| Sky occupied by structure in [2550,40,3390,390) | 0% | 4.25% | 16.69% |
| Sky occupied in [2640,390,2960,640) | 0% | 7.38% | 46.76% |
| Sky occupied between bell and shaft in [1730,130,2040,606) | 0% | 31.74% | 1.73% |
| Visible bridge span at row 710 | No identifiable span | 2282–2408 | 2547–2739 |

Raster spans count occupied extent inclusively. Painted widths are differences between approximate edges. The model intervals use axis heights Z 134, 120, 106 and 92, so they test cadence rather than individual trim edges. The tip of the round tower projects to (2576,108) or (3007,−147). A also exposes the tall tower's crown at v16. The bridge crosses the painted shaft in A. In B it crosses a smaller turret and open air. The unambiguous sky samples are stronger evidence than the absence of a recognisable bridge alone.

**Why the spacing matters.** The saved axes are 28.00 m apart. In A the winter shaft ray misses its axis in plan by 10.75 m. Intersecting that ray with the lawn centre pick (1097,100) gives XY (43.14,53.58) in A and (38.95,26.24) in B, compared with the saved (39.70,28). Shifting the lawn pick ±5 px gives Y 51.51–55.69 or 23.04–29.54 respectively. That disagreement is too large to treat the crossing as a move instruction.

**Other fits.** [Half-resolution depth tests](../src/rear/challenges.py) with new translations and the same axis constraints give approximate native widths. At 75° and 90° with A's lens and pitch the tall core spans about 536 and 652 px. At 90° the bridge disappears but the clock body spans about 592 px. Reprofiling 70 mm at 25° and 4.25° down gives about 452 px of shaft and a second tower at the top. At A's orientation, reassigning the shaft to the round tower, or the bell to the East Spire, leaves neither grand tower reaching row 100. The round tower also tapers to a cone. These tests weaken those identifications without ruling out an unknown third building.

## Which parts can be reused?

“New” means a visible mass missing from this study. It says nothing about an independent building, its function or its hidden footprint.

| Winter group | Working identity | Evidence to carry forward |
| --- | --- | --- |
| Bell and banded shaft | Likely existing clock and tall grand tower | Reuse as working anchors. Resolve the cap and course spacing separately from footprint. Existing round tower and bridge remain unexplained. Keep the small dome beside the shaft unresolved. |
| Left lantern, two cones, road and gabled front | Unresolved eastern return with additional visible forms | The saved east spire tip projects to (408,461) or (−135,395), far from (1346,595). The cone reaches (1152,655) or (943,647), much higher than the pair near v910. In both views the spire lies left of the cone. It cannot be the lantern with that cone among the two smaller turrets to its left. No proven road destination. |
| Seven-bay roof in front of shaft | New visible front, parent range uncertain | The snow lip at (2190,1202) hits the tall tower in both views. The existing arched wing ends visibly at x1965 or 2095. Its seven bays lie behind the shaft. No visible NW wing pixels survive the nearer arcade. The skylit corridor appears at x2883–3043 or 3433–3568. |
| Middle spire and staggered roofs | Unresolved | Hall roof and belfry fragments start around v865 or 894, hundreds of pixels below (3087,566). The Hall is partly hidden. Neither this spire nor the large left window identifies it. |
| Upper lantern, cone, distant peak, right block and needle | New visible skyline, connections uncertain | All four tips hit sky in both tests. The existing keep appears around x2675–2954 or 3130–3536, far left of the right block. Do not move it on resemblance alone. |
| High gallery | Possible related return, unchanged reverse rejected | See the plane test below. Retain the open garden arches and both upper rows. |
| Foreground drum, chimney gable, short wall and turret cluster | New enclosure front | At the drum and gable, A sees the slab and B sees the tower and bridge base. Both lack the nearer stepped outline. Leave daylight behind the wall. |
| Right descent and retaining bends | New visible shelves, route uncertain | Separate the steep flight near x3920 from the lower paths and exposed wall ends. Nothing establishes a link to the lawn switchback. |

## Can the gallery be the other side of the arcade?

**The rhythm is plausible. The current section fails.** The [garden side](../renders/rear/eye.png) seen 1.65 m above paving at (−40,70,65.4) has two upper rows and arches with a recessed wall behind. Its [four aerial crowns](visual_study.md#measured-placement) still project to (279,462), (516,462), (308,694), (541,694). The evaluated outer back is blind. Its 20 vertices on local Y 6.35 fall only at stations −2.65 and 44. The 5.25 m passage and 1.10 m backing are inferred.

The projecting lantern cuts off the left of the winter ridge. The block cuts off the right. **Only (4136,673)–(4450,665) is measurable**, rising 8 ±6 px to the right. Neither building end is visible. The paler strip behind the cone has different bands. Joining it continuously across the lantern would assume the conclusion.

| On the saved back plane | A | B |
| --- | --- | --- |
| Ridge ends at Z 93.49 | (3042,963)–(3950,966) | (3570,1084)–(4965,1114) |
| Projected row levels, transposing Z 83.37 and 79.32 from the front | v1159–1171 and 1237–1253 | v1372–1433 and 1486–1560 |
| Local stations hit by the visible ridge | −11.31 to −26.10, beyond end | 24.26 to 13.94, within span |
| Implied Z at (4250,670) | 107.74 m, +14.25 m | 107.48 m, +13.99 m |
| Implied Z at (4250,777) and (4250,874) | 102.64 and 97.99 m | 104.01 and 100.85 m |
| Projected pitch of a representative 2.95 m bay there | 62 px | 88 px |

A ends 186 px short of even the visible start. B overlaps the lantern horizontally, yet the ridge at x4250 is about 428 px low. In both views the winter ridge is above the horizon while the present roof is below camera height. Even shifting the assumed plane ±10 m normal to the wall leaves the implied ridge between Z 107.23 and 108.16. A's estimates extrapolate the plane beyond the building. These heights are conditional on the bell anchor.

Five pier picks suggest ≈62 px spacing. If the v777 and 874 bands are sills, the winter ridge sits 2.10 row intervals above the lower one, against 3.50 in the current section. A different band at v800 complicates identification. A uniform lift would still miss the rows. A simple veneer cannot solve this.

As a cross-check, intersect the rays through the cone, lantern, needle and ridge with the same extended plane. Both ridge samples lie above the aerial crop and behind existing lawn structures. The lantern tip falls behind the keep in A and the round tower in B. The cone in A would break lawn sky near (878,170). In B it is behind the round tower. A projecting lantern should stand forward of that plane. These are single-point visibility tests, never clearance for a whole volume.

## Ground and next decision

[Plan with cut lines](../renders/rear/plan.png) · [Two sections at equal scale](../renders/rear/sections.png)

- At X −13.75 the NW wing ends at Y 84.60. The plinth spans Y 101.50–112.26 and passes the cliff limit at 105. At Y112 it reaches Z −9, four metres into the valley, with 69 m from valley surface to floor. Across the **nearest** rotated boundaries at Z65.65 the gap is 8.96 m. Cliff levels along it are 64.00, 62.95 and 55.22 m.
- At X 39.70 the slab underside is Z58. Rock drops away at Y53.15, leaving 12.85 m of slab beyond contact and 27.84 m of air at Y66. The two saved scenes agree on the sampled terrain and slab levels. A blank area of plan cannot be assumed to provide ground.

**Pass 2** should first retain the footprints and mark the daylight and support conflicts, then compare a taller connected return with a distinct range behind the measured face. Test the projecting lantern separately. Require the four garden crowns, garden eye view, lawn cone clearance and open bridge in every variant. Only then compare one connected tower placement at a time along lawn sightlines. Preserve the round tower, span and tall tower as a group. Check the existing 14 m course spacing as a separate proportion problem. No placement has been approved.

## Reproduce

After [building the full study](../README.md#rebuild-the-study), run `make rear`. This opens both saved files, rebuilds the search, checks it against the frozen poses and writes only to ignored build locations. Use `build/study/rear/index.html` locally for the winter slider and native-size inspection. The same folder contains `rear.blend` with CAM_REAR_A active and CAM_REAR_B available, optional winter camera backgrounds, A/B clay and edge PNGs, masks, per-object visibility JSON, search profiles, section probes and review sheets. The six selected sheets in `renders/rear/` are the Pass 1 baseline. The regular gallery is unchanged.

Blender 5.3.1 reopened the copy and agreed with ten host projections to 0.01 px. The original camera matrices and lenses matched. The copy passed mesh, camera, packed image, 27 waypoint, 825 sample, three stair, nine socket, seven volume, west approach and exterior join checks. Both input blends stayed unchanged. Gate 2 remains open.
