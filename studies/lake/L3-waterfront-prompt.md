# Begin Lake Study L3a — The western waterfront

I am happy with **Lake L2e candidate W**. Use it as the provisional landscape baseline for L3. This is my latest decision, even if the tracked notes still describe L2 as in progress. W has visual approval for this purpose only. **Do not promote anything.** Phase 1 Gate 2 remains open.

Please carry out the first waterfront architecture study through measured, reversible Blender candidates and an interactive comparison viewer. Stop for my visual review. I want to decide where the building sits, what form it takes, and how it meets the water and hillside before we develop the rest of the lake-facing architecture.

## 1. Establish the session and freeze W

Work in the primary lake checkout. Read `docs/current_state.md` first, then `AGENTS.md` and `docs/lake_study.md`. Follow the current pass setup, refinement, parallel-session, Blender, reference and render-worker instructions. Check `git status --short --branch`, `git worktree list`, `make sessions` and `make refs`. This is a lake placement and support study. Respect active building claims and leave their generators and worktrees alone.

Use a separate ignored directory at `build/lake/l3a/`. Keep the generators, recipes, frozen inputs, variants, measurements, logs and evidence there. Preserve every prior study. Use deterministic Blender Python in metres. Start from copies of these exact L2e files, verified against `build/lake/l2e/measure/artifacts.json`.

| File under build/lake/l2e/ | SHA-256 |
| --- | --- |
| W/candidate.blend | e12e950604e0cfc42ffcd7ec52470208a5b6c902f144daf15a23788104e96996 |
| W/layout.blend | 4deb202ec940e9e6a5dfd75b17fe7d82680606987f2c8257209cc593a78daaf9 |

The older **L1 W** is an unselected western tower experiment. Keep it out of this baseline. Keep the accepted combined scene at `build/greybox_zfight/rear_candidate/approach.blend`, the promoted `build/castle_greybox.blend`, the masterplan and rollback files intact as separate controls.

Review both L0 survey viewers, their camera files, the L1 hillside and placement findings, and the L2 through L2e evidence relevant to this shore. Spend most time on `build/lake/l2e/index.html`, `README.md`, W’s recipe, edit records, structural extracts, checks, terrain and planting generators, native crops, parallax board, plans and sections. Freeze the relevant inputs before editing. Record sources and hashes. L2e’s audit records two live render-tool changes. Use the current queue workflow and distinguish tool drift from an altered scene, reference or camera. If the selected geometry cannot be verified, explain the discrepancy before building against another baseline.

## 2. Define the architectural question

Concentrate on the **left waterfront lights, stepped return, multi-storey arcaded façade and roof pavilions**. Include the immediate rock, terrace, retaining structures and access needed to explain them in three dimensions.

Read the whole composition in both paintings. Trace how this frontage relates to the ascending western walls and turrets, lookout, central openings and terraces, upper arcade, Hall and distant right-hand roofs. Map later L3 questions and leave credible space for their connections. Keep existing buildings fixed in this batch. Defer separate tower, summit, gate, belfry and eastern roof placement trials. Flag any genuine conflict with accepted geometry or an active claim.

I am particularly interested in whether the apparent bow of the frontage reflects a curved plan, angled ranges, a straight building seen obliquely, or overlapping structures partly hidden by rock and trees. Establish whether the building actually reaches the lake, stands behind a narrow ledge, or rises from a retaining platform. Let the evidence determine which interpretations deserve modelling.

## 3. Return independently to the originals

Inspect `reference/lake.png` at 7420 × 3392 and `reference/lake-higher.png` at 7196 × 3272. Study the full compositions, then the waterfront at native resolution. Preserve the original pixels. Label any diagnostic shadow lifts separately. Make independent traces before reconciling them with `build/lake/l0/measure/catalogue.csv` and `build/lake/l0_higher/measure/register.csv`.

These survey coordinates are search anchors in the two native grids. They may refer to different parts of the same feature. Repeated labels alone do not establish point correspondence.

