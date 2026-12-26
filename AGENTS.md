# Gothic Hilltop Castle

Build an explorable, metre-scale Gothic campus for UE5 in deterministic Blender Python. Preserve the walk from the lawn to the Great Hall.

**Read [current state](docs/current_state.md) first.** The next batch is [Lake L0](docs/lake_study.md#l0--survey-the-unchanged-castle). Survey the unchanged campus and fit cameras. Stop for review before changing placement. Phase 1 Gate 2 is still open.

## Working on a batch

- Start a fresh conversation for each approved batch. Follow [pass setup](docs/workflows.md#start-a-modelling-pass) and [refinement](docs/refinement.md). Check Git status, inspect the relevant originals, run `make refs` and handle [registration](docs/visual_study.md#reference-intake). Read [Blender conventions](docs/blender_env.md) before bpy or export changes.
- Use the accepted assembly and promoted layout listed in current state. Published viewers and standard build outputs may be older. Consult [archived evidence](docs/archive/README.md) by feature. Ignore local experiments as starting points.
- Default to one agent. Use [parallel work](docs/workflows.md#build-in-parallel) only for substantial independent features. Keep one writer per feature and one integrator. Use medium reasoning for modelling, low for administration and higher effort for difficult structural decisions.
- [Measure before editing](docs/workflows.md#measure-before-changing-geometry). Freeze matching inputs under ignored `build/`. Batch diagnostics, reuse unchanged geometry and planting, and inspect both sides in solid views before rendering. For [rear work](docs/workflows.md#working-on-the-rear-campus), preserve locked A/B cameras and material recovery order.
- Follow [iteration checks](docs/workflows.md#checks-during-iteration). Run `make check` for docs, registration or host tooling. Report checkpoint drift separately. Keep tracked review images and checkpoints intact.
- Never delete scenes by age. Follow [retention and cleanup](docs/workflows.md#retain-rear-revisions), including the exact dry run, retained copies and explicit owner approval.

## Match render quality to the decision

**Apple Metal GPU only.** Run renders with Metal access outside a sandbox that hides it. Confirm Cycles METAL/GPU before each batch. Stop immediately and tell the owner if unavailable or initialization fails. Never fall back to CPU. Use one Blender render process and one shared queue, `WORKERS=1`.

High-quality working renders are authorised. Limit views to affected features and nearby regression checks. Aim for four to six Cycles renders and one or two comparison boards for a small pass. Expand when the evidence requires it.

| Purpose | Settings |
| --- | --- |
| Composition only | 1280 px wide, 4 samples |
| Review | 2400 px wide, 12 samples or match a higher-quality baseline |
| Detail | Native reference frame, render borders, 16–32 samples, inspect at 1:1 |

Keep camera, lens, crop, lighting, sampling and planting matched. Never upscale previews for review. Finish the queue, inspect labelled reference/before/after comparisons and retain measurements. Check joins, sightlines and walking clearance in the combined scene. Separate measured changes from visual judgments, inferred depth and remaining misses.

## Keep the greybox current

The accepted detail defines reviewed features. The [tracked greybox](build/castle_greybox.blend) records the last promotion. Keep separate generators with shared metre-scale dimensions. Preserve structural masses, traversable openings and interior reserves. Leave ornament, tiles, finishes and planting in detail.

Test proposals under `build/` first. Compare sections, landmarks, terrain contacts, duplicate shells, transforms, stairs, headroom, sockets, interior reserves, locked views and the lawn walk. Check both studies for shared edits. After acceptance record structural promotions and detail-only work in the study notes or [rear register](docs/archive/rear_checklist.md#greybox-sync). Promote small batches only after approval using [layout changes](docs/visual_study.md#layout-changes). Reconcile all changes before Unreal integration.

## Finalise only after owner approval

Stop for visual feedback. Visual acceptance, layout promotion and production gates are separate. **Wait for explicit approval before full verification, publication renders, publication or reproduction.** Follow [finalisation procedures](docs/workflows.md#finalise-only-after-owner-approval). After approval update current state with the accepted scene, rollback, affected modules, measurements, remaining issues and next checklist items.
