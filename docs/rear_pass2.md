# Northern campus · Pass 2 layout review

**Recommend layout A for the high range and retain the existing tower positions.** Both proposed galleries fit the small visible strip of winter roof. The separate range leaves the garden arcade legible from below, reveals the second peak beside the lantern and needs no concealed link. Layout B has a closer bay pitch, a smaller outward reach and a better foundation strategy. Carry its foundation cuts forward as a separate test after review. No combined scheme has been approved. Gate 2 remains open.

[Open the comparison viewer locally](../renders/rear/layout/index.html) · [Measurements](../renders/rear/layout/measurements.json) · [Object projections](../renders/rear/layout/projections.csv) · [Placement trials](../renders/rear/layout/trials.json) · [Pass 1](rear_pass1.md)

![Winter ridge and lantern over the upper garden in the baseline, separate and connected studies](../renders/rear/layout/junctions.jpg)

## How to review

Start with **Winter ridge** and move the divider across the projecting lantern. Switch between A and B at the top. Then try **Garden skyline**, **Range footprints** and **Slab support**. Use **Tower pivot** and **Lawn opening** to compare A with C. The left selector can show the original painting, baseline or any layout. Structure puts depth-tested cyan edges over the original on each model side. Home shows the right image, End the left. The two winter cameras always use the same scene. Camera letters and layout letters are independent.

| Layout | Rear camera A | Rear camera B | Locked originals | Survey |
| --- | --- | --- | --- | --- |
| Unchanged | [42°](../renders/rear/layout/base/A.jpg) | [32°](../renders/rear/layout/base/B.jpg) | [Aerial](../renders/rear/layout/base/above.jpg) · [Lawn](../renders/rear/layout/base/below.jpg) | [Plan](../renders/rear/layout/base/plan.png) · [Cuts](../renders/rear/layout/base/sections.png) |
| A · Separate | [42°](../renders/rear/layout/A/A.jpg) | [32°](../renders/rear/layout/A/B.jpg) | [Aerial](../renders/rear/layout/A/above.jpg) · [Lawn](../renders/rear/layout/A/below.jpg) | [Plan](../renders/rear/layout/A/plan.png) · [Cuts](../renders/rear/layout/A/sections.png) |
| B · Connected | [42°](../renders/rear/layout/B/A.jpg) | [32°](../renders/rear/layout/B/B.jpg) | [Aerial](../renders/rear/layout/B/above.jpg) · [Lawn](../renders/rear/layout/B/below.jpg) | [Plan](../renders/rear/layout/B/plan.png) · [Cuts](../renders/rear/layout/B/sections.png) |
| C · Pivot | [42°](../renders/rear/layout/C/A.jpg) | [32°](../renders/rear/layout/C/B.jpg) | [Aerial](../renders/rear/layout/C/above.jpg) · [Lawn](../renders/rear/layout/C/below.jpg) | [Plan](../renders/rear/layout/C/plan.png) · [Cuts](../renders/rear/layout/C/sections.png) |

The drawings use metres. Sections 1 and 2 repeat the Pass 1 cuts at X −13.75 and 39.70. Section 3 passes through the end drum and projecting lantern. Section 4 crosses the enclosure drum and middle frontage. Blue represents the existing campus, ochre the proposals and green the hill. These are structural views of the evaluated Blender triangles. Planting, individual slates and air are omitted as in Pass 1. No new surface, lighting or colour fit enters the comparison.

## What can be identified

Winter controls the overlap order. Generated spring helped read the white road edge and separate rock from roof. It supplied no measurements, openings or additional camera. The [winter picks](../specs/rear/winter.json) and supplementary picks in [fronts](../src/rear/fronts.py) and [shelves](../src/rear/shelves.py) are native pixels from the top left. Tip uncertainty is typically 5–12 px, roof edges 10–20, ground 20–40. Values close to fitted points establish feasibility only. Occlusion, the other camera and the two original plates are stronger checks.

