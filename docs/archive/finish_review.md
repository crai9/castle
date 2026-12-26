# Rear campus · Photorealism implementation guide

> Historical record. Use [current state](../current_state.md) for accepted inputs and [the agent guide](../../AGENTS.md) for current procedures.

22 December 2026 · [Accepted assembly](../current_state.md#which-files-to-open) · [Finish evidence](rear_priorities.md#rear-photorealism-finishes) · [Checklist](rear_checklist.md)

> Paths under `build/` other than the tracked `build/castle_greybox.blend` are machine-local ignored artifacts (review viewers, intermediate scenes, and batch scripts).

**S1–S5, the [rear bank study](rear_priorities.md#rear-bank-study), all optional [finishes §§1–10](rear_priorities.md#rear-photorealism-finishes), and the shared `src/greybox/` [geometry investigations](#separate-geometry-investigations) (plus Option 1 W5 belfry pier sync and Wave 2 circulation decisions) are approved and promoted (`357b7a660913caed`, 22 December 2026).**

The ranking below covers optional further work. It gives equal weight to the locked rear compositions and a person walking the site. A flaw that recurs along an approach or occupies much of a frame ranks above a detail that needs a tight crop. For a distant still alone, move slate and atmospheric depth ahead of stair wear.

Earlier S5 evidence lives in `build/s5/audit/`. Open `priorities.png` for ten native crops. The five additional 2400 px, 12-sample Metal inspections are `wide.png`, `road.png`, `stair.png`, `walk.png` and `eaves_close.png`. The [approved S5 review](rear_priorities.md#weathering-and-light-study) supplies the other seven views. Older S1 drum and S2/S4 bridge images are supporting evidence only.

## What to preserve

| Finish | Evidence from the accepted passes | Remaining limit |
| --- | --- | --- |
| S1 · Stone | 21 beds per 6 m of field stone, 13 per 5.4 m of dressing. All 20 landmark checks passed. | Correct dimensions can still look flat. The accepted tapered-face mapping has 80 rear and 42 inherited ashlar faces over 15% stretch. Check visibility before touching their seams. |
| S2 · Openings | Explicit glass, recess and stone assignments. All 40 opening probes retained at least 95 mm of reveal. | A reveal measures the front of the opening. It says little about what is visible behind the glass. |
| S3 · Slate | 145,288 physical tiles on 38 roofs, zero missed deck contacts. Keep the measured 191.5 mm mean exposed gauge. | Tile-to-tile contrast and the treatment at roof penetrations can give away the construction. |
| S4 · Paving and coping | 1,788 paving faces within 1.91% edge error, 53/53 nosings with at least 50 mm overlap. | Aligned joints and stair-edge wear still need variation across the width of a route. |
| S5 · Weathering and light | The drum field darkened about 0.6% while a selected enclosure patch darkened over 15% under both rigs. Two keep windows lost 14–20% in mean rendered RGB. | Local staining works. The present corner samples approximate contact, and light varies more obviously within some windows than between rooms. |

## How to start a batch

Use this as a queue. Start with the first unfinished section unless the owner chooses a view. Each section describes a small first experiment, the generator to change, the comparison that should show the result and reasons to reject it. Numeric trial values below are starting points for tests. Only measurements identified as accepted are baselines. Hidden construction, particular repairs, species and room layouts are inferred.

1. Read [current state](../current_state.md), [project instructions](../../AGENTS.md), [Blender notes](../blender_env.md) and [refinement](../refinement.md). Check `git status` and run `make refs`. Start a fresh conversation per approved batch. Check the latest accepted file and hash before using the paths below. If local evidence is absent, recover the accepted inputs and establish parity before comparing a regenerated scene.
2. The approved starting point on 22 December is `build/greybox_zfight/rear_candidate/approach.blend`, SHA-256 prefix `97437106af3e85d5` (`approach_full_signature` `452b47b8e1d65b5f`, `rear_geometry` `83de560b443bc927`; opt-in §8 `T2` daylight alternative `build/wave2/daylight_alt/approach.blend`, `6015bdb137a0dc6f`). Open `build/greybox_zfight/index.html`, `build/wave2/index.html`, `build/timber_iron/index.html`, `build/atmos/index.html` and [the acceptance record](rear_priorities.md#rear-photorealism-finishes). Keep `build/wave2/candidate/approach.blend` (`7f88915158bd54e1`) as immediate rollback (`build/slate/candidate/approach.blend`, `a6b339db6fc89817`, as previous rollback); intermediate checkpoints (`timber_iron`, `atmos/daylight_alt`, `paving`, `windows`, `banks2`, `masonry`, `shrubs`, `banks`) are also retained under `build/`. Use **the approved after images** only where all settings still match. Older views locate problems but need new matched baselines. Keep the original seven-layer and rear viewers for historical comparisons.
3. Prepare a new recipe, e.g. `build/shrubs_r1.json`, using `build/banks/recipe.json` as a pose source. Change the feature ID, baseline and views. Keep `rear_probes` true. For an incremental assembly use `build: candidate` and a new output file. The banks build script already adds the four approved meshes to S5. Running it on the accepted banks scene would double them. For a clean rear build use the camera input in current state. Select `replant: true` for ground or planting changes. Verify the bank attributes and shader survive any collection reuse because they also live on the underlying terrain. Preserve object names and part order for material recovery.
4. Freeze before editing. For the candidate example below, assemble and save the new combined scene from the edited generators between the first and second commands. Inspect `solid.html`, both `checks.json` files, sections, contacts and protected masks after diagnosis. Proceed to review only after these checks and Metal device confirmation.

```sh
make refine RECIPE=build/shrubs_r1.json REFINE_PHASE=prepare
make refine RECIPE=build/shrubs_r1.json REFINE_PHASE=build CANDIDATE=build/shrubs_r1/candidate/approach.blend
make refine RECIPE=build/shrubs_r1.json REFINE_PHASE=diagnose
make refine RECIPE=build/shrubs_r1.json REFINE_PHASE=review
```

Use one Blender render process, Cycles on Apple Metal GPU only. Stop and notify the owner if unavailable. Keep cameras, exposure, light, seed, crop, planting outside the test area and sample count identical across each pair. Use 2400 px wide at 12 samples for full comparisons, matching higher baselines. Use 16–32 samples for native borders. Prefer two or three matched pairs per experiment, including a neighbouring control. Use bare and planted comparisons where planting can hide a defect. Inspect at 1:1 and show labelled reference, before and after. No upscaled preview can establish detail.

### View and evidence map

Use `CAM_REAR_A` and [winter](../../reference/rear-winter.png) for registration. These rectangles are top-left pixel bounds in the full 6356 × 3256 frame, with exclusive right and bottom edges. They locate the feature and are not survey points. Mark new independent targets before changing proportions. Use `CAM_REAR_B` for depth. The generated spring image suggests finishes only.

| Native crop | Bounds | Inspect |
| --- | --- | --- |
| Enclosure | 1760, 1400, 3740, 2360 | Gate shoulder, drum, join, runoff. Repeat under `above` for the second rig. |
| Upper stair | 3460, 1380, 4350, 2140 | Banks, lamps and landing |
| Cones and lantern | 980, 560, 1920, 1620 | Gable glazing, conical slate, road side |
| Seven bays | 1860, 860, 3160, 1480 | Room groups, dormers, stacks |
| Keep and gallery | 3480, 240, 5150, 1180 | Recesses, high lantern and window brightness |
| Terraces | 3650, 1050, 5500, 2220 | Paving, edges, water paths |

For the 2400 × 1350 `below` rig, copy `gate` and `stair` poses directly from the banks recipe. Reuse `road`, `walk` and `east_run` from `build/s2s4/s2s4_config.py`. If missing, the following pose triples give position, aim and lens in mm. `SDZ` means convert the first two entries through [mass.xy](../../src/rear/mass.py) then append world Z. `XYZ` is already world space.

| View | Position | Aim | Lens |
| --- | --- | --- | --- |
| gate | SDZ(−22, 152, 55.1115) | SDZ(−18, 172, 63) | 22 |
| stair | SDZ(30.95906745, 186.94081093, 58.09) | SDZ(33, 206, 65.3) | 19 |
| road | SDZ(−85.45390625, 217.33984375, 71.71640625) | XYZ(85, 44, 75) | 22 |
| walk | SDZ(−24, 171.05, 51.65) | SDZ(−6, 170.5, 55) | 21 |
| east_run | SDZ(69.41753205, 198.39809572, 83.65) | SDZ(85.68246795, 205.00190428, 77.1) | 24 |
| eaves_close | SDZ(−26, 178, 77.5) | SDZ(−9, 189, 71.8) | 42 |

## Remaining finishes in priority order

### 1. Foreground shrubs and ground cover

**First target.** Inspect the lower left of `gate` beside the newly accepted moss, then move sideways at 1.65 m eye height. Trace several obvious flat fans back to their actual object and polygon ranges with camera rays. The likely source is the `RearScree{j}` understorey in [landscape.plant](../../src/rear/landscape.py). The similarly named `STUDY_Foliage_RearScree` in [bank_detail](../../src/rear/bank_detail.py) is loose stone. Preserve it and the new ferns.

1. Record each selected shrub's root, reach, tint, patch and original leaf ranges. Generate the original candidates in their existing sequence, including discarded sprays. Replace just the selected ranges after consuming their original draws. Use a separate deterministic seed from patch and seat indices for replacements. Check that untouched positions and tints remain identical.
2. Use [_Plant.spray](../../src/study/foliage.py) and its material conventions for distant growth. On near plants build tapered stems from the embedded root, fork them at different heights and place short shoots along the branches. Attach folded two-sided leaf clusters by their bases, varying azimuth, curl and elevation. Preserve the atlas UVs, transmission and colour family. Remove the corresponding old fans. Inspect from behind for disconnected leaves, dark backs and intersecting planes.
3. Add sparse fallen leaves, exposed stems, embedded chips and thin soil within the footprint of each clump. Query `landscape.surfaces` for support, exclude paving and masonry, and use [verges](../../src/rear/verges.py) margins and [meadow.clearing](../../src/rear/meadow.py) to keep the path readable. Avoid repeating circular dark patches. Reuse existing gravel where present.
4. In a separate extension inspect the lower bridge bank and gaps between meadow shrubs. Vary grass height, dead stems and bare soil in irregular patches. Review `_bank_trees` and `_valley_woodland` from A and B. Try regrouping distant silhouettes before adding trees. Preserve the accepted near roots and screen the L3 opening from encroachment.

**Accept when** the silhouette shows gaps, forks and overlapping leaves from both approach directions without popping into a thin plane. Compare the gate, lateral view and bridge. Report root errors, card and triangle deltas, changed tree IDs and route tests. The accepted banks already added 179,074 cards. Concentrate detail where it resolves in the camera and retain a separate cost estimate for eventual UE work.

### 2. Masonry depth, corners and mapping

**First target.** Use `road` at the gable return, `stair` on the lower left wall and `walk` for the near enclosure. Inspect the arcade join in light that rakes across the wall. The accepted [_lime](../../src/rear/weathering.py) changes colour and roughness on five groups. Preserve its height fade and S5 damp masks. The next improvement is relief, especially where a stone turns a corner.

1. Recover the part's material, local axes, bed heights and joint positions from [finish._s1_swatch and map_part](../../src/rear/finish.py). Overlay the joint mask on the accepted render. Drive displacement, mortar colour and face boundaries from that same pattern. Avoid a second independent brick grid. Distinguish occasional pale repointing from worn, granular recesses.
2. First test one outside corner. Continue the same course around both faces, alternating long and short returns. Try 3–8 mm of joint recess, a few millimetres of block projection and small chipped bevels on selected exposed arrises. These are inferred trials. Seat closed stones into the backing and remove coincident visible faces. Keep jamb openings, cap bearing, interior reserves and walk widths. Use true returns on the visible jambs and caps where parallax justifies them.
3. Elsewhere derive a height mask for bump and vary tooling direction and roughness by stone. Separate broad quarry and repair groups from fine pores. A 1536 px texture over 7.2 m gives about 4.7 mm per texel. Add independently scaled fine detail in [surfaces](../../src/study/surfaces.py) using a rear-only material variant. Check for identical noise across joints or double-darkened seams.
4. Audit tapered ashlar separately. Project the 80 rear and 42 inherited high-stretch faces into the target views, rank by visible area and fix only proven misses. Locally unwrap battered strips using per-course arc length, unwrap angles across the seam, keep world-Z beds and put the closure on the hidden return. Compare seam counts, stretch and Z error before extending to another drum. Preview both studies for shared edits.

**Accept when** side lighting and a shifted camera show real depth at the return, regular beds survive and distant walls stay quiet. Run `verify_s1_stone_scale`, S2 reveal and S4 trim checks. Keep 20/20 landmarks, preserve previously passing flat faces and report any remaining visible stretched faces. Do not move the collision surface to create recesses.

### 3. Remaining angular bank profiles and soil pockets

The approved slope blend removed the straight grass stripe. A smooth material can still leave a straight outer edge. Inspect `gate` near pixel (1390,629) and `stair` near (1290,445) in the full working views. Compare a flat solid silhouette with the shaded image. If the edge disappears in solid view, investigate the material or normals before adding geometry.

- In [bank_detail](../../src/rear/bank_detail.py) inspect `PATCHES`, `_slope_field`, `_anchors`, `_shelves` and `_scree`. Trace only the conspicuous exposed runs. Add uneven breaks, overlapping short lips and a shallow recess between ledges, following the existing bedding direction. Vary spacing and taper thickness into the support. Project the full footprint onto the local rock, bury both ends and reject spans over voids. A centre hit alone can leave floating tips.
- Use small neighbourhood height samples and sky shelter to separate convex, drained ridges from soil-bearing hollows. Blend thin turf into granular soil along those hollows and place sparse grit at their downhill edge. Preserve existing wear, moss and low plants. Keep the surveyed support mesh intact. A cut into the real hillside or a changed stair shoulder needs a separate layout assessment.
- Check the stair from both sides and the upper road from A. Compare sections through every changed ledge. Test closed outward solids, positive volumes, actual terrain overlap per stone, planting seats and exclusion from paths and architecture. Reject pasted discs, repeated sawteeth, buried lamps, unsupported ends and new hard transitions at patch boundaries. Compare at distance as well as eye level.

### 4. Window depth and room lighting

**First target.** Pair the bright stepped gable with a dark gallery control. Inspect [gable._great_light](../../src/rear/approach/gable.py), [gallery](../../src/rear/upper/gallery.py), [finish](../../src/rear/finish.py) and [weathering.occupied_glass](../../src/rear/weathering.py). Trace each chosen pane to its generated part, opening ID, material role and floor. Keep the existing occupied selection and explicit glass, void and stone routes. Never brighten a blind arch to fill a gap.

1. Section a jamb and head. Measure the glass setback and find any opaque wall behind it. Add short lining returns and a dark, recessed interior plane only where there is space. Check oblique rays through the daylight opening. If the current shader or backing blocks the interior, test a rear-only transmission mix on clear panes, or simulate the depth with a masked room gradient. Do not carve through a load-bearing mass or invent a playable room for a lighting test.
2. Keep the [glazing](../../src/study/surfaces.py) 215 × 308 mm diamond layout, lead mask, facet tilts and reflected sky. Use a deterministic key shared across the lights of one room, derived from range, storey and bay group. Write the group's intensity and opening-local coordinates to face corners before batching. One object can contain many rooms. Fade towards the jambs and head, vary neighbouring rooms modestly and retain only a small component of the existing per-pane noise. Keep lead non-emissive.
3. Render the cones, seven bays and keep gallery, then the relevant reverse view. In fixed rectangles compare average room values and within-room pane spread, excluding lead. The room should read before the diamonds. Keep unoccupied bays dark but reflective and avoid glowing stone reveals. Run `verify_s2_openings` on the reopened scene, preserve 40/40 probes at ≥95 mm and explicitly check blind roles, backing depth and new lining clearances.

### 5. Wear on paths, stairs and coping

**First target.** Compare the lantern bend and a straight flight in `east_run`, then the road, lower bridge and drum walk. Use [finish.step_finish](../../src/rear/finish.py) and [surface wear](../../src/study/surfaces.py). Preserve local road alignment and radial mapping at the drum.

- Compute distance along each route and signed offset across it from the same centreline and tread fronts used by the generator. Normalise by available width. Try a soft band through the middle half of the clear width with gradual drift around bends. Match its position across shared landing boundaries. Supply a separate interpolated coordinate to the shader so a wide quad with both corners outside the band still has a worn centre.
- Multiply the existing `Study_Nosing` response by that field. Keep `Study_Riser` separate. Round the perceived lip with normal and roughness changes first. Use small local bevels only where the visible edge needs relief. Leave tread heights, run, landings and supported overlaps unchanged. Put grit in recessed joints towards protected margins and avoid bright uninterrupted strips.
- Offset joints between adjacent flags without stretching the road UVs. Give a few complete replacement flags a distinct wear history. Carry road abrasion along the path, drain bridge edges towards actual outlets and weather coping below its drip edges. Kerbs and parapets must never inherit the stair mask.

**Accept when** the wear follows the bend through a landing without a jump, polished centres remain legible in overcast light and grazing highlights break naturally. Run `verify_s4_paving_and_coping`. Preserve the accepted 1,788 paving faces within 1.91% edge error, 56,044 trim faces within 12.79%, 53/53 nosings with ≥50 mm overlap and zero stray nosing masks. Recheck the swept route at both margins and headroom after any bevels.

### 6. Slate colour, roof lead and flashing

**First target.** Choose one pitched roof with a stack and a visible valley. Use `eaves_close`, the appropriate native border and wide A. For a distant still, move this and section 8 ahead of stair wear. Separate the material experiment from the flashing experiment so each can be judged alone.

1. Inspect [rear roofing](../../src/rear/roofing.py), [tile courses](../../src/study/roofing.py) and [surface shaders](../../src/study/surfaces.py). Identify the actual `STUDY_RivenSlate` batches and underlying `Rear_Slate` deck. Preserve the subdued deck and the solid laps. Use a rear-scoped variant if the tile material is shared. Reduce random tile contrast, then apply low-frequency colour and roughness variation shared by a slope, with one limited repair patch and drainage below actual obstructions. Keep variation continuous across 6 m batch boundaries. Use a stable roof and pitch key rather than the batch name.
2. In `build_rear_slates` give `_build_lead_trim` a dedicated dull grey, weathered roof-lead material. [masonry.LEAD](../../src/study/masonry.py) currently resolves to bronze. Keep the bell, rails and other bronze users unchanged. Verify material slots on reopened lead objects and check the existing 38 trim assemblies before adding parts.
3. Use the pitch plane and real course boundaries to form stepped side soakers, an uphill back gutter and a downhill apron. Turn the upper edge into the masonry joint. Tuck each step behind the upslope course and lap over the next downhill surface. Trace to the valley channel and eave drip. Avoid duplicate caps, exposed uphill edges, coplanar sheets, blocked channels and daylight between stack and roof.

**Accept when** wide A shows unified slopes, the eaves still show individual laps and a cross-section proves correct overlap. Compare neighbouring-tile value spread within a slope and across a batch seam. Run `verify_rear_slates` and the existing bed checks. Retain the 38 roofs, 145,288 solid tiles, zero missed seats and 191.5 mm mean exposed gauge. Inspect valley and cone edges separately.

### 7. Runoff, deposits and splash zones

**First target.** Use one enclosure wall under a real projection and a nearby dry drum field. In [weathering._measure](../../src/rear/weathering.py), `Rear_Exposure` stores height above ground, distance below a projection and the stone selector. Its corner samples can span a long wall. Draw a false-colour diagnostic of all three channels and mark where the interpolated field misses a ledge or a bank.

- Sample short spans along the wall at ledge ends, abrupt terrain changes and chosen outlets. Start at 0.5 m spacing on suspect runs, halve it near changes and compare the result. Cast outside the wall in world space and check the hit belongs to the intended receiver. Store local variation in a per-wall lookup or a secondary mask on the detailed surface. Four unchanged corner values cannot represent a narrow streak in mid-face.
- Follow gravity from a sill, damaged drip or valley exit. Interrupt the flow at each projecting course, move the next start to its lip and finish in a wider splash patch on actual rock or paving. Use sheltered deposits, pale dry lime and a darker, smoother recent water path sparingly. Mask out glass, voids, metal and unrelated walls. Check interaction with the approved lime and moss passes.
- Run `weathering.verify`. Compare paired enclosure crops in `below` and `above`. Use the historical S5 patch at crop-local (1872,624), 24 × 24 px, and drum field at (410,417), 125 × 63 px, after confirming they still cover the intended surfaces. Remeasure the current accepted baseline. The earlier 15% versus 0.6% darkening illustrates localisation, not another dose to apply. Report mean rendered RGB separately from physical light. Reject broad uniform darkening, isolated streaks with no outlet and stains crossing open air.

### 8. Distance, atmospheric depth and shadow detail

**First target.** Inspect wide A and B at native size and at a common thumbnail width. Mark fixed samples on the near gate, middle roofs, hillside, distant ridge and sky. Compare the solid depth view with colour. Check [mountains](../../src/rear/mountains.py) and `_valley_woodland` for a visible skirt, mound, repeated profile or gap. Fix any proven profile defect separately before evaluating haze.

1. Under the unchanged rig compare a noisy or soft border at 16 and 32 samples, holding denoising and exposure fixed. If edges return with sampling, record the render limitation. If softness persists check texture scale, normals, actual geometry and atmospheric layers.
2. Use [build.lights](../../src/study/build.py) and the existing `above` and `below` rigs as controls. In a separate study scene change one variable at a time. Try a more directional sky with soft shadow fill, then a low-density valley layer whose effect increases with optical path length. Keep near architecture clear. Avoid a full-frame grey wash or a flat gradient tied to screen height.
3. Record exposure, colour management, sky orientation, density, sampling and the actual camera depth ranges. Compare local edge contrast and shadow detail in the marked bands. Preserve the non-winter palette, window hierarchy, readable gate recesses and uninterrupted mountain silhouette. Inspect the nearest approach and shared campus views before considering any change to the default rig.

**Accept when** three depth bands remain distinct at thumbnail scale without crushed foreground shadows, pale clipped sky or halos at the treeline. Preserve the locked control renders. Present the daylight alternative separately for approval.

### 9. Timber, ironwork and lantern glass

**First target.** Section `ShortReturn_Shadow` in [enclosure](../../src/rear/geometry/enclosure.py). It is the recessed oak closure backed by a stone core. Preserve the void strips `ShortReturn_Gate_SlitTop/L/R` and [finish_lower.role](../../src/rear/finish_lower.py). Verify which face is visible before adding hardware.

- Reuse [Hall _oak](../../src/study/hall.py) as the grain reference. Fit individual boards inside the measured rebate, align long grain with each board, turn end grain onto exposed cut faces and vary the grain origin. Use narrow inset seams and bevels that catch light without opening a sightline through the backing. Place straps over plausible cross rails with hinge pins at the jamb and fixings actually seated in timber. Leave unsupported hardware out. Keep the blind gate closed and non-traversable.
- Select one [_lamp_standard](../../src/rear/geometry/steps.py) before extending to [road._lamp](../../src/rear/approach/road.py). Preserve the standard, hood and cage silhouette. Separate matte iron, touched edges, bronze hardware and slightly irregular glass. Put a small luminous source inside the cage, reduce any competing sheet emission and inspect through two sides. Keep the frame dark against the source. Confirm material routing after assembly because dark-role parts can be reassigned by the finish pass.
- Compare `gate`, `stair` and an oblique at eye height. Look for readable grain and seams, believable hinge alignment, an internal highlight visible through glass and illumination secondary to the windows. Check shadow strips, post footing, cage contact, approach width and S2 role checks. Reject bright white panels or light leaking through the hood.

### 10. Local maintenance and building identity

**First target.** Choose one repaired bay visible from A and an adjacent untouched control. Only after the underlying material reads correctly, record the building, part ID, physical cause and extent of each proposed mark. Place them with stable local coordinates so unrelated rebuilds do not move them.

- Carry a repair across whole stones and their joints. Use slightly cleaner mortar, different tooling and a small shift in quarry colour. At a proven drain, replace only stones that sit in its splash path. Reuse the field from section 7.
- Give a selected plausibly active stack restrained soot concentrated at the outlet and fading down the appropriate face. Add isolated anchored fixings where the masonry has a reason to carry them. Reuse the sheltered ivy return in `landscape.plant`. Inspect tendril contact and keep ivy out of glass, coping and walks. Treat activity and repair history as inferred.
- Compare A, B and one near crop with the detail toggled. Remove repeated silhouettes, decals crossing joints indiscriminately, arbitrary speckles and patches that draw more attention than the building. Record accepted placements and leave the control bay unchanged.

## Separate geometry investigations

**Resolved and promoted 22 December 2026 (`357b7a660913caed`, `build/greybox_zfight/index.html`).** Both shared `src/greybox/` coplanar defects and the 5-px W5 belfry skyline discrepancy are fixed (`0` coplanar ties, `0` sky loss above row 190 vs refreshed `build/study/rear/study.npz`), and keep-deck circulation is closed as **Option A** (scenic non-playable roof + sealed hatch for Gate 2 exterior). Original diagnostic scope retained below for history.

- **Clock tower.** In [campus_massing](../../src/greybox/campus_massing.py) inspect `STR_ClockBellTower`. The road ray at (800,750) previously hit a corner pilaster and shaft at 43.57209 m. Recast it and neighbouring rays in the original framing. Move the inspection camera slightly and compare depth, normals and material IDs. Where the four pilasters share the shaft plane, partition the hidden shaft faces or give the return a supported projection consistent with the reference. Preserve the shaft footprint and crown.
- **Plateau.** Section [terrain_and_ascent](../../src/greybox/terrain_and_ascent.py) against `STR_CampusPlateauSlabs`. Earlier measurements put 1,720 `TER_MainCliffCampus` quads at Z 64.00000–64.00014 m against six slab faces at 64 m. Map the coincident footprint, retain one exposed surface per point and join its perimeter to the surrounding terrain. Check edge gaps, foundations, door approaches, route levels and normals. Do not offset the whole campus to conceal flicker.
- **Proof.** Keep a short sequence of diagnostic camera offsets and matched ray-hit tables. Where panels persist with a single surface, isolate backfaces, opaque backing, shadows and shader roles individually. Compare both studies and use the [layout change procedure](../visual_study.md#layout-changes) for structural changes. The outstanding belfry pixels, keep-deck pinch and upper lawn stair alignment remain separate decisions in [current state](../current_state.md).

## Evidence to return with each batch

- Save the scene, frozen inputs, recipe, source revision or snapshot, deterministic seeds, changed part list, image pairs and measurement JSON under a new ignored `build/` directory. Record the candidate file SHA-256 separately from geometry signatures. Reopen the file and compare unchanged geometry independently from added meshes. Repeat the changed generator with the same seeds and check the result.
- Run `make test` and the applicable feature probes above. Preserve the existing failure cases. Compare the 825 lawn samples, nine sockets plus actual door approaches, 44 foundations, 11 rear routes and their swept widths. For vegetation use `landscape.verify` logic with local output paths and compare the 3,009 sampled positions, roots and stone overlaps. Retain the banks checks in `build/banks/verify.py` and `ferncheck.py` as examples. Update expected signatures for a new baseline without weakening exclusions or overwriting accepted reports.
- Preserve 1,850/1,850 bridge daylight pixels, zero additional loss above lawn row 190, four unchanged aerial crown masks and the protected L3 view. The former five-pixel belfry discrepancy against the refreshed campus is resolved (`0 px` in `357b7a660913caed`). State which baseline each comparison used.
- Return measured changes, visual judgment, inference, costs and remaining defects separately. Show the first improved crop and one regression control. Stop for owner review. On approval update current state, priority evidence and the greybox register, then re-rank unfinished entries. Leave tracked renders, checkpoints and greybox untouched until the appropriate separate approvals. Before runtime assets, LODs, baking or export consult the [kit contract](../../specs/kit_catalog.json) and [UE constraints](../blender_env.md#unreal-contract).
