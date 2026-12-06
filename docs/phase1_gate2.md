# Gate 2 visual review · north round turret

**Phase 1 remains incomplete.** The turret now sits between the west spires. Its diameter and the underside of its projecting rim read much closer to the aerial painting. The crest still misses the preset contour limit in both directions. Please decide whether to retain this diameter and position as the next checkpoint, and whether the central notch and right-hand roof overlap read correctly enough to retain the upper profile.

![Reopened before and after through the aerial camera, with a reference overlay under each render](../renders/phase1/north_turret/crown.png)

## What moved

The clean starting revision was `33c38dd9856944f53baa1f1ddfb2cb46a3739ab0`. The session before is a saved and reopened build of that revision. The much older original greybox and its 117.6 px held-out measurement remain available in the [historical comparison](phase1_gate2_history.md). Both checkpoint camera world and view-projection matrices are recorded at full precision in the [before record](../renders/phase1/north_turret/before.json) and [after record](../renders/phase1/north_turret/after.json).

The old crown extended past the left belfry on both sides. Its centre projected to x=1303, about 250 native pixels left of the painted drum centre. At y=535 the left belfry edge was just 1 px from its pick. The turret's position and diameter account for most of the miss. The turret moved 5.92 m east, retained its northing and base elevation, and its shaft radius fell from 3.50 to 1.78 m. The new parapet has eight shorter merlons and a flared stone course. Its peak is at 88.15 m. Depth along the aerial line of sight remains uncertain. Both belfries, the Hall bay and the skylit corridor retain their evaluated geometry. [Pre-edit diagnosis and tolerance](../renders/phase1/north_turret/fit.md) · [Enlarged native grid](../renders/phase1/north_turret/picks.png) · [Full overlap across the left spire](../renders/phase1/north_turret/overlap.png)

## Measured through the saved cameras

All distances use native aerial pixels. Each directed p95 samples the visible crest or rim of the evaluated mesh and the corresponding painted polyline. The reverse direction includes extra mesh outside the painted span. The checker identifies the crown by its merlons and deck surface, the rim by the widest circular course and the belfries by their square stages beneath the paired pyramids. Visibility comes from a full-scene depth test. The before crown has 199 columns behind the Hall. The after crown and rim are fully visible in the model and have zero cropped columns. The painted right tangent is less certain where it meets the stepped roof.

| Feature | Plate → mesh p95, before → after | Mesh → plate p95, before → after | Acceptance |
|---|---:|---:|---|
| Crown, fitted | 96.5 → 28.0 | 363.2 → 30.9 | ≤24 both ways · open |
| Lower molding underside, reserved | 112.8 → 5.1 | 375.5 → 5.6 | ≤9 both ways · passes |
| Left / right belfry edges at y=535 | 1 / 12 → 1 / 12 | 1 / 12 → 1 / 12 | ≤9 each · right edge open |
| Hall cap front south corner | 4.25 → 4.25 | 4.25 → 4.25 | ≤9 · passes |

The **worst crest miss** is 42.4 px at the right end of the modeled crown, (1669,512). Its nearest traced point is (1663,470), putting the model 6 px right and 42 px low. In the other direction the painted central notch at (1537,529) lies 32 px below and 1 px left of the nearest model crest. The model exposes a low end face beside the roof. The painting merges those forms. The reserved rim's largest local miss is 15.2 px at its right tangent even though its p95 passes.

On the historical trace, nearest visible owner-edge p95 improves from 117.6 to 18.0 px. The historical column at x=1549 regresses from 12 to 29 px low. The independent trace and old result stay archived. The crown is a fitted feature in this pass. The new named-contour measurements above govern the decision.

The lower camera sees zero turret pixels in either scene. Every lower-view owner and inverse-depth pixel agrees across the edit. [Full lower views](../renders/phase1/north_turret/lower.jpg)

## Four reopened-file audits

| Gate | Result |
|---|---|
| Mesh hygiene | Pass · 79 meshes, all 32 structures, zero scale, nonmanifold-solid or normal failures |
| Walkthrough and stairs | Pass · 15 waypoints, 668 capsule samples, zero clearance or slope failures. All three stairs pass. |
| Shells and sockets | Pass · 9/9 openings, seven reserved volumes, 27 wall probes within 1.6–2.0 m |
| Camera and render lock | Pass · both reference poses, lenses and native frames, all required QA renders and the 1.65 m eye path |

A disposable copy of each saved scene also passed the negative control. The checker found the real cap at its evaluated mesh corner, then returned `absent` with no distance after the eight cap vertices were removed and the copy reopened. [Detailed audit](../renders/phase1/audit_report.json)

## Next unresolved features

| Feature to review | Current error | Acceptance | Crop |
|---|---:|---:|---|
| Crown and stepped roof contact | 28.0 / 30.9 px directed p95, worst 42.4 px | ≤24 px both directions and visual agreement | [Crown and notch](../renders/phase1/north_turret/crown.png) |
| Right belfry inner edge at y=535 | 12 px right | ≤9 px | [Marked spire gap](../renders/phase1/north_turret/picks.png) |
| Aerial garden front walk edge | 85.1 px owner-edge p95 | ≤9 px on the clear paving boundary | [Garden](../renders/phase1/north_turret/garden.jpg) |
| Lower left crag break | 32.0 px owner-edge p95 | ≤10 px on the soft rock boundary | [Crag](../renders/phase1/north_turret/crag.jpg) |

## Reproduce on the Blender-capable Mac

Use a Git checkout with history through `33c38dd`, Blender 5.2.1, a C compiler and host Python 3.10+ with NumPy and Pillow 10.1+. Run from the repository root. Set `BLENDER` if the binary is outside the usual macOS Applications folder.

```sh
python3 src/verify/check_checkpoint.py
python3 src/verify/reproduce_checkpoint.py
```

The reproduction command rebuilds the pinned before from tracked inputs, then builds the current tree. Each pass saves the scene, reopens it for the four-gate audit and two-camera capture, and runs the comparisons and cap-removal regression. After the before exists, use **one command per edit**.

```sh
python3 src/verify/gate2.py after
```

Each invocation prints the exact saved path and SHA-256, gate outcomes and feature-paired changes. The machine-readable record, full camera captures, evaluated meshes and annotated comparison images live under `build/gate2/before` or `build/gate2/after`. The current review sheets are in `build/gate2/after/review`. Blender also produces `build/castle_greybox.blend` and refreshes the standard Phase 1 renders. CI checks the tracked reproduction inputs, local Markdown links, structure and feature IDs, paired records and a fresh SVG generated from the masterplan.

For a full-frame RGB comparison with a previous run, add `--compare-rgb /path/to/other/checkout/build/gate2` to the reproduction command. It checks deterministic data exactly and reports mean absolute RGB error, maximum channel error and changed pixels separately.

### Clean-checkout result

A fresh local clone at `cda3581` ran the documented commands on the Blender-capable Mac. The tracked-input check passed. For each scene, the evaluated vertex, triangle, owner and object-name arrays, camera matrices, five named measurements and both full owner-edge coverage tables reproduced exactly. Both disposable cap deletions returned `absent`. Across rebuilds the aerial RGB captures differed at 156 pixels before and 297 after out of 9,193,440 pixels per frame, by at most one 8-bit channel value. Both lower captures were pixel-identical. The saved Blender files have distinct SHA-256 identities per build. [Clean-run evidence](../renders/phase1/north_turret/reproduction.json)