| Winter evidence | Correspondence and decision |
| --- | --- |
| Clock, gallery and banded shaft | Probable existing clock and tall grand tower. Keep both axes. Test a plain cap to Z 132.25 on the flat clock crown. Its tip lands at (1555,211) in camera A and (1549,24) in B. The shaft top remains unconstrained. Revisit band spacing independently. |
| Round tower, skybridge and little dome | Existing connected group with no convincing winter silhouette. The cone and span occupy painted sky. The dome has no secure identity. Leave the conflict visible. |
| Left approach | Existing east spire and cone are too far left or too high. Retain the lawn range. Use provisional new masses for two small cones, the taller lantern, gable and lower roof. The leftmost new cone misses by −63 px in camera A to clear the road and wing. B's short return tests attachment. The existing east range still projects into open air. |
| Seven bays and stepped roofs | A new visible front stands in front of the shaft. The earlier arched gallery survives only at x1723–1815 in camera A and disappears in B. The NW wing is hidden in both. The model leaves 4 m between the front and higher roof behind it. Their ownership remains open. |
| Central spire | Use a provisional new mass. The Hall core first shows at v900 or 894, well below the tip at (3087,566). Its lantern, the skylit corridor and keep remain in place. A gable or large window is insufficient to identify the Hall. |
| High gallery and towers | A taller related range is plausible. The unchanged arcade reverse fails. Test a distinct cone, distant peak, projecting lantern, block and needle. The keep at x2717–2947 or 3194–3482 cannot account for the block at x4450. |
| Foreground and descent | New drum, chimney gable, short wall, roofed projection, tower cluster and retaining segments. No evidence fixes a closed perimeter, interior function, hidden gates or route to the lawn. |

The projection CSV lists pre-occlusion bounds, visible bounds and pixel counts for every structural object in each plate. Empty visible bounds with zero pixels indicate a hidden or off-frame object. Bounds are for the named mesh, which can contain multiple pieces. Coordinates in the table above use layout A and the named structural cores. The Hall, formal garden, court turrets, keep, garden arcade, NW wing, ascent and gatehouse have zero rigid displacement in all three trials.

## The high range

Use the garden frame from [high.py](../src/rear/high.py). Station U runs southeast at −56.188° from world X, starting at (−17.25,106.73). N measures perpendicular distance behind the garden face. The arcade back is at N 6.35. Its roof is at Z 93.49. Moving that face alone cannot put the ridge above either camera horizon.

| Definition or check | A · Separate | B and C · Connected |
| --- | ---: | ---: |
| U limits in metres | −26 to 11.67 | −26 to 12.89 |
| N limits in metres | 18 to 28 | 6.35 to 16.35 |
| Main length × depth | 37.67 × 10 | 38.89 × 10 |
| Lower and upper row datums, Z | 97.90 and 102.15 | 98.00 and 102.50 |
| Eave and ridge, Z | 104.70 and 107.00 | 105.00 and 107.55 |
| Camera A ridge, upper and lower at x4250 against 670, 777, 874 | 671, 777, 875 | 670, 775, 873 |
| Camera A visible ridge span at v673 against x4136–4450 | 4119–4446 | 4121–4447 |
| Projected 2.95 m pitch at x4250 against about 62 px | 67.9 px | 64.6 px |
| Visible far peak cap in camera A | 12,047 px | 2,004 px |
| Camera B visible ridge span at v673 | 5254–5832 | 5257–5822 |
| Garden sky covered at the Pass 1 eye | 194,119 px | 197,493 px |
| Garden sky covered looking up, 1589 × 814 | 202,793 px | 317,634 px |

Both main ridges rise about 3.3 px over the measured 314 px interval against 8 ±6. In camera A the geometric ridge ends project to x3897–4448 in A and 3909–4448 in B. The lantern hides the left part. The two row boundaries represent possible sill levels. The intervening v800 band, construction and exact bay count remain open. At A's depth a pitch near 2.70 m would better match the five pier picks. The middle frontage is independent of this rhythm.

