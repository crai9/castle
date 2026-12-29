# Lake L3c — The western hillside above the arena

Carry out a measured, reversible Blender study of the **rock, rising walls, lookout and turrets above the western arena**. Take it through checked candidates and a local interactive comparison viewer. Stop for my visual review.

I want to understand how the slope rises from the arena to the upper castle. **Can one buildable arrangement explain which turrets, walls and stretches of rock are visible in both lake paintings?** In particular, establish whether the diagonal masonry belongs to a continuous ascent or to separate terraces that overlap in projection. Let the geometry leave a gap where the evidence runs out.

## Start from my selections

Work in the primary lake checkout. Read `docs/current_state.md` first, then `AGENTS.md`, `build/lake/L3b-arena-decision.md` and the relevant lake, workflow, refinement, parallel, visual study, Blender and render-worker instructions. My latest selections supersede the older L2 progress notes. Run `make sessions`, `git status --short --branch`, `git worktree list` and `make refs`. Respect active claims. This is a lake placement and support study.

**L3b E2 is my visual selection for the arena. L2e W is my provisional landscape.** E2 already contains W with the arena and its local tree moves. Start every candidate from fresh copies of E2. Use the arena-free W pair to isolate what the arena changed. Never combine the two scenes or restore W planting over E2. The earlier L1 W tower experiment is evidence of a failed trial only.

Freeze inputs under a new ignored `build/lake/l3c/`. Verify the full SHA-256 values against `build/lake/l3b/measure/artifacts.json` and the files below. Stop on a baseline discrepancy. Keep previous studies, the owner-accepted assembly, promoted greybox, masterplan, camera locks and rollbacks intact.

| Under build/lake/l3b/ | SHA-256 |
| --- | --- |
| E2/candidate.blend | e9767cc777901cd20561b35d1e3526c04ed3a840790b32f09c8ace60854e8e1a |
| E2/layout.blend | ed746df6e61f76212f6e60385451bcfb1406109455e21b8b7a19a9df259fa2be |
| W/candidate.blend | e12e950604e0cfc42ffcd7ec52470208a5b6c902f144daf15a23788104e96996 |
| W/layout.blend | 4deb202ec940e9e6a5dfd75b17fe7d82680606987f2c8257209cc593a78daaf9 |

Keep all new generators, recipes, input records, diagnostics, scenes, render evidence and notes private to L3c, using the shared queues and their normal job directories. Use deterministic Blender Python in metres.

## Read the slope in depth

Inspect the full originals `reference/lake.png` (7420 × 3392) and `reference/lake-higher.png` (7196 × 3272), then native crops from the arena parapet to the upper skyline. Trace each independently before consulting the L0 picks. Mark tips, eaves, shaft sides, shoulders, bases, coping lines, wall openings, changes of grade, crag breaks, tree screens and where each line disappears. Distinguish observed edges, soft boundaries and inferred continuations. Label any shadow lift. Lights can locate openings but cannot establish a path or stair on their own.

Inspect the supplied `reference/{34,36,37,48}.webp` frames or their pixel-identical PNG copies in `build/lake/l3b/inputs/arena/`. In 36 and 37, study the rock behind the inland seats and the walls, towers and gaps seen from the field. The private `measure/fit*.json` cameras under L3b were estimated from field markings. Use them as secondary checks with uncertainty. Leave their hillside features out of the initial lake fit. No further references are expected for this pass.

Reconcile with both L0 viewers, `build/lake/l0/measure/catalogue.csv` and `build/lake/l0_higher/measure/register.csv`. Use these as search anchors in independent native grids. Matching labels do not prove a shared 3D point.

| Feature | Low u, v | Higher u, v | Decision |
| --- | --- | --- | --- |
| N02 | unresolved | 3017, 1540 | Is the flagged lookout supported by the lower wall or a separate spur? |
| S01 / S02 | 2938, 1718 / 3066, 1524 | 3099, 1104 / 3196, 946 | How do the two pointed roofs, shafts, lit opening and connecting masonry overlap? |
| S03 / S08 | 3230, 1947 / 3587, 1950 | 3245, 1312 / unresolved | Is the rising line a wall, route, ledge or several interrupted surfaces? |
| S07 | 3584, 1210 | 3923, 1047 | How far forward is the banded turret? |
| S04 / S05 / S06 | 3548, 730 / 3426, 1138 / 3352, 1348 | 3544, 304 / 3430, 632 / 3397, 865 | Separate the large drum, overlapping shoulder and small projecting cap. |
| S09 / S10 / S11 | 3761, 2004 / 3900, 1900 / 4148, 1766 | 4104, 1626 / 4200, 1530 / 4360, 1361 | Where do the low coping, slit wall and stepped masonry actually join or end? |

Focus construction on the western ascent. Use S04–S06 and the S09–S11 return to bound its upper and lateral joins. Model supported portions within that slope. Keep uncertain adjoining masses provisional. Check N03–N05 against the existing garden turret, arcade, summit and rear silhouettes before adding anything. Preserve all existing buildings, including the garden arcade and crag watch. Defer unrelated summit, gate, belfry, eastern roofs, atmosphere and finish work.

## Measure before editing

Use both exact L0 `lake-camera.json` poses, original framing, lenses, native grids and 0.1–32,000 m clip. Keep water at Z −0.18 m. Review the L1 western trial, L2e W, L3a and L3b evidence. In L1 W the S01/S02 tips projected within 37 px per axis yet disappeared behind the low hillside. One terrace intersected a tower. **A hidden tip earns no credit for projection accuracy.**

