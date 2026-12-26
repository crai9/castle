# Lake, hillside and castle

**Planning only.** Reconstruct the whole [lake view](../reference/lake.png) as one continuous environment with the accepted campus. The first review should answer which buildings we already have, how they overlap from the water and where the terrain must change. Keep the [accepted scene, layout and rollback](current_state.md#which-files-to-open) intact.

## L0 · Survey the unchanged castle

1. Freeze the accepted combined scene and promoted greybox as separate inputs using the [refinement workflow](refinement.md). Keep the study under ignored `build/lake/`. Review the locked aerial, lawn and winter views alongside the plan and south elevation.
2. Run `make refs` and use [reference intake](visual_study.md#reference-intake) for each new original. Give each distinct viewpoint its own camera and native pixel grid. The 7420 × 3392 lake image's `below.png` routing selects previews only. Register a crop against a parent only if a measured fit supports it.
3. Catalogue every visible mass, including partially hidden roofs. Record native picks, candidate object IDs, confidence, front-to-back order and contradictions by view. Mark unknowns explicitly. The apparent curved facade at the far left needs its own evidence before assigning a footprint or identity.
4. Fit camera position, orientation and focal length to widely spaced summit landmarks on the unchanged assembly. Try the paired Hall pinnacles, round tower shoulders and tall tower corners where identities hold. Reserve independent points to test the fit. Compare several plausible lenses and distances. Record native pixel errors and mismatched overlaps by region. If a painting cannot fit one camera, map the conflicts.
5. Ask for the most useful missing angle only after testing the available ones. A view from farther along the shore that separates the same towers, with the waterline and summit in frame, is particularly useful. A higher oblique showing the lawn relative to the shore would resolve a different ambiguity.

**Camera setup.** The [recipe validator](../src/refinement/run.py) accepts a `reference` field only for the locked aerial, lawn and Rear A plates. For L0 use a separate inspection pose or study camera without that field. Record the lake PNG hash, native picks and camera parameters alongside the recipe and compare the original independently. Keep existing camera locks intact.

**First review** — labelled reference and unchanged projection, a plan with camera rays, and two sections through the hill. Cut one along the ascent and one along the lake sightline. Show visible and hidden landmarks, water-level alternatives and confidence. Keep the fitted camera fixed for subsequent comparisons. No shared geometry edits in L0.

## L1 · Test hillside depth

The [masterplan](../specs/masterplan.json) uses metres, +Y north, +X east and +Z up. The lawn sets Z = 0. Its centre near Y = −140 and the Hall at Y = +20 give roughly 160 m of northward separation for 64 m of rise. This is a starting constraint. Measure the saved objects before using it. The route bends east to the gatehouse and west to the Hall. Lake camera depth can involve both X and Y.

- Compare the existing layout with a terrain-only alternative first. Test a local shift of a building and its supporting terrace only where a discrepancy persists across plausible cameras. Record ΔX, ΔY and ΔZ, changes in projection, occlusion order and impacts on stairs, walls, paths and foundations.
- Keep aerial, lawn and rear cameras locked. The aerial controls Hall and court footprints, the lawn controls ascent and eastern skyline, and winter controls rear overlaps. Propose the lake view as primary evidence for exposed shoreline and lake-facing cliffs. Present conflicts on shared structures to the owner before revising their accepted placement.
- Keep water elevation separate from the lawn datum. The visible near shore need not be the horizon. Check sections against the existing [distant valley](../src/greybox/terrain_and_ascent.py), including the protected lawn sightline. Identify where replacement terrain must join the existing hillside. Mark unseen basin depths and far-bank extent as inferred.

## L2–L5 · Build in reviewable passes

| Pass | Whole-view coverage | Review evidence |
| --- | --- | --- |
| L2 · Land and water | Lake extent, basin, far ridges, shore bends, headlands, cliff shelves and rock faces | Plan, waterline sections and daylight silhouettes. Check exposed terrain edges, flooded paths and floating foundations. |
| L3 · Architecture | Left waterfront lights and multi-storey facade, ascending turrets and walls, central openings and terraces, upper castle, right-hand belfry and descending roofs | Matched bare crops and a second angle. Reuse confirmed structures. Keep uncertain masses provisional. Resolve access, supports and joins. |
| L4 · Landscape | Shore rocks, trees, scrub, exposed crag, gaps framing walls and distant woods | Bare and planted pairs, root contacts, views from the water and a 1.65 m approach. |
| L5 · Night | Sky, clouds, atmospheric depth, lit windows, paths, pools of light, ripples and reflections | Matched daylight and night views from the same geometry. Check light sources against their reflections. Keep lake lighting and cameras study-local to preserve the [base audit](../src/verify/audit_phase1.py). |

For each structural change, share dimensions between lightweight and detailed candidates. Check the walk from lawn to Hall, landings, headroom, sockets, interior reserves, rear routes and protected silhouettes. Review labelled reference, before and after crops under the [render rules](../AGENTS.md#match-render-quality-to-the-decision). Log measured changes separately from inferred depth. Visual acceptance, greybox promotion, Gate 2 and publication remain separate decisions.