| Feature | Low (u, v) | Higher (u, v) | Question |
| --- | --- | --- | --- |
| W01 | 1553, 2852 | 1860, 1956 | Are the shore lights on a narrow ledge, approach, platform or separate structure? |
| W02 | 1732, 2652 | Unresolved | Does the stepped return continue behind the rock? |
| W03 | 1877, 2458 | 2150, 1700 | How many ranges, storeys, bays and changes of direction are visible? |
| W04 | 1971, 2238 | 2256, 1471 | Which cap, if either, is shared between views? |
| N01 | Unresolved | 2022, 1505 | Is the smaller left cap an end pavilion or a separate roof? |
| W05 | 3533, 2856 | 3970, 2170 | Are these isolated lights connected to the frontage? |
| N04 | Unresolved | 4000, 738 | Does the existing garden arcade explain this upper range? |

Trace the water contact, reflection starts, visible base, piers, opening heads and spring lines, solid wall areas, horizontal bands, parapets, roof eaves and ridges, end returns, terraces, rock contacts and screening trees. Count visible bays or give a defensible range. Mark which boundaries disappear behind other surfaces. Separate direct observations, approximate tonal boundaries, possible repeated landmarks and inferred hidden geometry. Use the lights as evidence in daylight. Leave emissive windows, night lighting, atmosphere and reflection treatment for L5.

The original garden arcade was invisible in the low survey and visible beside the Hall near N04 in the higher survey. The existing crag watch projected to the opposite side. Recheck those identities in W, including other registered views where useful. Reuse confirmed structures. Preserve the garden arcade and watch in place. Avoid duplicating a known building or inferring a quay, boathouse, bridge, tunnel or rotunda from the lights alone.

## 4. Measure unchanged W before adding anything

Use the exact full-precision poses from both L0 `lake-camera.json` files, W’s matching recipes and the established 0.1–32,000 m lake clip. Preserve orientation, framing, sensor, lens, shifts, native grids and water at **Z −0.18 m**. Never align the paintings by scaling one onto the other. Keep all protected cameras locked.

For each important pick, report W’s first visible surface, depth, world position, and material or planting occlusion where relevant. Show bare and planted readings separately. For credible shared corners, roof tips and contacts, calculate ray convergence, closest separation, plausible depth and reprojection in both views. For uncertain features, project a range of positions, elevations and orientations into the other frame. The L0 shore-light rays missed by roughly 13 m. Test the correspondence again before using it to locate a foundation.

Draw a scaled site plan with both sightline fans, actual shoreline, submerged bed, contours, rock masses, existing architecture and likely access elevations. Cut sections along the façade, perpendicular to the shore and uphill toward the nearest credible connection. Establish a buildable envelope with dimensions and uncertainty. Identify where W’s foreground shelf screens the structure and where the far bank shows through. Use independent landmarks to check any fit. Document conflicts between the paintings rather than moving a camera.

Carry forward W’s composition controls and measure the same quantities on every serious candidate.

| Control | W |
| --- | ---: |
| Continuous winding course | 14,021.31 m |
| Higher column 860, first land in plan | 1,001.98 m |
| Higher 860, water row / skyline row / intervening band | 1669 / 1427 / 242 px |
| Connected higher opening at rows 1775 / 1700 | 424 / 177 px |
| Higher opening water / water visible beyond land | 463,111 / 32,541 px |
| Low column 860, first land / water row | 99.10 m / 2885 |
| Low opening mean absolute shoreline error | 4.80 px |

Use W’s full measurements and masks for both views. Preserve the near intimacy, open corridor, overlapping wooded points, concealed continuation, N’s ranges and D’s hillside transitions. The low edge near row 2885 has the opposite shallow slope to the trace. The far right low contact misses by 107 px and the higher bright line at 860 by 97 px. Record inherited discrepancies separately. Keep the lake course, mountain studies and broad terrain closed. Distinguish a building screening water from a real change in shoreline.

## 5. Develop reversible architecture

Begin with unchanged W. Test the simplest credible arrangement in solid massing. Compare it with a materially different interpretation if the two views support one. For example, isolate a change in heading or a faceted return before committing to a continuous curve. Hold unrelated variables fixed. Record footprint, rotation, shoreline setback, depth, floor levels, roof and cap heights, bay spacing and visible area for each. Retain rejected tests with a short explanation. Combine findings only where the comparison warrants it.

Develop the strongest form far enough to judge the architecture in daylight. Give it real depth, back and end walls, a plausible roof structure, legible structural bays, substantial piers, recessed openings, upper ranges, parapets and the supported roof forms indicated by the evidence. Match the existing Gothic campus in scale and construction. Keep uncertain details reversible. Avoid a flat scenic façade or a row of arches with no usable space behind them.