1. On untouched E2, record bare and planted first hits, object IDs, depth and world position for the decisive picks. Show what W alone explains. Identify existing structures that already account for painted fragments. Map the rock and planting that screen prospective bases.
2. For credible point pairs, calculate closest ray separation, depth range and reprojection in each eye. Sweep depth, radius, elevation and heading where correspondence is weak. Check widths at eaves and shafts, exposed heights and overlap order. S07 lies about 36 px right of S04 low and 379 px right higher. Use this change to test separation. Never copy L1 W's 132.9 m spacing as a requirement.
3. Before fitting, reserve specific independent tests, such as the lower turret's exposed shaft, a wall disappearing behind a crag and the lookout's position below the pair. Record what each interpretation predicts. Use one eye to propose depth, test in the other, then reverse the exercise. Report pixel residuals, visible fractions and wrong foreground order separately. State which observations actually discriminate between alternatives.
4. Draw a scaled plan with both sightline fans, E2 footprints, contours and existing foundations. Cut sections along the ascent, from the inland stand through the lookout and lower pair, and through S07 toward the upper drum. Show where a foundation can bear, where the slope blocks a sightline and where a wall could be retaining ground.

## Build only what the comparisons support

First try simple structural masses on untouched E2 terrain. If both readings survive, compare a linked, stepped wall against separate rock-backed terraces. Hold unrelated variables fixed. Test the smallest local rock adjustment separately where needed. Record the edit boundary, cut and fill, before/after sections, tree movements and rejected tests. Keep W's lake course, mountains, foreground shelf and broad hillside transitions fixed. Do not manufacture visibility by clearing a swathe of trees.

Develop the strongest arrangement enough to judge from both sides. Give each turret a credible footprint, shaft, supported roof, interior reserve, entrance or explicit future socket. Show the uphill side of each wall, real thickness, foundations, returns, coping and openings. Distinguish a retaining wall from a defensible walk. Check drainage direction, unsupported spans, buried doors, dead ends, intersecting shells, exposed seams and floating roots. Share structural dimensions between the lightweight layout and combined scene. Keep ornament in detail.

Test whether a person could reach the first defensible terrace from E2's north landing at approximately (−177.827, 149.632, +14.30) m, pointing (−0.309, +0.951) in plan. Measure the actual vertical and horizontal gap first. Preserve the +16.10 m field, both open ends and the separate +12.40 m gallery reserve. Where justified, walk the local route with the project capsule and 1.65 m eye, checking widths, grades, steps, headroom and landings. Where evidence stops, give the last viable socket's coordinates, heading, width and elevation. Leave an unresolved connection explicit. Do not force a stair to the Hall.

## Prove the result and stop

Reopen both scenes. Compare every serious candidate with **E2 as BEFORE**. Separate inherited E2–W differences from new changes. E2's large roof already falls 1,427 px left low and 295 px left higher. Keep the arena fixed. Report any conflict that would require moving it. Check the exposed south wall, field sightlines and both end gaps from inside as well as from the lake.

- Preserve all sixteen wet arches. Reuse the E-labelled geometry probes that apply to E2, including 4,400 wet samples, 12,674 arena probes, 2.23 m minimum overhead and 236/240 clear seat rays. Identify any newly blocked ray. Recheck changed planting and bed contacts.
- Compare both water masks and profiles. E2 higher has 448,543 opening pixels, 32,385 beyond intervening land, connected widths 424/177 and water/skyline rows 1669/1427 at column 860. Low has rows 2885/2345 there and 4.80 px mean shoreline error. Distinguish screening from any real change to land or water.
- Recheck aerial, lawn and Rear A/B against E2 and accepted controls. Preserve the lawn-to-Hall walk with 825 samples, 27 waypoints, three stairs, nine sockets, three joins, seven reserves, eleven rear routes, 44 foundation checks and 3.94 m covered gate clearance. Report new sky loss, hidden accepted features and structural conflicts explicitly.

Inspect solids first from both lake cameras, the arena, an uphill reverse, an oblique along the walls and the local walk. Follow the current GPU and recovery instructions. Use one Blender process per machine, `WORKERS=1`, `RENDER_HOST=auto`, verified local Metal and the checked RTX 4080 OptiX worker. No CPU fallback. Use `make lake-plan` and `make lake-review` with frozen E2, one AFTER and all ready alternatives in ALSO, once per matched bare and clear mode. Match daylight, planting, seed and framing. Use 2400 px at 12 samples for review and matched native borders at 16–32 samples for decisive joins. Reuse verified frames, inspect the returned boards and check receipts and poses. Avoid duplicate submissions.

Deliver **`build/lake/l3c/index.html`** using the L3b viewer as the starting point. Lead with the comparison that best distinguishes the two depth readings. Include originals, E2 and candidates in both eyes, bare/planted toggles, native crops, wipe and side-by-side controls, measured overlays, sections, field and reverse views, and a concise table of predictions against observations. Link the scenes, generators, recipes, measurements, receipts and short study notes. Test the viewer locally.

Recommend the strongest supported arrangement and identify what remains conjectural. If no single arrangement works, show the specific conflicting sightlines and the smallest unresolved choice. **Stop for my visual review.** Do not modify accepted state, active building generators or canonical registrations. No promotion, merging, full verification, publication, reproduction or Gate 2 advancement.
