# Gate 2 review · Great Hall south aisle and westwork

**All four automated checks pass on the reopened build. Visual sign-off is open.** The corrected flyer matches all three painted widths. The independent bay reproduces the widths within 4 px, with a residual eastward offset in the crossings.

## Native review frames

All crops use the original 4280 × 2148 aerial frame at one image pixel per plate pixel. Cyan shows depth-tested model edges. Yellow and orange mark clear and soft picks. Magenta marks occlusions. On the buttress crops green spans are plate targets. White spans show the model three rows below their measured rows for readability.

| Region | Labeled plate | Clean before / after | Visible edges before / after |
|---|---|---|---|
| South aisle and western neighbor | [Grid](../renders/phase1/hall_section/aisle_targets.png) | [Before](../renders/phase1/hall_section/aisle_before.png) · [After](../renders/phase1/hall_section/aisle_after.png) | [Before](../renders/phase1/hall_section/aisle_before_edges.png) · [After](../renders/phase1/hall_section/aisle_after_edges.png) |
| Westwork | [Grid](../renders/phase1/hall_section/westwork_targets.png) | [Before](../renders/phase1/hall_section/westwork_before.png) · [After](../renders/phase1/hall_section/westwork_after.png) | [Before](../renders/phase1/hall_section/westwork_before_edges.png) · [After](../renders/phase1/hall_section/westwork_after_edges.png) |
| Three buttress openings | [Grid](../renders/phase1/hall_section/openings_targets.png) | [Before](../renders/phase1/hall_section/openings_before.png) · [After](../renders/phase1/hall_section/openings_after.png) | [Before](../renders/phase1/hall_section/openings_before_edges.png) · [After](../renders/phase1/hall_section/openings_after_edges.png) |
| Eastern elevation check | [Grid](../renders/phase1/hall_section/east_check_targets.png) | [Before](../renders/phase1/hall_section/east_check_before.png) · [After](../renders/phase1/hall_section/east_check_after.png) | [Before](../renders/phase1/hall_section/east_check_before_edges.png) · [After](../renders/phase1/hall_section/east_check_after_edges.png) |

The neutral oblique shows the sloping stage shoulders, the 0.38 m blind reveals on both exposed belfry faces and the three-arch gallery return over the existing ledge. Its camera is temporary. [Solid westwork view](../renders/phase1/hall_section/oblique_westwork.png)

## South aisle section

The fitted bay lies between the piers at X = −47.0 m and −42.2 m. The low slate runs from the nave at Y = 12.65 m, Z = 78.22 m down to the aisle eave at Y = 10.57 m, Z = 76.47 m. The upper opening runs from sill to head at Z = 72.91–74.58 m. The taller lower opening runs from Z = 67.26–71.76 m. Both have a 0.34 m reveal. The same levels continue along the elevation, with the lower sill raised to 68.85 m over the south cloister portal.

The six visible section picks A1–A6 and all five western checks W1–W5 meet their original bands. East of the ivy shaft, the upper head and sill exceed the 9 px band, with maximum errors of 10.1 and 14.9 px. The lower head meets the 16 px band. The east check was measured after fitting. [Frozen section and westwork picks](../specs/phase1/hall_section.json) · [Eastern check picks](../specs/phase1/hall_section_east_check.json)

## Flyer crossings

At rows 1272, 1240 and 1208, the checkpoint's first visible far-side triangles all belong to the west face of the transverse flyer at X = −47.30 m. Their heights are 3.416, 3.816 and 4.188 m above the fitted aisle eave. The spring bears on the pier centred at X = −47.0 m and the inner bearing spans Y = 11.04–12.98 m. The opposite boundary belongs to the preceding pinnacle at X = −51.8 m. The thick rear quadrant of the old lower pier hid much of the glazing at window height.

The western transition keeps its original arm. All standard bays use one eave-relative section between the pier and the nave bearing. The pier stations, pinnacle positions and walkway footings retain their checkpoint coordinates. The chamfered shafts above the footings expose both tiers of lights. The independent test uses the pier at X = −37.4 m, beyond the square obstruction in the intervening bay. Its trace was frozen before fitting.

Signed errors are model minus plate, in native pixels. Each pair gives the left and right crossings. The last column compares width errors before and after.

| Bay | Row | Plate | Before | After | After ΔL / ΔR | Width Δ before → after |
|---|---:|---:|---:|---:|---:|---:|
| control | 1370 | 2311–2398 | 2314–2397 | 2314–2397 | +3 / -1 | -4 → -4 |
| control | 1334 | 2306–2372 | 2307–2371 | 2307–2371 | +1 / -1 | -2 → -2 |
| control | 1302 | 2300–2342 | 2301–2339 | 2301–2339 | +1 / -3 | -4 → -4 |
| corrected | 1272 | 2488–2562 | 2485–2577 | 2485–2559 | -3 / -3 | +18 → 0 |
| corrected | 1240 | 2481–2537 | 2479–2555 | 2479–2535 | -2 / -2 | +20 → 0 |
| corrected | 1208 | 2472–2506 | 2473–2523 | 2473–2507 | +1 / +1 | +16 → 0 |
| holdout | 1108 | 2800–2851 | 2813–2878 | 2813–2862 | +13 / +11 | +14 → -2 |
| holdout | 1090 | 2800–2839 | 2811–2866 | 2811–2848 | +11 / +9 | +16 → -2 |
| holdout | 1068 | 2800–2820 | 2807–2850 | 2807–2831 | +7 / +11 | +23 → +4 |

The previous continuous flyer traces give a 14.0 px maximum on the corrected lower arm and 9.6 px on the pier shoulder, both outside their 9 px bands. Their p95 errors are 5.6 and 8.9 px. The corrected upper arm and the western control contours meet their original bands.

