# Lake L3d · Two lower turrets

Historical study notes · [Decision index](../README.md) · Links into `build/` open the local study.

Review the pair (`../../../build/lake/l3d/index.html`) · Native daylight (`review/native-clear.jpg`) · Bare geometry in daylight (`review/native-bare.jpg`) · [Checks](measure/summary.json)

**I recommend J for visual review.** The lower eave clears more of the tree crown in Low. In Higher, the lower roof still overlaps S02 and both shafts are visible. The lower cone looks shorter than the painted one. T retains the taller cone and places the tips slightly closer horizontally in Higher. The positions remain approximate in both views.

T is the only before scene. It carries the approved western slope, E2 arena, provisional W landscape, independent lookout, split terraces, 24 m wall break and existing tree moves. J changes the two turrets alone. The first trial V (`../../../build/lake/l3d/trial/index.html`) has a sill conflict and is retained as rejected evidence. This is a private study awaiting review. No change to the accepted assembly, promoted greybox, registration, shared generators, camera locks, rollback or Gate 2.

## What moved

| Measure in metres | S01 T | S01 J | S02 T | S02 J |
| --- | ---: | ---: | ---: | ---: |
| East X | −104.50 | −103.65 | −95.50 | −95.55 |
| North Y | 70.00 | 70.50 | 75.00 | 74.10 |
| Shaft radius | 3.65 | 3.38 | 3.75 | 3.50 |
| Floor | 37.20 | 34.30 | 43.00 | 42.50 |
| Eave | 42.00 | 43.80 | 53.60 | 53.25 |
| Tip | 53.00 | 53.10 | 63.00 | 63.35 |
| Clear diameter | 4.08 | 3.54 | 4.28 | 3.78 |
| Clear height | 4.20 | 8.90 | 10.00 | 10.15 |

The movements are 0.99 and 0.90 m in plan. Axis spacing falls from 10.30 to 8.86 m. The smallest horizontal gap between the circular roof envelopes is 0.88 m. Raising S01's eave and lowering its floor replaces part of the dark exposed pedestal with a hollow shaft. The extra flare near each eave is an interpretation of the painted silhouette. Each cap remains continuous under its roof.

## Evidence from the water

Low trace (`../../../build/lake/l3d/review/trace0.png`) · Higher trace (`../../../build/lake/l3d/review/trace1.png`) · T first surfaces (`../../../build/lake/l3d/measure/T-rays.csv`) · J first surfaces (`../../../build/lake/l3d/measure/J-rays.csv`) · Axis checks (`../../../build/lake/l3d/measure/model-hits.csv`) · T visibility (`../../../build/lake/l3d/measure/T-visibility.csv`) · J visibility (`../../../build/lake/l3d/measure/J-visibility.csv`)

Both T files reproduce the original tip offsets at full precision using the fixed L0 poses. The low and higher paintings have separate native grids. The cyan traces follow visible edges. Gold indicates soft boundaries and dashed pink indicates inference. Only the trace backgrounds have a twofold RGB lift. Both Low right eave edges disappear into foliage. Identification of the painted apertures is uncertain.

| Model minus painting, native px | Low T | Low J | Higher T | Higher J |
| --- | ---: | ---: | ---: | ---: |
| S01 tip | −277, −176 | −260, −173 | +61, +2 | +70, +1 |
| S02 tip | −225, −159 | −220, −171 | +55, +13 | +61, +6 |
| Horizontal tip spacing error | +52 | +40.5 | −6 | −9 |
| Tip rise error | −17 | −2 | −11 | −5 |

Both tips are actual first hits on their own roof in every T (`../../../build/lake/l3d/measure/T-axis-rays.csv`) and J (`../../../build/lake/l3d/measure/J-axis-rays.csv`) axis test. The *painted* Low tip rays still hit main cliff at 198.6 and 198.7 m. The Higher picks hit distant rock and sky. The Low painted opening at (3010, 1848) hits foliage with planting and cliff without. The inferred Higher return at (3247, 1221) hits S02. These misses argue against treating individual lights as shared architectural landmarks. No rock was removed. The L3c ray sections (`../../../build/lake/l3c/review/rays.png`) and cuts (`../../../build/lake/l3c/measure/cuts.csv`) show why the nominal paired positions would need 5.77 and 3.56 m cuts merely to expose the points.

The sweep (`../../../build/lake/l3d/measure/sweep.csv`) tests east and north displacement, elevation, radius, eave height and spacing, then combined moves. Translating both 2 m east and 4 m north improves both Low tips by about 17–24 px per coordinate, yet S01 shrinks from 41 to 20 planted shaft pixels vertically and the footing would need deepening. At +6, +12 m its shaft disappears entirely. Moving 2 m due east pushes the Higher offsets to +90 and +83 px. The fine sweep (`../../../build/lake/l3d/measure/fine.csv`) screened 15 combinations before the final shaping. Samples are diagnostic meshes. A favourable tip offset alone confers no visibility or support credit.

