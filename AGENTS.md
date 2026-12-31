# Gothic Hilltop Castle

Build an explorable, metre-scale Gothic campus for UE5 in deterministic Blender Python. Preserve the walk from the lawn to the Great Hall.

**Read [current state](docs/current_state.md) first.** Follow the owner's assignment for this conversation. Protect the [accepted geometry](docs/current_state.md#accepted-geometry) as the comparison baseline. Stop for review before promotion. Phase 1 Gate 2 is still open.

## Choose the session before editing

- **Building detail.** A named building or close-up is its own batch alongside the lake study. Follow [parallel sessions](docs/parallel.md). Check `git status --short --branch`, `git worktree list` and `make sessions`. From the primary checkout, claim the feature with `make session FEATURE=hall-entrance MODULE=src/study/hall.py` using the actual name and generator. Switch to the printed worktree for **every** edit and command. When resuming an assigned session, verify the existing claim with `make session-check`. Never take over another writer's tree.
- **Detail boundaries.** Work in the assigned generator, using local dimensions. Keep placement, footprint, height, roof silhouette, openings, foundations, stairs and the walk fixed. Flag structural conflicts for the lake session. Use private reference proposals, candidates and evidence. Run `make session-check` before handoff. Leave the claim active through review.
- **Lake.** The primary checkout owns placement and terrain. Start from the [Z2 working baseline](docs/current_state.md). Work on independent copies. Preserve the L0 surveys, J, corrected Q, Z, original Z2 and the last installed structural pair. The [reconstruction record](studies/lake/reconstruction/DECISIONS.md) identifies open questions. Keep active building generators unchanged.
- **Integration.** One integrator owns shared code, canonical registration, accepted state and the combined rebuild. Check claims before shared changes. Integrate approved generator changes individually and recheck both studies and the walk. Never merge Blender scenes.

## Before generating or copying files

- Run `make sessions`, `make disk` and [host checks](docs/health.md). For the complete local study run `make refs-complete`. Use `make check-reconstruction` for the numerical controls, `make check-walk check-r4` for saved walk evidence and `make check-checkpoints` to report publication drift. Record what was actually rechecked.
- Use [linked camera files](docs/linked_cameras.md) for inspection. Keep the photographs and model in place. Freeze writable candidates independently and keep [build receipts](docs/storage.md). Before moving a file, run `make consumers FILE=...` and check active worktrees.
- Give each authorised independent investigation a separate folder, a bounded question and shared read-only inputs. Return small scripts, measurements, reproducible commands and a decision recommendation. Leave scenes, rendering, canonical registration and integration to their owners. Record adopted, rejected and open recommendations.

## One review workspace

- Use [Castle Studio](docs/studio.md) for comparisons, render progress, building names and feedback. Read `make studio-notes` at the start of a pass. Report active, blocked and completed assignments with `python -m src.studio work` from the project environment. The integrator reports for agents restricted to independent folders.
- Prefer the built-in comparison writer or `python -m src.studio board` for existing frames. Link one decision in Studio with `python -m src.studio request` when owner feedback is needed. Keep exploratory results in the library. A saved note or viewed item does not grant approval.
- For private R4 variants use [incremental geometry](docs/incremental.md) and a named [score run](docs/visual_scoring.md) before expensive builds. Preserve the shared parents and inspect the combined model, routes, contacts and matched images. Follow [scene retention](docs/scene_archives.md) for old trials.

## Working on a batch

