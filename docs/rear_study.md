# Rear exterior study · plan for Gate 2

## Woodland and approaches · 17 December

[Compare the planting with the material study](../renders/rear/landscape/index.html). Use Rear A for the slopes, Rear B for the enclosure and the three 1.65 m views for the road and stairs. The rear plates use half the native dimensions with the original framing. The Hall and lawn retain their native resolutions.

The [new planting](../src/rear/landscape.py) follows the broken canopy and exposed rock of [the lawn painting](../reference/below.png). Winter locates the ravine, ledges and approaches. The generated spring image suggests groups of trees in the hollows, with no independent depth evidence. The positions and species are inferred. The clumps use the original packed sprays and bark, with yews among broadleaf crowns, shorter shoots on ledges and [tussocks and daisies](../src/rear/verges.py) along the paving. Ivy follows the stepped plinth of the blind gable beside the approach.

Run `make rear-landscape` from the saved material copy. It writes `build/study/rear_landscape/landscape.blend` and a separate review. The collection **Study • Rear planting** contains the entire addition. Reopening verifies the original geometry and cameras against the material copy, ray checks all 205 tree roots and repeats the rear foundation, door and walk probes. The [report](../renders/rear/landscape/report.json) includes 1,929 clearance samples over nine strips. No new stems or leaves intersected the architecture outside the intentional climbing ivy. The route, terrain, planting on the original campus and both earlier rear reviews remain in place.

## Rear materials · 17 December

[Open the textured review](../renders/rear/textured/index.html) or [keep comparing the clay revision](../renders/rear/revision/index.html). Start with the frozen rear A and B views. The Hall and lawn sliders compare the original textured campus with the combined scene under the same study lights. The approach, lantern stair, enclosure walk and lower flight use 1.65 m eye heights. Gate 2, GardenArcade placement and rear camera choice remain open.

The [material pass](../src/rear/finish.py) starts from the saved revision. It rebuilds the named part lists in memory and checks each vertex, face and original material against its place in the merged meshes. It changes the finish on 7,690 solids across 72 meshes, including the provisional bell cap. The [assignment report](../renders/rear/textured/coverage.json) gives face counts by mesh. Names beginning with `MAT_Greybox` refer to the original campus materials with the study shaders already installed.

The Hall and lawn paintings control the colour and exposure. Winter and its lantern crop distinguish roof, masonry, openings and fittings. The new walls use the existing 21 beds per 6 m, the dressings use 13 per 5.4 m and the flags use 13 per 7.8 m. Tower sides follow the perimeter with one closing joint. The garden addition shares the existing gallery’s patina. The rock shader uses slope to separate exposed beds from green ledges. The short return’s timber gate, glazing behind the lights and bronze fittings are inferred.

The roof shader uses the packed slate swatch with a 300 mm mean width and 189 mm gauge along the slope. Relief and shading represent the lap so the roof outlines remain fixed. The earlier campus retains its individual slates. Existing blind recesses and shallow window backs remain closed, and the rear slopes have no added planting.

Run `make rear-finish` from the saved revision, or run `make rear-build` first if needed. The copy lives at `build/study/rear_finish/rear_finish.blend`. After reopening, geometry and camera fingerprints matched. The audit checked 37,278 mapped faces, including 411 slate pitches and 5,128 vertical masonry faces. All 44 foundation groups, nine rear walk strips and door probes matched the revision. Use `make rear-finish-render REAR_VIEWS="stair road"` to repeat selected views. Keep one Metal queue active. Only `make rear-finish-review` publishes the textured plates.

## Geometry history

**Lower terraces · 16 December.** [Compare the terraces](../renders/rear/revision/index.html) against the enhanced winter crop or choose “Before terrace changes” for the preceding daylight render. Inspect the [new wall line](../renders/rear/revision/terraces.jpg), [stair at eye level](../renders/rear/revision/lantern_stair.jpg) and [terraces from above](../renders/rear/revision/terrace_plan.jpg).

