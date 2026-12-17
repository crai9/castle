# Left approach & middle roofs · Pass 4 review

**Pass 4 complete. The left approach road, flanking conical turrets, East Wing shoulder return, three-story lantern, crow-stepped left gable, seven-bay middle frontage, higher rear range, staggered cross-gables, central lucarne spire and linking roofs into `HighCone` are built as coherent primary architectural shells over the approved Pass 3 Refined baseline.** Gate 2 remains open; the authoritative greybox (`build/castle_greybox.blend`), detailed exterior study (`build/study/campus/castle_study.blend`), Pass 2 layout archive (`renders/rear/layout/`) and Pass 3 review archive (`renders/rear/pass3/`) remain untouched.

[Open the Pass 4 comparison viewer locally](../renders/rear/pass4/index.html) · [Pass 3 → Pass 4 sheet](../renders/rear/pass4/comparison_sheet.jpg) · [Spatial & eye-level sheet](../renders/rear/pass4/spatial_sheet.jpg) · [Measurements](../renders/rear/pass4/measurements.json) · [Object projections](../renders/rear/pass4/projections.csv) · [Pass 3 review](rear_pass3.md)

![Pass 4 progression from winter reference and Pass 3 context blockouts to architectural shells](../renders/rear/pass4/comparison_sheet.jpg)

## How to review

Open [the Pass 4 viewer](../renders/rear/pass4/index.html) locally in the checkout. Use the top buttons to switch between the **Unchanged study**, **Pass 3 · Refined** (Pass 3 high northern range with Pass 2 left/middle blockouts) and **Pass 4 · Refined** (full left approach & middle roof shells over Pass 3 Refined). Toggle **Structure** to inspect depth-tested cyan edges over `rear-winter.png`, `above.png` and `below.png`.

| Primary outputs | Rear camera A | Rear camera B | Locked originals | Drawings |
| --- | --- | --- | --- | --- |
| Pass 4 · Refined | [42°](../renders/rear/pass4/refined/A.jpg) | [32°](../renders/rear/pass4/refined/B.jpg) | [Aerial](../renders/rear/pass4/refined/above.jpg) · [Lawn](../renders/rear/pass4/refined/below.jpg) | [Plan](../renders/rear/pass4/refined/plan.png) · [Sections](../renders/rear/pass4/refined/sections.png) |

Additional Pass 4 evidence: [Oblique NE aerial](../renders/rear/pass4/refined/aerial_ne.jpg) · [Oblique SW aerial](../renders/rear/pass4/refined/aerial_sw.jpg) · [Close cones & East Wing return](../renders/rear/pass4/refined/close_left_return.jpg) · [Close LeftLantern & LeftGable](../renders/rear/pass4/refined/close_left_lantern.jpg) · [Close 7-bay Middle & BackRoof](../renders/rear/pass4/refined/close_middle.jpg) · [Close MiddleSpire & HighCone link](../renders/rear/pass4/refined/close_spire.jpg) · [Road climb (1.65 m)](../renders/rear/pass4/refined/road_climb.jpg) · [Road bend at (1200,1460) (1.65 m)](../renders/rear/pass4/refined/road_bend.jpg) · [Middle 4 m alley (1.65 m)](../renders/rear/pass4/refined/middle_terrace.jpg) · [Middle front terrace (1.65 m)](../renders/rear/pass4/refined/middle_front_eye.jpg) · [Garden looking up (regression)](../renders/rear/pass4/refined/up.jpg) · [Intermediate 11.65 m court (regression)](../renders/rear/pass4/refined/between.jpg).

## Established Pass 4 architectural shells

