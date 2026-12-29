# Lake L3e · The broad western drum above the turrets

Continue L3 through a measured Blender comparison and a working local viewer. **I visually approved L3d J for S01 and S02, L3c T for the western hillside and L3b E2 for the arena. L2e W remains my provisional landscape.** Carry them all forward in J.

**What accounts for the broad conical roof and drum at S04 in both lake paintings?** Test whether the shoulder at S05 and projecting cap at S06 belong to the same structure, overlap it at a different depth or are already explained by the castle. Show what the strongest interpretation would hide from the other side. Keep J if the evidence does not justify a change.

## Start from J

Work in the primary lake checkout. Read `docs/current_state.md` first, then `AGENTS.md`, the three owner decisions in `build/lake/` (`L3d-turrets-decision.md`, `L3c-hillside-decision.md`, `L3b-arena-decision.md`) and the L3d and L3c study notes. The decisions supersede earlier recommendations and pending choices. Follow the lake study, workflows, refinement, visual study, parallel, Blender and render-worker instructions. Check `make sessions`, `git status --short --branch`, `git worktree list` and `make refs`. Respect active claims.

Freeze J and matching inputs under a new ignored `build/lake/l3e/`. Verify the source and copies against `build/lake/l3d/measure/artifacts.json` and these SHA-256 values before editing. Stop on a baseline discrepancy.

| Under build/lake/l3d/J/ | SHA-256 |
| --- | --- |
| candidate.blend | f6308727f17e751086be81726e7193ef9aca33b177153bbb583e33a4531d1207 |
| layout.blend | dd29df4a8326374ad925bd6ca89fd38603aefc400c0509db50ad61522291b0ed |

Use **J as BEFORE** throughout. Reopen a fresh copy of the appropriate J file for each trial. Keep S01 and S02 including J's raised slits, S07, both rock-backed terraces, the 24 m wall break, N02, S09–S11, the E2 field and stands, existing castle, planting, terrain, water at −0.18 m and mountains fixed. No rebuilding the lower hillside, moving approved buildings, cutting rock, clearing trees, adding access routes or solving the field tower in this batch. Preserve the accepted assembly, promoted greybox, masterplan, shared generators, registration, camera locks, rollbacks and all prior studies.

## Measure before modelling

Inspect both complete originals and native crops from the western skyline down to S07. Trace `reference/lake.png` (7420 × 3392) and `reference/lake-higher.png` (7196 × 3272) independently. Mark visible edges, tree and rock screens, uncertain continuations, roof breaks, eaves, drum sides, openings and connecting masonry. Keep both exact L0 camera poses, lenses, framing, native grids and 0.1–32,000 m clip. Compare the L0 surveys, the L1 western trial, L3c traces and `measure/pairs.csv`, and L3d `measure/J-rays.csv`. The old L1 western trial W is unrelated to the provisional L2e landscape W.

| Search anchor | Low u, v | Higher u, v | Bare first surface on J, Low / Higher |
| --- | --- | --- | --- |
| S04 broad drum tip | 3548, 730 | 3544, 304 | sky / sky |
| S05 shoulder | 3426, 1138 | 3430, 632 | sky / sky |
| S06 projecting cap | 3352, 1348 | 3397, 865 | main cliff / high block outshot |
| S07 fixed banded turret | 3584, 1210 | 3923, 1047 | S07 roof / main cliff |

1. Recheck those first surfaces bare and planted. Record object IDs, depth, world positions and visible spans across the full traces. Identify the rear needle, high block, garden turret, garden arcade, formal gardens and crag watch in the actual geometry. Check N03–N05 and the protected views before inferring a missing mass. A tip in sky alone cannot establish a new building.
2. Fit from each lake eye separately and predict the other. The prior closest-ray gaps for S04, S05 and S06 were 5.33, 6.78 and 8.11 m. Treat the midpoints as hypotheses. Sweep depth, elevation, footprint and roof proportions independently. Compare widths, exposed drum height, base contact, overlap order and visible fractions. The painted S07 tip is 36 px right of S04 Low and 379 px right Higher. Report the actual model separation separately. Reject hidden landmarks and solutions requiring a camera change.
3. Reserve independent checks before choosing a design. Use the existing uphill and spectator views, field frames 36 and 37 with their provisional cameras, and the locked aerial, lawn and Rear A/B views. L1's broad cone masked the rear needle and that trial cost rear sky. Measure those risks explicitly. Show a scaled plan with both sightline fans and foundations, a section from S07 toward S04 and a cross-section through the shoulder, crag and nearest accepted structure.

## Test the smallest supported interpretation

Compare untouched J against the smallest credible proposal. Test a shared drum and shoulder against separate depth planes only where the evidence supports both. Keep unsupported features unresolved. Use deterministic private Blender Python in metres, sharing structural dimensions between layout and detail. Build bearing bodies, walls, real openings where justified, roof support, interior reserves and a plausible future door site. Inspect the uphill side and foundation contact. Report any conflict that requires changing approved geometry. Do not build through existing rooms or add duplicate shells. If no credible addition survives, show the best rejected test and why J should stand.

Reopen each candidate and layout. Check mesh and planting signatures, scale, duplicate shells, seams, supports, openings, clearances, sockets and sightlines. Compare both water masks and protected silhouettes against J. The inherited 3,127 lawn sky pixels relative to E2 are all below row 190. Separate new losses from existing obstruction. Recheck the 825 lawn samples, 27 waypoints, three stairs, nine sockets, three joins, seven reserves, rear routes, 44 foundations and 3.94 m covered gate clearance. Preserve the 16 wet arches, 4,400 wet samples, 12,674 arena probes, 2.23 m minimum sampled headroom and 236/240 clear seat rays. Identify changed rays individually. Use L3d diagnostics as references and adapt their feature filters to include every new part.

## Compare and stop

Inspect matched solids first from both lake eyes, the uphill reverse, the field and the protected cameras. Follow the current queue, device, thermal, offline and recovery rules. One Blender process per machine, `WORKERS=1`, `RENDER_HOST=auto`, verified local Metal and commissioned RTX 4080 OptiX only. Stop on device, identity or initialization failure. Never use CPU. Use the shared local queue for custom Blender commands. Run `make lake-plan` and `make lake-review` with frozen J and all ready alternatives together for each matched mode. Reuse verified frames. Match daylight, seed, crop and planting. Review at 2400 px and 12 samples, with native 16–32 sample borders covering the entire drum, shoulder and S07 in both eyes. Choose new borders from the traces because the L3d crops exclude the upper skyline. Inspect receipts, poses, boards and native pixels. Never submit a duplicate.

Deliver **`build/lake/l3e/index.html`**. Lead with the most discriminating J versus trial comparison and keep the other eye one click away. Include originals, full frames, native crops, bare/planted toggles, wipe and side-by-side views, measured overlays, plan, sections, reverse and field checks, and protected-view differences. Link scenes, generators, recipes, measurements, receipts and a short decision note. Test the viewer locally. Separate observation, inferred depth, visual judgment and remaining misses.

Recommend one outcome and **stop for my visual review**. No scene merging, promotion, full verification, publication renders, publication, reproduction or Gate 2 advancement.