The [crop picks](../specs/rear/lantern_steps.json) locate the stair, corner ribs and changes of level. In the enhanced crop the stair centre now swings from x 228 at the top to 144 at the turn and 185 at the bottom. Two flights of 21 rises drop 7.56 m over a bank with a 2.91 m intermediate landing. The western wall stands back from a low shelf. Three buttresses follow the projecting bend and smaller retaining walls step down into the rock where the earlier model had a tall arcade. A second stair descends beside the eastern parapet.

The exact depth of the bend, ground behind the walls and tread counts are inferred. The bottom landing ends higher in the image than the last stair pick, and the separate lower descent starts 7.54 m below it. No route across that gap is established. The lighting and camera match the previous pass. Trees, snow and textures remain outside this geometry study.

**Lantern detail review · 16 December.** [Compare the enhanced crop and the earlier model](../renders/rear/revision/index.html) or inspect the [full-resolution geometry](../renders/rear/revision/lantern.jpg). Select “Lantern” in the viewer and choose “Before detailing” to see the prior daylight render, which was rendered at half resolution. Both use the same camera.

[The enhanced image](../reference/enhanced_crops/enhanced-winter-lantern-high.png) controls the observed details of the projecting chamber, window rhythm, east keep, spire and surrounding retaining walls. [Crop measurements](../specs/rear/lantern.json) map its pixels to rear winter. A fit across 140 patches gave a median residual of 1.51 winter pixels and a 95th percentile of 2.98. The grid remains in crop coordinates. The enhanced version suggests detail in indistinct parts of the original. The scroll profile, small turrets, parapet returns and window recesses are interpretations.

HighRange now has one tall opening beneath each upper bay. The lantern balcony projects on seven consoles, with an open crown and three gabled lights. The eastern keep has a separate domed turret, flues and offsets. The work also adjusts the stepped walls and trims rock near their foot. The existing GardenArcade, its rear addition, the cone, the far peak and both rear camera poses remain unchanged. The camera and depth question remains open.

**Winter massing revision · 16 December.** [See the two connections](../renders/rear/revision/links.png) or [open the comparison](../renders/rear/revision/index.html) or see the [matched plan](../renders/rear/revision/plan.png), [building crops](../renders/rear/revision/details.jpg) and [daylight view](../renders/rear/revision/daylight.jpg). Gate 2 remains open. The clay viewer remains the placement and support review.

The plan looks along A, with distance increasing up the page. These depths are inferred. Both camera poses, focal lengths and crops stayed fixed.

| Tower axis | Pass 5 depth | Revised depth | Behind lantern |
| --- | ---: | ---: | ---: |
| Lantern | 220.36 m | 220.36 m | 0 m |
| Cone | 233.36 m | 240.80 m | 20.44 m |
| Far peak | 229.95 m | 255.30 m | 34.94 m |

HighRange now runs from RightBlock to the flank of the lantern. Its end moves from U +11.90 to −7.05 m in the GardenArcade frame. At winter x 4250 the ridge and upper courses project to rows 670.0, 776.4 and 874.4 against 670, 777 and 874.

The other roof is a proposed rear extension of the existing GardenArcade. Its garden elevation stays in place. The far peak rises over the pier at U 4.45 m and the return at the opposite end of the extension meets the cone. Their tips still match winter (3831, 189) and (3541, 370). Compared with the preceding revision, the peak moved 7 m back and the cone 2.5 m forward. The depth difference grew from 5 to 14.5 m. A deeper freestanding shaft in the garden obscured the aerial arches. The five wall contacts are checked below the roofline. The extension and upper tower support are inferred, and the new shells have no interior connection yet.

The middle roofs now reach from approximately 203 to 261 m in depth. Their cross-gables project towards the foreground, with the seven-bay face held in place. The taller rear roof stops short of the lawn bridge opening.

The foreground house and four-turret bastion turn 24° in plan. The second turret pair stands 8.77 m behind the first. The long eave rises about 61 winter pixels to the right, where it used to run level. The recess under the bastion remains blind. The [ground picks](../specs/rear/relief.json) guide separate spurs under the road and drum, the cleft between them, the open slope and the stepped right flank. The lower stair still has no confirmed link to the upper landing.

