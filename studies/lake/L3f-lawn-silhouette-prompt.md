# Lake L3f · The banded turret, stepped return and lawn skyline

Continue L3 through a measured Blender comparison and a working local viewer. **I kept J after L3e.** Carry forward L3d J for S01 and S02, L3c T for the split hillside and independent lookout, and L3b E2 for the arena. L2e W remains provisional. Leave the L3e drum trials out.

**Can the stepped return at S09–S11 recover some of the lost lawn sky while keeping the terrace, slits and banded turret legible from both lake eyes?** Start with S07 fixed. Test S07 separately only if the lawn attribution and lake measurements justify it. Show what a person walking up from the lawn would notice. Keep J if the change simply shifts the obstruction or weakens the lake composition.

## Start from J

Work in the primary lake checkout. Read `docs/current_state.md` first, then `AGENTS.md` and the four owner decisions in `build/lake/` from `L3e-western-drum-decision.md` through L3d, L3c and L3b. These supersede the earlier recommendations and planning notes. Read the L3c and L3d study notes and L3e measurements. Follow the lake study, workflows, refinement, visual study, parallel, Blender and render-worker instructions. Check `make sessions`, `git status --short --branch`, `git worktree list` and `make refs`. Respect active claims.

Freeze copies of the J pair and matching inputs under a new ignored `build/lake/l3f/`. Verify source and copies against `build/lake/l3d/measure/artifacts.json` and these SHA-256 values before editing. Stop on a baseline discrepancy.

| Under build/lake/l3d/J/ | SHA-256 |
| --- | --- |
| candidate.blend | f6308727f17e751086be81726e7193ef9aca33b177153bbb583e33a4531d1207 |
| layout.blend | dd29df4a8326374ad925bd6ca89fd38603aefc400c0509db50ad61522291b0ed |

Use **J as BEFORE** for every comparison. Reopen a fresh copy of the appropriate J file for each trial. Use E2 only to measure inherited hillside effects. Keep the accepted castle, promoted greybox, masterplan, shared generators, registration, camera locks, rollbacks and all previous evidence intact.

Keep S01 and S02 including the raised slits, S03, the 24 m break from Y +26 to +50 m, N02, the E2 field and stands, planting, terrain, water at −0.18 m and mountains fixed. Preserve the split terraces and their separate bearings. No cuts to rock, tree moves, new towers, routes or continuous wall walk. Do not reopen S04–S06, add the uncertain S08 shelter, or solve the field tower or arena access.

## Establish the cost before modelling

1. Inspect the complete originals and native crops of `reference/below.png`, `reference/lake.png` (7420 × 3392) and `reference/lake-higher.png` (7196 × 3272). Use the locked lawn camera and both exact L0 poses, lenses, native grids and 0.1–32,000 m lake clip. Compare both L0 surveys, L1, L3c traces, L3d’s lawn overlay and `build/lake/l3e/measure/J-rays.csv`. Trace coping, wall ends, stepped crowns, slit heads and sills, turret bands, exposed foot, cliff and foliage separately. Mark uncertain continuations.
2. Reproduce `build/lake/l3d/measure/protected.json` against actual J and E2 geometry. The extra structural lawn obstruction is **3,127 pixels**, columns 247–333 and rows 389–559, zero above row 190. S07 alone covers 2,152 pixels and the return 1,745. They share 770. S03 and N02 project onto 173 already covered pixels. S01 and S02 contribute zero. Recompute which object would appear behind each removed part. Distinguish actual sky recovery from a change of foreground object. Check the original lawn painting, structural silhouette and planted appearance separately.
3. For each variant show recovered, still blocked and newly blocked pixels against J, plus the residual against E2. Report the union, overlap and frontmost ownership. Protect every previously clear pixel above row 190. Inspect nearby 1.65 m views along the existing walk on both sides of the strongest change. Keep those stations fixed.

