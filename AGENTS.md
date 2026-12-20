# Working on Gothic Hilltop Castle

Build an explorable, metre-scale Gothic campus for Unreal Engine 5. Work in deterministic Blender Python. Each pass should make a visible, reference-backed improvement and preserve the walk from the lawn to the Hall.

**Current decision** — Phase 1, Gate 2 awaits the owner's visual approval of placement and proportions. Continue reversible work across the whole exterior while that review is open. The latest owner-accepted detailed assembly sets the visual design for the features reviewed. Keep its lightweight layout and detailed presentation in sync through shared dimensions and separate builds.

## Keep refinement sessions economical

- Start a fresh conversation for each approved modelling batch. Read [current state](docs/current_state.md) first and use it as the handover. Update its accepted scene, rollback, open issues and next checklist candidates when the owner approves a batch. The detailed study notes remain the evidence and layout record.
- Default to one agent for local and related checklist refinements. Use parallel agents for substantial independent features when the modelling time saved justifies duplicated context and integration. Assign clear feature ownership when delegating.
- Use medium reasoning for ordinary modelling, low for administrative work and higher effort when a difficult reference or structural decision requires it. Keep approval and Git work concise.
- Read the relevant sections and generator functions. Batch independent measurements and diagnostics, cap routine tool output, send image paths or labelled comparison boards, and expand investigation when evidence requires it.
- Aim for two to four investigation calls, one focused geometry pass, a batched verification command and one or two review boards for a small refinement. Iterate further when reference accuracy, contacts or circulation require it. These are economy targets.
- Use the [refinement pipeline](docs/refinement.md) to freeze the accepted inputs before editing, assemble a candidate, check geometry and compare matched reference crops. Reuse an existing candidate or its assembly generator when appropriate. Run the render queue to completion with concise logs, inspect evidence at native resolution and retain feature-specific probes and measurements.
- At the end of an approved batch, provide a compact handover with the accepted scene, affected modules, measurements, outstanding issues and the next checklist items. Use a fresh conversation for subsequent modelling.

## Match render quality to the decision

- Before editing, preserve a matching baseline under ignored `build/`. Reuse the last reviewed scene and renders when they match the working source, framing, lighting, sampling and planting. Retain the starting scene or frozen inputs so detail crops can be rendered later.
- Start with geometry checks, sections and solid views from both sides. Iterate on the affected parts in memory. Reuse unchanged landscape and planting where possible. Reassemble the combined scene for contact, clearance and sightline checks before review.
- Keep one Blender render process active at a time on the laptop. Share a single queue across agents. Render only changed views and any neighbouring view needed to detect regressions. For a small feature such as the belfry, aim for four to six new Cycles renders across the pass. Reserve a wider inspection set for structural changes or unresolved defects.
- **Always render on GPU (Apple Metal). Never fall back to CPU.** Run Blender renders with Metal access (outside a sandbox that hides Metal). Confirm the active Cycles device is `METAL`/`GPU` before starting a batch; if no GPU device is available or Metal fails to initialize, stop immediately and let the owner know there is a problem rather than rendering on CPU.
- **High-quality working renders are allowed during iteration without further approval.** Limit them to affected views and crops. Use these defaults for Cycles.
  - For an initial composition check, use 1280 px wide at 4 samples. Quick previews alone cannot establish visual quality or reference accuracy.
  - For before/after review, use 2400 px wide at 12 samples or match a higher-quality baseline.
  - For detail, use 16–32 samples and render borders at the controlling reference's native resolution. Inspect at 1:1. Keep the full camera framing and crop identical pixel bounds from the original. Never upscale a preview to judge detail.
- Show labelled reference, before and after comparisons for each changed area. Match camera, lens, lighting, crop, resolution and sampling between renders. Check joins, sightlines and walk clearance. Add a depth or eye-level view where useful. Separate measured changes from visual judgments, inferred depth and remaining misses.
- Stop for owner feedback and repeat this loop for revisions. **Wait for explicit owner approval before the full publication render suite, full verification, publication or reproduction.** Keep working outputs under ignored `build/` and tracked review images and checkpoints untouched. Visual approval of a study pass does not grant production gate approval.

## Keep the greybox current