The follow-up pass deepens the ravine by up to 6.03 m on the ground mesh (S −41.08, D 149.86). Smaller inclined beds now follow both sides. The stair foot has a pair of short returns, and the hillside parapet folds around the three piers at winter (4520, 1450). The transverse ridge continues inside the long roof, and the near turrets finish 0.51 m below the far pair. The paired gable lights and hidden roof intersections are inferred. The outside eye is 1.65 m above the new rock surface at Z 53.46 m.

The [reopened scene checks](../renders/rear/revision/measurements.json) cover 44 foundation groups, nine rear walk strips and the original lawn-to-Hall route. The four aerial crowns and 1,850 protected bridge pixels survive. Across the full lawn plate the rear additions occupy 1,592 former sky pixels, down from 1,749 in the first revision and up from 1,532 in Pass 5. The existing east wing at the left edge, tall shaft and exposed bridge still disagree with winter. Some rock faces remain angular. A trial projection moving the east spire tip 10% towards the lawn camera held its lawn pixel but shifted its winter u from 411 to just 575. This would displace it about 25 m horizontally and still leave it well left of the winter buildings. The wing and its connection remain in place. The matched daylight renders use temporary flat colours and identical lighting.

Run `make rear-revision` with the existing Pass 5 files. In a clean checkout first build the study, then run `make rear-layout` and `make rear-pass5` for the comparison inputs. Open `build/study/pass5/revision/pass5.blend` for the new geometry. The greybox, full study and previous rear viewer retain their original layouts.

## Earlier passes

[Open Pass 5 comparison viewer](../renders/rear/pass5/index.html) and read [the Pass 5 review & Pass 6 handoff](rear_pass5.md). Earlier phases: [Pass 4 viewer](../renders/rear/pass4/index.html) ([review](rear_pass4.md)), [Pass 3 viewer](../renders/rear/pass3/index.html) ([review](rear_pass3.md)), [Pass 2 layout viewer](../renders/rear/layout/index.html) ([recommendation](rear_pass2.md)) and [Pass 1 camera findings](rear_pass1.md) retain [A](../renders/rear/A.jpg) as the working rear view and [B](../renders/rear/B.jpg) as a depth check. Keep both [poses](../specs/rear/cameras.json) fixed. The four earlier 70 mm angles below are historical tests.

[Measured landmarks](../renders/rear/details.jpg) · [Plan](../renders/rear/plan.png) · [Terrain sections](../renders/rear/sections.png) · [From the garden](../renders/rear/eye.png)

[Winter original](../reference/rear-winter.png) · [Generated spring](../reference/rear-generated-spring.png) · [Current review](visual_study.md) · [Layout from above](../renders/phase1/ortho_top.png) · [Layout from the south](../renders/phase1/ortho_south.png)

Run `make rear-layout` with the saved second study to reproduce the baseline and all three alternatives. Layout A leaves the high range 11.65 m behind the garden arcade. B tests a connected return and shorter foundations. C also pivots the tower group. Only the isolated copies change. Gate 2 still needs owner approval.

## What to repeat from the two studies

The [first study](../renders/study/previous/manifest.json) built the exterior in seven independently previewable layers on a copy of the greybox. Comparing whole frames exposed missing surroundings. Walking in from the plaza exposed a wall that a test starting at the Hall socket missed. Use the same three scales here, from skyline to junction to eye level.

