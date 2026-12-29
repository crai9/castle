# Lake study · L0 to L3e

The owner [kept J after the western drum trials](L3e-western-drum-decision.md). J includes the lower turrets, split terraces, separate lookout and waterfront arena on the provisional W landscape. The [current state](../../docs/current_state.md) records the accepted castle and promoted layout. The [L3f brief](L3f-lawn-silhouette-prompt.md) starts from J.

## What led to J

| Stage | Decision and evidence | Source |
| --- | --- | --- |
| L0 · Cameras | Keep independent [Low](l0/lake-camera.json) and [Higher](l0_higher/lake-camera.json) views. See [survey assumptions](../../docs/lake_study.md#l0--survey-the-unchanged-castle). | [Low fit](l0/fit.py) · [Higher fit](l0_higher/calibrate.py) |
| L1 · Near slope | Keep D’s near hillside. Its lake closes too early in [Higher](../../docs/lake_study.md#the-bend-in-the-higher-view). | [Terrain](l1/code/land.py) · [Assembly](l1/code/build_trial.py) |
| L2e · Basin | [W remains provisional](l2e/README.md). Compare headlands and planting (`l2e/review/daylight.png`) in both views. | [Basin](l2e/code/basin.py) · [Shore](l2e/code/relief.py) · [Planting](l2e/code/planting.py) |
| L3b · Arena | [E2](L3b-arena-decision.md) keeps two open ends and sixteen wet arches. See the field comparison (`l3b/review/arena-board.png`). | [Oval](l3b/code/oval.py) · [Structure](l3b/code/make4.py) |
| L3c · Hillside | [T](L3c-hillside-decision.md) keeps the 24 m gap. Compare planted (`l3c/review/native-clear.jpg`) and bare (`l3c/review/native-bare.jpg`) views. | [Terraces](l3c/code/rise.py) · [Assembly](l3c/code/assemble.py) |
| L3d · Lower turrets | [J](L3d-turrets-decision.md) raises the S01 slits. Compare the whole view (`l3d/review/full-clear.jpg`), planted (`l3d/review/native-clear.jpg`) and bare (`l3d/review/native-bare.jpg`) details. | [Dimensions](l3d/code/variant.py) · [Turrets](l3d/code/rise.py) · [Assembly](l3d/code/assemble.py) |
| L3e · Drum trials | [Keep J](L3e-western-drum-decision.md). Both trials obstruct the rear skyline. Check planted (`l3e/review/native-clear.jpg`) and bare (`l3e/review/native-bare.jpg`) views, rear controls (`l3e/review/solid-guard.jpg`), plan (`l3e/review/plan.png`) and sections (`l3e/review/sections.png`). | [Trial geometry](l3e/code/drum.py) · [Measurements](l3e/measurements.md) |

## Spatial reconstruction

The [portable recipe](reconstruction/README.md) includes the fitted cameras, geometry generators, numerical parameters and independent tests. The [building names and decision record](reconstruction/DECISIONS.md) cover the later Q, Z and Z2 studies. See [current state](../../docs/current_state.md) before selecting a baseline.

## Using the local study

Git keeps the decisions, briefs, camera definitions, selected generators and measurements. Milestone boards stay in the local review folders. The decision notes take precedence over earlier trial recommendations. Keep the working folders under `build/lake/` when transferring a study. They contain the Blender scenes, frozen inputs, generated viewers, measurements and full manifests. Links into `build/` in historical reports require that local copy.

The working pair is `build/lake/l3d/J/candidate.blend` and `build/lake/l3d/J/layout.blend`. The [checksums](SHA256SUMS) cover the camera files, selected scenes and each full local manifest from L1 through L3e. From the repository root, check those files after a local transfer with `shasum -a 256 -c studies/lake/SHA256SUMS`.

Use the archived Python as a record of the geometry. The checksums apply to the frozen working files in `build/lake/`. The original scripts expect the working directory structure and some write results there. Preserve frozen inputs and follow the [current refinement workflow](../../docs/refinement.md) in a fresh working folder.
