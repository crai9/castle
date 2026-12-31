# Castle · Current state

**31 December · [Z2 is the working baseline](z2.md).** Use the eastern High Lantern model for placement and camera work. Its geometry and camera fits are provisional. Start with `make check-z2` and keep the originals read-only. Review cleanup before starting the manual editing workspace. No visual approval, Gate 2 decision or publication is implied.

**Portable rebuild passed.** Two clean clones of the [private Z2 bundle](z2.md#two-machine-proof--31-december-2026) rebuilt both scenes on the Mac and Windows PC. [Review cleanup in Studio](http://127.0.0.1:8765/#page?file=build%2Fcomparisons%2Fz2-cleanup.html). Keep the v3 bundle, source and protected controls.

**Previous [installed structural pair](structure.md).** Use `build/structure/pairs/1ffbac5ba1a9f97e/candidate.blend` and `build/castle_greybox.blend`. The owner authorised a local correction to use the shared Z and Z2 campus, full lake, valley, terrain and waterfront arena. The installed pair omits the High Lantern. [Compare the six views in Castle Studio](http://127.0.0.1:8765/#board?file=build/comparisons/common-z.review.json). Rebuild with `make structure` and verify the installed pair with `make check-structure`. Visual acceptance, Gate 2 and publication remain open.

**Lake session.** Work from Z2. Keep the historical J, corrected Q, Z and Z2 scenes, controls and poses separate. Leave the proposed layout map out of camera fitting and registration. Next review the winter Clock Tower, the angular shoreline below the gallery, the rear mountain edge and the two High Lantern placements. Keep the stair reserve with the Clock Tower. Preserve the lawn walk and the accepted detail baseline.

**Earlier lake studies.** The [L3e decision](../studies/lake/L3e-western-drum-decision.md) kept J. Neither drum trial carried forward. [L3d J](../studies/lake/L3d-turrets-decision.md), [L3c T](../studies/lake/L3c-hillside-decision.md), [L3b E2](../studies/lake/L3b-arena-decision.md) and L2e W remain historical comparisons. Their provisional arena and landscape were superseded for the working pair.

**Replaying the older lake study only.** Freeze the combined scene (`build/lake/l3d/J/candidate.blend`) and layout (`build/lake/l3d/J/layout.blend`) against the manifest (`build/lake/l3d/measure/artifacts.json`). Retain T for the before comparison (`build/lake/l3d/index.html`). Run `make sessions` for the current checkout, claims and both queue states. Follow the [current render workflow](render_worker.md#lake-pairs) for new work.

**Private reconstruction review · 29 December.** Compare [Z and Z2 in Studio](http://127.0.0.1:8765/#review), use the named atlas and review the measurements (`build/lake/recon4/HANDOFF.md`). Both trials remove the forward Watch Tower, put the Chimney Range behind the Ivy Turret and connect the turret to the North Tower. The winter and eastern High Lantern placements remain alternatives. Preserve J, the corrected Q inputs and both trial pairs. Consult the retention inventory (`build/lake/recon4/retention/PLAN.md`) before cleanup. No approval or checkpoint changed.

**Studio.** Open [the local workspace](http://127.0.0.1:8765/) for Z2 inspection, image comparisons, named atlas, GPU progress and research updates. See the [Studio guide](studio.md). Run `make studio-notes` before a new pass. The local [incremental revisions](incremental.md), [visual scores](visual_scoring.md) and [historical archive](scene_archives.md) leave the four control and trial pairs intact. These checks do not promote geometry.

**Workspace.** Start with [offline checks](health.md) and the [storage guide](storage.md). `make check-reconstruction` replays the portable numerical controls without opening any working scene. Add `PRIVATE_ROOT=.` to check both designs against the frozen arrays. Use `make check-viewers` on the local comparisons. Seven reference PNGs are distributed with the code. The full study uses seven additional local originals.

**Building sessions · [Parallel detail workflow](parallel.md).** Owner-assigned close-ups can proceed independently against the same accepted assembly. Run `make sessions` for live claims. Keep all placement experiments with the lake session. A building handoff stays in its own worktree until integration.

Phase 1, Gate 2 awaits owner approval of exterior placement and proportions. Reversible exterior work can continue. Publication, reproduction and UE5 production remain pending.

## Progress

| Work | Status |
| --- | --- |
| Phase 0 foundations | Masterplan, metre scale, camera locks, UE kit specification and Blender generators exist. |
| Original campus | Seven-layer exterior built and measured. Great Hall symmetry and recessed roses approved on 19 December. Remaining visual issues are in the [campus review](archive/campus_review.md#results-and-limits). |
| Rear exterior study | [63/63 approved](archive/rear_checklist.md), including all finishes. See [December evidence](archive/rear_priorities.md) if a feature needs review. |
| R4 common layout | Installed locally on 31 December. The full water surface, terrain, arena, shared buildings and circulation agree with both study exports. The Clock Tower fits winter less well. See [measurements](structure.md). |
| Earlier layout promotion | **All 48 structural rear items plus Great Hall symmetry, `STR_GardenArcade`, shared `src/greybox/` Z-fighting repairs and W5 belfry pier sync promoted** in `357b7a660913caed`. The other 15 items cover detail, planting and finishes. `below.png` sky loss above row 190 is **`0`**. See the [layout register](archive/rear_checklist.md#greybox-sync). |
| Lake L0 | Survey only. Two provisional inspection cameras, 53 low-view picks and 66 higher-view picks. No generator edits, scene saves or promotions. |
| Lake L1 | D opens the channel and preserves the walk. Mean shoreline errors are 36 px low and 49 px higher. The far bend still misses by 219 px. Water elevation, lake extent and ridge distances remain open. No building trial or terrain change was promoted. |
| Lake L3d | J uses private `build/lake/l3d/code/` scripts `variant.py`, `rise.py` and `assemble.py`. S01 spans 80 px Low and 161 px Higher under the planting mask. The Higher eaves overlap by 37 px. Low tip offsets, the field tower identity, lawn silhouette and arena access remain open. |
| Lake L3e | [J retained](../studies/lake/L3e-western-drum-decision.md). D and B both hid 92% of the rear needle in Higher and added a roof behind both rear parapets. No geometry carried forward. Retain the viewer (`build/lake/l3e/index.html`) and [measurements](../studies/lake/l3e/measurements.md). |
| Publication and reproduction | Both public viewers and checkpoints predate the accepted work. Current `make check` is blocked. |
| UE5 production | Pending Gate 2 layout approval. The [kit contract](../specs/kit_catalog.json) is provisional. Modular assets, interiors, LODs, collision, UVs, material bakes and export/import verification remain to do. |

## Accepted geometry

**Accepted geometry is the reviewed baseline for comparison and rollback.** The owner-accepted combined scene defines reviewed architecture, detail, finishes and planting. The tracked greybox records the last structural promotion, including masses, openings, circulation and interior reserves. Check both [inputs](#which-files-to-open) separately. A detail approval does not automatically update the layout.

- **Protect the originals.** Preserve the accepted files, rollback copies, aerial and lawn camera locks, Rear A/B locks and the continuous, walkable route from lawn to Great Hall. Retain approved detailing and finishes wherever possible.
- **Test placement in candidates.** A reviewed building can still be in the wrong place. Under ignored `build/`, test positions, orientations, elevations, spacing, proportions, terraces and hillside depth against multiple views. Show what changes at neighbouring joins and along the walk.
- **Stop for review.** A successful experiment leaves the baseline intact. Visual acceptance, greybox promotion, Gate 2 and publication each require their own decision.

## Which files to open

Paths under `build/` are machine-local except the tracked greybox. The [lake archive](../studies/lake/README.md) preserves the L0–L3e scripts, decisions, selected evidence and L3f brief in Git. Resuming from J requires the local scene and layout. Hashes are SHA-256 prefixes. The [session input list](../specs/study/session_inputs.json) pins the full hashes for new worktrees. The integrator updates it alongside approved input changes.

| Purpose | File or viewer |
| --- | --- |
| Z2 working detail | `build/lake/recon4/Z2/candidate.blend` (`a711cb6c4f966ccc`) |
| Z2 working layout | `build/lake/recon4/Z2/layout.blend` (`03782b4d49db8773`) |
| Z2 inspection | `build/lake/recon4/review/linked/Z2-candidate-link.blend` and `Z2-layout-link.blend` |
| 22 December visual baseline and detail source | `build/greybox_zfight/rear_candidate/approach.blend` (`97437106af3e85d5`, `full` `452b47b8e1d65b5f`, `rear_geo` `83de560b443bc927`, default `below`/`above` rigs). Review `build/greybox_zfight/index.html`, `build/wave2/index.html`, `build/timber_iron/index.html` and `build/atmos/index.html`. Opt-in §8 `T2` showcase (pre-Z-fight): `build/wave2/daylight_alt/approach.blend` (`6015bdb137a0dc6f`) |
| Installed comparison layout | `build/castle_greybox.blend` (`086248879685ec36`, 790 meshes, 1,790,398 triangles). `specs/masterplan.json` (`d16b99d439a60956`) |
| Installed comparison detail | `build/structure/pairs/1ffbac5ba1a9f97e/candidate.blend` (`d972b045ef9cd985`). |
| Structural rollback | Pair `build/structure/pairs/15fc6863ee9b3871/` and the [verified rollback](structure.md#rollback). |
| Lake L0 evidence | Open `build/lake/l0/index.html` and `build/lake/l0_higher/index.html` locally. Each directory contains its own `lake-camera.json` and `inspection.json`. See the [survey record](lake_study.md#l0--survey-the-unchanged-castle) for input hashes, measurements and limits. |
| Earlier lake baseline · J | L3d combined scene (`build/lake/l3d/J/candidate.blend`) (`f6308727f17e7510`) and layout (`build/lake/l3d/J/layout.blend`) (`dd29df4a8326374a`). L3e frozen copies (`build/lake/l3e/measure/artifacts.json`) match. Keep E2 for attributing the inherited lawn obstruction. |
| Historical L2 starting point | L1 D (`build/lake/l1/index.html`) supplied the near hillside. See [L1 evidence](lake_study.md#l1-evidence) for hashes, scripts and comparisons. |
| Local rear generator input | `build/study/rear/rear.blend` (`65b647ef29a92054`, later rebuild). Its 9/9 report belongs to the previous layout. The earlier promotion recorded `255a4fe8f02350e3`. Use the accepted combined scene for lake comparisons. |
| Accepted Hall study | `build/hall2/GreatHall.blend`, `build/study/hall_roses/castle_study.blend`. [Hall review](archive/campus_review.md#great-hall-approved-study--19-december-2026) |
| Accepted detail rollback | Wave 2 §§7–10 · `build/wave2/candidate/approach.blend` (`7f88915158bd54e1`). Previous rollback: Stage 6B slate · `build/slate/candidate/approach.blend` (`a6b339db6fc89817`) |
| Historical public evidence | [Campus viewer](../renders/study/index.html) and [rear viewer](../renders/rear/index.html). Standard campus and rear build outputs are separate from the accepted assembly. |

## Verified and outstanding

- The 22 December combined scene passed 825 lawn walk samples, nine sockets, 11 rear routes, 44 foundations and 206 planting contacts. See [December verification and retained revisions](archive/december_verification.md) for measurements, circulation decisions, finish history and remaining defects.
- Fourteen references and 76 routes are registered locally. A clean source checkout checks seven PNGs and 41 routes. The [six inspection cameras](visual_study.md#inspection-cameras) are provisional. The [two L0 lake images](visual_study.md#lake-view) have independent local pixel grids. L0 confirmed the upper left lawn stair remains about 50 px east of its painted axis. The grand stair is within 4 px. Investigate the side flight locally.
- Both published checkpoints predate the promoted layout. `make check` stops at the original layout hash. Run `make test` and `make refs` independently during planning. Preserve both checkpoints until publication is authorised.

## Next batches

1. Review the cleanup list, then prepare a separate hands-on workspace for Z2. Use [the alternatives](../studies/lake/reconstruction/DECISIONS.md) as calibration evidence. Keep the winter and eastern High Lantern sites separate. Check the obstruction at the left edge of both Ivy views, the old fixed-site probes, gallery joining stone, recessed glazing and foliage clearance. Preserve the measured 0.266 m Q stair going with its samples while testing a separate production solution to the 0.30 m requirement. Recheck sky, water and stair lighting with the same night poses. The [western shoulder brief](../studies/lake/R2-western-shoulder-prompt.md) records an earlier stage. [L3f](../studies/lake/L3f-lawn-silhouette-prompt.md) remains postponed.
2. After visual review, track structural promotions separately and seek explicit Gate 2 and publication decisions. Follow [finalisation instructions](../AGENTS.md#finalise-only-after-owner-approval) for approved builds.
3. After Gate 2 approval, begin Z01 modular production, followed by Z02, Z03 and walkable interiors.