The [second study](visual_study.md#measured-placement) remeasured visible edges before adding detail. The mean miss at four arcade crowns fell from about 91 to 12 aerial pixels. The east range eave moved from v=198.4 to 169.4 against 168 on the lawn plate. Yet the aerial RGB difference increased slightly. Judge placement by edges, openings and occlusion. Judge lighting and planting separately, especially across seasons.

Keep the first archive intact and use the second study at `33327e0` as the before state. Preserve its [measurements](../renders/study/metrics.json), gallery and camera frames before publishing a successor. Gate 2 remains open.

## What the rear images establish

Winter controls visible rear silhouettes, overlap order and exposed ground. Spring comes from the same view and supplies no independent depth. It turns the dark bays below the high gallery into large traceried windows and gives the foreground gable a central lancet where winter shows dark marks and growth. Leave the opening types undecided. Use spring to suggest slate, masonry and planting only where winter supports the form.

[Above](../reference/above.png) still controls the Hall and courts, including the [garden detail](../reference/enhanced_crops/garden-above-crop.png). [Below](../reference/below.png) controls the climb and eastern skyline. Keep both cameras, lenses and crops fixed. “Left” and “right” below describe the winter picture. World directions and building identities remain hypotheses.

### First picks and ownership

Approximate native winter pixels from the top left. These are landmarks for inspection. Recheck the exact edges and mark uncertainty on the labelled grids before fitting. An overlap constrains which surface is in front even when neither depth is known.

| Group | Visible evidence in winter | First decision and owner |
| --- | --- | --- |
| Bell and cropped shaft | Bell roof tip near (1555,210), ledge from (1448,710) to (1709,711). Shaft cuts the top edge at x≈2126–2474. Bands near v=230, 405, 590 and 755. | `skyline.py` tests the clock and tall tower identities, their widths and the missing bridge. Keep the top of the shaft unconstrained. The present clock has a flat crown. |
| Left approach | Small roof tips near (1150,910) and (1240,910), taller lantern near (1346,595), road disappearing between them around (1200,1460). Stepped gable and tall window just to the right. | Test the east wing and its turrets in reverse before adding another range. `skyline.py` owns existing ends, `ascent.py` owns the road. Keep its hidden destination open. |
| Middle roofs | Long roof from x≈1950 to 2480 at v≈1048, eave near 1222. Staggered gables and a slim tower at (3087,566). | `court.py` tests separate ridges and cross-gables against the NW wing and corridor. `hall.py` checks for the existing Hall in projection. A tall window alone cannot identify it. |
| Upper right | Cone (3541,370), more distant peak (3831,189), projecting lantern (3991,22), gallery ridge (4136,671)–(4451,667), crenellated block and needle (4988,94). | `range.py` tests the gallery behind the lantern. `court.py` checks the block against the keep. Preserve the roof gaps and the two visible upper rows. Test a separate range only if the shared one fails. |
| Foreground enclosure | Broad corbelled drum near (2231,1668), stepped gable below a chimney near (2688,1599), short wall, roofed projection and clustered smaller turrets around x=3075–3450. | A new study layer can own this group if unmatched. Fit the wall **in front of** the lower roofs and keep daylight between the groups. The function, hidden perimeter and access remain unknown. |
| Right slope | Steps near x=3920, v≈1640–1930, small openings to their right, retaining wall bends near (4364,1465) and (4977,1523), lower paths beyond. | `ascent.py` tests stepped shelves against rock. Trace visible flights separately. Avoid assuming a connection to the lawn switchback or a continuous enclosing wall. |

## What the existing geometry predicts

I reopened the tracked greybox and the generated second study in Blender 5.3.1. Two issues warrant early tests.

**The skyline does not identify a unique camera.** Four provisional projections of the saved architecture used a 70 mm lens, 36 mm horizontal sensor, 6° downward pitch, no roll and the full winter frame. For each bearing, solve camera translation so the clock axis at (65,16,107) projects to (1578,710) and the tall axis at (39.7,28,106) projects to x=2295. Those three scalar constraints are assumed. They cannot count as independent successes.

| Horizontal bearing from target to camera, east of north | Camera XYZ in metres | What happens with the existing buildings |
| --- | --- | --- |
| 0° | (10.43, 438.49, 119.92) | The bridge at (2756,710) and spire at (3276,280) occupy winter sky. |
| 35° | (290.85, 447.28, 121.77) | The spire still cuts sky near (2950,280). The shaft spans about 436 px at v=100. |
| 75° | (381.76, 146.30, 117.39) | The span largely disappears. The east wing crosses the bell tower and the two large towers overlap. |
| 85° | (335.27, 75.23, 115.39) | The bridge and round tower hide behind the shaft. The shaft now spans about 718 px at v=100. |

Winter spans about **345 px** at v=100. Widths are approximate outer silhouettes from a half-resolution depth test expressed in winter pixels. These trials omit planting and individual slates. They show why hiding the bridge alone is a poor fit. They do not establish that either tower should move.

**The garden arcade has an exposed back.** Its garden face is well measured. Its [5.25 m gallery depth and returns](../src/study/range.py) are inferred. The study mesh spans X −22.78…12.51, Y 68.62…114.23 and reaches Z −9 m. The main cliff ends at Y 105. The [NW wing](../src/greybox/campus_massing.py) spans Y 56.53…84.60 and the garden reaches Y 89. These are world bounds, so check actual rotated edges before claiming an intersection.

At X 40, downward rays against `TER_MainCliffCampus` alone give Z 63.95, 33.18 and 10.90 m at Y 44, 65 and 75. At X −21 the same samples are all about 64 m. Test stepped rock and foundations in section before assuming that the open area on plan is buildable. Check the [plateau slabs](../src/greybox/campus_massing.py), [main cliff and distant valley](../src/greybox/terrain_and_ascent.py) separately at every proposed join.

## Proposed passes

### 1 · Find the rear camera without moving a building (complete)

Save the unchanged rear projection, a top plan and two sections through the arcade and tower line under `build/study/`. Build a study-only rear camera and depth-tested comparison at 6356 × 3256. Sweep azimuth, elevation, distance and focal length, including oblique and long-lens views. Check vertical convergence, bell faces and band spacing. Test alternate tower identities. Hold out the shaft width, the space beside it and at least one independent roof group. Compare the visible silhouettes and gaps against winter with the vegetation off.

**Show the two best candidates** with labelled misses, including anything that should be hidden. Freeze one working camera before testing geometry. If neither explains the overlaps, keep both to see which conclusions survive a change of view and defer absolute depth. Keep rear picks local. The current [camera helper](../src/verify/plate_camera.py) only knows above and below.

### 2 · Compare layouts in plain masses

Completed in the [layout comparison](rear_pass2.md). The original test brief follows.

Start with the [Pass 1 classification](rear_pass1.md#which-parts-can-be-reused) and the object bounds in `build/study/rear/A.json` and `B.json`. Check the 8.96 m gap from NW wing to arcade and 27.84 m of air below the slab edge at X 39.70. On the extended back plane the winter ridge would sit near Z 107.5 m, about 14 m above the existing roof. A depth change alone cannot resolve it. A's cone ray would break lawn sky near (878,170). Check that before committing to a height. Treat the 204 px shaft offset in A and the 110 px excess width in B as competing constraints. Neither is an instruction to move the tower.

For each variant project every building and mark **same building**, **new visible mass** or **unresolved**. Test a common gallery by projecting its ends, upper floor levels, roof direction and overlap with the lantern. Look back through the arches from the garden. Test three alternatives in order using the same cameras and simple closed volumes.

1. **Keep all existing footprints.** Add only unmatched visible masses and plausible ground. Record impossible contacts and unwanted silhouettes.
2. **Rework hidden depth.** Keep measured faces fixed. Try the gallery back and returns, NW wing depth, eastern roof returns and supporting rock. Test a distinct upper range if the gallery cannot reach both ends.
3. **Challenge a placement.** If a conflict survives the camera tests, vary one connected group at a time. For example, move the bell and gallery along the lawn sightline, then recheck their widths, bases, socket and neighbours. Treat the round tower, bridge and tall tower as a connected span. Revisit the Hall only with independent evidence in the aerial and rear views.

**Compare a dimensioned plan, sections and three overlays.** For each proposed move record the XYZ and rotation change, the edges used to fit it and the before/after misses on independent checks in each view. Keep errors in each plate's own pixels. Prefer the smallest change that resolves a winter conflict and keeps both original views and the walk intact. Reject a fix that plugs the lawn bridge opening, loses an aerial crown or relies on foliage. Record any irreconcilable trade-off for the owner. Keep alternatives reversible in the study.

### 3 · Build the high range and its support (complete)

Completed in [the Pass 3 review](rear_pass3.md) (`make rear-pass3`). Approved Alternative A's detached high range (11.65 m behind the garden arcade, refined 2.70 m bay pitch), cardinal projecting lantern (2.17 m upper landing clearance), grounded secondary peak, flanking cone, five-bay stepped right-hand block, lower crag outshot and flared terminal needle are built as architectural shells and verified with Alternative B's foundation and plateau cuts (eastern slab Y 52 m, garden arcade footing Z 56 m) and sculpted crags. Gate 2 remains open; the authoritative greybox is untouched.

### 4 · Build the left approach and middle roofs (complete)

Completed in [the Pass 4 review](rear_pass4.md) (`make rear-pass4`). Built the curved stone-parapet approach road (`4.0–5.8 m`, max grade `14.8%`), twin conical turrets (`WestCone`, `InnerCone`) tied into the blind northern shoulder of `STR_EastGothicWing` via `EastWingReturn`, pinned 3-story octagonal `LeftLantern`, crow-stepped `LeftGable` and `LeftShoulder`, seven-bay `3.40 m` `Middle` frontage, 3-dormer `BackRoof`, `Step`, crow-stepped `Cross`, four-lucarne `MiddleSpire`, `EndGable` and `RightLink` into `HighCone` while keeping Pass 3 fixed, all 1,850 bridge sky pixels and 0 upper sky loss in `below.png`, all 4 aerial arcade crowns identical, and Pass 2 foreground enclosure/lower descent isolated for Pass 5.

### 5 · Bring the foreground down the hill (complete)

Completed in [the Pass 5 review](rear_pass5.md) (`make rear-pass5`). Built the foreground lower enclosure (`Drum` + side bastion, sloped 7-merlon `FrontWall` & raking terrace, twin-arch hipped `Projection`, 8-step `ChimneyGable` & peak stack, extended 4-stack `LowRoof`, machicolated `ShortReturn`, crenellated `Cluster0–3`, `RightBastion` & cliff `RightLowDrum`) resolving all three Pass 2 enclosure joints (`Drum ↔ FrontWall`, `Projection ↔ ShortReturn`, `2.22 m` clear walk behind `FrontWall`), plus the 3-bay blind `RetainingArcade`, stone-parapeted `LowerSteps` with unobstructed `LowerShelf` turn threshold, buttressed `LowerRetaining`, isolated mid-slope retaining spur and sculpted rock shelves. Obscured lower routes (`7.54 m` mid-slope drop and hidden perimeter) remain unresolved; all 9 study gates, 43 foundations (`0.000 m` air), 8 bidirectional walk strips, 1,850 bridge sky pixels and 4 aerial arcade crowns pass.

### 6 · Detail and publish

After massing review, reuse masonry profiles, openings, slate courses and shared material roles. Add `foliage.py` and `ground.py` last. Compare a bare structural pass and a snow-free daylight pass from the same camera. Keep winter geometry visible through planting. Snow and generated spring colour are unnecessary for sign-off.

## Checks for each modelling milestone

- One integrator owns cameras, common levels, helpers, surfaces, integration and checks. Give parallel writers a physical boundary, picks, neighbours and acceptance view. Add a new layer to the build order, reference routes and provenance together when needed.
- Run `make refs` and `make plan SOURCE="reference/rear-winter.png"`. Both rear sources currently route to the **below** preview and keep independent grids. Until a rear render is supported, use a separate study comparison. Run one preview queue, for example `make preview LAYERS="range court skyline"`, then `make draft`.
- For each model change run `make study`, reopen and inspect the saved scene, both original native plates and cyan overlays, the extra rear comparison, the changed crop and a nearby 1.65 m view. Report native edge misses and wrong occlusions separately from colour. Keep the existing 27 waypoints, 825 route samples, three stairs, nine sockets, seven volumes, west approach and join tests passing. Probe any new approach from outside.
- After inspection use `make review` and `make check`. Keep exploratory renders and blends in ignored `build/`. Only promote an owner-approved layout through the greybox generators, then refresh the seven layout images and the study together. Production modules, interiors and export remain separate.
