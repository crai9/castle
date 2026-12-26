# Local refinement pipeline

Use this workflow for a single feature or a small related checklist batch. It builds local evidence under `build/refinements/<feature>/` with one Blender subprocess at a time. The [current state](current_state.md) identifies the accepted starting scene.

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

Before building, confirm the generator input matches the accepted campus. Rear shell generation intentionally starts from the clean camera-equipped campus, since applying its cuts or detail shells twice would corrupt the assembly.

Diagnosis reopens both scenes and runs the existing lawn-to-Hall route, socket and exterior-join checks. Set `rear_probes` for rear geometry to also collect the existing rear route, contact and foundation measurements. It produces native-frame solid views and depth-tested cyan reference overlays with matching crops. The resulting `solid.html` links each image at its saved resolution. Rear probes also compare the lawn sky, bridge daylight and four aerial crown masks with the accepted assembly; review any changes in `protected-skyline.json`. The previously recorded skyline discrepancy against the refreshed campus remains open. Read both `checks.json` files and inspect the before and after views.

For structural edits, additionally run the established feature probes for contacts, landings, headroom, planted clearances, protected skyline and actual door approaches. Record numerical reference targets, sections and any inferred depth or unresolved misses. The general diagnostics cannot determine whether a feature-specific change reproduces the painting.

## 3. Matched Cycles review

After the solid and clearance checks, run:

```sh
make refine RECIPE=build/terraces.json REFINE_PHASE=review
```

This renders paired before/after images using the existing lighting and Cycles configuration on **Metal GPU** (never CPU). Verify a `METAL`/`GPU` device is active before launching; if GPU rendering is unavailable in the current environment or fails to initialize, stop and notify the owner instead of falling back to CPU. The pipeline checks matching camera projections, the registered plate camera and exact pixel crop dimensions and creates `cycles.html` with labelled reference and comparison images. Open the original images at 1:1 for details.

- Full working reviews use at least 2400 px wide and 12 samples. Native plate frames can be narrower, including the lawn reference.
- Registered detail crops use the native plate frame and 16 or more samples, defaulting to 24. Set higher samples to match a higher-quality baseline.
- Use `camera` with an existing name or `pose` with `[[x,y,z],[target_x,target_y,target_z],lens_mm]` for an independent inspection. Each uses `light` of `above` or `below` with identical pose and lighting across the pair.
- The default render profile follows the scene (rear or campus). Use `render_profile` when comparing an assembly with a different existing profile. Where past evidence uses other lighting, sampling or planting, rerender both sides with matching settings.
- Repeated review invocations reuse verified renders for the same scene, view settings and render code. To reuse an accepted prior candidate for the next baseline, set `"reuse_before": "build/refinements/<prior_feature>/after"` before preparation. The command regenerates the render if its scene, view recipe, references, render scripts or executable fingerprint differs.
- Log output is retained in the refinement directory. Each phase reports concise results. The command locks its own render queue. Coordinate with any Blender process launched outside this pipeline.

Review the evidence and stop for owner feedback. After approval, update the checklist, study notes and current state with the candidate scene path and measured results. The command writes no tracked renders, replaces no greybox and has no publication or reproduction target.
