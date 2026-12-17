# Foreground enclosure & lower descent · Pass 5 review

**Pass 5 complete. The lower foreground enclosure, exposed retaining arcade, stone-parapeted lower descent stair, buttressed lower terrace shelf and sculpted rock shelves are built as coherent primary architectural shells over the approved Pass 3 + Pass 4 Refined baseline.** All three Pass 2 foreground enclosure joint defects are resolved, obscured lower routes remain honestly open, and Gate 2 remains open with all tracked baselines (`build/castle_greybox.blend`, `build/study/campus/castle_study.blend`, `renders/rear/layout/`, `renders/rear/pass3/`, `renders/rear/pass4/`) untouched.

[Open the Pass 5 comparison viewer locally](../renders/rear/pass5/index.html) · [Pass 4 → Pass 5 sheet](../renders/rear/pass5/comparison_sheet.jpg) · [Spatial & eye-level sheet](../renders/rear/pass5/spatial_sheet.jpg) · [Measurements](../renders/rear/pass5/measurements.json) · [Object projections](../renders/rear/pass5/projections.csv) · [Pass 4 review](rear_pass4.md)

![Pass 5 progression from winter reference and Pass 4 context blockouts to architectural shells](../renders/rear/pass5/comparison_sheet.jpg)

## How to review

Open [the Pass 5 viewer](../renders/rear/pass5/index.html) locally in the checkout. Use the top buttons to switch between the **Unchanged study**, **Pass 4 · Refined** (Pass 3 high range + Pass 4 left/middle with Pass 2 foreground/descent blockouts) and **Pass 5 · Refined** (complete rear exterior massing shells across Pass 3, Pass 4 and Pass 5). Toggle **Structure** to inspect depth-tested cyan edges directly over `rear-winter.png`, `above.png` and `below.png`.

| Primary outputs | Rear camera A | Rear camera B | Locked originals | Drawings |
| --- | --- | --- | --- | --- |
| Pass 5 · Refined | [42°](../renders/rear/pass5/refined/A.jpg) | [32°](../renders/rear/pass5/refined/B.jpg) | [Aerial](../renders/rear/pass5/refined/above.jpg) · [Lawn](../renders/rear/pass5/refined/below.jpg) | [Plan](../renders/rear/pass5/refined/plan.png) · [Sections](../renders/rear/pass5/refined/sections.png) |

Additional Pass 5 evidence: [Oblique NE aerial](../renders/rear/pass5/refined/aerial_ne.jpg) · [Oblique descent aerial](../renders/rear/pass5/refined/aerial_descent.jpg) · [Close Drum, FrontWall & ChimneyGable](../renders/rear/pass5/refined/close_drum_wall.jpg) · [Close Projection, ShortReturn & Clusters](../renders/rear/pass5/refined/close_clusters.jpg) · [Close RetainingArcade](../renders/rear/pass5/refined/close_retaining_arcade.jpg) · [Close LowerSteps & LowerShelf](../renders/rear/pass5/refined/close_lower_steps.jpg) · [Enclosure outer approach (1.65 m)](../renders/rear/pass5/refined/enclosure_front.jpg) · [Enclosure inner walk (1.65 m)](../renders/rear/pass5/refined/enclosure_walk.jpg) · [LowerSteps top looking down (1.65 m)](../renders/rear/pass5/refined/lower_descent_down.jpg) · [LowerSteps foot looking up (1.65 m)](../renders/rear/pass5/refined/lower_descent_up.jpg) · [LowerShelf approach (1.65 m)](../renders/rear/pass5/refined/lower_shelf_eye.jpg) · [Road bend regression (1.65 m)](../renders/rear/pass5/refined/road_bend.jpg).

## Established Pass 5 architectural shells

All Pass 5 geometry is generated deterministically under `src/rear/pass5/` (`common.py`, `enclosure.py`, `descent.py`, `assemble.py`) using the closed-solid `ShellBuilder` contract and restrained existing material roles. Pass 3's high northern range/terrain and Pass 4's left approach/middle roofs remain fixed; only the provisional `P2Ctx_BellPeak` cap remains in `Rear • Pass 2 • Context` (owner-deferred clock-tower discrepancy).

### 1. Foreground lower enclosure (`enclosure.py`)

Seated on the `Z = 50.0 m` shelf with all foundations embedded cleanly below grade (`Z = 38.0 m` / `36.0 m`, min embedment `8.84–14.00 m`, zero air gap):