| Painted anchor | Low u, v | Higher u, v | J bare first surface Low / Higher |
| --- | --- | --- | --- |
| S07 tip | 3584, 1210 | 3923, 1047 | S07 roof / main cliff |
| S07 band | 3586, 1491 | 3920, 1244 | S07 cornice / S07 roof |
| S09 retaining terrace | 3761, 2004 | 4104, 1626 | S10 slits / S10 base |
| S10 stepped wall | 3900, 1900 | 4200, 1530 | S10 crown / S11 base |
| S11 upper fragment | 4148, 1766 | 4360, 1361 | S11 slits / main cliff |

Record actual first surfaces, ranges and world positions bare and planted. Test edge spans, visible fractions and depth order along each trace. The Low S09 and S10 picks hit foliage with planting. Distinguish painted picks from actual geometry. S07’s model tip is near (3585, 1208) Low and (3893, 1070) Higher. Check tip visibility, eave width and exposed shaft in both eyes. A hidden roof earns no match credit.

## Test the smallest useful adjustment

- Start with diagnostic masks for each return component. Sweep crown height, uphill endpoint and short return depth independently where they affect lawn sky. Test what the other eye sees. Preserve the five genuine openings, coping support, shelf and wall thickness. Reject buried sills, exposed hollow ends, unsupported caps and disconnected slivers. Do not chase a zero count by deleting masonry.
- If warranted, screen small S07 changes independently and compare against the best return-only result. Protect the Low alignment, Higher separation from S01/S02, roof bands, hollow room, future door site and nearby returns. Only combine changes if the independent tests support both. Retain the least disruptive credible option and explain the rejected trade-offs.
- Use deterministic private Blender Python in metres with shared dimensions for layout and detail. Inspect `l3d/code/rise.py`, `variant.py` and `assemble.py` under `build/lake/`. Adapt their filters to replace only the selected existing objects once. Do not append another hillside. Show a scaled plan with the lawn and lake sightlines, sections through the coping, slits, rock and footings, and an uphill reverse. Reserve the existing seat views and provisional field frames 36 and 37 for independent checks.

## Compare and stop

Reopen every trial pair. Check scale, unchanged mesh and planting signatures, duplicate shells, seams, rock contact, openings, clearances, sockets and sightlines. Compare both water masks and protected aerial, lawn and Rear A/B views against J. Separate architectural skyline changes from mountain backdrop. Repeat the 825 walk samples, 27 waypoints, three stairs, nine sockets, three joins, seven reserves, 11 rear routes, 44 foundations and 3.94 m covered gate clearance. Preserve 16 wet arches, 4,400 wet samples, 12,674 arena probes, 2.23 m minimum sampled headroom and 236/240 clear seat rays. Identify changed rays individually. Adapt L3d and L3e checks to include every affected part.

Inspect matched solids first. Follow the current shared queue, device, thermal, offline and recovery rules. One Blender process per machine, `WORKERS=1`, `RENDER_HOST=auto`, verified local Metal and commissioned RTX 4080 OptiX only. Stop on GPU, identity or initialization failure. Never use CPU. Use the local queue wrapper for custom Blender commands. Run `make lake-plan` and `make lake-review` with frozen J and all ready variants together per matched mode. Reuse verified frames. Match daylight, crop, planting and seed. Compare 2400 px full views at 12 samples and native 16–32 sample borders covering S07 through the entire return in both eyes. Use the locked native lawn crop for the decisive comparison. Inspect receipts, poses, boards and native pixels. Never submit a duplicate.

Deliver **`build/lake/l3f/index.html`**. Lead with the J versus trial lawn difference and keep Low and Higher one click away. Include originals, bare and planted views, full frames, native crops, wipe, side-by-side, labelled ownership and recovery overlays, walk views, plan, sections, reverse and field checks. Link scenes, generators, recipes, measurements, receipts and a short decision note. Test locally. If no trial improves J, show the strongest rejected test and why. Separate measurements, inferred geometry, visual judgment and remaining misses.

Recommend one outcome and **stop for my visual review**. No merging, promotion, full verification, publication renders, publication, reproduction or Gate 2 advancement.