- Start a fresh conversation for each approved batch. Follow [pass setup](docs/workflows.md#start-a-modelling-pass) and [refinement](docs/refinement.md). Check Git status, inspect the relevant originals, run `make refs` and handle [registration](docs/visual_study.md#reference-intake). Read [Blender conventions](docs/blender_env.md) before bpy or export changes.
- Use Z2 for placement and camera work. Keep the accepted assembly and promoted layout as comparison controls. Published viewers and standard build outputs may be older. Consult [archived evidence](docs/archive/README.md) by feature. Ignore local experiments as starting points.
- Keep [one writer per feature](docs/workflows.md#build-in-parallel) across views and sessions.
- [Measure before editing](docs/workflows.md#measure-before-changing-geometry). Freeze matching inputs under ignored `build/`. Batch diagnostics, reuse unchanged geometry and planting, and inspect both sides in solid views before rendering. For [rear work](docs/workflows.md#working-on-the-rear-campus), preserve locked A/B cameras and material recovery order.
- Follow [iteration checks](docs/workflows.md#checks-during-iteration). Run `make check` for docs, registration or host tooling. Report checkpoint drift separately. Keep tracked review images and checkpoints intact.
- Never delete scenes by age. Follow [retention and cleanup](docs/workflows.md#retain-rear-revisions), including the exact dry run, retained copies and explicit owner approval.

## Match render quality to the decision

**GPU only, one Blender process per machine, `WORKERS=1`.** Use the [shared queues](docs/parallel.md#one-blender-queue). Run with local Metal and home LAN access as applicable. Confirm Cycles METAL/GPU on the Mac or RTX 4080 OPTIX/GPU on Windows. Stop and notify the owner on GPU, identity or initialization failure. Never use CPU.

- **Start with `make sessions`.** It shows local queues, mode and assignments. The [Windows worker](docs/render_worker.md) is commissioned. Leave `RENDER_HOST=auto`. Use `make render-status` only if connectivity is in doubt. No new pilot or Windows chat is needed.
- **Submit checked work once.** Use `make refine RECIPE=... REFINE_PHASE=review` for building pairs. For lake studies run [`make lake-review`](docs/render_worker.md#lake-pairs) with one baseline and all ready variants in the same mode. Do not copy old Metal-only render or log checks. Keep builds, solids and custom diagnostics local. Use the queue wrapper for custom Blender commands only.
- **Overnight or independent backlog.** After the same checks, use [`make lake-queue` or `make refine-queue RECIPE=...`](docs/render_worker.md#overnight-queue) for unattended RTX work. Keep frozen inputs in place. The [Studio render queue](docs/studio.md#what-is-live) and `make render-jobs` show progress, cache hits and recovery. Check for an existing job before retrying. Never rerender a submitted job to recover a download. Honour Mac thermal deferrals.
- **While queued or rendering in the foreground**, keep the running command handle. Continue independent measurements, sections, comparisons or a separate frozen revision within scope. Keep submitted inputs fixed. Collect the result and inspect the printed board before deciding on dependent work. Never submit a duplicate.
- **When offline**, small automatic reviews may use Metal. Foreground lake and large jobs stop before submission. Explicit overnight jobs wait. Give the owner the exact rerun command and continue independent work. Follow [away mode](docs/render_worker.md#away-from-home). Never force heavy work onto the Mac without owner direction or automatically restart an interrupted job.

High-quality working renders are authorised. Limit views to affected features and nearby regression checks. Aim for four to six Cycles renders and one or two comparison boards for a small pass. Expand when the evidence requires it.

| Purpose | Settings |
| --- | --- |
| Composition only | 1280 px wide, 4 samples |
| Review | 2400 px wide, 12 samples or match a higher-quality baseline |
| Detail | Native reference frame, render borders, 16–32 samples, inspect at 1:1 |

Keep camera, lens, crop, lighting, sampling and planting matched. Never upscale previews for review. Finish the queue, inspect labelled reference/before/after comparisons and retain measurements. Check joins, sightlines and walking clearance in the combined scene. Separate measured changes from visual judgments, inferred depth and remaining misses.

## Keep the greybox current

Use the [staged pair](docs/structure.md) for new structural work. Edit the shared generator under `src/structure/` once. Run `make structure` to stage detail and layout together, then review both before replacing either. Run `make check-structure` for the installed pair. Z2 is the working site. Keep Z for comparison until visual acceptance.

The accepted detail defines reviewed features. The [tracked greybox](build/castle_greybox.blend) records the last promotion. Keep separate generators with shared metre-scale dimensions. Preserve structural masses, traversable openings and interior reserves. Leave ornament, tiles, finishes and planting in detail.

Test proposals under `build/` first. Compare sections, landmarks, terrain contacts, duplicate shells, transforms, stairs, headroom, sockets, interior reserves, locked views and the lawn walk. Check both studies for shared edits. After acceptance record structural promotions and detail-only work in the study notes or [rear register](docs/archive/rear_checklist.md#greybox-sync). Promote small batches only after approval using [layout changes](docs/visual_study.md#layout-changes). Reconcile all changes before Unreal integration.

## Finalise only after owner approval

Stop for visual feedback. Visual acceptance, layout promotion and production gates are separate. **Wait for explicit approval before full verification, publication renders, publication or reproduction.** Follow [finalisation procedures](docs/workflows.md#finalise-only-after-owner-approval). After approval update current state with the accepted scene, rollback, affected modules, measurements, remaining issues and next checklist items.
