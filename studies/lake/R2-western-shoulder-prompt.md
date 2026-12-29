# Reconstruction 02 · The western shoulder

**Can the same two western towers, S01 and S02, explain both lake paintings with less excavation than Z?** Show me where the hill has to stay as well as where it gets in the way. A well-supported decision to keep J is a successful result.

I agree with the direction of the first reconstruction study. Keep the camera locks, upper castle and arena fixed. **J remains the working scene.** Z is a hypothesis about the far site. ZT tests sensitivity to tree size. Neither has visual approval. Keep L3f postponed, leave S04–S06 unresolved and exclude the discarded map and its derivatives entirely.

## Start from the originals

Work in the primary lake checkout. Read `docs/current_state.md` first, then `AGENTS.md`. Follow the current lake, refinement, Blender and render-worker workflows. Check Git status, worktrees, `make sessions` and `make refs`. Respect other writers. Leave the older publication checkpoints intact.

Freeze the J detail and layout from `build/lake/l3d/J/` under a fresh, ignored `build/lake/recon2/`. Check both originals and copies against `build/lake/l3d/measure/artifacts.json`. Use J as BEFORE. Protect the accepted assembly and promoted greybox separately. Keep previous evidence read-only.

Inspect full frames and native crops of `reference/lake.png` (7420 × 3392) and `reference/lake-higher.png` (7196 × 3272). Use the exact `lake-camera.json` files under `build/lake/l0/` and `build/lake/l0_higher/`. Reopen the Blender files and measure evaluated world-space triangles. Use the original lawn, aerial and winter images for regression checks.

Under `build/lake/recon1/`, consult `README.md`, `cameras/findings.md`, `measure/summary.csv`, `measure/open-sky.csv` and `measure/surface-hits.csv`. Verify inputs against `measure/artifacts.json`. Adapt copies of `code/hits.py`, `sky.py`, `sections.py` and `guard.py` in your own folder.

## Decide what would disprove the proposal

1. **Check tower identity first.** Trace visible roof edges, eaves, exposed shaft intervals, wall ends and where one surface hides another. Mark uncertain edges and estimate how far a second plausible trace could move them. Compare J, the narrower R roofs and the wider Z roofs. Use the relative order, overlap and exposed masonry to challenge the proposed correspondence. Both tips and Higher roof sizes informed R1. They cannot independently validate it.
2. **Reserve a check before editing.** Have a separate reviewer trace a stretch of Higher rock or wall edge and a neighbouring stretch of Low silhouette. Save those traces and tolerances before fitting. Keep them out of the terrain search. Shape the trial using the remaining Low evidence and freeze the preferred geometry before scoring the reserved segments. If a segment is too ambiguous, mark it inconclusive. Never count a hidden roof as a match or a distant mountain as nearby rock.
3. **Measure errors in both directions.** On each reliably traced segment, count model cover in painted sky and missing mass where the painting requires solid ground or masonry. Report native-pixel edge distances and visibility by view. Separate vegetation, terrain, towers, walls and distant range. Track what becomes visible behind a removed obstruction. A smaller sky count can hide a worse hill.

## Isolate the smallest useful change

Use Blender Python, NumPy, the existing triangle depth and object-ID tools, and sections in metres. Recheck the Low sky sample and its 25 px inset. On Z the remaining rock first appears near **X −89, Y 46–49, Z 54 m** under the two Low poses. Those are visible surface locations. Derive the cutting limits from rays through both sides of the painted edge, the next surface behind the cliff, and foundation clearance. Use the alternate shore pose only to test sensitivity.

Keep J and Z as controls. In private copies of J, recreate Z’s far pair and northern wall. Hold that masonry fixed across terrain trials. **The projected tips cannot move in this test.** Score changes in what we actually see. Compare the unchanged hill, Z’s cut and a short series of local shoulder profiles. Restore the foreground bank towards J wherever possible.

Keep tree positions and sizes fixed apart from seating roots on changed ground. Test a targeted canopy change separately only where rays identify individual trees. ZT scaled 337 trees and left too much wall exposed.

For each profile show cut and fill against J on the same 10 cm grid, maximum depth, affected area, shaft visibility and exposed retaining wall. Z removed about 23,321 m³ with no fill. Its lower shaft spans 139 px bare and zero under opaque foliage in Low. Verify with rendered leaves.

Recommend a smaller cut only if the two views still support the far pair and the reserved edges match or improve on Z within the recorded uncertainty. If the result depends on a disputed trace or the camera assumption, show that sensitivity. If it requires removing supporting ground, moving a camera or hiding the wall in trees, show the conflict and keep J.

## Deliver the evidence and stop

Keep one geometry writer. Use independent subagents for tracing and checking the candidate against the reserved evidence. Use deterministic private scripts and matched detail and layout copies. Reopen both. Check seams, footing support, slits, room and door reserves, the northern wall gap and whether a future landing could physically fit. Draw the unresolved access in section. Leave the route unbuilt.

Compare against J in the locked lawn, aerial and Rear A/B views. Protect existing clear lawn sky, both water masks, the 825 walk samples, stairs, joins, sockets, foundations, arena arches and seat rays. Report any changed samples. Inspect both sides in solids before Cycles. Use the shared queues with `WORKERS=1`, `RENDER_HOST=auto` and GPU only. Use local Metal for diagnostics and the commissioned RTX 4080 for grouped lake reviews when available. Follow the device, thermal and offline rules. Run `make lake-plan` then `make lake-review` once per matched mode with J and the ready variants. Verify receipts and inspect matched full frames and native crops at 1:1.

Deliver a tested local viewer at `build/lake/recon2/index.html`. Lead with **original, J, Z and the strongest new trial** in Low and Higher. Include a wipe, bare and planted views, a plan locating the rays, a section through the decisive obstruction and a reverse oblique. Link the scene pairs, scripts, measurements and receipts. Show the strongest counterexample. Tell me what is measured, what is inferred and whether the evidence justifies changing J.

**Stop for my visual review.** No merging, promotion, full verification, publication renders, publication, reproduction or Gate 2 advancement.
