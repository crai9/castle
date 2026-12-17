# Working on Gothic Hilltop Castle

Build an explorable, metre-scale Gothic campus for Unreal Engine 5. Work in deterministic Blender Python. Each pass should make a visible, reference-backed improvement and preserve the walk from the lawn to the Hall.

**Current decision** — Phase 1, Gate 2 awaits the owner's visual approval of placement and proportions. Continue reversible work across the whole exterior while that review is open. Keep the production path separate from the visual study.

## Start a modelling pass

1. Read [the current review](docs/visual_study.md) for open problems. Inspect the relevant original PNGs and open [the viewer](renders/study/index.html) locally. Compare the structure overlay and a close view. Identify the largest visible mismatch and the view that will prove it improved.
2. Check `git status`. The tracked [greybox](build/castle_greybox.blend) defines the layout. The original seven-layer scene is generated at `build/study/campus/castle_study.blend`. Read [the setup](README.md#rebuild-the-study) before running commands in a new checkout. Read [the Blender notes](docs/blender_env.md) before editing bpy or export code.
3. Run `make refs` before modelling. Inspect the relevant layer briefs and labelled grids under `build/study/references/`. For new, changed or unassigned PNGs, follow [reference intake](docs/visual_study.md#reference-intake). Handle registration and routing yourself. Keep originals intact.

## Working on the rear campus

- Begin with the [rear viewer](renders/rear/index.html), [ranked priorities](docs/rear_priorities.md) and [ownership table](docs/rear_study.md). Run `make reproduce` in a fresh checkout. The latest combined scene is `build/study/rear_landscape/landscape.blend`.
- Mark points on [winter](reference/rear-winter.png) at 6356 × 3256. Rear A is the working angle and B checks depth. Planted plates are half size. Keep both cameras locked. Generated spring suggests finishes only. Check the aerial and lawn views, the nearest 1.65 m approach and the lawn-to-Hall walk.
- Assign one writer per feature. Use `src/rear/geometry/` for the current ranges, stairs, terraces and enclosure, `upper/` for shared shells, `approach/` for the left wing and road and `foreground/` for lower descent and assembly. One integrator owns materials in `finish*.py`, planting in `landscape.py` and `verges.py`, shared cuts and verification. Preserve mesh names and part order used for material recovery.
- After the first build, run `make rear-preview REAR_VIEWS="A stair"` for a quick local rebuild of rear edits. Refresh the camera base with `make rear` after campus or camera changes. For final rear work use `make rear`, then `make rear-render`. Inspect the masks under `build/study/pass5/revision/` and PNGs in `rear_finish/` and `rear_landscape/` under `build/study/`. Publish with `make rear-review` only after inspection. Repeat `make reproduce` to confirm the new checkpoint. Keep the December geometry comparisons fixed.
- The commands below for `make study`, `make verify` and `make review` apply to the original campus. When changing shared campus inputs, check and refresh both studies.

## Measure before changing geometry

- [above.png](reference/above.png) controls Z01, the Great Hall and courtyards. [below.png](reference/below.png) controls the Z02 lawn and ascent and the Z03 eastern skyline. Use every relevant crop under `reference/`. The paintings disagree in places. Resolve joins at zone boundaries and record uncertain depth or hidden detail as inferred.
- Mark independent native-pixel targets on a labelled grid before changing proportions. Use [the camera helper](docs/visual_study.md#measure-a-point-on-a-known-plane) for a known floor or wall. Hold the cameras, crop and lens fixed. Compare visible edges on the controlling plate and check the other view for regressions. Keep unregistered evidence in its own pixel coordinates. Avoid invented wings, including the curved rotunda, north curtain wall and rear cloisters.
- Before changing **layout**, inspect the saved greybox in Blender, [top](renders/phase1/ortho_top.png), [south](renders/phase1/ortho_south.png), [campus](src/greybox/campus_massing.py) and [terrain](src/greybox/terrain_and_ascent.py). The [masterplan](specs/masterplan.json) supplies cameras, route, sockets and selected parameters. Measure actual footprints in the scene. Earlier picks in [the measurement archive](specs/phase1/README.md) are evidence only.

## Build in parallel

- Default to a layer in `src/study/`. When a modelling pass has independent features, use parallel agents if available. Split the work using [the ownership table](docs/visual_study.md#parallel-work). Assign one writer per physical feature, even if several pictures show it. Give each writer the module, picks, neighbours, acceptance view and constraints.
- One integrator owns shared geometry helpers, materials, camera and lighting code, reference registration and the combined build. Layer writers return changed files, measurements, inferred choices and seam risks. Keep shared edits out of simultaneous passes. Reuse existing profiles and material roles before adding a new system.
- Run `make plan SOURCE="reference/path/to/image.png"` for a registered PNG. Preview affected modules with `make preview LAYERS="hall court"`. Run one queue per checkout. The queue uses up to two Metal processes and separate output folders. Use `WORKERS=1` under memory pressure. Inspect the results before rendering the whole scene.
- Use `make draft` for a combined geometry check without rendering. Never save a study over the greybox. Promote accepted layout changes through its generators and refresh the layout, its seven QA images and the study together.

## Finish with evidence

- Before changing QA, read [the base audit](src/verify/audit_phase1.py), [study checks](src/study/check.py) and [current results](renders/study/metrics.json). Preserve existing failure cases. Probe actual approaches to doors, stair landings and scene joins. A clear socket can still have a wall in front of it.
- For a model change run `make study`. Inspect the new PNGs and cyan edges in `build/study/campus/`, both full plates, the changed crop and a nearby 1.65 m view. Check the saved scene after reopening. Report remaining misses and measured changes separately from colour differences.
- Run `make review` to refresh the tracked viewer after checking the renders. Run `make check` for documentation, registration or host tooling changes. Keep generated blends, intermediates, scratch comparisons and machine-specific reports under ignored `build/`. Commit reproducible inputs and current review evidence only.
- Before modular assets, LODs, bakes or export, read [the kit contract](specs/kit_catalog.json) and [UE constraints](docs/blender_env.md#unreal-contract). Require automated checks and human visual sign-off at each production gate. After layout approval, tackle Z01 modules first, then baked materials and export verification. Expand to Z02, Z03 and walkable interiors in that order.