Resolve how the building stands and how someone reaches it. Show a continuous load path from roof and floors through walls, piers and foundations into rock or a credible retaining structure. Measure water clearance, ground penetration, cut and fill, and the space behind the frontage. Distinguish intentional submerged foundations from flooded floors and paths. Show a plausible entrance, landings, stairs or ramps, headroom, circulation and interior reserves. Walk the proposed local connection at human scale. Where the route depends on an unbuilt later structure, show its endpoint and reserve a connection with measured position, direction and elevation. State where access remains conjectural.

Fit the first massing to untouched W. If construction requires local excavation, grading, retaining walls or tree movement, isolate the effect in a separate comparison. Bound and quantify each change. Reseat affected planting and check roots, crowns, roofs and openings. Keep the foreground shelf and hillside support wherever possible. Defer unrelated vegetation and shoreline dressing to L4. Share structural dimensions and placements between lightweight layout and detailed candidates. Keep ornament in detail.

## 6. Inspect and render

Inspect solids from both L0 cameras before expensive work. Add an oblique along the waterfront, a landward or reverse view showing the back and foundations, and a 1.65 m access view. Check negative space, overlap, structural plausibility and unintended visibility from above. Use sections and cutaways where they explain hidden supports.

Follow the current GPU, queue and recovery rules in `AGENTS.md` and `docs/render_worker.md`. Keep builds, solids and custom diagnostics on the Mac through the shared queue. Use `WORKERS=1`, `RENDER_HOST=auto`, verified Metal locally and the checked RTX 4080 OptiX worker for lake pairs. Stop and report GPU or identity failure. Never fall back to CPU. Keep each pair on one GPU.

Prepare the checked lake directory format for each scene. Use `make lake-plan` to validate when useful, then `make lake-review` with frozen W as BEFORE, a ready candidate as AFTER and other ready variants in ALSO. Submit each matched mode once. Use `LAKE_MODE=bare` and `LAKE_MODE=clear`. Verify receipts, hashes and camera agreement. Reuse verified matching frames through the approved workflow. If offline, report exact deferred commands and complete independent work. Preserve interrupted jobs for recovery.

Match W’s daylight, seed, sampling, framing, water material and planting treatment. Keep scattering off. Use 2400 px at 12 samples for review and native borders at 16–32 samples for the façade, roof returns, openings and water contacts. Define new matching borders from the traces so both roof caps and the full base fit. Inspect at 1:1. Keep the render set focused on decisions that survive solid review.

## 7. Verify and present

Reopen the combined and lightweight scenes. Check structural parity, transforms, duplicate shells, exposed edges, water containment, terrain joins, support, planting contacts, stair geometry, landings, headroom, sockets, interior reserves and rear routes. Recheck the complete lawn-to-Great-Hall walk in each combined candidate. Compare with W’s 825 samples across 27 waypoints, three stair checks, nine sockets, three joins, seven reserves, 11 rear routes, 44 foundation checks and 3.94 m minimum covered gate clearance. Check new waterfront access separately. Compare protected aerial, lawn and Rear A/B views against W and the accepted geometry. Separate inherited differences from new regressions.

Provide a local interactive viewer at **`build/lake/l3a/index.html`** using the L2e viewer as the starting point. Include both full-resolution originals, unchanged W and the credible alternatives. Provide full frames, native waterfront details, bare and planted comparisons, side-by-side and wipe controls, toggleable measured overlays, water visibility masks, scaled site and floor plans, elevations, sections, diagnostic viewpoints and preservation checks. Include a concise comparison table with image residuals, dimensions, visibility, support, access, terrain and planting changes, and remaining conflicts. Link the scenes, generators, recipes, measurements, render receipts and a short README.

Recommend the strongest candidate for the next architectural batch, or explain why a choice is premature. Tell me which forms are well established, which are inferred, what remains unresolved and which additional reference angle would discriminate between surviving interpretations. Keep visual judgment distinct from measured agreement.

**Stop for my visual review.** Leave all work private and reversible. Do not promote W or the architecture, modify accepted state, merge scenes, update canonical registrations, run full verification, publish, reproduce or advance Gate 2.
