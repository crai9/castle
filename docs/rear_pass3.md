# High northern range & supporting terrain · Pass 3 review

**Pass 3 complete. High northern range shells, towers, right-hand block and supporting terrain are established on Alternative A's approved spatial arrangement combined with Alternative B's foundation and plateau cuts.** Gate 2 remains open; the authoritative greybox, detailed exterior study and Pass 2 comparative layouts remain untouched.

[Open the Pass 3 comparison viewer locally](../renders/rear/pass3/index.html) · [Pass 2 → Pass 3 sheet](../renders/rear/pass3/comparison_sheet.jpg) · [Spatial & eye-level sheet](../renders/rear/pass3/spatial_sheet.jpg) · [Measurements](../renders/rear/pass3/measurements.json) · [Object projections](../renders/rear/pass3/projections.csv) · [Pass 2 review](rear_pass2.md)

![Pass 3 progression from winter reference and Pass 2 Alternative A to architectural shells](../renders/rear/pass3/comparison_sheet.jpg)

## How to review

Open [the Pass 3 viewer](../renders/rear/pass3/index.html) locally in the checkout. Use the top buttons to switch between the **Unchanged study**, **Pass 2 · Alt A**, **Pass 3 · Alt A ground** (Pass 3 shells on Alternative A's provisional ground) and **Pass 3 · Refined** (Pass 3 shells combined with Alternative B's foundation/plateau cuts and sculpted crags). Toggle **Structure** to inspect depth-tested cyan edges directly over the original paintings.

| Variant | Rear camera A | Rear camera B | Locked originals | Drawings |
| --- | --- | --- | --- | --- |
| Pass 3 · Refined (primary) | [42°](../renders/rear/pass3/refined/A.jpg) | [32°](../renders/rear/pass3/refined/B.jpg) | [Aerial](../renders/rear/pass3/refined/above.jpg) · [Lawn](../renders/rear/pass3/refined/below.jpg) | [Plan](../renders/rear/pass3/refined/plan.png) · [Sections](../renders/rear/pass3/refined/sections.png) |
| Pass 3 · Alt A ground | [42°](../renders/rear/pass3/groundA/A.jpg) | [32°](../renders/rear/pass3/groundA/B.jpg) | [Aerial](../renders/rear/pass3/groundA/above.jpg) · [Lawn](../renders/rear/pass3/groundA/below.jpg) | [Plan](../renders/rear/pass3/groundA/plan.png) · [Sections](../renders/rear/pass3/groundA/sections.png) |

Additional Pass 3 evidence: [Oblique NE aerial](../renders/rear/pass3/refined/aerial_ne.jpg) · [Oblique SW aerial](../renders/rear/pass3/refined/aerial_sw.jpg) · [Close lantern & gallery](../renders/rear/pass3/refined/close_lantern.jpg) · [Close block & needle](../renders/rear/pass3/refined/close_block.jpg) · [Upper garden](../renders/rear/pass3/refined/garden.jpg) · [Garden looking up](../renders/rear/pass3/refined/up.jpg) · [Through third arch](../renders/rear/pass3/refined/arch.jpg) · [Between buildings (11.65 m)](../renders/rear/pass3/refined/between.jpg) · [Lantern terrace](../renders/rear/pass3/refined/lantern_eye.jpg) · [Upper stair descent](../renders/rear/pass3/refined/descent.jpg) · [Upper stair climb](../renders/rear/pass3/refined/climb.jpg).

## Established architectural forms & refinements from Alternative A

All Pass 3 geometry lives in deterministic Blender Python modules under `src/rear/pass3/` (`common.py`, `gallery.py`, `towers.py`, `block.py`, `terrain.py`, `assemble.py`) using restrained existing greybox/study material roles (`MAT_Greybox_Stone_Warm`, `MAT_Greybox_Stone_Trim`, `MAT_Greybox_Stone_Dark`, `MAT_Greybox_Roof_Slate`, `MAT_GB_TerrainRock`, `MAT_GB_CragOutcrop`, `MAT_Greybox_Paving`, `MAT_GB_StoneWall`). Pass 2's left approach, middle roofs, foreground enclosure, road and lower shelf remain isolated in `Rear • Pass 2 • Context` for whole-campus evaluation.

### 1. High northern range (`gallery.py`)

