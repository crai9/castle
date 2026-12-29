# L3e · Measurements and limits

Historical study notes · [Decision index](../README.md) · Links into `build/` open the local study.

Viewer (`../../../build/lake/l3e/index.html`) · [Decision note](README.md)

## What the images show

Planted comparison (`review/native-clear.jpg`) · Bare comparison (`review/native-bare.jpg`) · Low traces (`../../../build/lake/l3e/review/marks-lake26.jpg`) · Higher traces (`../../../build/lake/l3e/review/marks-higher30.jpg`)

- Low places S07 almost under the broad cone. In Higher it moves well to the right. The shoulder crosses the bright belt. Higher shows another roof edge and a projecting lower course. Trees and rock conceal their return in Low.
- On J (`../../../build/lake/l3e/measure/J-rays.csv`), S04 and S05 meet sky bare in both eyes. Low S05 meets canopy 112 at 219.2 m planted. All 36 bare samples along Low’s S06 cap meet the main cliff. In Higher the outshot accounts for 44 of 56 cap picks and all 32 upper edge picks. The other 12 cap picks are sky. In B the shoulder covers 12 outshot picks on the cap. A surface hit does not establish a matching roof edge.
- The garden turret starts around column 3,849 Low and 3,980 Higher. The crag watch is off the Low frame to the right and beyond 6,068 Higher. Neither explains S05. See the mesh catalogue (`../../../build/lake/l3e/measure/identity.csv`). S07’s painted tip hits the roof Low and cliff Higher. The actual turret stays fixed.

## Tested depths

The paired rays (`../../../build/lake/l3e/measure/pairs.csv`) reproduce the L3c gaps of 5.33, 6.78 and 8.11 m. Fitting S04 exactly on the Low ray still misses Higher by at least 69.75 px across the tested depths. The reverse miss is 89.48 px. The equivalent S05 misses are 87 and 112 px. The Low S06 line reaches rock at 200.21 m. Before that limit the best Higher miss is 349 px. Cross-projections (`../../../build/lake/l3e/measure/crossfit.csv`) use a 1 cm range step from 10 to 650 m, with separate first-hit limits.

The 135 profiles (`../../../build/lake/l3e/measure/sweep.csv`) test each eye separately, compromise positions, height, ring radius and roof rise. These are depth screens, including unsupported and colliding positions. Counts ending in 9 use one pixel per 3 × 3 block. Rear counts use quarter-size images scaled by 16, excluding the mountain backdrop. The nearer S04 site at (−46.2, 118) trades horizontal error for a closer roof height and less rear exposure than the prior L1 W test. Its +117.2 m tip and +101 m rim give a projected rise of 271 / 218 px. The nominal rim spans 292 / 221 px. Model minus painting at the tip is (−60, −7) / (+35, −3) px. S07 is 120.63 m away in plan. Model horizontal spacing is **97 / 314 px**, painted **36 / 379**. Both model tips of S04 are first hits on its roof. Both painted S04 picks still see sky.

The shoulder tests (`../../../build/lake/l3e/measure/planes.csv`) compare coaxial, offset and independent bodies. The paired midpoint sits behind S04 and contributes no foreground overlap. An offset round bay at (−52, 115) overlaps the trial envelope by 5.37 m and enters the interior reserve. It would require redesign as one shell. Neither overlapping proxy was assembled. B places S05 at (−57, 112), 12.35 m from S04. Its +91.6 m eave misses by (−80, −40) / (+62, −6) px. The Low eave and belt remain visible but foliage intercepts the centre ray to its shallow roof. The planted S05 pick itself still sees foliage Low and sky Higher.

## What disappears

Visibility (`../../../build/lake/l3e/measure/visibility.csv`) · Landmarks (`../../../build/lake/l3e/measure/landmarks.csv`) · Holdouts (`../../../build/lake/l3e/measure/B-holdout.json`) · Rear differences (`../../../build/lake/l3e/measure/protected.json`)