The planted mask treats nearby foliage cards as opaque. It gives a conservative estimate separate from the final Cycles images. Shaft span measures the uppermost to lowermost exposed shaft pixel, including the short foot transition. It excludes belts, corbels, cornices and the pedestal. It need not be continuous. S01 goes from **41 to 80** Low and **87 to 161** Higher. Low exposed shaft area grows from 771 to 3,984 pixels. Without foliage its Low span changes from 138 to 214. S02's Low span holds at 261–262, though its exposed area falls from 25,256 to 22,182. Just under the cornice the shaft widths change from 178 / 174 to 164 / 163 Low and 116 / 116 to 107 / 109 Higher.

Horizontal eave overlap falls from 42 to 37 px Higher, close to the traced 32. S01 hides 2,308 S02 pixels there, down from 2,632. The Low overlap changes from 19 to 20 px, against roughly 29. The S01 roof rise in projection falls to 216 / 147 px against approximately 291 / 223 painted. This is the principal cost of gaining shaft exposure without raising a tip already too high in Low. T's longer roof is the stronger match on that measure.

## Bearings and movement

Plan (`../../../build/lake/l3d/review/plan.png`) · Shaft sections (`../../../build/lake/l3d/review/sections.png`) · Uphill return (`../../../build/lake/l3d/review/return.png`) · T structure (`../../../build/lake/l3d/measure/T-structure.json`) · J structure (`../../../build/lake/l3d/measure/J-structure.json`) · Joints (`../../../build/lake/l3d/measure/joints.json`) · Sill sampling (`../../../build/lake/l3d/measure/sills.csv`)

The minimum sampled embedment of J's footings is 4.68 / 8.42 m at 5 cm grid spacing. These are provisional bearing masses. No construction excavation is implied. S03's north return and the turrets bear independently. Their conservative plan gap at S01 increases from 0.40 to 1.17 m. The coping remains at +38.5 m and the east return is 2.61 m long. No new path or continuous wall walk. Corbels key into the belts and shafts as in T. Convex section tests (`../../../build/lake/l3d/measure/J-seams.csv`) found no other positive volume overlaps among hillside pieces.

A centre ray through the opening did not reveal the first trial's sill conflict. A 17 × 17 grid across each lower sill found rock reaching 0.455 m into V at the outside edge of S01 slot 30. J raises the six lower slits of S01 and their course by 2.25 m. These become high lights with sills 3.25 m above the floor. The worst sill clearance is 1.795 m, with 0.584 m remaining at an additional half metre outward. No other geometry differs from V. The opening checks (`../../../build/lake/l3d/measure/openings.csv`) cover six lower slots per turret and eight upper slots in S02, alongside solid sectors and cap bearings in both saved scenes.

The 1.6 m shells leave space for 1.50 × 2.65 m future door cuts. T's due-west sites cross the inner reveal of a slit. J rotates one slit on each shaft by one sector and reserves closed sites 11.25° north of west at +34.30 / +42.50 m. These are prospective openings. Drops to rock remain over 10 m. They require supported landings. All 770 disconnected local samples (`../../../build/lake/l3d/measure/J-local.csv`) pass. The inherited north approach, gallery access, south retaining face, unbuilt drainage and unresolved field tower remain open.

## Independent field check

36 (`../../../build/lake/l3d/inputs/36.webp`) · 37 (`../../../build/lake/l3d/inputs/37.webp`) · Eave projections (`../../../build/lake/l3d/measure/field.csv`) · Uncertainty (`../../../build/lake/l3d/measure/field.json`) · Spectator poses (`../../../build/lake/l3d/measure/poses.json`)

The L3b camera fits are provisional, with 7.2 / 3.7 px contour RMS. No field frame set the turret positions. All three eaves project above 36. In 37 both J eaves project above the left stand at (194, −111) and (18, −294). S07 remains at (896, −55) in 36 and (594, 31) in 37 against the estimated field eaves at (880, 80) and (980, 134). The pair appears in reverse order from the west seats. S02 is on the left. The arena and opposite stands stay fixed.

One unidentified eave could explain both field observations. Their rays miss by 2.86 m and bracket (−145.26, 56.13, +32.12). Stressing each coordinate by 0 or ±10 px in 36 and 0 or ±20 px in 37 gives 81 combinations with ray gaps from 0.10 to 5.70 m. Midpoints remain 69.5–79.3 m from the S07 eave. These bounds test picking only. Field calibration and the assumption of a common scene remain uncertain. The data do not establish another tower.