**A** leaves an 11.65 m slot behind the arcade. The high cone at (11.54,107.96) reaches Z 120.8. A smaller peak sits over the range at (4.27,119.16) and Z 128.5. The lantern at (7.74,130.69) has radius 6.6 and rises from Z 64 to a shoulder at 121 and apex at 134. Its back facet meets the range. The 26 × 13 m block centred at (−19.43,152.21) reaches 111.4. The needle at (−22.00,160.54) ends at 130.55. All heights and concealed ends are conditional.

**B** pulls the main back against the arcade for 15.54 m. Keeping the lantern in projection requires a 4.9 × 10.55 m link which is invisible in camera A. The distant peak shifts 43 px right against a 2 px miss in A. The narrower reach and closer bay rhythm favour B. The concealed link, lost peak and much larger wall above the arcade weaken it. Compare [A looking up](../renders/rear/layout/A/up.jpg) with [B](../renders/rear/layout/B/up.jpg). Both lose sky beside the end drum, so the garden backdrop still needs review.

**Camera B remains a serious counterexample.** At x4250 the nearest structure is the flanking cone in both alternatives. At Z 134, the lantern tip ray in camera B reaches (−21.21,55.13), beside the NW wing, while camera A puts it at (6.99,130.20). At Z 64, B's stair head ray reaches (−40.08,30.13) near the Hall. A's hits (8.86,129.83), inside the proposed lantern. Moving the landing forward to clear it costs 35 px vertically. The same assembly also puts the lantern apex at (5054,−419) and the needle at (6897,−357) in camera B, outside the winter frame. A different height would move those crossings. Neither camera recovers a unique plan.

## Existing placements under challenge

The [14 trials including control](../renders/rear/layout/trials.json) apply one transformation at a time to the saved structural geometry. Horizontal scales leave Z fixed. Origins, rotations, offsets, native errors, contacts and sightlines are recorded there. Roof and terrain additions are held out of this sweep. Layout C alone carries the small pivot into a complete saved scene, with the curtain and both slate caps. Other buildings stay fixed.

| Trial | Shaft axis error in camera A | Width A / B against 346 | Clear lawn pixels out of 1850 | Consequence |
| --- | ---: | ---: | ---: | --- |
| Existing · layouts A and B | −204 px | 313 / 456 | 1850 | Width from lawn 93 px at v100 |
| C · +6° about (17.6,28.5) | −180 px | 313 / 456 | 1850 | Lawn width 90. Aerial shaft edge retreats. |
| +20° | −110 px | 320 / 444 | 1745 | Starts closing the aperture |
| +37.5° | +2 px | 333 / 477 | 880 | Loses gallery contact |
| Move whole span group (+3.44,+25.58,0) along intersecting rays | 0 px | 346 / 510 | 521 | Round socket left behind |
| Move group (−0.78,−5,0) | −238 px | 310 / 447 | 1850 | Improves tentative aerial edge but loses socket |
| Scale shaft horizontally ×1.105 or ×0.759 | −204 px | 348 / 504 or 237 / 346 | 1850 | Lawn widths 104 or 66 |

The small pivot moves the shaft (−0.069,+2.313,0) m and a span reference point (+0.224,+0.735,0) m. The round tower and its socket stay fixed. At Z 70, the horizontal overlap of shaft and gallery falls from 17.41 to 2.39 m². At Z 98, round-to-span falls from 8.66 to 7.46 m² and span-to-shaft stays 12.31 m². These section areas use a 50 mm grid. They measure contact only. A tentative aerial right edge at (3868,150) and (3850,300) has errors −160 and −215 px before the pivot, −244 and −277 afterwards. Its identity is uncertain.

