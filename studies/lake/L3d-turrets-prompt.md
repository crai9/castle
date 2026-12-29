# Lake L3d · The two lower turrets above the western arena

Continue the lake study through a measured Blender comparison and a working local viewer. **I visually approve L3c T for the western hillside and L3b E2 for the arena. L2e W remains my provisional landscape.** Keep T's split terraces, 24 m break in the ascending wall and independent lookout. The T/L choice is settled.

**Can the two lower turrets read more clearly from the low lake view while keeping the overlap I like in the higher painting?** Focus on S01 and S02. Show me the trade-off against T, including what a spectator sees from the arena. Keep T if a change only shifts the problem to another view.

## Start from T

Work in the primary lake checkout. Read `docs/current_state.md` first, then `AGENTS.md`, `build/lake/L3c-hillside-decision.md`, `build/lake/L3b-arena-decision.md` and `build/lake/l3c/README.md`. These owner decisions supersede earlier progress and planning notes. Follow the lake study, workflow, refinement, visual study, parallel, Blender and render-worker instructions. Check `make sessions`, `git status --short --branch`, `git worktree list` and `make refs`. Respect active claims. Stay within the lake study.

Freeze the T pair and matching inputs under a new ignored `build/lake/l3d/`. Verify both files against `build/lake/l3c/measure/artifacts.json` and these SHA-256 values before editing.

| Under build/lake/l3c/T/ | SHA-256 |
| --- | --- |
| candidate.blend | c2aaac25f61e5e796137a14b465d213412134beedce299c7085595e3410cca26 |
| layout.blend | 76aa9852f92bb60249e8c536f2597b9f869cd0a516bc595757c0866963f83872 |

Use **T as BEFORE** for every comparison. T already contains E2, W and the local tree moves. Use E2 only to isolate inherited hillside effects. Keep prior studies intact. Work in metres with deterministic private Python generators and shared dimensions for layout and detail. Inspect `l3c/code/rise.py` and `assemble.py` before adapting them locally. The old assembler adds a complete hillside to E2. On copies of T, replace only the affected parts once. Check for duplicate shells and compare unchanged geometry and planting signatures.

## Measure before editing

Inspect the full originals `reference/lake.png` and `reference/lake-higher.png`, native crops, both L0 surveys, L1 and the L3c viewer. Keep both L0 camera poses, lens and framing locked. Trace tips, eaves, shaft edges, openings, connecting masonry, ridge and tree occlusion independently in each painting. Mark inferred edges. Check the following L3c measurements against the actual geometry. Offsets are model minus painting in each image's native pixels.

| Feature | Low painted tip | Low offset | Higher painted tip | Higher offset |
| --- | --- | --- | --- | --- |
| S01 | 2938, 1718 | −277, −176 | 3099, 1104 | +61, +2 |
| S02 | 3066, 1524 | −225, −159 | 3196, 946 | +55, +13 |

Read the L3c ray profiles, `measure/tips.csv`, `cuts.csv`, `sweep.csv` and `field.json`. The nominal two-view solutions bury the tips behind rock. L3c's rejected cuts would take up to 5.77 and 3.56 m off the ridge just to expose the points. Preserve the rock. Measure first visible surfaces, exposed shaft heights, eave widths, roof spacing, overlap and wall contacts in bare and planted views. A hidden tip cannot count as a match.

## Test the smallest useful change

1. Sweep plan position, elevation and radius separately, then refine the most promising combination. Compare moving the pair together with changing their spacing or proportions. State what each change predicts in the other view. Keep S07, N02, the wall gap, upper castle, E2 arena, terrain, water, lighting and planting fixed. Adjust only directly affected foundations or short wall joints where needed. Show sections through the shafts and uphill returns. Preserve credible interior space, roof support and future door sites.
2. Reserve `reference/36.webp` and `reference/37.webp` as independent checks using the provisional L3b field cameras. Show where the pair and S07 project relative to the stands and field tower. In 37 the S07 eave lands around (594, 31) against an estimated (980, 134). Test whether the same tower could explain both field frames. Report uncertainty before inferring another tower. Leave the arena, new towers and access routes outside this batch.
3. In diagnostic solids isolate the contributions of the pair, S07 and the S09–S11 return to T's 3,127 pixels of extra lawn sky obstruction relative to E2, all below row 190. Account for overlap. Show any new loss against T separately. Preserve the lawn-to-Hall walk and protected silhouettes.

## Compare and stop for my review

Reopen the candidate and layout. Check signatures, scale, joins, bearings, openings, sockets, planting contacts, sightlines and both water masks against T. Repeat the 825 lawn samples and protected aerial, lawn and Rear A/B checks. Verify the 16 wet arches, 4,400 water samples, 12,674 arena probes, 2.23 m minimum sampled headroom and 236/240 clear seat rays. Identify changed rays individually. Report inherited issues separately.

Inspect solids from both lake views, the field, uphill reverse and lawn before rendering. Use the shared queues, one Blender process per machine, `WORKERS=1`, `RENDER_HOST=auto` and verified GPU only. Follow the current device, offline and recovery rules. Use `make lake-plan` and `make lake-review` with frozen T and all ready alternatives together per matched mode. Reuse verified frames. Keep daylight, crop, planting and seed matched. Review at 2400 px and 12 samples, with native 16–32 sample borders for decisive details. Inspect boards, receipts and poses. Avoid duplicate submissions.

Deliver **`build/lake/l3d/index.html`**. Lead with Low, T versus the best refinement, and make the corresponding Higher comparison one click away. Include the original paintings, bare/planted toggles, native crops, wipe and side-by-side views, field 36/37, reverse sections, lawn overlay and a short before/after measurement table. Link scenes, generators, recipes, evidence and notes. Test the viewer locally. If no variant improves on T, show the strongest rejected trial and explain the conflicting sightlines.

Recommend one outcome and **stop for my visual review**. Keep accepted files, masterplan, shared generators, registration, camera locks and rollbacks intact. No scene merging, promotion, full verification, publication, reproduction or Gate 2 advancement.
