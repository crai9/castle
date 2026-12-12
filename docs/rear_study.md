# Rear exterior study · plan for Gate 2

**Start with a view of the unchanged castle.** The best first building test is the high gallery on the right. It might be the other side of the garden arcade. Resolving that question will tell us where the hill needs support, how much space remains for new buildings and whether the existing layout needs to move.

[Winter original](../reference/rear-winter.png) · [Generated spring](../reference/rear-generated-spring.png) · [Current review](visual_study.md) · [Layout from above](../renders/phase1/ortho_top.png) · [Layout from the south](../renders/phase1/ortho_south.png)

**Scope the next session to [pass 1](#proposed-passes).** Bring back two candidate views with the unmatched buildings labelled. Pass 2 compares footprints. Passes 3–5 build one part of the hill at a time. Pass 6 finishes the surfaces and planting.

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

### 1 · Find the rear camera without moving a building

Save the unchanged rear projection, a top plan and two sections through the arcade and tower line under `build/study/`. Build a study-only rear camera and depth-tested comparison at 6356 × 3256. Sweep azimuth, elevation, distance and focal length, including oblique and long-lens views. Check vertical convergence, bell faces and band spacing. Test alternate tower identities. Hold out the shaft width, the space beside it and at least one independent roof group. Compare the visible silhouettes and gaps against winter with the vegetation off.

**Show the two best candidates** with labelled misses, including anything that should be hidden. Freeze one working camera before testing geometry. If neither explains the overlaps, keep both to see which conclusions survive a change of view and defer absolute depth. Keep rear picks local. The current [camera helper](../src/verify/plate_camera.py) only knows above and below.

### 2 · Compare layouts in plain masses

First project every existing building and mark **same building**, **new visible mass** or **unresolved**. Test a common gallery by projecting its ends, upper floor levels, roof direction and overlap with the lantern. Look back through the arches from the garden. Test three alternatives in order using the same cameras and simple closed volumes.

1. **Keep all existing footprints.** Add only unmatched visible masses and plausible ground. Record impossible contacts and unwanted silhouettes.
2. **Rework hidden depth.** Keep measured faces fixed. Try the gallery back and returns, NW wing depth, eastern roof returns and supporting rock. Test a distinct upper range if the gallery cannot reach both ends.
3. **Challenge a placement.** If a conflict survives the camera tests, vary one connected group at a time. For example, move the bell and gallery along the lawn sightline, then recheck their widths, bases, socket and neighbours. Treat the round tower, bridge and tall tower as a connected span. Revisit the Hall only with independent evidence in the aerial and rear views.

**Compare a dimensioned plan, sections and three overlays.** For each proposed move record the XYZ and rotation change, the edges used to fit it and the before/after misses on independent checks in each view. Keep errors in each plate's own pixels. Prefer the smallest change that resolves a winter conflict and keeps both original views and the walk intact. Reject a fix that plugs the lawn bridge opening, loses an aerial crown or relies on foliage. Record any irreconcilable trade-off for the owner. Keep alternatives reversible in the study.

### 3 · Build the high range and its support

Build the chosen return or separate gallery, the projecting lantern, flanking roofs and right block as plain shells. Agree the roof seats, ground levels and wall ends first. Replace the exposed backing only where the sections justify it. Check the right skyline, the four garden crowns, the upper garden at 1.65 m and daylight through the lawn bridge. This is the first useful standalone modelling milestone.

### 4 · Build the left approach and middle roofs

Fit the road between the turrets, gabled front, long windowed range, roof steps and central spire. Reuse the identified existing buildings. Check the road bend at eye height, the gap beside the tall shaft, the lawn's east range and the Hall roof. Split left and middle between writers once their common ridge and ground levels are fixed.

### 5 · Bring the foreground down the hill

Build the lower enclosure, then the stair, exposed retaining segments and rock shelves. Check the drum, gable and wall overlap from winter and the stair landings from both directions. Probe foundations and thresholds against actual surfaces. Leave obscured routes unresolved. Avoid a speculative rear cloister, continuous north curtain or rotunda.

### 6 · Detail and publish

After massing review, reuse masonry profiles, openings, slate courses and shared material roles. Add `foliage.py` and `ground.py` last. Compare a bare structural pass and a snow-free daylight pass from the same camera. Keep winter geometry visible through planting. Snow and generated spring colour are unnecessary for sign-off.

## Checks for each modelling milestone

- One integrator owns cameras, common levels, helpers, surfaces, integration and checks. Give parallel writers a physical boundary, picks, neighbours and acceptance view. Add a new layer to the build order, reference routes and provenance together when needed.
- Run `make refs` and `make plan SOURCE="reference/rear-winter.png"`. Both rear sources currently route to the **below** preview and keep independent grids. Until a rear render is supported, use a separate study comparison. Run one preview queue, for example `make preview LAYERS="range court skyline"`, then `make draft`.
- For each model change run `make study`, reopen and inspect the saved scene, both original native plates and cyan overlays, the extra rear comparison, the changed crop and a nearby 1.65 m view. Report native edge misses and wrong occlusions separately from colour. Keep the existing 27 waypoints, 825 route samples, three stairs, nine sockets, seven volumes, west approach and join tests passing. Probe any new approach from outside.
- After inspection use `make review` and `make check`. Keep exploratory renders and blends in ignored `build/`. Only promote an owner-approved layout through the greybox generators, then refresh the seven layout images and the study together. Production modules, interiors and export remain separate.