- Treat the tracked [greybox](build/castle_greybox.blend) as the last promoted layout for scale, circulation, collision planning, sockets and interior reserves. It can lag the reviewed design. Check the feature notes and accepted source before reusing its geometry. Preserve reviewed changes when rebuilding from an older base.
- After each accepted batch, record which structural changes still need promotion in the relevant study notes. For rear work use the [greybox checklist](docs/rear_checklist.md#greybox-sync). Record purely decorative changes as detail only. Keep visual acceptance, layout promotion and production gate approval separate.
- Promote structural changes in small batches. Define footprints, centre lines, floor and roof heights, walking widths, openings, landings and terrain contacts once in shared metre-scale parameters or geometry helpers. Have both generators consume them. Keep simplified roof masses, load-bearing forms and real traversable voids in the greybox. Leave individual tiles, ornament, finishes and planting in the detailed assembly.
- Test the proposed layout under ignored `build/` first. Compare the same sections and landmarks in both versions. Check for duplicate shells or study transforms applied twice. Verify sockets, interior reserves, stairs, headroom, the lawn-to-Hall walk and locked views. Follow the [layout promotion procedure](docs/visual_study.md#layout-changes) after owner approval and record the verified revision against the checklist.
- Before Unreal integration, reconcile all outstanding accepted structural changes and verify the reopened layout against the accepted detailed assembly. Keep the greybox reproducible from its generators. Never replace it with a detailed scene.

## Start a modelling pass

1. Read [current state](docs/current_state.md) for open problems and consult [the original campus review](docs/visual_study.md) for measured evidence. Inspect the relevant original PNGs and open [the viewer](renders/study/index.html) locally. Compare the structure overlay and a close view. Identify the largest visible mismatch and the view that will prove it improved.
2. Check `git status`. Compare the tracked layout with the latest accepted assembly and any pending promotions. The original seven-layer scene is generated at `build/study/campus/castle_study.blend`. Read [the setup](README.md#rebuild-the-study) before running commands in a new checkout. Read [the Blender notes](docs/blender_env.md) before editing bpy or export code.
3. Run `make refs` before modelling. Inspect the relevant layer briefs and labelled grids under `build/study/references/`. For new, changed or unassigned PNGs, follow [reference intake](docs/visual_study.md#reference-intake). Handle registration and routing yourself. Keep originals intact.

## Working on the rear campus

- Begin with the latest accepted scene and review listed in [current state](docs/current_state.md), the [checklist](docs/rear_checklist.md), [priority evidence](docs/rear_priorities.md) and [ownership table](docs/rear_study.md). The published rear viewer and standard `build/study/rear_landscape/landscape.blend` can predate the accepted assembly.
- Mark points on [winter](reference/rear-winter.png) at 6356 × 3256. Rear A is the working angle and B checks depth. Planted plates are half size. Keep both cameras locked. Generated spring suggests finishes only. Before publication, check the aerial and lawn views, the nearest 1.65 m approach and the lawn-to-Hall walk.
- Assign one writer per feature. Use `src/rear/geometry/` for the current ranges, stairs, terraces and enclosure, `upper/` for shared shells, `approach/` for the left wing and road and `foreground/` for lower descent and assembly. One integrator owns materials in `finish*.py`, planting in `landscape.py` and `verges.py`, shared cuts and verification. Preserve mesh names and part order used for material recovery.
- Use `make rear-preview REAR_VIEWS="A stair"` for a quick diagnostic only. For working comparisons, assemble the same layers in memory and use the quality settings above. Render Rear A detail borders in the 6356 × 3256 frame. If `build/study/rear/rear.blend` is missing or stale after campus or camera changes, run only the camera preparation commands in [rear-shell](Makefile) from the rear campus build through `src/rear/cameras.py`. Skip checkpoint creation and the rest of the full build.
- For shared campus edits, preview affected areas in both studies. Refresh both studies after approval.

## Retain rear revisions

- Keep the latest accepted combined scene and its predecessor for rollback. Until a replacement is reviewed, keep the current candidate too. Keep the production greybox, study inputs, frozen baselines, source, measurements, comparison images and local viewers. Record the accepted scene path in the priority notes. Keep generated revisions under ignored `build/` and maintain the deterministic generators in version control.
- After review, register only superseded experiments and redundant scene copies in [rear cleanup](src/verify/rear_clean.py). For a unique experiment record its SHA-256 and the accepted replacement's SHA-256. For a duplicate name the independent copy to retain. Never select files by age alone. Unlisted files stay in place.
- With Blender saves and builds stopped, run `make rear-clean` for a read-only report. Use `REAR_GROUP=duplicates` or `REAR_GROUP=trials` to narrow the plan. Show the owner the exact paths, retained copies and logical sizes before removal. Shared filesystem blocks can reduce the actual space recovered.
- Wait for explicit owner approval of that list. Only then repeat the same command with `REAR_APPLY=<plan-id>` from the dry run. A changed plan needs a fresh review. Study approval alone does not authorise deletion.

## Measure before changing geometry

- [above.png](reference/above.png) controls Z01, the Great Hall and courtyards. [below.png](reference/below.png) controls the Z02 lawn and ascent and the Z03 eastern skyline. Use every relevant crop under `reference/`. The paintings disagree in places. Resolve joins at zone boundaries and record uncertain depth or hidden detail as inferred.
- Mark independent native-pixel targets on a labelled grid before changing proportions. Use [the camera helper](docs/visual_study.md#measure-a-point-on-a-known-plane) for a known floor or wall. Hold the cameras, crop and lens fixed. Compare visible edges on the controlling plate and check the other view for regressions. Keep unregistered evidence in its own pixel coordinates. Avoid invented wings, including the curved rotunda, north curtain wall and rear cloisters.
- Before changing **layout**, inspect the saved greybox in Blender, [top](renders/phase1/ortho_top.png), [south](renders/phase1/ortho_south.png), [campus](src/greybox/campus_massing.py) and [terrain](src/greybox/terrain_and_ascent.py). The [masterplan](specs/masterplan.json) supplies cameras, route, sockets and selected parameters. Measure actual footprints in the scene. Earlier picks in [the measurement archive](specs/phase1/README.md) are evidence only.

## Build in parallel

- Default to a layer in `src/study/`. For substantial independent features, consider parallel agents when justified by the refinement scope. Split the work using [the ownership table](docs/visual_study.md#parallel-work). Assign one writer per physical feature, even if several pictures show it. Give each writer the module, picks, neighbours, acceptance view and constraints.
- One integrator owns shared geometry helpers, materials, camera and lighting code, reference registration and the combined build. Layer writers return changed files, measurements, inferred choices and seam risks. Keep shared edits out of simultaneous passes. Reuse existing profiles and material roles before adding a new system.
- Run `make plan SOURCE="reference/path/to/image.png"` for a registered PNG. Preview affected modules with `make preview LAYERS="hall court"`. Keep the laptop default of `WORKERS=1`. Batch independent measurements and, when using multiple writers, coordinate them with the integrator’s render queue.
- Use `make draft` for a combined geometry check without rendering. Never save a study over the greybox. Promote accepted layout changes through its generators and refresh the layout, its seven QA images and the study together.

## Checks during iteration

- Before changing QA, read [the base audit](src/verify/audit_phase1.py), [study checks](src/study/check.py) and [current results](renders/study/metrics.json). Preserve existing failure cases. Probe actual approaches to doors, stair landings and scene joins. A clear socket can still have a wall in front of it.
- Run `make check` for documentation, registration or host tooling changes. Keep generated blends, intermediates, scratch comparisons and machine-specific reports under ignored `build/`. Commit reproducible inputs and current review evidence only.

## Finalise only after owner approval

- **Rear campus.** Run `make rear`, then `make rear-render`. Inspect the masks under `build/study/pass5/revision/` and PNGs in `rear_finish/` and `rear_landscape/` under `build/study/`. Publish with `make rear-review` only after inspection. Repeat `make reproduce` to confirm the new checkpoint. Keep the December geometry comparisons fixed.
- **Original campus.** Run `make study`. Inspect the new PNGs and cyan edges in `build/study/campus/`, both full plates, the changed crop and a nearby 1.65 m view. Check the saved scene after reopening. Report remaining misses and measured changes separately from colour differences. Run `make review` to refresh the tracked viewer after inspection.
- Before modular assets, LODs, bakes or export, read [the kit contract](specs/kit_catalog.json) and [UE constraints](docs/blender_env.md#unreal-contract). Require automated checks and human visual sign-off at each production gate. After layout approval, tackle Z01 modules first, then baked materials and export verification. Expand to Z02, Z03 and walkable interiors in that order.