All Pass 4 geometry is generated deterministically under `src/rear/pass4/` (`common.py`, `road.py`, `left_approach.py`, `middle_roofs.py`, `middle_spire.py`, `assemble.py`) using the same closed-solid `ShellBuilder` contract and restrained existing material roles as Pass 3 (`MAT_Greybox_Stone_Warm`, `MAT_Greybox_Stone_Trim`, `MAT_Greybox_Stone_Dark`, `MAT_Greybox_Roof_Slate`, `MAT_GB_TerrainRock`, `MAT_GB_CragOutcrop`, `MAT_Greybox_Paving`, `MAT_GB_StoneWall`). Pass 3's high northern range, towers, right-hand block and refined terrain remain fixed; Pass 2's foreground enclosure (`LowRoof`, `ChimneyGable`, `Chimney`, `Drum`, `FrontWall`, `Projection`, `ShortReturn`, `Cluster0–3`, plus provisional `BellPeak`) and lower descent (`LowerSteps`, `LowerShelf`, `LowerRetaining`) remain isolated in `Rear • Pass 2 • Context` and `Rear • Pass 3 • Context` for Pass 5.

### 1. Approach road, stone embankments & parapets (`road.py`)

- **Geometry & grade:** Replaces Pass 2's faceted road bench with a Catmull-Rom subdivided carriage approach climbing from Z = 57.0 m to a level arrival landing at Z = 71.0 m across **127.3 m** of plan length. Width tapers cleanly from **5.8 m** on the lower ridge to **4.0 m** at the upper bend; monotonic grade limiting caps the steepest slope at **14.8%** (down from Pass 2's 15.72%).
- **Stone embankments & parapets:** Continuous battered masonry retaining walls (`ApproachRoad_OuterRetaining`, `ApproachRoad_InnerRetaining`) and low coped stone parapets border both edges of the curved climb, grounded into a sculpted rocky road bench (`Z = 15.0 m` base) and crag outcrops beneath `LeftLantern` and the lower bend.
- **Upper bend & concealed arrival:** At 1.65 m eye height (`road_bend.jpg`), the road rounds `InnerCone` (**2.65 m** centreline clearance) and `LeftLantern` (**6.12 m** centreline clearance) into an open Z = 71.0 m arrival terrace (`D = 226.5..232.0`) concealed behind `LeftLantern`. No gate passage or hidden courtyard destination is invented.

### 2. Left approach buildings & East Wing return (`left_approach.py`)

