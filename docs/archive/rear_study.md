# Rear exterior study

> Historical record. Use [current state](../current_state.md) for accepted inputs and [the agent guide](../../AGENTS.md) for current procedures.

[Open the rear viewer](../../renders/rear/index.html) · [Inspect the measured plan](../../renders/rear/revision/plan.png) · [Choose the next improvement](rear_priorities.md)

The rear study adds the northern ranges, approaches, terraces, materials and woodland to the seven-layer campus. [Current state](../current_state.md) identifies the latest accepted assembly, the working layout and the publication status. The published viewer and the geometry described in the dated study below are earlier evidence. Phase 1 Gate 2 remains open.

## Rebuild and inspect

For a new modelling pass, start with the [current accepted scene and camera input](../current_state.md#which-files-to-open). After approval for the publication run, use [setup](../../README.md#rebuild-the-study) and `make rear` to rebuild `build/study/rear_landscape/landscape.blend`. Keep one Metal queue active. Use `make rear-preview REAR_VIEWS="stair road"` for selected views. Run `make rear-render` for both sets of colour plates. Check the saved scene and inspect the results before publishing with `make rear-review`.

1. Compare [Rear A](../../renders/rear/landscape/A.jpg) to [winter](../../reference/rear-winter.png) for silhouettes and overlaps. Repeat in [Rear B](../../renders/rear/landscape/B.jpg) to expose depth assumptions. The landscaped images are half the native winter dimensions with the same framing.
2. Compare the Hall and lawn at native resolution with the [campus study](../../renders/study/index.html). Check the aerial garden crowns, lawn bridge opening and the whole lawn-to-Hall walk.
3. Inspect the [road bend](../../renders/rear/landscape/road.jpg), [lantern stair](../../renders/rear/landscape/stair.jpg) and [lower descent](../../renders/rear/landscape/descent.jpg) at 1.65 m. The [enclosure walk](../../renders/rear/textured/walk.jpg) shows the masonry before planting. Probe real approaches and landings in addition to checking sockets.

## Camera evidence

Use the [winter targets](../../specs/rear/winter.json) in native 6356 × 3256 pixels from the top left. Typical uncertainty is 5–12 px at tips, 10–20 px on roofs and 20–40 px on ground. Mark independent points before fitting. [Generated spring](../../reference/rear-generated-spring.png) suggests foliage and finishes from the same viewpoint. It supplies no independent depth or architectural evidence.

| [Frozen pose](../../specs/rear/cameras.json) | Origin XYZ in metres | Back bearing east of +Y | Down | Lens | Horizontal field |
| --- | --- | ---: | ---: | ---: | ---: |
| A · local scale | 180.027, 270.267, 97.257 | 42° | 8.5° | 28 mm | 65.47° |
| B · fixed spacing | 125.793, 229.162, 102.938 | 32° | 8.5° | 31 mm | 60.28° |

Both use a centred 36 mm horizontal sensor, square pixels and zero roll. The previous assembly put the shaft 204 px left of the winter axis in A. The new shaft matches that axis in A, but projects too far right in B. The horizon inferred from the shaft bands is near row 883, compared with 889 in A and 810 in B. Neither camera determines a unique footprint. Keep both fixed during geometry work.

Use the [enhanced lantern crop](../../reference/enhanced_crops/enhanced-winter-lantern-high.png) in its own coordinates. The [crop transform](../../specs/rear/lantern.json) across 140 patches has a median residual of 1.51 winter pixels and a 95th percentile of 2.98. Cross-check enhanced details against winter. Scroll profiles, parapet returns, small turrets and recesses remain inferred.

## Feature ownership and constraints

Assign one writer per row. Coordinate shared edges before changing geometry. One integrator owns cameras, reference registration, shared helpers, lighting and the combined build. Refer to [campus ownership](../visual_study.md#parallel-work) where the studies meet.

| Owner | Winter evidence and scope | Adjacent features to protect |
| --- | --- | --- |
| Left approach | Twin cones near (1150,910) and (1240,910), lantern (1346,595), road near (1200,1460) | Existing east wing, concealed arrival and hillside |
| Central skyline | Bell tip (1555,210), cropped shaft at x 2126–2474, exposed bridge | Keep the round tower, span and tall tower together. Leave the shaft top unconstrained. |
| Middle roofs | Seven bays under the roof at x 1950–2480, staggered gables and spire (3087,566) | Lawn opening, upper cone and Hall silhouette |
| High range | Gallery ridge (4136,671)–(4451,667), far peak (3831,189), cone (3541,370) | GardenArcade face, pier contacts and aerial arches |
| Lantern and keep | Lantern (3991,22), eastern needle (4988,94) and high block | Range end, stair head and retaining walls |
| Foreground enclosure | Drum (2231,1668), stepped gable (2688,1599) and turret cluster | Keep daylight behind the front wall. Hidden perimeter and access remain unknown. |
| Terrain and stairs | Steps near x 3920, bends (4364,1465) and (4977,1523), [rock contacts](../../specs/rear/relief.json) | Road and drum foundations, lower shelf and ravine |
| Planting | Exposed ledges in winter, [lawn](../../reference/below.png) canopy and clearings | Root contacts, sightlines, doors and path clearance |

## Why the shells sit here

### Archive · Rear silhouette study · 18 December

The 18 December trial scaled the wing, towers, slate batches and applied detail about the lawn camera to 81.2% of their previous distance. The subsequent [W2–W3 review](rear_priorities.md#east-wing--hillside--w2-and-w3-reviewed-and-resolved-for-this-study) superseded that transform with a true 1:1 wing. A trial at 90% left the terminal spire nearly 160 px above the approach cones. The new plinth, stepped return, woodland and hidden depth are inferred. The original cone tips were already visible against taller architecture. In the revised structural mask, row 901 is sky at x 1150 and 1240 and row 915 hits the two cone caps.

The [central tower](../../src/rear/geometry/skyline.py) now stands at (40.93, 35.60) m. A level bridge at Z 110.04 links its landing to the round drum at (7.20, 26.00). The steep cone and visible arch increase the winter silhouette error. See the [crossings review](rear_priorities.md) for the alternative layouts, signed residuals and daylight checks.

| Native measurement | Winter | Audited A | Working A | Working B |
| --- | ---: | ---: | ---: | ---: |
| Shaft centre at row 100 | 2302 | 2302 | 2152 | 2349 |
| Shaft width at row 100 | ≈346 | 347 | 305 | 435 |
| Bridge bounds at row 710 | No identifiable span | 0 | 155 | 243 |

B is a separate depth test. The wider shaft and visible bridge in that view are unresolved. The [December comparison](../../renders/rear/revision/measurements.json) predates these edits. Rebuild to inspect the current masks and survey under `build/study/pass5/revision/`.

**Approach.** The road rises from Z 57 to 71 m over 127.3 m in plan, tapering from 5.8 to 4 m with a maximum grade of 14.8%. Its destination is concealed.

**Garden and upper range.** The saved arcade ridge at Z 93.49 m cannot reach winter (4250,670). On its back plane that pixel implies Z 107.74 m in A or 107.48 m in B. Preserve the measured garden face. The working solution starts from the detached layout with an 11.65 m gap behind the backing and the shorter foundation cut to Z 56 m. The revised HighRange ends at U −7.05 m in the arcade frame beside the lantern. Five visible pier picks support a 2.70 m pitch. At x 4250 the ridge and courses project to rows 670.0, 776.4 and 874.4 against 670, 777 and 874.

The other roof extends GardenArcade to support the far peak over U 4.45 m and meet the cone at the return. A deeper freestanding shaft obscured the aerial arches. The plan looks along A with depth increasing up the page. The lantern, cone and far peak have inferred depths of 220.36, 240.80 and 255.30 m. Check all five wall contacts below the roofline. The projecting lantern has a rectangular lower shaft, seven balcony consoles, an open crown and three gabled lights. The eastern keep has a separate domed turret. Interior connections remain unproven.

**Middle and foreground.** The middle roofs span approximately 203–261 m in depth. Preserve the seven-bay face and the gap to the lawn bridge. A tall window alone cannot identify the Hall. The foreground house and four-turret bastion turn 24° in plan. The second pair stands 8.77 m behind the first and 0.51 m higher. The eave rises about 61 winter pixels to the right. The recess beneath the bastion stays blind. Separate rock spurs support the road and drum with a cleft between them.

**Terraces.** The [stair picks](../../specs/rear/lantern_steps.json) turn from crop x 228 through 144 to 185. Two flights of 21 rises drop 7.56 m around a 2.91 m intermediate landing. Three buttresses follow the bend and a second stair descends beside the eastern parapet. The bottom landing projects above the last pick. The [meadow bridge](../../src/rear/geometry/traverse.py) lies 7.54 m below the castle landing. A graded diagonal leads from Z 46.50 to a level crossing at 48.90 m. A single masonry arch and the three interrupted hillside flights are inferred. Both routes stay separate from the castle and lawn switchback. The former connecting staircase is recorded in the [audit](rear_priorities.md).

## Materials, planting and verification

Use aerial and lawn lighting for colour and exposure. The rear walls use 21 beds per 6 m, dressings 13 per 5.4 m and flags 13 per 7.8 m. The roof shader uses a packed slate swatch with 300 mm mean width and 189 mm gauge along the pitch. The original campus retains individual slates. Preserve the blind recesses and shallow window backs. The timber gate, glazing and bronze fittings are inferred.

The [material coverage](../../renders/rear/textured/coverage.json) records 8,437 solids across 72 meshes. The reopened material audit checked 40,198 mapped faces including 411 slate pitches and 5,940 vertical masonry faces. The archived [geometry measurements](../../renders/rear/revision/measurements.json) record 44 foundation groups, four protected aerial crowns, 1,850 protected bridge pixels and 1,592 former sky pixels occupied on the lawn plate.

The **Study • Rear planting** collection uses packed sprays and bark, yews, broadleaf crowns, ledge shoots, tussocks, daisies and climbing ivy. Positions and species are inferred. The [landscape report](../../renders/rear/landscape/report.json) records 236 trees and 2,244 walk samples across ten strips. Recheck every root, geometry and camera fingerprints, foundation support, door probes and the original route after reopening. Keep the intentional ivy contact distinct from unintended foliage intersections.


## Reproduction and retained evidence

The [assembly](../../src/rear/foreground/assemble.py) builds the current [upper ranges](../../src/rear/geometry/ranges.py), [approach road](../../src/rear/approach/road.py) and [enclosure](../../src/rear/geometry/enclosure.py) on an isolated copy. P3, P4 and P5 names preserve Blender mesh identities. The [material pass](../../src/rear/finish.py) recovers the solids in that order, then [planting](../../src/rear/landscape.py) runs on a separate saved copy.

Use `make reproduce` to compare a clean build with the [current checkpoint](../../renders/rear/checkpoint.json). The [geometry measurements](../../renders/rear/revision/measurements.json) and drawings are fixed comparison evidence from December. Historical layout trials and Pass 3–5 measurements live in [the measurement archive](../../specs/rear/history/layout.json). The old galleries and their generators remain available at Git revision `4f3c044`.