In camera A the pivot reduces structure between the bell and shaft from 31.74% to 23.81%. The two clear sky boxes to the right stay 4.25% and 7.38% occupied. Camera B gets worse there, from 16.69% and 46.76% to 17.51% and 47.22%. At row 710 the visible bridge shrinks from 127 to 109 px in camera A and from 193 to 172 px in B. Both spans remain visible against painted sky. No new tower should be added to hide it.

- Translating the bell and its gallery ±(1.40,5,0) m along the lawn bearing changes the camera A trim span from 282 to 278 or 288 px against 260. Camera B still has 353 or 370 px. The dial moves off its lawn pick and the fixed doorway no longer follows the building.
- Turning the east group 17° puts its spire eave about 13 px low on the lawn. Solving two depth orders for the cone and lantern yields +78.34° and −121.15° with shifts about (−16,+16,0) m. The spire eave moves 228 or 242 px left of the lawn pick and the winter tip is still 143 or 90 px high. Preserve the existing orientation.
- The 14 m tower registers produce intervals about 267, 263, 259 px in A against 179, 179, 160. Inverse projection gives 9.38, 9.48, 8.56 m in A, 6.74, 6.80, 6.14 in B, and 9.09, 7.71 on the representative lawn face. Test roughly 9 m registers separately in a later study. There is no evidence here for cutting down the shaft.

## From the road to the lower shelves

The [plan](../renders/rear/layout/A/plan.png) shows how far the new ground extends beyond the old cliff. The [sections](../renders/rear/layout/B/sections.png) show which parts carry buildings. S and D in the measurements are horizontal metres right and away from camera A's plan position. Z is the project elevation. The [conversion](../src/rear/mass.py) uses the frozen camera basis.

**Left approach.** The [road](../renders/rear/layout/A/road.jpg) climbs from Z 57 to 71 over 125.55 m of plan distance, narrowing from 5.8 m to 4 m. Its steepest segment is 15.72%. The passage at (1200,1460) projects to (1195,1461) in A and (887,1794) in B. A lantern at depth 205 m fits (1346,595) while keeping the upper lawn sky clear. Placing it at road depth 228 m would break that skyline. Layout A leaves the cone detached. B and C add a 3.5 m square return with 2.38 m² of overlap into the east wing and 3.28 m² into the cone at Z 65.5. Neither contact proves a doorway. The arrival behind the bend is unknown.

**Middle roof.** Centre the 24.7 × 11 m front at (61.72,72.00), yaw 138° from X. Seat it at Z 64 with eave 82.05 and ridge 89.90. The camera A ridge ends are (1924,1053) and (2466,1053) against (1950,1053) and (2480,1052). The eave is (2176,1233) against (2190,1232). The right ridge pick actually hits the round tower. The proposed spire lands at (3087,566) in A but (3602,501) in B. These fits establish the visible roof order only. Keep the seven-bay reading provisional.

**Slab and garden.** At X 39.70, Y 66, the old cliff ends at Z 30.16 below the Z 58 soffit. A keeps the 12.85 m overshoot and fills the 27.84 m of air with a shelf reaching Z 64. B and C also pull the eastern slab edge from Y 66 to 52, leaving the western slab alone. The middle buildings still need the shelf. Shortening the arcade backing and drum foundations from Z −9 to 56 leaves 8 m embedded. The ground solids overlap the existing hill and parts of the slab have flush faces. The northern reach, steep faceted edges and road bench are inferred. They need a continuous terrain surface before production.

The NW wing and arcade still stand 8.96 m apart at their nearest edges. B and C test a 3.6 × 12 m exterior landing and a 4.6 × 4.4 m apron at Z 64.06. The [third arch](../renders/rear/layout/B/arch.jpg) stays open. The NW wall is blind. Keep the level ground and defer any connecting wing or internal passage.

**Lower enclosure.** Place the drum and gabled roof on the Z 50 shelf. In A they reach (2229,1656) and (2679,1617) against (2231,1668) and (2688,1599). The short wall sits forward of the low roofs and overlaps the projection by 4.56 m² at Z 65.5. The drum stops 1.16 m short of the wall, the return 0.16 m short of the projection and the chimney gable only 46 mm from the wall. Resolve these joints before assigning access. Leave the hidden perimeter open.