The corrected left crossings stay inside 3 px. At the independent bay both crossings exceed 9 px on row 1108, the left exceeds it on row 1090, and the right exceeds it on row 1068. The width errors there are −2, −2 and +4 px.

## Marked contours

Each score measures the directed distance from the sampled plate trace to the matching evaluated 3D arris, sill or aperture curve after projection and scene-depth testing. The maximum determines band membership. Occlusions have no numeric score.

| Trace | Band (px) | After p95 (px) | After max (px) |
|---|---:|---:|---:|
| A1 roof foot at nave | 16 | 1.0 | 1.1 |
| A2 aisle eave in notch | 16 | 0.3 | 0.3 |
| A3 upper head | 9 | 3.3 | 3.4 |
| A4 upper sill | 9 | 5.2 | 5.4 |
| A5 lower head | 9 | 5.8 | 5.9 |
| A6 lower sill | 16 | 11.7 | 11.9 |
| A7 eave behind coping | occluded | — | — |
| A8 roof behind flyer | occluded | — | — |
| W1 adjacent roof foot | 16 | 6.2 | 6.3 |
| W2 adjacent upper head | 9 | 6.3 | 7.4 |
| W3 adjacent upper sill | 9 | 2.8 | 2.9 |
| W4 adjacent lower head | 16 | 3.7 | 3.9 |
| W5 adjacent lower sill | 16 | 13.2 | 13.4 |
| B1 south shoulder lower | 9 | 5.6 | 5.8 |
| B2 south shoulder upper | 16 | 7.2 | 8.5 |
| B3 south shoulder arris | 9 | 7.8 | 8.1 |
| B4 lower west reveal | 9 | 3.2 | 3.2 |
| B5 lower south reveal | 9 | 2.9 | 3.8 |
| B6 upper west reveal | 16 | 4.2 | 4.4 |
| B7 upper south reveal | 16 | 2.5 | 2.6 |
| N1 north shoulder | 9 | 2.6 | 2.7 |
| N2 north shoulder arris | 16 | 6.3 | 6.9 |
| P1 parapet crest | 9 | 6.7 | 7.0 |
| P2 crest behind tower | occluded | — | — |
| G1 last return arch | 9 | 4.4 | 4.5 |
| G2 visible arcade end | 9 | 1.8 | 2.1 |
| E1 upper head | 9 | 9.9 | **10.1** |
| E2 upper sill | 9 | 14.8 | **14.9** |
| E3 lower head | 16 | 11.2 | 11.2 |
| E4 lower sill behind foreground parapet | occluded | — | — |
| E5 next bay behind the ivy shaft | occluded | — | — |

The visible westwork picks meet their bands. The roof foot disappears behind the flyers, coping hides portions of the aisle eave, and the tower interrupts the parapet crest. The ivy shaft masks the immediate eastern neighbor. The foreground parapet masks the farther lower sill. The redrawn belfry shoulders and arches retain the west spire tips and original gallery front.

## Reopened checkpoint

The before capture reopened the saved scene at commit `f4cd85f`. Its evaluated vertices, triangles, owner IDs and names match the preceding checkpoint capture exactly. Only `STR_GreatHall` changed among the evaluated visible objects. The Hall floor, six nave roof vertices, three spire solids, nine gallery arch solids and five solids forming the existing cap and ledge have identical world-space vertex hashes. All 45,791 visible pixels of the gallery's west face mask also match. Both reference camera world matrices, view-projection matrices, lenses and frame sizes match. The east nave ridge retains **1.2 px p95**. The previous cap eave and return, five-light sill and flèche shoulder retain 3.8, 4.9 and 3.2 px p95 respectively. [Before record](../renders/phase1/hall_section/before.json) · [After record](../renders/phase1/hall_section/after.json)

Blender 5.2.1 reports 79 meshes and 32 structures with zero scale, manifold or normal failures. All 15 walkthrough waypoints and 668 capsule samples pass, including the stair checks. All nine sockets and seven reserved interior volumes pass. All five required cameras and the full render set pass. [Gate 2 audit](../renders/phase1/audit_report.json) · [Previous Great Hall checkpoint](phase1_gate2_great_hall.md)

## Reproduce

From the repository root, use Blender 5.2.1, a C compiler and host Python with NumPy and Pillow. The before build comes from the pinned generator and masterplan. The inspection cameras operate on reopened copies in memory.

```sh
root="$PWD"
blender=/Applications/Blender.app/Contents/MacOS/Blender
cache="$root/build/hall_section"
old="$cache/source"
mkdir -p "$old" "$cache/before" "$cache/after"
git archive f4cd85f src/greybox specs/masterplan.json | tar -x -C "$old"
"$blender" -b --factory-startup --python-exit-code 1 -P "$old/src/greybox/build_greybox.py" -- --skip-renders --samples 8
cp "$old/build/castle_greybox.blend" "$cache/before/checkpoint.blend"
"$blender" -b "$cache/before/checkpoint.blend" --python-exit-code 1 -P src/verify/capture_phase1.py -- before "$cache/before"
python3 src/verify/hall_section_review.py targets
python3 src/verify/hall_section_review.py before
"$blender" -b --factory-startup --python-exit-code 1 -P src/greybox/build_greybox.py -- --samples 8
"$blender" -b build/castle_greybox.blend --python-exit-code 1 -P src/verify/audit_phase1.py -P src/verify/capture_phase1.py -P src/verify/great_hall_oblique.py -- after "$cache/after" --hall-depth
python3 src/verify/hall_section_review.py after
python3 src/verify/great_hall_review.py after "$cache/after" --output "$cache/legacy_review"
```
