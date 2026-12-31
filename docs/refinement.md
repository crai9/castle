# Local refinement pipeline

Use this workflow for a single feature or a small related checklist batch. It builds local evidence under `build/refinements/<feature>/` with one Blender subprocess at a time. The [current state](current_state.md) identifies the accepted starting scene.

For a [building assignment](parallel.md), run `make session-check` in the assigned worktree first. Keep recipes, frozen inputs, candidates and review files in that tree. Use underscores in recipe IDs. For example, claim `hall-pintles` uses `"feature": "hall_pintles_r1"`. The next revision gets a new ID.

Run `make disk` before a new study. Preparation, builds and diagnostics create [local receipts](storage.md#find-the-users-of-a-file). Staging keeps private scene paths outside the worker bundle. A full disk can defer admission, dispatch or recovery. Inspect `make render-jobs` before retrying. Use [health checks](health.md) to separate a host or walk regression from checkpoint drift.

## 1. Prepare before editing

Create a JSON recipe under ignored `build/`. Choose a unique feature revision identifier for each new candidate. For example, a prospective terrace study could start with the following recipe after confirming the current accepted scene and selecting its crop boundaries.

```json
{
  "feature": "terraces_r1",
  "baseline": "build/greybox_zfight/rear_candidate/approach.blend",
  "build": "rear",
  "source": "build/study/rear/rear.blend",
  "rear_probes": true,
  "views": [
    {
      "name": "winter",
      "camera": "CAM_REAR_A",
      "light": "below",
      "size": [6356, 3256],
      "crop": [3600, 1250, 5450, 2300],
      "reference": "reference/rear-winter.png",
      "samples": 24
    },
    {
      "name": "reverse",
      "camera": "CAM_REAR_B",
      "light": "below",
      "size": [2400, 1230],
      "samples": 12
    }
  ]
}
```

Crop coordinates in this example are framing suggestions, not measured targets. Mark the independent targets from the actual reference and confirm the reverse camera covers the affected feature. Add an oblique or eye-level inspection when needed.

```sh
make refine RECIPE=build/terraces.json REFINE_PHASE=prepare
```

The command freezes the baseline and generator input, records their SHA-256 hashes and the reference hashes, and refreshes the reference intake. Keep the selected camera, resolution, crop and samples fixed. If you need changed framing, a new recipe revision retains the earlier evidence. Preserve feature-specific source/measurement snapshots when needed for reproducibility.

### Matching an independent photograph

For the [six inspection views](visual_study.md#inspection-cameras) or either original lake frame, a recipe view can use an explicit `pose` with `inspection` and `reference`. The pose contains the camera origin, a point along its optical axis in world metres and a focal length in millimetres on a 36 mm horizontal sensor. Give `inspection` both `roll_deg` about local +Z and `principal_offset_px` as an X,Y pair measured from the **full native frame centre**, positive right and down. A centred view with no roll uses zeroes for all three values. A crop never changes the centre. Use the same measured pose on both sides of the comparison.

The loader checks the original image hash and native frame. Diagnosis compares the projection against the declared pose including roll and lens shift. This verifies the implementation of the pose. Use shared landmarks, unoccluded edges and other photographs to judge the fit itself. Aerial, lawn and winter A still require their registered cameras. Keep the original lake pair for the separate `make lake-review` comparison.

## 2. Build and diagnose

Edit the existing deterministic generators. Then run:

```sh
make refine RECIPE=build/terraces.json REFINE_PHASE=build
make refine RECIPE=build/terraces.json REFINE_PHASE=diagnose
```

Build modes:

- `rear` rebuilds the current rear shells and finishes from the frozen camera-equipped campus input. It imports the accepted rear planting collection by default. For changes to ground or planting, explicitly set `"replant": true` before preparation and verify the roots and clearance. If planting changes affect the comparison, include a matched bare view (`"planting": "bare"`) alongside a planted view (default `"planting": "scene"`).
- `campus` runs the existing seven-layer assembly from the frozen `build/castle_greybox.blend`. If shared features have accepted changes absent from that input, use the current promoted source or an explicitly assembled candidate that carries them forward.
- `candidate` imports an already assembled feature-specific Blender scene. Omit `source` and supply `CANDIDATE=build/.../candidate.blend` with the build command. This mode also supports in-memory local feature rebuilds and exact reuse of accepted geometry and planting outside the changed area.

For a private placement trial that translates the east spire and cone together, give `candidate_east_translation_m` the world XYZ displacement in metres from the promoted layout. If the comparison also starts from a displaced trial, supply its own `baseline_east_translation_m`. These optional fields apply independently to the after and before models in a `candidate` build. On each specified side, diagnosis keeps the original join measurements, checks both evaluated tower tips against that displacement to 1 mm, then probes the glass at its moved position. Report departures from the promoted positions in the review.

Before building, confirm the generator input matches the accepted campus. Rear shell generation intentionally starts from the clean camera-equipped campus, since applying its cuts or detail shells twice would corrupt the assembly.

Diagnosis reopens both scenes and runs the existing lawn-to-Hall route, socket and exterior-join checks. Set `rear_probes` for rear geometry to also collect the existing rear route, contact and foundation measurements. It produces native-frame solid views and depth-tested cyan reference overlays with matching crops. [Studio](studio.md) loads `solid.review.json` with full-resolution images, edge overlays and check links. Existing `solid.html` files remain compatible. Rear probes also compare the lawn sky, bridge daylight and four aerial crown masks with the accepted assembly; review any changes in `protected-skyline.json`. The previously recorded skyline discrepancy against the refreshed campus remains open. Read both `checks.json` files and inspect the before and after views.

For structural edits, additionally run the established feature probes for contacts, landings, headroom, planted clearances, protected skyline and actual door approaches. Record numerical reference targets, sections and any inferred depth or unresolved misses. The general diagnostics cannot determine whether a feature-specific change reproduces the painting.

## 3. Matched Cycles review

After the solid and clearance checks, run:

```sh
make refine RECIPE=build/terraces.json REFINE_PHASE=review
```

For an unattended batch use [`make refine-queue RECIPE=build/terraces.json`](render_worker.md#overnight-queue) after the same checks. Inspect results in the assigned worktree.

The [review queues](render_worker.md) select one GPU for the complete pair. Leave `RENDER_HOST=auto` to prefer RTX 4080 OptiX and use Mac Metal for a short pair when the PC is busy or unreachable before submission. Larger reviews wait for a busy PC and stop if [offline](render_worker.md#away-from-home). Use self-contained scenes. Confirm the selected GPU and stop on device failure or a lost connection after submission. Never use CPU. The printed Studio link uses `rtx/job-.../review/cycles.review.json` on a Windows return or `cycles.review.json` for Metal. The pipeline checks matching camera projections, the registered plate camera and exact pixel crop dimensions before writing the labelled manifest. Open the original images at 1:1 for details.

- Full working reviews use at least 2400 px wide and 12 samples. Native plate frames can be narrower, including the lawn reference.
- Registered detail crops use the native plate frame and 16 or more samples, defaulting to 24. Set higher samples to match a higher-quality baseline.
- Use `camera` with an existing name or `pose` with `[[x,y,z],[target_x,target_y,target_z],lens_mm]` for an independent inspection. Choose `light` of `above` or `below` for daylight. Keep identical pose and lighting across the pair.
- For a centred free pose without a reference, optional `pose_roll_deg` rotates around the local camera Z axis. Keep the output at least 2400 pixels wide. Diagnosis checks the projected axes. A saved camera or a fitted plate retains its own roll.
- For a fitted photographic `inspection`, `light` can also be `dusk`, `night`, `moonlit`, `moonfog` or `lowmist`. All five use a cooler sky, reduced direct light and valley haze. The moonlit profile uses a western key for the north court and attenuates the daytime glow of the outer valley and woodland for that frame. The optional `moonfog` inspection keeps that direction and puts the densest mist below the gallery. Density falls smoothly from 0.016 at 62 m to 0.00078 at 95 m. Use `lowmist` for a darker horizon with stronger ground fog, falling from 0.024 to 0.00052 over the same heights. Both mist profiles remove their temporary shader links after each view. Keep the same profile on both sides. Add optional warm point lights with `"lamps": [[x, y, z, watts, radius]]`. Use world coordinates and radii in metres. The same positions illuminate both assemblies. Use the same lamp list for different cameras on a single scene. These temporary lights exist only during rendering. Keep lamp-assisted tests separate from daylight evidence and record inferred light sources in the review.
- The default render profile follows the scene (rear or campus). Use `render_profile` when comparing an assembly with a different existing profile. Where past evidence uses other lighting, sampling or planting, rerender both sides with matching settings.
- Repeated Metal and RTX reviews use separate cross-session caches of verified renders for the same scene, view settings and render code. To reuse an accepted prior candidate for the next baseline, set `"reuse_before": "build/refinements/<prior_feature>/after"` before preparation. The command regenerates the render if its scene, view recipe, references, render scripts or executable fingerprint differs.
- Log output is retained in the refinement directory. Each phase reports concise results. Both sides of a comparison hold the [shared Blender queue](parallel.md#one-blender-queue) across worktrees. Independent recipe revisions can run concurrently in the same worktree. One process owns each revision. Input checks and board generation run outside the Blender queues.

Review the evidence and stop for owner feedback. Building writers [hand off the candidate](parallel.md#review-and-integration) with their claim intact. After approval and integration, the integrator updates the checklist, study notes and current state with the candidate scene path and measured results. The command writes no tracked renders, replaces no greybox and has no publication or reproduction target.