- **Footprint & separation:** U = −26.00 to +11.90 m (37.90 × 10.00 m), N = 18.00 to 28.00 m in the garden arcade frame (−56.188° from +X). Preserves the full **11.65 m clear separation** behind the existing garden arcade backing (N = 6.35 m). Embedded 8 m into bedrock down to Z = 56.0 m.
- **Measured 2.70 m bay pitch:** Independent pixel projection of winter's five visible upper piers (`x = 4154, 4216, 4278, 4340, 4402`) onto Alternative A's front plane N = 28.0 m yielded U = −13.54, −16.25, −18.93, −21.61, −24.26 m (mean spacing **2.681 m**). Anchoring 14 structural bays at **2.70 m pitch** (`U = −24.30 + 2.70k`) projects to **62.02 px** at x = 4250 against winter's ≈62 px (down from 67.9 px under the garden's 2.95 m pitch), landing all five visible piers within **1.6–3.7 px** of the winter picks.
- **Vertical datums & roof geometry:** Preserves Pass 2's tight vertical alignment at x = 4250: ridge Z 107.00 → **670.9 px** (target 670), mid stringcourse Z 102.15 → **777.5 px** (target 777), lower gallery sill Z 97.90 → **874.6 px** (target 874), eave Z 104.70 → **719.0 px** (target 722). A steep pitched slate roof (N = 18.60..27.40, ridge N = 23.0) sits behind crenellated stone parapets (Z 105.30) and breaks cleanly around `HighFarPeak`'s roof seat.
- **Lower grand arcade & garden elevation:** Below the gallery floor band (Z 96.80..97.90), seven deep recessed pointed-arch grand bays at **5.40 m pitch** (2× upper rhythm) descend between stepped buttresses to a battered substructure plinth. On the concealed garden-facing SW wall (N = 18.00), matching horizontal stringcourses (including Z 79.20 aligned to the existing garden arcade upper floor), pilaster buttresses, recessed blind Gothic arches and upper twin rows integrate the range visually with the formal garden.

### 2. Projecting lantern & flanking towers (`towers.py`)

- **Projecting lantern (`HighLantern`):** Re-examined on 25 px winter grids, the lantern is not a uniform 13.2 m octagon — it is a **cardinal-aligned (−90°) rectangular tower** whose two front faces show at winter's ~3:2 width ratio (`x = 3838 / 3995 / 4100`). Centred at U = −6.00, N = 32.70 m (bridged solidly back into `HighRange` via an integral masonry neck), a compact **8.2 × 7.8 m** lower shaft (8.6 × 8.2 m at Z 64 plinth) rises to a heavy 3-tier **corbelled machicolation flare** (Z 113.2..116.25), carrying a cantilevered **10.4 × 10.0 m upper belfry** with recessed twin-arch openings, overhanging cornice, four corner bartizan pinnacles, four steep gabled roof dormers, pyramidal slate roof and open octagonal cupola peaking at Z 134.10 m (**+0.8, −0.5 px** from winter `(3991, 23)`).
- **Distant secondary peak (`HighFarPeak`):** Centred at U = +1.85, N = 24.80 m. Now structurally grounded through `HighRange` down to Z 56.0 m with a roof-seat flashing collar instead of perched on the roof deck. Widening the shaft to **8.6 × 8.2 m** fixes Pass 2's ~40 px left-edge under-width while preserving **10,248 visible cap pixels** and **157,034 total tower pixels** beside the projecting lantern (vs 2,004 cap pixels in Pass 2 Alternative B). Apex Z 128.50 m lands at **−2.8, −0.7 px** from `(3831, 189)`.
- **Left flanking cone (`HighCone`):** Centred at U = +15.00, N = 24.60 m. Refined from a straight cylinder into a 16-sided drum (r = 3.35 m shaft, battered r = 3.85 m plinth, stringcourses) flaring via corbel brackets to an overhanging eave (r = 4.15 m) and steep conical slate roof peaking at Z 120.85 m (**−1.9, +0.4 px** from `(3541, 370)`).

### 3. Right-hand block & terminal needle (`block.py`)