- In B the shoulder covers 1,993 / 22,990 otherwise visible drum pixels under the opaque planting mask. S04 exposes 7,447 / 60,426 drum pixels over 285 / 478 rows. Only 5.8% / 39.2% of the projected S04 assembly in the native border survives, including its buried foot in the denominator. Rows and widths are outer spans, with gaps. The cards overstate occlusion compared with Cycles.
- Bare, D and B hide 8,299 of 10,811 needle pixels Low and 7,431 of 8,050 Higher, including the cap. B covers 95,683 of 150,361 Higher high block pixels. N03 changes from high block to S04. N04 and N05 stay on the garden arcade and formal gardens. Structural masks omit individual slates, ironwork and applied masonry. The ray logs use evaluated meshes.
- The uphill reverse loses 6,415 turf and 10,408 water pixels at 1280 × 800. The existing lower uphill view is unchanged. From the west stand the foreground covers much of the high lantern. B replaces 1,975 rock pixels in provisional frame 36. Frame 37 is unchanged. The fits have 7.2 / 3.7 px contour RMS. Neither new eave lies inside either field frame.
- The new roof replaces 6,815 / 6,698 backdrop pixels in Rear A/B. Without mountains these are sky losses, compared with 10,429 / 7,591 for the older multi-part L1 W test. With the current mountains in place the sky mask alone shows zero loss. The aerial and lawn depths match J. The inherited 3,127 lawn pixels relative to E2 occupy rows 389–559. Both lake water masks match J exactly. B changes the crest in 325 / 151 columns.

## Construction and checks

Plan (`review/plan.png`) · Sections (`review/sections.png`) · Bearings (`../../../build/lake/l3e/measure/bearings.json`) · [Checks](measure/summary.json) · [Generator](code/drum.py)

D and B each reopen both frozen J inputs (`../../../build/lake/l3e/inputs/pins.json`). The reopened trials retain all 2,498 original object signatures, including 1,060 planting objects, and the camera locks. All eight structural parts per tower match the respective layout. Each tower adds one detail object for string courses. No duplicate part, sampled structural overlap, planting intrusion or contact with accepted rooms was found. No change to the approved lower hillside, E2, the provisional W landscape or water at −0.18 m.

Solid footings bear 3.96 / 3.25 m into existing rock at minimum on a 5 cm grid. The 1.6 m walls leave 10.98 / 4.28 m clear diameters at floors +59 / +40 m. The stone caps carry both roofs. The 64 / 40 real slots test the repeated openings. Their exact pattern, plain cones and finishes are provisional. East-facing 1.50 × 2.65 m future door sites remain closed. Ground falls up to 2.17 / 3.01 m below the landing reserves. There are no intermediate floors, stairs, landings or new routes. A garden wall appears above the rock in section A, away from these trials. The section records the inherited cut and does not establish lateral bearing there.

The saved checks match J across 825 samples, 27 waypoints, three stairs, nine sockets, three joins, seven reserves, 11 rear routes and 44 foundations. The 327 gate probes retain 3.94 m minimum covered clearance. All 16 arches and 4,400 wet samples match, as do 12,674 arena probes and 2.23 m minimum headroom. All 240 seat rays match, 236 clear. The four inherited post hits on side −1 are block 0 row 11 to (0,0), block 13 row 5 to (29,0), and block 15 row 5 to (−29,0) and (0,−16).

Mac diagnostics used the shared Metal queue. Four RTX 4080 OptiX jobs matched both L0 poses, 0.1–32,000 m clips, daylight and seed 173. The 2,400 px reviews used 12 samples. Native borders used 16. Four full J frames came from validated cache. Camera bounds were below 0.11 px at 1 m. Viewer files (`../../../build/lake/l3e/index.html#files`) include all recipes, receipts and board links. No promotion, full verification, publication, reproduction or Gate 2 decision.