All 240 seat rays (`../../../build/lake/l3d/measure/J-sightlines.csv`) match T (`../../../build/lake/l3d/measure/T-sightlines.csv`). The four blocked rays still meet L3_TurretPosts on side −1. Block 0 row 11 toward (0,0), block 13 row 5 toward (29,0), and block 15 row 5 toward (−29,0) and (0,−16). The arena report (`../../../build/lake/l3d/measure/J-support.json`) records 12,674 probes, 2.23 m minimum headroom, 16 wet arches (`../../../build/lake/l3d/measure/J-arches.csv`) and 4,400 water samples (`../../../build/lake/l3d/measure/J-water.csv`) at depths of 0.61–5.17 m.

## Protected controls

Overlay (`../../../build/lake/l3d/review/overlay.png`) · Attribution (`../../../build/lake/l3d/measure/protected.json`) · Walk and contacts (`../../../build/lake/l3d/J/after/checks.json`) · [Summary](measure/summary.json)

The 3,127 inherited sky pixels relative to E2 occupy lawn rows 389–559. The pair alone covers zero. S07 covers 2,152 and S09–S11 cover 1,745. Their intersection is 770, with the return in front. S03 and N02 together project onto 173 already covered pixels and contribute no extra loss. The visible ownership is 1,382 for S07 and 1,745 for the return. J changes zero protected depth pixels against T, including both Rear A/B views. No loss above row 190.

Both Low (`../../../build/lake/l3d/review/J-lake26-mask.png`) and Higher (`../../../build/lake/l3d/review/J-higher30-mask.png`) water masks match T byte for byte. The castle crest changes across 389 / 69 columns relative to T. Column 860 remains 2885 / 2345 Low and 1669 / 1427 Higher for water edge / crest. The reopened checks match T across 825 lawn samples, 27 waypoints, three stair checks, nine sockets, three joins, seven reserves and the rear report including 44 foundations. The 327 additional gate probes (`../../../build/lake/l3d/measure/J-gate.csv`) retain 3.94 m minimum covered clearance.

## Local files and method

- Frozen inputs (`../../../build/lake/l3d/inputs/pins.json`) and L3c manifest (`../../../build/lake/l3d/inputs/l3c-artifacts.json`) pin T. Compare T detail (`../../../build/lake/l3d/T/candidate.blend`) and layout (`../../../build/lake/l3d/T/layout.blend`) to J detail (`../../../build/lake/l3d/J/candidate.blend`) and layout (`../../../build/lake/l3d/J/layout.blend`). The J hash prefixes are f6308727f17e7510 and dd29df4a8326374a. Both reopen at metre scale.
- The [dimensions](code/variant.py), [generator](code/rise.py) and [assembler](code/assemble.py) use one design. J shares the V dimensions with a 2.25 m sill correction. The assembler reopens T for each output, replaces data only on existing S01 and S02 objects and verifies their materials, scale and unique watertight pieces. In the combined scene 13 objects change (`../../../build/lake/l3d/J/candidate-edits.json`). Signatures match for the other 2,485 objects, including 1,060 planting objects. The layout (`../../../build/lake/l3d/J/layout-edits.json`) shares all eight structural mesh signatures. The 25 previously moved hillside tree groups retain 0.80 m sampled root burial. No new sampled plant intrusion.
- Both L0 (`../../../build/lake/l3d/inputs/l0-lake-camera.json`) poses (`../../../build/lake/l3d/inputs/l0_higher-lake-camera.json`) stay fixed. The review recipe (`../../../build/lake/l3d/J/recipe.json`) and native recipe (`../../../build/lake/l3d/native/J-clear/recipe.json`) use daylight, seed 173, the 0.1–32,000 m clip and matched planting within each comparison. The Mac queue ran diagnostics on Metal. All four final pairs of views went through the RTX 4080 OptiX queue with cached T frames. The frame record (`../../../build/lake/l3d/measure/images.json`) keeps the image and worker hashes. Viewer (`../../../build/lake/l3d/index.html#files`) links each receipt and board. Full views are 2,400 px wide at 12 samples. The native borders use 16 samples. Solids use structural depth with planting omitted. Spectator and field views are solids.
- Screening (`../../../build/lake/l3d/code/explore.py`), refinement (`../../../build/lake/l3d/code/fine.py`), visibility (`../../../build/lake/l3d/code/measure.py`), field test (`../../../build/lake/l3d/code/field.py`), sections (`../../../build/lake/l3d/code/sections.py`), [planting](code/plant.py), arena (`../../../build/lake/l3d/code/arena.py`), silhouettes (`../../../build/lake/l3d/code/protect.py`) and check summary (`../../../build/lake/l3d/code/checks.py`) are local. Gather (`../../../build/lake/l3d/code/gather.py`) reads the finished jobs without submission. Boards (`../../../build/lake/l3d/code/boards.py`) make the crop sets. The browser test (`../../../build/lake/l3d/code/test.js`) covers 90 comparison states. Existing submitted scenes and recipes stay frozen.