**Right descent.** The [upper landing](../renders/rear/layout/A/descent.jpg) clears the lantern by 0.95 m in A and 2.04 m in B and C. The [climb](../renders/rear/layout/A/climb.jpg) has two flights of 21 rises at 180 mm, 332 mm treads, 3.4 m width and 3.2 m landings between Z 64 and 56.44. Its head projects 35 px low at (3919,1675) and its foot within 1 px at (3920,1931). Retaining bends reach (4358,1465) and (4976,1523) against (4364,1465) and (4977,1523). The [lower path](../renders/rear/layout/A/path.jpg) descends from 48.90 to 43.72 in 28 rises of 185 mm with 719 mm treads. The intervening 7.54 m drop is unresolved. Neither fragment implies a route to the lawn.

## Preservation checks

After saving and reopening, the baseline had 1,173 meshes, A had 1,243 and B and C had 1,247. All four passed the existing geometry checks. The two original cameras and both winter poses stayed fixed.

- All 27 waypoints, 825 walk samples, three existing stair systems, nine door sockets and seven reserved volumes passed. All 45 Hall approach positions and 7,755 floor probes passed with 2.682 m minimum central headroom. Separate rays from 3 m outside each of the nine doors found no blockers across three lateral offsets and three heights.
- In each proposal, floor probes at centre and ±1.35 m checked the road (822), upper flights (135), lower path (93) and third arch (165). Maximum vertical deviations were 96 mm on the road and 60 mm at the apron. Centreline rays at 0.35, 1.2 and 1.8 m found no obstacles. Foundation probes at 515 sites in A and 551 in B and C found no air gap over 1 mm beneath the sampled ground-bearing masses. These are sampled clearances. The rear fragments have no continuous navigation test.
- The four 25 × 25 px aerial edge patches centred at (279,462), (516,462), (308,694) and (541,694) remain identical. Their reference targets remain (279,455), (509,470), (318,685) and (536,708). No addition covers a visible Hall or formal garden surface. Ground covers 78,418 pixels of exposed arcade backing and 229,613 of valley. C additionally exposes 10,684 pixels of new work formerly hidden by the shaft and its buttresses.
- Every layout retains all 1,850 sky pixels in the lawn bridge sample, x1005–1041 and v140–189 inclusive. A and B lose no sky above v190. They fill 1,511 sky pixels lower down by the gate and eastern cone. C loses 537 upper sky pixels outside the sample. The garden skyline changes in all three.

## Pass 3 handoff

**Await the owner's spatial review.** Judge the extra height behind the garden, the far peak, the extent of the rock platform and the pinch beside the upper landing together. If A is accepted, start with its detached range, projecting lantern, independent smaller peak, flanking cone, block and needle. Keep the 11.65 m interval free of an invented link. Compare B's shorter backing and cut slab under A as a new test. That combination has yet to be built or checked.

Limit the next pass to plain high-range shells, roof seats and their immediate support. Recheck the landing, both garden eyes, the aerial crowns, the Hall and the lawn silhouette. Retain camera B to test depth assumptions. Keep the existing tower group in place and carry the exposed bridge and shaft discrepancy forward. Defer left and middle roofs to Pass 4 and lower enclosure joins to Pass 5. No layout has been promoted.

## Reproduction

With the [host environment](../README.md#rebuild-the-study) and existing detailed study available, run `make rear-layout`. This includes `make rear`, the independent placement trials, three Blender builds, reopen checks, structural renders, drawings and evidence publication. The baseline lives at `build/study/rear/rear.blend`. Each alternative lives in its own `build/study/layout/{A,B,C}/layout.blend`. The viewer reads local files without a server. Keep the reference PNGs in place for the overlays. Run `make check` for the host tests. The production greybox and completed detailed study are read-only inputs to this workflow.
