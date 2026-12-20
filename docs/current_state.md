# Castle · Current state

20 December 2026, audited against the working tree. **Phase 1, Gate 2 awaits owner approval of exterior placement and proportions.** Layout parity, final review and UE5 production remain open.

## Progress

| Work | Status |
| --- | --- |
| Phase 0 foundations | Masterplan, metre scale, camera locks, UE kit specification and Blender generators exist. |
| Original campus | Seven-layer exterior built and measured. Great Hall symmetry and recessed roses approved on 19 December. Remaining visual issues are in the [campus review](visual_study.md#results-and-limits). |
| Rear exterior study | **60/63 visually approved** (95%). U, L, W, M, H, T, F, R groups plus S2 (openings) and S4 (paving/coping) closed. Three [finishes](rear_priorities.md#finishes) open (S1, S3, S5). |
| Layout promotion | **All 48 structural rear items (of 58 structural-eligible approved) + Great Hall symmetry + `STR_GardenArcade` promoted** in `e5db0751e709e186` (S2/S4 add detail/UV/finish routing and study-only slit surrounds; 12 approved rear items are detail/planting only). L1/T1, L3, T5, M9 alley and R3 parity issues resolved and verified. See the [layout register](rear_checklist.md#greybox-sync). |
| Publication and reproduction | Both public viewers and checkpoints predate the accepted work. Current `make check` is blocked. |
| UE5 production | Pending Gate 2 layout approval. The [kit contract](../specs/kit_catalog.json) is provisional. Modular assets, interiors, LODs, collision, UVs, material bakes and export/import verification remain to do. |

## Which files to open

Paths under `build/` are machine-local except the tracked greybox. Hashes are SHA-256 prefixes.

| Purpose | File or viewer |
| --- | --- |
| Latest owner-accepted combined scene | `build/s2s4/candidate/approach.blend` (`c301bb54c24f7424`). Review `build/s2s4/index.html` |
| Latest promoted working layout | `build/castle_greybox.blend` (`e5db0751e709e186`, 166 meshes). `specs/masterplan.json` (`d16b99d439a60956`) |
| Rear generator input after promotion | `build/study/rear/rear.blend` (`26f5a30649751eca`) |
| Accepted Hall study | `build/hall2/GreatHall.blend`, `build/study/hall_roses/castle_study.blend`. [Hall review](visual_study.md#great-hall-approved-study--19-december-2026) |
| Rollback scenes | `build/tfr/phase2/approach.blend` (`bf9e0decb7263877`), `build/h512/final/approach.blend` (`d4b6a93030d7690a`), `build/tfr/phase1b/approach.blend` (`932a9a161d54ac12`), `build/h14/final/approach.blend` (`ecc5e27861baf7df`) |
| Historical public evidence | [Campus viewer](../renders/study/index.html) and [rear viewer](../renders/rear/index.html). Standard `build/study/campus/castle_study.blend` and `build/study/rear_landscape/landscape.blend` also predate the latest approvals. |

The T/F/R refinements and layout promotion (`e5db0751e709e186`) are committed at `a37ae21`. S2 (openings) and S4 (paving/coping) are approved over `a37ae21` (`src/rear/` only; `build/castle_greybox.blend` and `build/study/rear/rear.blend` unchanged). Preserve the local accepted scene and evidence.

## Verified and outstanding

- **Layout promotion & parity verified (`e5db0751e709e186`).** `make test` `56/56` passed (including closed/outward solid checks on all 25 rear layout proxy groups). `make base-check` passed (`166/166` `layout_sync`, Gates 1–4 PASS, `520,650` tris, `825` lawn-route samples, `9/9` sockets, `7` interior volumes, `check_bay_cap.py` PASS) with Metal-rendered `renders/phase1/` QA plates. `make draft` (`9/9`) and refreshed `build/study/rear/rear.blend` (`26f5a30649751eca`, reopened cameras + `9/9`) passed. All 10 promoted greybox rear routes verified (`castle_stair`, `skybridge`, `lower_bridge`, `lower`, `hillside`, `east_stairs`, `enclosure_walk`, `bend_stairs`, `middle_alley` all `0` off-level >25 mm / `0` misses / `0` obstacles; `approach_road` matches accepted `phase2` identically). Fresh `assemble.build_shells()` from `rear.blend` matched `build/tfr/phase2/approach.blend` with `1,305` common objects, `0` `old_only`, `0` `new_only`, `0` remaining proxies or proxy slates, `0` `TER_DistantValley` vertices differing >1 mm (`mean_abs_dz=0.000000`), `0` `below.png` sky loss above row 190, and `0/0/0/0` aerial crown changes.
- **S2/S4 openings, paving and coping verified (`build/s2s4/candidate/approach.blend`, `c301bb54c24f7424`).** `make test` `58/58`. `verify_s2_openings()`: explicit dark-role routing across 856 `MAT_DARK` solids (112 moved out of `GLASS`: +103 `VOID`, +9 `MAT_Greybox_Stone_Dark` tympana; `ValueError` guard on fallthroughs) and 40/40 exposed opening probes ≥ 95.0 mm reveal. `verify_s4_paving_and_coping()`: 1,788 `MAT_PAVING` faces ≤ 1.91% edge error (13/7.8 m local run, `ApproachRoad_Deck` V-align 0.9996, `Drum_WalkBench` radial V-align 0.9962), 56,044 `MAT_TRIM` faces ≤ 12.79% (6.4×5.4 m `Freestone`), 53/53 nosings ≥ 50 mm overlap, zero non-stair `Study_Nosing`. Reopened `verify_reopened.py` passed (`rear_geometry` `ecc5889e38423e8d` invariant, `full_scene` `52d797a4a4b93350`, `1,759` objects, `85,618` mapped faces, 11/11 walks & swept corridors, 44/44 foundations, 0/9 door blockers, 825 lawn-route samples, 0 new sky loss above row 190 across structural/mountains/planted, 1,850/1,850 bridge daylight, 0/0/0/0 aerial crown changes, 0 floating roots, 0 stone overlaps, 0 walk hits).
- **Diagnosed shared `src/greybox/` Z-fighting (left untouched).** `STR_ClockBellTower` (`src/greybox/campus_massing.py:2731-2745`) shares exact outer planes between 4 corner pilasters and shaft walls (`road (800, 750)` hits both at 43.57209 m); `TER_MainCliffCampus` (1,720 quads, `Z=64.00000..64.00014`) is coplanar with `STR_CampusPlateauSlabs` (6 polys, `Z=64.00000`).
- Retained T/F/R detailed-scene checks (`build/tfr/phase2/verify_report.json`): 825 lawn-route samples, nine clear sockets, 11 rear swept strips, 44 foundations, 3,009 planting walk samples and 550 meadow-path samples without failures.
- Open design/circulation items: Keep deck circulation remains unresolved (`1.56 m` parapet cap pinch). Decide whether other inferred decks and meadow steps become playable routes.
- Fresh campus mask comparison found five belfry sky-loss pixels, 1,850/1,850 clear bridge pixels and four unchanged aerial crown masks. Earlier 38-pixel EastLanterns loss was absent. T/F/R zero-new-loss compares its frozen predecessor. Preserve both tests.
- Accepted visual residuals are recorded with the [T/F/R review](rear_priorities.md#terraces-enclosure-and-landscape-study), including close woodland, grass, terrain skirt/mound and existing black render panels. Other campus issues include intersecting masonry, solid window backs, depth uncertainty and the roughly 50 px upper lawn stair offset in the December baseline.
- Reference intake passes (seven PNGs, 41 routes). The [lake view](visual_study.md#lake-view) is registered as independent secondary evidence with local coordinates. Checkpoint blockers remain: the original checkpoint expects layout `556250bc6229` (plus old masterplan, model and verification hashes), and the rear checkpoint expects inputs `a756a6419e94` while current inputs are `812e22e1e3e6`. Archive fingerprints and links passed. Full publication/reproduction awaits approval.

## Next batches

1. In the exterior study, finish S1 stone scale, S3 slate and S5 weathering/light. Optionally fix the diagnosed shared `src/greybox/` Z-fighting (`STR_ClockBellTower` corner pilasters and `TER_MainCliffCampus` vs `STR_CampusPlateauSlabs`), address the remaining 5-px belfry skyline discrepancy and resolve keep-deck circulation/depth decisions needed for Gate 2.
2. Seek explicit Gate 2 sign-off and the separate publication approval. Refresh both studies, rerun final verification and reproduce against the new checkpoint. After Gate 2 approval, begin Z01 modular production, followed by Z02, Z03 and interiors.

For work instructions use [AGENTS.md](../AGENTS.md) and the [refinement pipeline](refinement.md). The checklist owns feature and promotion status. The priority and visual-study notes retain measurements and past reviews.