- **Stepped crenellated block (`HighBlock`):** Replaces Pass 2's flat 26 × 13 m slab with **five articulated bays** across U = −26.00 to −51.60 m (back aligned cleanly to `HighRange` at N = 18.00 m, front stepped between N = 28.40 and 30.40 m, founded to Z 54.0 m): Bay 1 left bastion with corner watch turret (Z 111.75) and lower projecting foreground terrace parapet (Z 96.25), Bay 2 recessed central bay (Z 109.60), Bay 3 taller projecting central-right pavilion (Z 111.55) with projecting stone oriel, Bay 4 step-down shoulder (Z 108.80), and Bay 5 terminal needle wing (Z 107.45). Both NE and SW faces carry pointed recessed Gothic window bays, stringcourses and battlements.
- **Lower crag outshot (`HighBlockOutshot`):** Directly visible in winter (`x = 5065..5405, v = 940..1350`), a three-bay arcaded lower wing (U = −51.60..−59.20, hipped slate roof Z 93.45) and low crag corner turret (U = −59.20..−64.50, Z 95.85) step down cleanly onto the descending NW rock spur without inventing any concealed rear perimeter.
- **Terminal needle (`HighNeedle`):** Seated squarely inside Bay 5 at U = −47.35, N = 26.20 m. Replaces the simple cone with a grounded 16-sided drum (r = 2.15 m), **flared corbelled balcony gallery** (r = 2.88 m with battlements matching winter `x = 4922..5036, v = 385..425`), stepped-in octagonal lantern (r = 1.65 m with gablets) and slender spire peaking at Z 130.55 m (**+0.3, −0.2 px** from `(4989, 94)`).

## Evaluation of Alternative B's foundation & plateau cuts under Alternative A

Building and comparing `groundA` (Pass 3 shells + Alternative A's provisional ground) directly against `refined` (Pass 3 shells + Alternative B's cuts + sculpted hilltop rock & crags) confirms that **Alternative B's foundation and plateau strategy succeeds cleanly under Alternative A's spatial arrangement**:

| Metric | Pass 3 · Alt A ground (`groundA`) | Pass 3 · Refined (`refined`) | Result |
| --- | ---: | ---: | --- |
| Eastern plateau slab north edge (`X = 39.70`) | Y = 66.00 m | **Y = 52.00 m** (−14 m cut) | Eliminates 12.85 m cantilevered soffit overhang; solid rock support ≥ Z 58.0 m |
| Garden arcade foundation depth | Z = −9.0 m (73 m deep) | **Z = 56.0 m** (+65 m cut) | Leaves clean **8.00 m** bedrock embedment below Z 64.0 m |
| Pass 3 foundation air gaps (10 groups) | 0.000 m | **0.000 m** (8.0–23.1 m embed) | Zero floating geometry or exposed undersides |
| Right-hand block ground transition | Flat Z 64.0 m tabletop | **Sculpted crags Z 66–76 m** | Masonry emerges directly from multi-faceted cliff outcrops |
| Upper stair landing clearance to lantern | 2.17 m tread / 2.09 m cheek | **2.17 m tread / 2.09 m cheek** | More than double Pass 2 Alt A's pinched 0.95 m gap |

![Pass 3 eye-level and aerial spatial verification sheet](../renders/rear/pass3/spatial_sheet.jpg)

## Effect on the existing formal garden, aerial & lawn views

- **Formal garden (`garden.jpg`, `up.jpg`, `between.jpg`):** Articulating the SW garden-facing elevations of `HighRange` and `HighBlock`, aligning `HighBlock`'s back cleanly to N = 18.0 m (removing Pass 2's 1 m forward step), and articulating the battlements, pilasters and pointed lancets transforms the looming blank orange wall of Pass 2 into a convincing Gothic continuation of the castle. The 11.65 m separation remains an open, paved outdoor courtyard at Z 64.0 m with no invented cloister or doorway.
- **Locked aerial (`above.png`):** All four 25 × 25 px edge patches at the measured garden arcade crowns `(279,462)`, `(516,462)`, `(308,694)`, `(541,694)` remain **pixel-identical**. Zero pixels of the Great Hall or Formal Gardens are occluded.
- **Locked lawn (`below.png`):** All **1,850/1,850** sky pixels in the skybridge opening (`x1005–1041, v140–189`) survive intact, and **0** sky pixels above `v = 190` are lost.

## Upper landing, terrain & circulation resolution