- **Fortified Drum & side bastion (`Drum`, `DrumLeftBastion`):** 20-sided circular drum tower (`S = -33.6, D = 173.0`, `r_shaft = 4.42 m`, `r_crown = 5.18 m`) with 24 corbel brackets, 12 coped battlements peaking at `Z = 70.00 m` (**−1.5, −0.8 px** from winter `(2231, 1668)`), flush wall slits, and lower stepped circular side bastion (`S = -38.9, D = 175.2, Z = 65.4`) matching winter `x = 1975..2090`.
- **Sloped crenellated curtain & raking terrace (`FrontWall`):** Sweeps cleanly from `(-30.8, 170.5)` to `(-6.6, 168.0)` rising from `Z = 63.35` to `64.95 m` with seven bold stone-coped merlons matching winter `(2385, 1845)–(2925, 1800)`, a shed-roofed left buttress outshot, and a raking lower retaining terrace (`Z = 56.2 → 60.2 m`) matching winter's diagonal snow line below the wall.
- **Hipped guard projection (`Projection`):** Rectangular bastion (`S = -7.8..-3.4, D = 166.8..171.8`) with low hipped slate roof peaking at `Z = 67.48 m` (**+1.9, +0.3 px** from `(3015, 1755)`), twin recessed pointed-arch front windows and a recessed left-flank niche.
- **Crow-stepped gable & extended hall (`ChimneyGable`, `LowRoof`):** `ChimneyGable` (`S = -23.5..-11.5, D = 172.0..182.5`) carries an 8-step crow-stepped gable front (`Z = 72.55 m`, **−7.9, +0.9 px** from `(2688, 1599)`), heavy rectangular gable-peak chimney stack (`Z = 75.05 m`, **0.0, −1.8 px** from `(2680, 1530)`), and a restrained shallow blind recess (avoiding the speculative traceried lancet in `rear-generated-spring.png`). `LowRoof` extends behind `Drum` (`S = -35.2..+1.8, D = 180.5..192.0`, ridge `Z = 76.55 m`) with crow-stepped end gables, four ridge chimney stacks and a lower side stack matching winter `x = 2200..3235`.
- **Machicolated return & clustered turrets (`ShortReturn`, `Cluster0–3`, `RightBastion`, `RightLowDrum`):** Four crenellated corbelled turrets (`Cluster0–3`) bound by a 14-corbel machicolated `ShortReturn` wall (`S = -4.2..+10.5, Z = 66.95 m`), stepping down via crenellated `RightBastion` and cliff-edge `RightLowDrum` (`Z = 62.95 m`) into sculpted rock outcrops. No hidden rear perimeter, cloister or continuous north curtain wall is invented.

#### Resolution of Pass 2 enclosure joints

| Pass 2 joint defect | Pass 5 resolution (verified in `probes.json`) |
| --- | --- |
| Drum stopped `1.16 m` short of `FrontWall` | `FrontWall` embeds solidly into `Drum` right flank (**100 overlapping triangles**) |
| `ShortReturn` stopped `0.16 m` short of `Projection` | `ShortReturn` embeds `0.80 m` solidly into `Projection` right flank (**66 overlapping triangles**); `FrontWall` embeds into `Projection` left flank (**198 overlapping triangles**) |
| `ChimneyGable` pinched `46 mm` behind `FrontWall` | `ChimneyGable` seated at `D = 172.0` behind `FrontWall` → **2.22 m clear walk** (75 floor probes, `0.0 mm` deviation, 0 obstacles) |
| `ChimneyGable` ↔ `LowRoof` contact | Solid roof & wall tie (**34 overlapping triangles**) |

### 2. Right-hand lower descent, retaining arcade & rock shelves (`descent.py`)

