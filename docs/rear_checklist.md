# Rear campus checklist

[Priority details and acceptance tests](rear_priorities.md) · [Study notes](rear_study.md)

**24 of 63 reviewed and resolved.** Checked items are closed for this study. Unchecked items are open. Keep any accepted differences in the priority notes. Publication requires separate approval.

**Left approach complete for this study.** [W6–W8](rear_priorities.md#left-approach-study) were approved on 19 December 2026. Open `build/w678/index.html` for the comparisons. The skyline discrepancy remains open for reconciliation before publication.

## Greybox sync

Start the next study from the approved combined scene `build/m59/final/approach.blend` (SHA-256 prefix `fa6a6d4a4dc54419`). Keep `build/m14/final/approach.blend` (SHA-256 prefix `6808c1136c3baf6a`) as the rollback copy.

The last promoted layout is `build/castle_greybox.blend` (SHA-256 `0a918695540b0741`, 143 meshes), with `specs/masterplan.json` (SHA-256 `ae02135eb36ccbfa`), [shared parameters](../src/greybox/promoted_layout.py) and Metal-rendered `renders/phase1/` views. The previous promotion covered U1–U4, L1–L3, W5 and W2–W3. W6–W8 and M1–M9 still need layout review. Layout tasks are separate from the 63 study priorities.

| Accepted features | Layout status | What to carry forward |
| --- | --- | --- |
| U1–U4 | Promoted (`0a918695540b0741`) | Tower footprints and roof profiles, level upper bridge (`Z = 110.04`), open arch, landings, 5-bay stepped curtain, flanking turrets and stair reserve (`STR_RoundGrandTower`, `STR_SkybridgeArch`, `STR_TallGrandTower`). Lawn daylight preserved (`1,850/1,850`). |
| L1–L3 | Promoted (`0a918695540b0741`) | Independent castle landing (`STR_RearCastleStair`), rocky banks & valley cut (`TER_RearCrossingBank`, `TER_DistantValley`), 14 m open lower span & graded approach (`STR_RearLowerBridge`) and 3-flight hillside steps (`STR_RearHillsideSteps`). Hairpin kept out. |
| W1 | Detail only | Retain the belfry dressings in the study and repeat the protected skyline check when the tower mass changes. |
| W4 | Detail only | Keep the hollow bell, clapper and supports in the detailed study. Preserve the open chamber. |
| W5 | Promoted (`0a918695540b0741`) | Narrower octagonal crown roof profile, low parapet and four corner piers carried into `STR_ClockBellTower` (`z >= 118.60`). Individual slates and metalwork stay in the study. |
| W2–W3 | Promoted (`0a918695540b0741`) | True 1:1 east wing (`STR_EastConicalTower`, `STR_EastGothicWing`, `STR_EastSpireTower`), fitted battered plinths, two-stage stepped connecting gallery, tucked hipped return (`STR_EastWingReturn`), trimmed plateau slab (`X <= 85.0`), sculpted approach shoulder, receding eastern hillside & south bedrock promontory (`TER_MainCliffCampus`) and relocated upper-east `FOL_Cluster_C05` lobes. Individual slates, dressings and planting stay in the study. |
| W6 | Pending promotion | Carry the lantern shaft, four stage heights, gallery and cap profile into the layout. Keep tracery, glazing, rail detail and lit bays in the study. |
| W7 | Pending promotion | Preserve the twin cone tips, stepped gable, main openings and 1.34 m shoulder projection with its roof. Keep slit dressings, mullions and coping joints in the study. |
| W8 | Pending promotion | Preserve the graded centreline, 4 m minimum width, widened Z 71 m landing, low end wall, inner return, edge protection and terrain contacts. Keep lamps, individual stones and planting in the study. |
| M1 | Pending promotion | Preserve the west return, main roof span, paired dormer openings, eastern skew and lower tie. Keep flashing and coping joints in the study. |
| M2 | Pending promotion | Carry the attic, battlement, ridge lantern and flue masses at the accepted heights to preserve the lawn skyline. Keep lantern posts and pots in the study. |
| M3 | Pending promotion | Preserve the seven-bay roof profile, stepped ends and narrower hipped return set back 1.80 m. Keep corbels and leadwork in the study. |
| M4 | Pending promotion | Preserve the 3.40 m pier pitch, seven pointed openings, sill heights and reveal depth. Keep tracery, glazing and mouldings in the study. |
| M5 | Pending promotion | Preserve the stepped profiles, low rear hip, clearance to the seven windows and corbelled return. Keep coping joints and flashing in the study. |
| M6 | Pending promotion | Carry the two dormer pairs, lower triple and flue masses into the roof layout. Keep pots, leadwork and window dressings in the study. |
| M7 | Pending promotion | Preserve the tapered shaft, crown envelope, finial position and neighbouring stair and porch roofs. Keep ribs, screen and slit trim in the study. |
| M8 | Pending promotion | Preserve the narrower hip, inset return, stepped bay, connecting roof and chamfered porch clear of both raked walls. Keep gutter and pier dressings in the study. |
| M9 | Pending promotion | Preserve Z 64 m, 3 m clear width, two closed door positions and 100 mm thresholds. Keep glass, ironwork and drainage trim in the study. |

Update this table after each accepted batch. Record the verified layout revision when promoted. Reconcile pending items [before Unreal integration](../AGENTS.md#keep-the-greybox-current).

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

- [ ] H1 — High Lantern roof
- [ ] H2 — Main opening, glazing and light
- [ ] H3 — Balcony and shoulder
- [ ] H4 — Tower body
- [ ] H5 — Cone and far peak
- [ ] H6 — Forehouse
- [ ] H7 — Upper gallery rows
- [ ] H8 — Lower arcade
- [ ] H9 — Keep skyline
- [ ] H10 — Keep elevations
- [ ] H11 — Needle and outshot
- [ ] H12 — Garden join

## P1 · [Terraces](rear_priorities.md#terraces)

- [ ] T1 — Upper stair alignment
- [ ] T2 — Wall bends
- [ ] T3 — Missing low shelves
- [ ] T4 — Western rakes
- [ ] T5 — Upper platform
- [ ] T6 — Rock and edge finish

## P1 · [Foreground enclosure](rear_priorities.md#foreground-enclosure)

- [ ] F1 — Main drum
- [ ] F2 — Drum crown and satellite
- [ ] F3 — Chimney house
- [ ] F4 — Curtain and rake
- [ ] F5 — Projecting guard bay
- [ ] F6 — Turret positions
- [ ] F7 — Bastion face
- [ ] F8 — Rock contact and rear

## P2 · [Landscape](rear_priorities.md#landscape)

- [ ] R1 — Ravine
- [ ] R2 — Rock contacts
- [ ] R3 — Mountain profiles
- [ ] R4 — Valley woodland
- [ ] R5 — Approach woodland
- [ ] R6 — Bastion and keep planting
- [ ] R7 — Meadow
- [ ] R8 — Meadow path

## Across all areas · [Finishes](rear_priorities.md#finishes)

- [ ] S1 — Stone scale
- [ ] S2 — Openings
- [ ] S3 — Slate
- [ ] S4 — Paving and coping
- [ ] S5 — Weathering and light
