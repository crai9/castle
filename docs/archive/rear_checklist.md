# Rear campus checklist

> Historical record. Use [current state](../current_state.md) for accepted inputs and [the agent guide](../../AGENTS.md) for current procedures.

[Priority details and acceptance tests](rear_priorities.md) · [Study notes](rear_study.md)

> Paths under `build/` other than the tracked `build/castle_greybox.blend` are machine-local ignored artifacts (review viewers, intermediate scenes, and batch scripts).

**63 of 63 visually reviewed and resolved.** Checked items are closed for the detailed study. Layout and publication have separate status. See [current state](../current_state.md) for the latest audit.

**Weathering, light and optional finishes complete for this study.** [S5](rear_priorities.md#weathering-and-light-study) was approved on 20 December 2026 (`build/s5/index.html`), the [rear bank study](rear_priorities.md#rear-bank-study) the same day, and all [photorealism finishes §§1–10](rear_priorities.md#rear-photorealism-finishes) (plus Stage 3 `gate` lip moss tint and opt-in §8 `T2` daylight alternative) on 22 December 2026 (`build/banks2/index.html`, `build/slate/index.html`, `build/timber_iron/index.html`, `build/atmos/index.html`, `build/wave2/index.html`).

**Slate complete for this study.** [S3](rear_priorities.md#slate-study) was approved on 20 December 2026 (`build/s3/index.html`).

**Stone scale complete for this study.** [S1](rear_priorities.md#stone-scale-study) was approved on 20 December 2026 (`build/s1/index.html`).

**Openings and paving/coping complete for this study.** [S2 and S4](rear_priorities.md#openings-paving-and-coping-study) were approved on 20 December 2026 (`build/s2s4/index.html`).

**Terraces, foreground enclosure and landscape complete for this study.** [T1–T6, F1–F8 and R1–R8](rear_priorities.md#terraces-enclosure-and-landscape-study) were approved on 20 December 2026 (`build/tfr/index.html`).

## Greybox sync

The [current state](../current_state.md#which-files-to-open) identifies the accepted scene, rollback and current generator input. **All 48 structural rear items plus Great Hall symmetry (`hall_layout.py`), `STR_GardenArcade` (`study/range.py`), shared `src/greybox/` Z-fighting repairs and W5 belfry pier sync are promoted in `build/castle_greybox.blend` (`357b7a660913caed`, 166 meshes).** Fifteen approved rear items (including S1–S5 materials, physical slates, roles, UVs and study-only slit surrounds) remain detail/planting only.

**22 December Z-fighting & W5 belfry promotion (`357b7a660913caed`):**

- `STR_ClockBellTower` lower shaft walls partitioned cleanly between the four `2.10 × 2.10 m` corner pilasters (`X = 62.2 / 67.8`, `Y = 13.2 / 18.8`; outer-plane overlaps `12 → 0`, `road` grid ties `14/12/14 → 0/0/0`).
- `TER_MainCliffCampus` clamped `<= 63.82 m` under shared `pl.T5_PLATEAU_SLAB_BOXES` (`0.6 m` smoothstep; BVH overlaps vs T5 slabs `532 → 0`, `wing` grid ties `7/7/7 → 0/0/0`, `0` interior rays `>= 63.99 m`).
- Option 1 W5 pier sync (`BELFRY_PIER_CAP_W = 2.21`, `BELFRY_PIER_CAP_Z = (120.77, 120.96)`, `BELFRY_PINNACLE_PROFILE`) drives `below.png` sky loss above row 190 **`5 → 0 px`** against refreshed `build/study/rear/study.npz`.
- `make test` (`58/58`), `make base-check` (`166/166` `layout_sync`, Gates 1–4 PASS, `check_bay_cap.py` PASS), `make draft` (`9/9` PASS), refreshed `build/study/rear/rear.blend` (`255a4fe8f02350e3`, `9/9` PASS), and accepted combined rear scene `build/greybox_zfight/rear_candidate/approach.blend` (`97437106af3e85d5`, `0` sky loss, `0` ties) all passed.

**20 December promotion & parity verification (`e5db0751e709e186`):**

- L1/T1, L3, T5 and M9 circulation parity resolved: `STR_RearCastleStair`, `STR_RearLowerBridge`, `STR_RearHillsideSteps`, `STR_RearTerraces`, `STR_RearEnclosure` and `TER_RearCrossingBank` consume the shared deterministic rear builders (`rear_layout.py`, `terrain.rock_hill`), and obsolete `FOL_Backdrop_North` lobes overlapping the rear ranges and M9 alley were pruned. All 10 promoted greybox rear routes pass (`castle_stair`, `skybridge`, `lower_bridge`, `lower`, `hillside`, `east_stairs`, `enclosure_walk`, `bend_stairs`, `middle_alley` all `0` off-level >25 mm / `0` misses / `0` obstacles; `approach_road` matches accepted `phase2` identically).
- R3 valley parity resolved: `TER_DistantValley` evaluates the compounded gully, western mound and single R3 wedge once via `eval_valley_layout_z` (`rear_valley_layout = True`), skipped by `study/ascent.py`, `assemble._cut_valley` and `mountains.sculpt_valley_wedge` (`0` vertices differing >1 mm vs `build/tfr/phase2/approach.blend`, `mean_abs_dz=0.000000`).
- W6–W8, M1–M9, H1–H3, H5–H11, Great Hall symmetry and `STR_GardenArcade` promoted via shared generators (`rear_approach_layout.py`, `rear_high_layout.py`, `hall_layout.py`, `study/range.py`). `assemble.build_shells()` retires all `rear_layout_proxy` objects and all `.001+` suffixed `STUDY_Slate_` buckets (`0` duplicate proxies, `0` leaked slates, `0` `old_only`/`new_only` vs `phase2`, `0` `below.png` sky loss above row 190, `0/0/0/0` aerial crown changes).
- `make test` (`56/56`), `make base-check` (`166/166` `layout_sync`, Gates 1–4 PASS, `check_bay_cap.py` PASS), `make draft` (`9/9`) and refreshed `build/study/rear/rear.blend` (`26f5a30649751eca`, `9/9`) all passed.

| Accepted features | Layout status | What to carry forward |
| --- | --- | --- |
| Great Hall (`hall1`) | Promoted (`e5db0751e709e186`) | Shared symmetry, portal opening, 11-bay gallery, paired belfries (`Y = 15.40 / 24.60`), paired aisles, flyer bearings/piers, centred nave (`Z = 86.95`) and lantern (`−39.4, 20`) in `hall_layout.py`. Recessed 240 mm roses (`hall2`), tracery and mouldings stay in the study. |
| U1–U4 | Promoted (`0a918695540b0741`) | Tower footprints and roof profiles, level upper bridge (`Z = 110.04`), open arch, landings, 5-bay stepped curtain, flanking turrets and stair reserve (`STR_RoundGrandTower`, `STR_SkybridgeArch`, `STR_TallGrandTower`). Lawn daylight preserved (`1,850/1,850`). |
| L1–L3 | Promoted (`e5db0751e709e186`) | Shared-source castle stair (`STR_RearCastleStair`), accepted rear hill (`TER_RearCrossingBank`, `TER_DistantValley`), 14 m open lower span & graded approach (`STR_RearLowerBridge`) and 3-flight hillside steps (`STR_RearHillsideSteps`). Hairpin kept out; circulation parity verified (`0` off-level). |
| W1 | Detail only | Retain the belfry dressings in the study and repeat the protected skyline check when the tower mass changes. |
| W4 | Detail only | Keep the hollow bell, clapper and supports in the detailed study. Preserve the open chamber. |
| W5 | Promoted (`357b7a660913caed`) | Narrower octagonal crown roof profile, low parapet, four corner piers with `2.21 m` cornice caps (`Z = 120.77..120.96`), 2-stage lofted octagonal pinnacles (`120.96..122.24..124.02`, **`0` sky loss** vs refreshed campus), and partitioned lower shaft/pilasters in `STR_ClockBellTower`. Individual slates and metalwork stay in the study. |
| W2–W3 | Promoted (`0a918695540b0741`) | True 1:1 east wing (`STR_EastConicalTower`, `STR_EastGothicWing`, `STR_EastSpireTower`), fitted battered plinths, two-stage stepped connecting gallery, tucked hipped return (`STR_EastWingReturn`), trimmed plateau slab (`X <= 85.0`), sculpted approach shoulder, receding eastern hillside & south bedrock promontory (`TER_MainCliffCampus`) and relocated upper-east `FOL_Cluster_C05` lobes. Individual slates, dressings and planting stay in the study. |
| W6 | Promoted (`e5db0751e709e186`) | Lantern shaft, four stage heights, gallery and cap profile (`STR_RearApproachLantern` via `rear_approach_layout.py`). Tracery, glazing, rail detail and lit bays stay in the study. |
| W7 | Promoted (`e5db0751e709e186`) | Twin cone tips, stepped gable, main openings and 1.34 m shoulder projection with roof (`STR_RearApproachCones`, `STR_RearApproachGable`). Slit dressings, mullions and coping joints stay in the study. |
| W8 | Promoted (`e5db0751e709e186`) | Graded centreline, 4 m minimum width, widened Z 71 m landing, low end wall, inner return, unjointed guard masses and rock bench (`STR_RearApproachRoad`, `TER_RearApproachBench`). Lamps, individual stones and planting stay in the study. |
| M1–M9 | Promoted (`e5db0751e709e186`) | West return, attic/battlement/flue masses, 7-bay roof & 3.40 m piers, stepped fronts, dormer/flue masses, tapered spire, east return/porch, and clear Z 64 m / 3 m alley with closed doors & thresholds (`STR_RearMiddle*` via `rear_approach_layout.py`). Flashing, pots, tracery, glass and ironwork stay in the study. |
| H1–H3 | Promoted (`e5db0751e709e186`) | High Lantern hip, dormer masses, cage posts, main & side openings, shoulder, projecting slab, consoles and rail envelope (`STR_RearHighLantern` via `rear_high_layout.py`). Finials, tracery, lighting and dressings stay in the study. |
| H4 | Detail only | Retain the shaft axis and taper. Keep shallow slit recesses, masonry relief and drain in the study. |
| H5–H11 | Promoted (`e5db0751e709e186`) | Flared cone, far peak, forehouse, 0.20 m shifted gallery bays, blind lower arcade, keep hip/parapets/chimneys, 225 mm room bay recesses, needle, outshot, upper retaining and `STR_GardenArcade` front (`STR_RearHigh*` via `rear_high_layout.py`, `study/range.py`). Keep deck (`1.56 m` pinch) approved as **Option A** (scenic non-playable roof + sealed hatch for Gate 2 exterior). |
| H12 | Detail only | Keep the garden front, wall contacts and approach fixed. Retain the rear recess dressings and capital in the study. |
| T1–T5 | Promoted (`e5db0751e709e186`) | Shared-source flush open apron (`STR_RearCastleStair`), wall bends, staggered Tier 2/3 shelves, western rakes, stepped `BendYard` decks (11 risers) and 2-flight east descent stair (`STR_RearTerraces` via `rear_layout.py`). Verified `0` off-level / `0` obstacles. |
| T6 | Detail only | Inclined rock outcrops, flush nosings, tapered gravel verges and Gothic iron lamp frames stay in the detailed study. |
| F1–F8 | Promoted (`e5db0751e709e186`) | Shared-source drum, satellite turret, 24° chimney house, curtain wall & inner apron, guard bay, depth-ordered cluster turrets, bastion core/blind gate and right return (`STR_RearEnclosure` via `rear_layout.py`). Finials, shields, pots, tracery and outcrops stay in the study. |
| R1–R2 | Promoted terrain (`e5db0751e709e186`) | Measured accepted rear hill with road, stair, tiered bench and sightline cuts (`TER_RearCrossingBank` via `terrain.rock_hill`). Crushed ravine slabs, talus and blended cliff outcrops stay in the detailed study. |
| R3 | Promoted (`e5db0751e709e186`) | Single-evaluation valley relief (`eval_valley_layout_z` on `TER_DistantValley`, `rear_valley_layout = True`), verified `0` vertices differing >1 mm vs `phase2`. Distant 3-layer `Rear mountain ranges` and mountain woodland stay in the detailed study. |
| R4–R6 | Detail / planting only | Valley woodland (`STUDY_Ground_ValleyCanopy` hidden), approach woodland (`Z <= 79.6 m`), and bastion/keep/L3 specimen planting stay in the detailed study. |
| R7–R8 | Detail / planting only | Meadow undulations, boulders, deadfall, rough grass/tussocks and four contour-fitted partly buried meadow-path step runs stay in the detailed study (independent of L3). |
| S1 | Detail only | Rear-only `Rear_Rubble` (21/6.0 m), `Rear_Quoin`/`Rear_Coping` (13/5.4 m), inherited mesh reprojections (`STUDY_Range_GardenArcade`, `STR_CampusPlateauSlabs`) and cylindrical tower UVs stay in `src/rear/finish.py`. |
| S3 | Detail only | Physical 189 mm lapped `STUDY_RivenSlate` tiles (`145,288` tiles / `559` batches over `38` rear decks) and `38` closed `masonry.LEAD` trim objects (`STUDY_Slate_Lead_*`) stay in `src/rear/roofing.py` & `src/rear/finish.py`. |
| S2, S4 | Detail only | Explicit `MAT_DARK` roles (`VOID`/`GLASS`/`WOOD`/`METAL`/`MAT_Greybox_Stone_Dark`), study-only `MAT_TRIM` slit surrounds (120–165 mm reveals) and local/radial/mitred `Study_Metres` UVs + clamped stair wear stay in `src/rear/`. Shared `STR_ClockBellTower` / plateau Z-fighting fixed and promoted in `357b7a660913caed` (`0` coplanar ties). |
| S5 | Detail only | Local rock and drip distances, polished bevels and occupied leaded panes stay in `src/rear/weathering.py` and `src/rear/finish.py`. No new geometry, lighting rig or planting. |
| Post-S5 banks | Detail only | Approved 20 December. Rock shelves, loose stones, grass, ferns, soil blending and lime shading stay in the detailed assembly. No footprint, walking surface or collision change. Excluded from the 63 checklist items. |
| Post-S5 finishes (§§1–6) | Detail only | Approved 22 December (`a6b339db6fc89817`, `build/banks2/index.html`, `build/slate/index.html`). Near shrubs, corner/jamb masonry relief, bank lips/grit, room window grouping, route traffic wear, `Rear_RivenSlate`, `Rear_RoofLead` and stepped flashing stay in the detailed assembly. No greybox, footprint or collision change. Excluded from the 63 checklist items. |
| Post-S5 finishes (§§7–10) | Detail only | Approved 22 December (`7f88915158bd54e1`, opt-in §8 `T2` `6015bdb137a0dc6f`; `build/timber_iron/index.html`, `build/atmos/index.html`, `build/wave2/index.html`). `STUDY_Timber_GateDetail`, `STUDY_Iron_LampHardware`, `Rear_GateOak`/`Rear_WroughtIron`/`Rear_LampBronze`/`Rear_LanternGlass`/`Rear_LampCore`, opt-in `src/rear/atmosphere.py` (`T2`), `Rear_RunoffMap`/`Rear_Splash`, `Rear_BankLipRock`, `Rear_IdentityMap`, active-stack soot, `STUDY_Iron_IdentityFixings` and `STUDY_Foliage_WallIvy` stay in the detailed assembly. No greybox, footprint, default rig or collision change. Excluded from the 63 checklist items. |

Update this table after each accepted batch. Record the verified layout revision when promoted. Reconcile pending items [before Unreal integration](../../AGENTS.md#keep-the-greybox-current).

## P0 · [Upper bridge and towers](rear_priorities.md#upper-bridge)

- [x] U1 — Level bridge, bearings, landings and lower curtain
- [x] U2 — Steep cone, turret roofs and supported slate
- [x] U3 — Tower silhouette, windows and bands, with the winter offset accepted for this pass
- [x] U4 — Lawn arch opening and daylight

## P0 · [Lower bridge](rear_priorities.md#lower-bridge)

- [x] L1 — Independent castle landing and meadow route
- [x] L2 — Valley cut, rocky banks and open span
- [x] L3 — Masonry crossing, approaches, hillside steps and screening trees

## [Left approach](rear_priorities.md#left-approach) · W1 at P0, W2–W8 at P1

- [x] W1 — Protected lawn skyline and belfry dressings
- [x] W2 — East wing scale and foundations
- [x] W3 — Terminal roof and exposed return behind the twin cones
- [x] W4 — Bell chamber, clapper and daylight
- [x] W5 — Clock tower roof, crown and pinnacles
- [x] W6 — Left lantern tracery and openings
- [x] W7 — Twin cone window belts and stepped gable
- [x] W8 — Approach road, posts and edges

## P1 · [Middle campus](rear_priorities.md#middle-campus)

**Middle campus complete for this study.** [M1–M4](rear_priorities.md#middle-range-study) and [M5–M9](rear_priorities.md#middle-fronts-and-alley) were approved on 19 December 2026. Open `build/m14/index.html` and `build/m59/index.html` for the comparisons.

- [x] M1 — Long rear range
- [x] M2 — Skyline breaks, with the lower battlement and lantern accepted
- [x] M3 — Seven-bay roof
- [x] M4 — Seven tall windows
- [x] M5 — Stepped fronts
- [x] M6 — Dormers and flues
- [x] M7 — Middle spire
- [x] M8 — East return
- [x] M9 — Ground and rear elevations

## P1 · [High range](rear_priorities.md#high-range)

**H1–H4 approved on 20 December 2026.** Open `build/h14/index.html` for the winter comparisons, elevated roof and stair views. See the [High Lantern study](rear_priorities.md#high-lantern-study) for measurements and inferred details.

**H5–H12 approved on 20 December 2026.** Open `build/h512/index.html` for matched comparisons, the garden return, the view from below the keep and the [approved study measurements](rear_priorities.md#high-range-study).

- [x] H1 — High Lantern roof
- [x] H2 — Main opening, glazing and light
- [x] H3 — Balcony and shoulder
- [x] H4 — Tower body
- [x] H5 — Cone and far peak
- [x] H6 — Forehouse
- [x] H7 — Upper gallery rows
- [x] H8 — Lower arcade
- [x] H9 — Keep skyline
- [x] H10 — Keep elevations
- [x] H11 — Needle and outshot
- [x] H12 — Garden join

## P1 · [Terraces](rear_priorities.md#terraces)

**Terraces approved for this study (`build/tfr/index.html`, 20 December 2026).** T1–T5 layout masses and stairs promoted and verified in `e5db0751e709e186`.

- [x] T1 — Upper stair alignment
- [x] T2 — Wall bends
- [x] T3 — Missing low shelves
- [x] T4 — Western rakes
- [x] T5 — Upper platform
- [x] T6 — Rock and edge finish

## P1 · [Foreground enclosure](rear_priorities.md#foreground-enclosure)

**Foreground enclosure approved for this study (`build/tfr/index.html`, 20 December 2026).** F1–F8 layout masses promoted and verified in `e5db0751e709e186`.

- [x] F1 — Main drum
- [x] F2 — Drum crown and satellite
- [x] F3 — Chimney house
- [x] F4 — Curtain and rake
- [x] F5 — Projecting guard bay
- [x] F6 — Turret positions
- [x] F7 — Bastion face
- [x] F8 — Rock contact and rear

## P2 · [Landscape](rear_priorities.md#landscape)

**Landscape approved for this study (`build/tfr/index.html`, 20 December 2026).** R1–R3 valley/terrain contacts promoted and verified in `e5db0751e709e186`; R4–R8 remain detail/planting only.

- [x] R1 — Ravine
- [x] R2 — Rock contacts
- [x] R3 — Mountain profiles
- [x] R4 — Valley woodland
- [x] R5 — Approach woodland
- [x] R6 — Bastion and keep planting
- [x] R7 — Meadow
- [x] R8 — Meadow path

## Across all areas · [Finishes](rear_priorities.md#finishes)

- [x] S1 — Stone scale
- [x] S2 — Openings
- [x] S3 — Slate
- [x] S4 — Paving and coping
- [x] S5 — Weathering and light
