# Modelling and maintenance procedures

Use the relevant sections with the [agent guide](../AGENTS.md). Start each batch from [current state](current_state.md). Historical review pages supply evidence and ownership. They do not set the current task.

## Start a modelling pass

For a named building, [reserve or resume its worktree](parallel.md#start-or-resume) before intake, editing or writing diagnostics. For lake work, run `make sessions` in the primary checkout and preserve the listed claims.

1. Read [current state](current_state.md) for open problems and consult [the original campus review](archive/campus_review.md) for measured evidence. Inspect the relevant original PNGs and open [the viewer](../renders/study/index.html) locally. Compare the structure overlay and a close view. Identify the largest visible mismatch and the view that will prove it improved.
2. Check `git status`. Compare the tracked layout with the latest accepted assembly and any pending promotions. The original seven-layer scene is generated at `build/study/campus/castle_study.blend`. Read [the setup](../README.md#rebuild-the-study) before running commands in a new checkout. Read [the Blender notes](blender_env.md) before editing bpy or export code.
3. Run `make refs` before modelling. Inspect the relevant layer briefs and labelled grids under `build/study/references/`. For new, changed or unassigned PNGs, follow [reference intake](visual_study.md#reference-intake). Handle registration and routing yourself. Keep originals intact.

## Working on the rear campus

- Begin with the latest accepted scene and review listed in [current state](current_state.md), the [checklist](archive/rear_checklist.md), [priority evidence](archive/rear_priorities.md) and [ownership table](archive/rear_study.md). The published rear viewer and standard `build/study/rear_landscape/landscape.blend` may differ from the accepted assembly.
- Mark points on [winter](../reference/rear-winter.png) at 6356 × 3256. Rear A is the working angle and B checks depth. Planted plates are half size. Keep both cameras locked. Generated spring suggests finishes only. Before publication, check the aerial and lawn views, the nearest 1.65 m approach and the lawn-to-Hall walk.
- Assign one writer per feature. Use `src/rear/geometry/` for the current ranges, stairs, terraces and enclosure, `upper/` for shared shells, `approach/` for the left wing and road and `foreground/` for lower descent and assembly. One integrator owns materials in `finish*.py`, planting in `landscape.py` and `verges.py`, shared cuts and verification. Preserve mesh names and part order used for material recovery.
- Use `make rear-preview REAR_VIEWS="A stair"` for a quick diagnostic only. For working comparisons, assemble the same layers in memory and use the [working render settings](../AGENTS.md#match-render-quality-to-the-decision). Render Rear A detail borders in the 6356 × 3256 frame. If `build/study/rear/rear.blend` is missing or stale after campus or camera changes, run only the camera preparation commands in [rear-shell](../Makefile) from the rear campus build through `src/rear/cameras.py`. Skip checkpoint creation and the rest of the full build.
- For shared campus edits, preview affected areas in both studies. Refresh both studies after approval.

## Retain rear revisions

- Keep the latest accepted combined scene and its predecessor for rollback. Until a replacement is reviewed, keep the current candidate too. Keep the production greybox, study inputs, frozen baselines, source, measurements, comparison images and local viewers. Record the accepted scene path in current state and the relevant study notes. Keep generated revisions under ignored `build/` and maintain the deterministic generators in version control.
- After review, register only superseded experiments and redundant scene copies in [rear cleanup](../src/verify/rear_clean.py). For a unique experiment record its SHA-256 and the accepted replacement's SHA-256. For a duplicate name the independent copy to retain. Never select files by age alone. Unlisted files stay in place.
- With Blender saves and builds stopped, run `make rear-clean` for a read-only report. Use `REAR_GROUP=duplicates` or `REAR_GROUP=trials` to narrow the plan. Show the owner the exact paths, retained copies and logical sizes before removal. Shared filesystem blocks can reduce the actual space recovered.
- Wait for explicit owner approval of that list. Only then repeat the same command with `REAR_APPLY=<plan-id>` from the dry run. A changed plan needs a fresh review. Study approval alone does not authorise deletion.

- For the R3 and R4 portable camera copies, use the separate [archive checks](packed_cameras.md#local-camera-retirement) and `REAR_GROUP=camera-packs`. Verify active viewers and retained dependencies first. The same exact-list approval applies. [Scratch cleanup](storage.md#which-files-to-keep) has a separate dry run and never selects Blender files.

## Measure before changing geometry

- [above.png](../reference/above.png) controls Z01, the Great Hall and courtyards. [below.png](../reference/below.png) controls the Z02 lawn and ascent and the Z03 eastern skyline. Use every relevant crop under `reference/`. The paintings disagree in places. Resolve joins at zone boundaries and record uncertain depth or hidden detail as inferred.
- Mark independent native-pixel targets on a labelled grid before changing proportions. Use [the camera helper](visual_study.md#measure-a-point-on-a-known-plane) for a known floor or wall. Hold the cameras, crop and lens fixed. Compare visible edges on the controlling plate and check the other view for regressions. Keep unregistered evidence in its own pixel coordinates. Avoid invented wings, including the curved rotunda, north curtain wall and rear cloisters.
- Before changing **layout**, inspect the saved greybox in Blender, [top](../renders/phase1/ortho_top.png), [south](../renders/phase1/ortho_south.png), [campus](../src/greybox/campus_massing.py) and [terrain](../src/greybox/terrain_and_ascent.py). The [masterplan](../specs/masterplan.json) supplies cameras, route, sockets and selected parameters. Measure actual footprints in the scene. Earlier picks in [the measurement archive](../specs/phase1/README.md) are evidence only.

## Build in parallel

- Follow the [building session workflow](parallel.md). Split independent assignments using [the ownership table](visual_study.md#parallel-work). Assign one writer per physical feature, even if several pictures show it. Give each writer the module, picks, neighbours, acceptance view and constraints.
- One integrator owns shared geometry helpers, materials, camera and lighting code, reference registration and the combined build. Layer writers return changed files, measurements, inferred choices and seam risks. Keep shared edits out of simultaneous passes. Reuse existing profiles and material roles before adding a new system.
- Run `make plan SOURCE="reference/path/to/image.png"` for a registered PNG. Preview affected modules with `make preview LAYERS="hall court"`. Batch independent measurements and use the [shared Blender queue](parallel.md#one-blender-queue) with `WORKERS=1`.
- Use `make draft` for a combined geometry check without rendering. Never save a study over the greybox. Promote accepted layout changes through its generators and refresh the layout, its seven QA images and the study together.

## Checks during iteration

- Before changing QA, read [the base audit](../src/verify/audit_phase1.py), [study checks](../src/study/check.py) and [current results](../renders/study/metrics.json). Preserve existing failure cases. Probe actual approaches to doors, stair landings and scene joins. A clear socket can still have a wall in front of it.
- Run `make check` for documentation, registration or host tooling changes. Keep generated blends, intermediates, scratch comparisons and machine-specific reports under ignored `build/`. Commit reproducible inputs and current review evidence only.

## Finalise only after owner approval

- **Rear campus.** Run `make rear`, then `make rear-render`. Inspect the masks under `build/study/pass5/revision/` and PNGs in `rear_finish/` and `rear_landscape/` under `build/study/`. Publish with `make rear-review` only after inspection. Repeat `make reproduce` to confirm the new checkpoint. Keep the December geometry comparisons fixed.
- **Original campus.** Run `make study`. Inspect the new PNGs and cyan edges in `build/study/campus/`, both full plates, the changed crop and a nearby 1.65 m view. Check the saved scene after reopening. Report remaining misses and measured changes separately from colour differences. Run `make review` to refresh the tracked viewer after inspection.
- Before modular assets, LODs, bakes or export, read [the kit contract](../specs/kit_catalog.json) and [UE constraints](blender_env.md#unreal-contract). Require automated checks and human visual sign-off at each production gate. After layout approval, tackle Z01 modules first, then baked materials and export verification. Expand to Z02, Z03 and walkable interiors in that order.