- **Exposed blind retaining arcade (`RetainingArcade`):** Three-bay recessed blind pointed-arch masonry retaining segment (`S = 37.8..45.8, D = 192.6..195.0, Z = 46.0..61.3 m`) standing proud beside Pass 3's upper stair foot and `RetainingSpur` (matching winter's visible openings at `x = 4120..4310, v = 1775..1890`), without inventing any interior corridor or doorway.
- **Stone-parapeted lower descent (`LowerSteps`):** Preserves the compliant two-flight stepped path (`Z = 48.90 → 43.72 m`, `2 × 14` rises at `185 mm`, `719 mm` treads, `3.4 m` clear width, `3.2 m` landings) framed by continuous raked stone cheek parapets (`0.52 m` wide, `0.78 m` high with dressed copings) and a stair-aligned foot landing apron cradled by sculpted crags (replacing Pass 2's blocky `Ctx_RockLowerFoot`). Iterating on our `lower_shelf` threshold probe caught an initial parapet encroachment at the upper turn; terminating the front cheek parapet at `s_f1_start` joins it cleanly into `LowerRetaining` while opening a `0.0 mm`-deviation unobstructed threshold onto `LowerShelf`.
- **Buttressed lower shelf (`LowerShelf`, `LowerRetaining`):** Level `30.7 m` paved shelf (`Z = 48.90 m`) bordered by a battered 6-buttress stone retaining wall (`Z = 32.0..49.74 m`) and sculpted lower scree crags, terminating naturally into the eastern hillside (no invented route to the lawn).
- **Mid-slope outcrop & unresolved drop:** An isolated weathered stone retaining spur (`S = 57.5..65.5, D = 179..181.2, Z = 53.6 m`) and stratified rock crags articulate winter's visible mid-slope ledges (`x = 4850..5080, v = 1920..2010`) while leaving the **7.54 m vertical drop** between Pass 3's upper stair foot (`Z = 56.44 m`) and `LowerSteps` (`Z = 48.90 m`) honestly unresolved.

![Pass 5 spatial and eye-level verification sheet](../renders/rear/pass5/spatial_sheet.jpg)

## Verification summary

Reopened `build/study/pass5/refined/pass5.blend` (**1,249 mesh objects**, **459 Pass 5 closed outward-wound solids**) passed every automated gate and probe:

| Check | Result |
| --- | --- |
| Study gates (1–9) | All passed (`27` waypoints, `825` walk samples, `3` stairs, `9` sockets + 3 m exterior rays with 0 blockers, `7` interior volumes, `7,755` west floor probes, zero mesh hygiene failures, locked cameras intact) |
| Locked lawn (`below.png`) | **1,850 / 1,850** skybridge sky pixels preserved; **0** sky pixels lost above `v = 190` |
| Locked aerial (`above.png`) | All four 25 × 25 px garden arcade crowns **pixel-identical**; **0** Great Hall, skylit corridor or Formal Garden pixels occluded |
| Pass 3 & 4 regression guards | All 4 Pass 4 tips at `0.0 px`, 7-bay piers `≤ 1.3 px`, Pass 3 gallery `670.9 / 777.5 / 874.6`, FarPeak `10,248 px`, lantern gap `2.17 m`, slab north edge `Y = 52.0 m`, arcade footing `Z = 56.0 m` |
| Foundations (43 groups) | **0.000 m** max air gap across all 10 Pass 3, 15 Pass 4 and 18 Pass 5 ground-bearing groups (Pass 5 min embedment **8.84–14.00 m**) |
| Bidirectional walkways (8 strips) | **0 misses / 0 obstacles** across `enclosure_walk` (75), `lower` (93), `lower_shelf` (123), `road` (939), `middle_alley` (75), `stairs` (135), `courtyard` (213) and `third_arch` (165) — probed in both travel directions |

## Remaining discrepancies & Pass 6 handoff

- **Rear massing complete for review:** Passes 3, 4 and 5 together establish the complete rear exterior architectural shell from the high northern range and left approach road down through the middle roofs, foreground enclosure and lower right descent, with zero unresolved Pass 2 blockouts remaining (other than the intentionally deferred `P2Ctx_BellPeak` clock-tower cap).
- **Carried forward intentionally:** Camera B depth counterexample, clock-tower cap / shaft register spacing / exposed skybridge conflict, concealed upper road arrival destination, hidden enclosure rear perimeter and the `7.54 m` mid-slope drop between upper and lower stairs remain open by design.
- **Next — Pass 6 (Detail, surfaces, foliage & publish):** After massing sign-off, promote shared study masonry profiles, window tracery/leaded glass, individual overlapping slate courses (`src/study/roofing.py`), shared surface shaders (`src/study/surfaces.py`) and sparse hillside foliage/ground (`foliage.py`, `ground.py`) while keeping the rear winter geometry legible through planting. Produce matched bare-structural and snow-free daylight Cycles renders from frozen Camera A, then await Gate 2 owner sign-off before promoting any layout changes into `build/castle_greybox.blend` or starting UE5 modular production kits.

## Reproduction

Run `make rear-pass5` (requires `build/study/rear/rear.blend` from `make rear`). Run `make check` for all host unit tests (including `src.rear.test_pass5`), reference intake checks and checkpoint link verification.