- **Lantern clearance & stair head:** Replacing Pass 2's 13.2 m diameter octagonal lantern with the measured 8.6 × 8.2 m cardinal lower shaft pulls the ground-level masonry face back ~2 m while keeping the cantilevered upper belfry at full winter width. This lets the upper stair head (`Z 64.0 → 56.44`, two flights of 21 rises, 180 mm rise, 344 mm tread, 3.4 m width, 3.2 m landings, framed by stone cheek parapets) shift slightly to `SD = (31.80, 209.50)` while **increasing lantern-to-landing clearance from 0.95 m to 2.17 m (2.09 m to outer cheek)**.
- **Stair-head vertical residual:** Shifting `D` from 209.0 to 209.5 m trims the stair-head winter vertical offset from +34.7 px to **+27.1 px** (`(3918.7, 1667.1)` vs `(3920, 1640)`). Ray intersection proves that at Z = 64.0 m, pixel `(3920, 1640)` projects to `D = 218.89 m` — directly inside the projecting lantern's axis (`D = 219.9 m`). Reducing that ~27 px residual further without moving the lantern or stepping the terrace above Z = 64.0 m is geometrically impossible under Camera A; we preserve the Z 64.0 m terrace and 2.17 m clearance.
- **Retaining bends:** Buttressed upper retaining walls with stone copings and the central bastion pier track winter bends `(4364, 1465)` and `(4977, 1523)` within **−5.8, +0.3 px** and **−0.6, −0.4 px**.

## Verification summary

Both reopened Pass 3 scenes (`build/study/pass3/refined/pass3.blend` and `build/study/pass3/groundA/pass3.blend`) passed every automated gate and probe:

- **Mesh & scene hygiene:** 1,231 mesh objects (`refined`), zero scale, non-manifold, boundary or inverted-normal failures across all 1,300+ generated closed Pass 3 solids.
- **Playable campus preservation:** 27/27 waypoints, 825/825 walk capsule samples, 3/3 existing stair systems, 9/9 interior sockets (plus 3 m exterior approach rays — zero blockers), 7/7 protected interior volumes, 45 Hall approach samples and 7,755 floor probes (2.682 m central headroom), exterior joins and meadow roots all passed.
- **Pass 3 circulation & support probes:** Zero misses and zero centreline obstacles across upper stair (135 samples), intermediate 11.65 m courtyard (213 samples, 0.000 m deviation), third garden arch to blind NW wall (165 samples, 0.060 m max deviation), context approach road (822 samples) and lower flight (93 samples).
- **Cameras locked:** Original `above` and `below` cameras and frozen rear Camera A & B matrices and lenses verified unchanged.

## Remaining discrepancies & Pass 4 handoff

- **Carried forward intentionally:** Camera B remains an independent depth counterexample (high range shifts rightward and lantern/needle tips leave the top edge under Camera B's 32°/31 mm pose). Existing clock-tower cap, tall-tower shaft register spacing (~9 m vs 14 m) and exposed round-tower/skybridge conflict remain unchanged per the Pass 2 owner decision.
- **Inferred / deferred details:** SW garden-facing articulation of `HighRange`/`HighBlock`, intermediate courtyard paving, internal roof seats, fine window tracery, individual masonry coursing, slate lapping, foliage and snow are deferred to Pass 6 / production. The ~7.54 m drop between the upper stair foot (Z 56.44 m) and lower detached flight (Z 48.90 m) remains deferred to Pass 5.
- **Next — Pass 4 (Left approach & middle roofs):** Start from `build/study/pass3/refined/pass3.blend` (or rebuild via `make rear-pass3`). Replace `Rear • Pass 2 • Context` left-approach and middle-roof blockouts (`WestCone`, `InnerCone`, `LeftLantern`, `LeftGable`, `LeftShoulder`, `BackRoof`, `Middle`, `Step`, `Cross`, `MiddleSpire`, `EndGable`, `BellPeak`, road bench) with coherent architectural shells while holding the Pass 3 high range, towers, right-hand block and refined terrain fixed. Verify the road bend at eye height, gap beside the tall shaft, lawn eastern skyline and Hall roof before moving to Pass 5's foreground enclosure and lower descent.

## Reproduction

Run `make rear-pass3` (requires `build/study/rear/rear.blend` from `make rear`). Run `make check` for all host unit tests (including `src.rear.test_pass3`), reference verification and link checks.
