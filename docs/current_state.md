# Castle · Current state

**Next study · [Lake, hillside and castle](lake_study.md).** Start with camera fitting and a survey of the unchanged campus. The owner wants the entire view modelled and may supply more angles. Building placement is open for evidence-based review. No lake geometry or relocation has been approved.

Phase 1, Gate 2 awaits owner approval of exterior placement and proportions. Reversible exterior work can continue. Publication, reproduction and UE5 production remain pending.

## Progress

| Work | Status |
| --- | --- |
| Phase 0 foundations | Masterplan, metre scale, camera locks, UE kit specification and Blender generators exist. |
| Original campus | Seven-layer exterior built and measured. Great Hall symmetry and recessed roses approved on 19 December. Remaining visual issues are in the [campus review](archive/campus_review.md#results-and-limits). |
| Rear exterior study | [63/63 approved](archive/rear_checklist.md), including all finishes. See [December evidence](archive/rear_priorities.md) if a feature needs review. |
| Layout promotion | **All 48 structural rear items plus Great Hall symmetry, `STR_GardenArcade`, shared `src/greybox/` Z-fighting repairs and W5 belfry pier sync promoted** in `357b7a660913caed`. The other 15 items cover detail, planting and finishes. `below.png` sky loss above row 190 is **`0`**. See the [layout register](archive/rear_checklist.md#greybox-sync). |
| Publication and reproduction | Both public viewers and checkpoints predate the accepted work. Current `make check` is blocked. |
| UE5 production | Pending Gate 2 layout approval. The [kit contract](../specs/kit_catalog.json) is provisional. Modular assets, interiors, LODs, collision, UVs, material bakes and export/import verification remain to do. |

## Which files to open

Paths under `build/` are machine-local except the tracked greybox. Hashes are SHA-256 prefixes.

| Purpose | File or viewer |
| --- | --- |
| Latest owner-accepted combined scene | `build/greybox_zfight/rear_candidate/approach.blend` (`97437106af3e85d5`, `full` `452b47b8e1d65b5f`, `rear_geo` `83de560b443bc927`, default `below`/`above` rigs). Review `build/greybox_zfight/index.html`, `build/wave2/index.html`, `build/timber_iron/index.html` and `build/atmos/index.html`. Opt-in §8 `T2` showcase (pre-Z-fight): `build/wave2/daylight_alt/approach.blend` (`6015bdb137a0dc6f`) |
| Latest promoted working layout | `build/castle_greybox.blend` (`357b7a660913caed`, 166 meshes, `520,890` tris). `specs/masterplan.json` (`d16b99d439a60956`) |
| Local rear generator input | `build/study/rear/rear.blend` (`65b647ef29a92054`, later rebuild). The accompanying 9/9 report matches current layout, masterplan, model and verification inputs. The earlier promotion recorded `255a4fe8f02350e3`. Use the accepted combined scene for L0. |
| Accepted Hall study | `build/hall2/GreatHall.blend`, `build/study/hall_roses/castle_study.blend`. [Hall review](archive/campus_review.md#great-hall-approved-study--19-december-2026) |
| Immediate rollback | Wave 2 §§7–10 · `build/wave2/candidate/approach.blend` (`7f88915158bd54e1`). Previous rollback: Stage 6B slate · `build/slate/candidate/approach.blend` (`a6b339db6fc89817`) |
| Historical public evidence | [Campus viewer](../renders/study/index.html) and [rear viewer](../renders/rear/index.html). Standard campus and rear build outputs are separate from the accepted assembly. |

## Verified and outstanding

- The 22 December combined scene passed 825 lawn walk samples, nine sockets, 11 rear routes, 44 foundations and 206 planting contacts. See [December verification and retained revisions](archive/december_verification.md) for measurements, circulation decisions, finish history and remaining defects.
- Seven references and 41 routes are registered. The [lake image](visual_study.md#lake-view) has local pixel coordinates only. The upper lawn stair is about 50 px east of its painted axis in the December baseline. Recheck against the accepted scene before attributing this to depth.
- Both published checkpoints predate the promoted layout. `make check` stops at the original layout hash. Run `make test` and `make refs` independently during planning. Preserve both checkpoints until publication is authorised.

## Next batches

1. Complete [L0](lake_study.md#l0--survey-the-unchanged-castle) using the [refinement workflow](refinement.md). Return the labelled lake projection, plan with camera rays, ascent and sightline sections, and unresolved identifications. Stop for review before L1.
2. After visual review, track structural promotions separately and seek explicit Gate 2 and publication decisions. Follow [finalisation instructions](../AGENTS.md#finalise-only-after-owner-approval) for approved builds.
3. After Gate 2 approval, begin Z01 modular production, followed by Z02, Z03 and walkable interiors.