- **Twin flanking cones (`WestCone`, `InnerCone`):** Both are 16-sided drums with battered plinths (founded to Z = 52.0 m), dressed stringcourses, flush dark lancet slits, corbelled overhanging eaves and steep conical slate caps peaking at exact winter picks **`(1150.0, 910.0)`** (`D = 228.5 m`, fixing Pass 2's −63 px miss) and **`(1239.0, 910.0)`** (`D = 226.0 m`). Pinning `InnerCone` to `D = 226.0 m` places its lawn projection at `v = 192.4` in `below.png`, eliminating a 42-pixel sky encroachment encountered during iteration at `D = 236.5 m`.
- **Clean return to East Gothic Wing (`EastWingReturn`):** A stepped parapeted stone shoulder wing (`S = -96.0..-88.0, D = 229.0..237.2`, pitched slate roof `Z = 85.4..88.9`) tucks cleanly behind `WestCone`'s cylindrical drum and ties solidly into the blind northern shoulder of `STR_EastGothicWing` (**83 overlapping triangles** verified by BVH) without encroaching on the 4.0 m road passage.
- **Left lantern (`LeftLantern`):** Pinned to `D = 204.5 m` (`S = -74.31, Z_tip = 109.06`, **0.0 px** from `(1346, 595)`) so its `below.png` projection stays at `v = 176.3` behind `WatchAndGate` (**0 sky loss above `v = 190`**). Built as an octagonal 3-story Gothic tower with bold overhanging stone cornice ledges, recessed lancets, cantilevered 16-corbel gallery parapet, 8 corner pinnacles, 8 triangular lucarne gablets and steep octagonal spire, tied solidly back into `LeftGable` via an integral masonry neck.
- **Crow-stepped front & lower shoulder (`LeftGable`, `LeftShoulder`):** `LeftGable` (`S = -79.2..-65.8, D = 215.5..235.5`, eave Z = 87.3, ridge Z = 92.65) features a 7-step crow-stepped gable front (**−3.3, +1.9 px** from `(1505, 995)`), a tall 3-light recessed pointed Gothic window positioned clearly right of `LeftLantern`'s neck, a stepped plinth cornice and corbelled right eave. `LeftShoulder` (`S = -66.4..-56.6, D = 212.5..225.5`, eave 82.0, ridge 84.8) bridges cleanly into `Middle`'s left end with recessed pointed arched bays.

### 3. Seven-bay middle frontage, rear roofs & staggered gables (`middle_roofs.py`)

- **Seven-bay windowed frontage (`Middle`):** Independent projection of winter's eight pier picks (`x = 1920..2453`) onto front plane `D = 221.0 m` yields a uniform **3.405 m** bay rhythm across 23.83 m. Anchoring seven recessed pointed-arch Gothic bays at **3.40 m pitch** (`S = -56.25..-32.45`, total footprint `25.7 × 11.0 m`, founded to Z = 52.0 m) projects to **75.96 px/bay** with every pier landing within **0.01–1.28 px** of the winter picks (`[+1.28, +0.25, +0.21, +0.17, +0.13, −0.91, +0.05, +0.01]` px). Corbelled eave cornice (Z = 82.05 → `+0.1, +1.4 px` from `(2190, 1232)`), front parapet lip (Z = 83.40 → `+0.1, +1.1 px` from `(2190, 1202)`), steep pitched slate roof (Z = 89.90 → `v = 1052.6` vs `1052–1053`), crow-stepped end gables with right chimney finial, and stepped right return wing resolve the full frontage cleanly.
- **Higher rear roof (`BackRoof`):** Seated at `S = -65.5..-44.2, D = 236.0..245.5` (ridge Z = 99.65 → `v = 838`, eave Z = 93.80), preserving both the **4.0 m open service alley** behind `Middle` (`D = 232..236`) and **19.3 m clear separation** in front of `STR_TallGrandTower` (`D = 264.8`). Articulated with upper clerestory bays, crow-stepped end gables and three steep gabled roof dormers.
- **Staggered rear & cross-gables (`Step`, `Cross`):** `Step` (`S = -28.0..-14.0, D = 234.5..243.5`, ridge Z = 99.55 → `v = 840`) links back to `Middle` via a crenellated parapet wall and carries two roof dormers, a modest stone chimney (kept ≤ Z = 102.2 for zero `below.png` interference) and a right shoulder into `MiddleSpire`. Forward crow-stepped `Cross` (`S = -22.6..-11.4, D = 222.5..235.0`, eave 80.5, ridge 87.0 → `−6.3, +0.6 px` from `(2805, 1120)`) seats directly into `Step` with a recessed arched gable window and lower left projection.
- **Right cross-gable & `HighCone` link (`EndGable`, `RightLink`):** Replaces Pass 2's under-height `EndGable` (formerly `v = 1085`) and open gap before `HighCone` with a bold crow-stepped cross-gable (`S = -1.2..+8.8, D = 224.5..236.0`, ridge Z = 95.65 → `−2.5, +0.3 px` from `(3265, 925)`) backed by a hipped linking range (`RightLink`, `S = -2.5..+15.2, D = 230.5..239.5`, ridge Z = 97.3) meeting `P3_HighCone`'s SE flank cleanly at gallery coordinates `U ≥ 16.2, N ≥ 22.6` — completely outside the 11.65 m intermediate formal-garden courtyard (`U ≤ 14.0, N ≤ 18.0`).

### 4. Central spire (`middle_spire.py`)

- **Tall lucarne spire (`MiddleSpire`):** Anchored at `D = 240.0 m, S = −4.33, Z_tip = 112.46` (**0.0, 0.0 px** from `(3087, 566)`; `below.png` projection `(985.2, 201.1)` stays below `v = 190` and left of the skybridge aperture). Built with an octagonal battered plinth, stringcoursed shaft with narrow slits, cantilevered corbelled arched belfry, four leaning triangular spire lucarnes (5-vertex closed dormers sitting flush into the cone with zero side overhang), steep octagonal slate spire, and stepped left stair-turret shoulder tying seamlessly into `Step`.

![Pass 4 spatial and eye-level verification sheet](../renders/rear/pass4/spatial_sheet.jpg)

## Skyline, campus & verification summary

Reopened `build/study/pass4/refined/pass4.blend` (**1,244 mesh objects**, **547 Pass 4 closed outward-wound solids**) passed every automated gate and probe:

| Check | Result |
| --- | --- |
| Study gates (1–9) | All passed (`27` waypoints, `825` walk samples, `3` stairs, `9` sockets + 3 m exterior rays with 0 blockers, `7` interior volumes, `7,755` west floor probes at 2.682 m headroom, zero mesh hygiene failures, locked cameras intact) |
| Locked lawn (`below.png`) | **1,850 / 1,850** skybridge sky pixels preserved; **0** sky pixels lost above `v = 190` |
| Locked aerial (`above.png`) | All four 25 × 25 px garden arcade crowns **pixel-identical**; **0** Great Hall, skylit corridor or Formal Garden pixels occluded |
| Pass 3 baseline guards | HighRange `x = 4250` datums `670.9 / 777.5 / 874.6`; FarPeak cap `10,248 px`; lantern-to-landing `2.17 m` tread / `2.09 m` cheek; eastern slab north edge `Y = 52.0 m`; garden arcade footing `Z = 56.0 m` |
| Foundations (25 groups) | **0.000 m** max air gap across all 10 Pass 3 and 15 Pass 4 ground-bearing groups (min embedment **3.85–18.84 m**) |
| Approach road & walkways | **939** road probes (`max |dz| = 26.2 mm`, `0` misses, `0` corridor obstacles across ±1.45 m at 0.60/1.65/2.20 m), **75** middle-alley probes (`0.0 mm`), plus all Pass 3 stair, courtyard, third-arch and lower-path probes passed |

## Remaining discrepancies & Pass 5 handoff

- **Carried forward intentionally:** Camera B remains an independent depth counterexample (`WestCone` projects to `(825.6, 1017.6)`, `InnerCone` `(923.9, 1021.2)`, `LeftLantern` `(891.9, 581.4)`, `MiddleSpire` `(3602.6, 500.4)`). Existing clock-tower crown (provisional `P2Ctx_BellPeak`), tall-tower shaft register spacing and exposed round-tower/skybridge conflict remain untouched per Pass 2/3 decisions.
- **Inferred / deferred details:** Concealed road arrival destination behind `LeftLantern`, SW courtyard elevations behind `BackRoof` and `Middle`, fine Gothic tracery, individual masonry courses, overlapping roof slates, foliage and snow remain deferred to Pass 6 / production.
- **Next — Pass 5 (Foreground enclosure & lower descent):** Start from `build/study/pass4/refined/pass4.blend` (or rebuild via `make rear-pass4`). Replace the retained `Rear • Pass 2 • Context` foreground enclosure (`Drum`, `ChimneyGable`, `Chimney`, `LowRoof`, `FrontWall`, `Projection`, `ShortReturn`, `Cluster0–3`) and lower descent (`Ctx_LowerSteps`, `Ctx_RockLowerFoot`, `Ctx_LowerShelf`, `Ctx_LowerRetaining`) with coherent architectural shells, resolve the Pass 2 enclosure joints (drum-to-wall 1.16 m gap, return-to-projection 0.16 m gap, chimney-gable 46 mm pinch) and terraced descent rock shelves while keeping Pass 3 and Pass 4 fixed and leaving obscured lower routes unresolved.

## Reproduction

Run `make rear-pass4` (requires `build/study/rear/rear.blend` from `make rear`). Run `make check` for all host unit tests (including `src.rear.test_pass4`), reference checks and checkpoint link verification.
