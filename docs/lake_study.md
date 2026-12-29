# Lake, hillside and castle

The goal is a continuous environment from the water to the summit, seen from [lake](../reference/lake.png) and lake higher (`reference/lake-higher.png`). The owner selected [L1 candidate D](#l1--test-hillside-depth) for the near hillside. [L2](#l2--land-and-water) takes the lake beyond the bend towards very distant mountains. Keep the [accepted geometry](current_state.md#accepted-geometry) available for direct comparison and rollback.

The lake session owns terrain, structural placement and support tests in the primary checkout. Check `make sessions` for [building detail work](parallel.md). Test moves on frozen copies of the accepted buildings, leaving their generators and the writers' worktrees alone. Report candidate transforms, changes at joins and affected claims to the integrator. Keep detail experiments out of matched lake comparisons.

## L0 · Survey the unchanged castle

**Complete · 26 December 2026.** Both surveys used the same combined scene (`97437106af3e85d5`), promoted greybox (`357b7a660913caed`) and masterplan (`d16b99d439a60956`). L0 changed no geometry, planting or camera locks. The comparison poses are provisional. The paintings disagree with the model and with one another in places.

### Local evidence

Open both viewers under ignored `build/lake/`. The [registered originals](visual_study.md#lake-view) and the measurements below identify the views even when the local reports are unavailable.

| Directory | Review files | Measurements |
| --- | --- | --- |
| `build/lake/l0/` | `index.html`, `review/comparison.png`, `review/plan.png`, `review/sections.png` | `measure/catalogue.csv` has 53 readings. See `measure/vectors.csv`, `measure/water.json` and `frozen/before/checks.json`. |
| `build/lake/l0_higher/` | `index.html`, `review/comparison.png`, `review/terrain.png` | `measure/register.csv` has 48 repeated picks, 18 additional picks and five unresolved repeats. See `measure/variants.csv`, `measure/pair.csv`, `measure/visibility.json` and `measure/water.csv`. |

Both directories contain `lake-camera.json` with the source hash, full-precision pose, native picks and projection, plus `inspection.json` and `measure/fits.json`. Check `l0_higher/inputs/hashes.json` before reusing the frozen inputs in `l0/frozen/baseline.blend` and `l0/frozen/inputs/castle_greybox.blend`. Keep L1 outputs separate.

### Comparison cameras

| Native frame | Eye X, Y, Z (m) | Bearing east of north / pitch up | Lens | Assumed horizon row | Plan range to Hall S | RMS fit / check |
| --- | --- | --- | --- | --- | --- | --- |
| Low · 7420 × 3392 | −160.675, −146.886, +1.150 | 25.886° / +11.641° | 26 mm | 2800 | 193.9 m | 112 / 356 px |
| Higher · 7196 × 3272 | −271.507, −271.723, +30.000 | 30.212° / −1.586° | 30 mm | 1470 | 359.9 m | 102 / 265 px |

Both use a 36 mm horizontal sensor with zero shift and roll. Eye heights and horizons are assumptions. The low eye sits 1.65 m above a trial water plane at Z −0.5 m. The unconstrained 30 mm summit fit put the higher eye about 120 m below lawn level. Camera height, distance and lens remain coupled.

Each fit used the two Hall pinnacles, two keep corners, both round tower shoulders and the horizontal positions of the two shaft edges at row 450. Seven independent checks covered the Hall lantern, third keep corner, round tip, clock tip and dial, and two eastern tips. A scale and offset fitted per axis to 11 shared summit points missed the western cone by 358 px and the waterfront roof by 519 px in the higher frame. Keep separate grids and inspection poses. The [recipe validator](../src/refinement/run.py) takes lake views as `pose` without a locked `reference` field.

### Ground and circulation

- **Lawn to Hall.** The lawn centre is (1.5, −143.5, 0). WP01 is 3.5 m farther north. The west plaza at WP15 is (−61.5, 20, 64). From WP01 the northward separation is 160 m, the straight plan distance is 172 m and the route covers 317.8 m in plan. Lake sightlines cross both X and Y.
- **Low section.** Along the ray in plan to the south Hall pinnacle, the west terrain edge is 23 m from the eye. The shelf stays near Z 0 until 136 m and the hill reaches +60 m near 175 m.
- **Higher section.** The existing valley rises to +10.6 m where the painting shows water. The campus shelf begins 205 m from the eye and stays nearly flat for about 99 m. The main climb starts near 304 m and reaches +59 m near 340 m.
- **Water sensitivity.** At low pixel (4414, 2886), assumed water levels of 0, −0.5, −1 and −2 m imply horizontal ranges of 76, 108, 141 and 207 m. At higher pixel (4318, 2265) they give 227, 231, 235 and 242 m. The low ray meets dry ground near 75 m. The two rays through the left shore lights miss by about 13 m. These plane intersections leave the shoreline, basin depth and far bank unresolved.
- **Walk and layout.** The frozen assembly passed 825 samples across 27 waypoints, three stair checks, nine sockets and three joins. Seven interior reserves were present. The left upper side flight is about 50 px east in the lawn view while the main stair is within 4 px. The side flight exists in detail only. Pre-existing detail/greybox differences include the south apron limit (Y −173/−168 m), gate roof peak (+35.57/+37.50 m) and main terrain peak (+66.59/+69.80 m).

### Architecture and unresolved identities

| Region | Observations on the unchanged castle | Interpretation to test |
| --- | --- | --- |
| Western turrets S04 and S07 | The broad cone and banded roof tips are 36 px apart horizontally in the low view and 379 px in the higher view. The rear needle projects near S04 but spans only 62 px against a roughly 215 px cornice in the higher view. | The banded turret likely sits well forward of the broad cone. Its precise location and the identity of the larger tower remain open. The square rear peak also intrudes into painted sky. |
| Upper range N04 and waterfront W03 | The garden arcade is hidden in the low projection. In the higher view it is the first surface at (4000, 738) beside the Hall. The far-left waterfront screen has lit lower arches and two hipped caps. | Test the garden arcade against the upper range. Treat the waterfront facade separately. Its curved appearance leaves the plan shape unresolved. |
| Lower east N06–N17 | Two broad lit roofs, a low connecting range and smaller pavilions have no clear counterparts. The watch roof projects 39 px low. The forward gate ridge end falls 9 px left and 76 px high. | The gate and watch are plausible matches. Both model drum centres stay left of the gate ridge centre across 28 higher-camera tests. The painted drums sit to the right of the likely gate. Check the identities, pointed turret and relative placement together. |
| Hall and round tower | Hall pinnacles project 103–110 px below their targets in the low view and 97–111 px below in the higher view. The round shoulders project about 150–160 px high in both. | Test relative heights and overlap as well as horizontal spacing. Retain the approved Hall detailing. |
| Clock and eastern roofs | The clock tip falls 319 px left and 320 px high in the low frame, then 161 px left and 353 px high in the higher frame. The first eastern cone falls right and high in both. | Moving the dial to the midpoint between the two lake rays would shift it 25 px left and 88 px down in the locked lawn view. Check the clock, cone and east spire together before proposing a move. |

If more evidence is needed after comparing the available views, the most useful angle would look along the shore and separate the summit towers while showing the waterline, entrance, drums and a visible lawn edge. Follow [reference intake](visual_study.md#reference-intake) for additional originals. Register a crop only where measurements support a shared grid.

## L1 · Test hillside depth

**Complete · 26 December 2026. The owner selected D for the near hillside only.** Carry its castle-side shore, lower shelves and transition into the existing climb into L2. The trial water level, basin, far bank, planting and mountain distances remain provisional. Keep the accepted buildings in place. No changes were promoted to the [accepted assembly or greybox](current_state.md#which-files-to-open).

### Terrain and water

With buildings and cameras fixed, L1 measured the first break in continuous water from the bottom of each native frame. Errors are mean absolute row differences at seven low and eight higher picks. The accepted valley was dry. Bank ranges are horizontal distances from each eye along its section towards the south Hall pinnacle.

| Trial | Water Z relative to lawn | Low error | Higher error | Bank range, low / higher |
| --- | ---: | ---: | ---: | ---: |
| A · Inset bank | −1.00 m | 35.9 px | 344.8 px | 111.6 / 278.5 m |
| B · Wide shelf | −0.50 m | 62.4 px | 289.4 px | 65.9 / 238.4 m |
| **D · Open channel** | **−0.18 m** | **36.3 px** | **49.4 px** | **60.5 / 252.0 m** |

- **Depth.** A fits the low shore closely but leaves a ridge across the higher view. At a common water level of −0.50 m, higher errors are still 344, 289 and 46 px for A, B and D. Cutting the valley explains most of D's gain. On D, the +10 m crossings lie 147.6 / 311.6 m from the eyes, leaving 87 / 60 m of low ground behind the banks. The +59 m crossings stay at 173.7 / 339.6 m.
- **Elevation.** Of five tested levels on D, the low view favours −0.05 m and the higher favours −1.00 m. Start L2 at −0.18 m for comparison. The low eye then clears the water by 1.33 m. The low right edge misses by +107 px and the higher left bend by +219 px.
- **Planting.** C exposed suspended crowns. D adjusted the valley join, omitted 254 trees near or below water and reseated 210 vertically. A separate legacy canopy layer lost 1,071 pairs and had 723 reseated. Compare the bare pair to isolate terrain. The western join is still sharp.
- **Protected views and walk.** D's structural aerial and Rear B views match the baseline. The lower-left lawn foreground changes depth but loses no sky. Winter A reveals 278 sky pixels on the right flank. B covers 8,067 lawn sky pixels. D's saved checks match the accepted results, including the 825 samples over 27 waypoints, three stairs, nine sockets, three joins and 11 rear routes. Seven interior reserves remain.

### Building tests on D

Each trial started independently from D. All passed the sampled walk. None was selected for L2.

| Trial | Lake finding | Conflict |
| --- | --- | --- |
| W · Western towers | Putting S07 well in front of S04, 132.9 m apart in plan, gives horizontal gaps of 103 / 331 px against 36 / 379 px painted. The order is plausible. | S01 and S02 project within 37 px per axis but disappear behind the low-view hillside. One terrace overlaps the adjacent tower. The broad cone almost hides the rear needle and the additions obscure sky in both rear views. |
| G · Gate and bastions | Rotating the pair 38° clockwise and lowering it 14.2 m puts both drums right of the gate ridge in all 28 higher-camera tests. The accepted pair stays left in all 28. | Visible gate roof area falls 46%. Drum crowns shift 138 and 172 px right on the lawn. The moved drum intersects two trees. Minimum covered clearance on 327 gate probes falls from 3.94 to 3.69 m. Revisit the identity of the painted pair. |
| S · Summit and east | Changing upper heights reduces RMS error across 15 controls from 257 to 209 px low and 196 to 142 px higher. | Both Hall pinnacles leave the aerial frame, the round tip drops 212 px in Winter A and 1,520 lawn sky pixels above row 190 are covered. A separate projection-only fit moves the lawn clock dial 26 px left and 94 px down. |

### L1 evidence

Keep the originals under ignored `build/lake/l1/`. Verify the full hashes in `inputs/hashes.json` (repository-relative inputs) and `measure/artifacts.json` (L1-relative outputs) before copying. The [L0 inputs](#l0--survey-the-unchanged-castle) remain the protected comparison.

| Purpose | Local files under `build/lake/l1/` |
| --- | --- |
| Selected study copies | `D/candidate.blend` (`c77e1c409a83c84d`) and `D/layout.blend` (`fd88358289dc1c68`). See `D/recipe.json`, `D/candidate-edits.json`, `D/layout-edits.json` and `D/after/checks.json`. |
| Visual review | `index.html` includes the planted, bare, structural and layout views. Boards are `review/comparison.png`, `review/sections.png` and `review/placements.png`. |
| Ground | `code/build_trial.py`, `code/land.py` and `code/roots.py` use the [terrain generator](../src/greybox/terrain_and_ascent.py) and accepted grids. See `measure/levels.csv`, `measure/shore.csv`, `measure/D-views.json` and both `measure/D-*-section.csv` profiles. |
| Placement and contacts | Under `measure/`, see `displacements.csv` for ΔX/ΔY/ΔZ and projection errors, `separations.csv`, `order.csv`, `visibility.csv`, `supports.csv`, `contacts.json` and `G-approach.csv`. |

## L2 · Land and water

**The lake is very long and the mountains are very distant.** In the higher original, successive headlands narrow the water on the left and the ridges recede in layers. The low original leaves a long, low opening beside the castle. D closes that opening too soon. Establish the basin and distant silhouettes in daylight before refining the shoreline or adding atmosphere.

After inspecting solids and geometry checks, use [`make lake-review`](render_worker.md#lake-pairs) on a checked L2-format baseline and one or more frozen candidates. Use `ALSO` for additional variants sharing that baseline. The PC renders both L0 views for both sides while the Mac remains available. The retained daylight scripts are local only. Keep them unchanged.

### The bend in the higher view

At native column **860**, D's continuous water ends at row **1985**, against **1766** in the painting. With the L0 higher pose and Z −0.18 m, the two rows imply horizontal water ranges of **386 m** and **672 m** from the eye. The terrain blocks the channel first. Even clearing it would leave D's water mesh ending at Y +155 m, only **429 m** along this bearing. Both the basin and the water surface need extending.

The 672 m estimate describes one visible bend under assumed camera and water heights. The lake can continue behind the headlands. Its total length and the distances to the mountain ranges must be tested independently.

### Working plan

1. **Freeze D and measure.** Use the [refinement workflow](refinement.md) in a new revision under `build/lake/l2/`. Save D and the accepted assembly as separate comparisons. Keep both L0 poses and native grids fixed. Trace shore returns, water gaps, ridge crests and saddles in both originals. Record sensitivity to eye height and water level separately.
2. **Extend the lake.** Compare kilometre-scale courses curving behind overlapping headlands. Keep D's near hillside and accepted buildings fixed. Show where visible water ends and how the basin continues beyond it. Check the whole bank, including the low right edge, alongside the higher left bend.
3. **Separate the mountains.** Test successive foothills and ridges extending several kilometres into the distance. Vary distance and elevation independently. Compare overlap, apparent height and changes between views. Treat distances as hypotheses. Inspect the existing [rear ranges](../src/rear/mountains.py) for conflicts. The [inspection camera](../src/refinement/scene.py) clips at 3,000 m. Check clipping in matched lake tests and keep any range adjustment local to those views. Preserve all locked cameras.
4. **Review the full environment.** Return a scaled plan with lake centreline length, visible water ranges and distances to each ridge, plus sections along the lake and across the castle shore. Compare labelled originals, D and alternatives in matched daylight from both eyes. Check bare and planted views where planting changes, terrain joins, exposed edges, flooded paths, foundations, aerial, lawn, Rear A/B and the lawn-to-Hall walk. Report measurements, inferred distances and remaining misses separately. Stop for owner review before promotion.

## L2–L5 · Build in reviewable passes

| Pass | Whole-view coverage | Review evidence |
| --- | --- | --- |
| L2 · Land and water | Lake extent, basin, far ridges, shore bends, headlands, cliff shelves and rock faces | Plan, waterline sections and daylight silhouettes. Check exposed terrain edges, flooded paths and floating foundations. |
| L3 · Architecture | Left waterfront lights and multi-storey facade, ascending turrets and walls, central openings and terraces, upper castle, right-hand belfry and descending roofs | Matched bare crops and a second angle. Reuse confirmed structures. Keep uncertain masses provisional. Resolve access, supports and joins. |
| L4 · Landscape | Shore rocks, trees, scrub, exposed crag, gaps framing walls and distant woods | Bare and planted pairs, root contacts, views from the water and a 1.65 m approach. |
| L5 · Night | Sky, clouds, atmospheric depth, lit windows, paths, pools of light, ripples and reflections | Matched daylight and night views from the same geometry. Check light sources against their reflections. Keep lake lighting and cameras study-local to preserve the [base audit](../src/verify/audit_phase1.py). |

For each structural change, share dimensions between lightweight and detailed candidates. Check the walk from lawn to Hall, landings, headroom, sockets, interior reserves, rear routes and protected silhouettes. Review labelled reference, before and after crops under the [render rules](../AGENTS.md#match-render-quality-to-the-decision). Log measured changes separately from inferred depth. Visual acceptance, greybox promotion, Gate 2 and publication remain separate decisions.
