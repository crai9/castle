# Gate 2 visual review · Great Hall

**All four automated gates pass. Visual approval is open.** The west ledge turns onto the south cheek, and the flèche lip and roof junction meet their marked bands. All three fitted opening widths meet their section limits. Applying the same profile at the next pier leaves too much daylight on the right at all three heights.

## Frozen review frames

Each link opens a native-pixel crop from the 4280 × 2148 aerial frame. Cyan shows visible mesh edges. Yellow traces have a 9 px band and orange traces have a 24 px band. Magenta marks occlusion. Green bars show the plate opening widths and white bars show the model widths two pixels below for legibility. The lantern tip is outside the fit.

| Feature | Grid and target contours | Clean before / after | Edge overlay before / after |
|---|---|---|---|
| West bay | [Picks](../renders/phase1/great_hall/west_grid.png) | [Before](../renders/phase1/great_hall/west_before.png) · [After](../renders/phase1/great_hall/west_after.png) | [Before](../renders/phase1/great_hall/west_before_edges.png) · [After](../renders/phase1/great_hall/west_after_edges.png) |
| South buttresses | [Picks](../renders/phase1/great_hall/south_grid.png) | [Before](../renders/phase1/great_hall/south_before.png) · [After](../renders/phase1/great_hall/south_after.png) | [Before](../renders/phase1/great_hall/south_before_edges.png) · [After](../renders/phase1/great_hall/south_after_edges.png) |
| Flèche | [Picks](../renders/phase1/great_hall/lantern_grid.png) | [Before](../renders/phase1/great_hall/lantern_before.png) · [After](../renders/phase1/great_hall/lantern_after.png) | [Before](../renders/phase1/great_hall/lantern_before_edges.png) · [After](../renders/phase1/great_hall/lantern_after_edges.png) |

The oblique solid renders isolate the Hall and expose the depth of the stepped cornice and the curved soffits. [Ledge return](../renders/phase1/great_hall/oblique_ledge.png) · [Buttress openings](../renders/phase1/great_hall/oblique_openings.png)

## Checkpoint measurements

The starting capture matches the archived turret checkpoint’s evaluated geometry for every object. The final comparison changes only STR_GreatHall. Both cameras match the saved world matrices, projection matrices, lenses and native frames. Hall placement, nave roof vertices and ridge height are unchanged.

| Existing measure | Before (px) | After (px) |
|---|---:|---:|
| bay cap eave and side return · owner-edge p95 | 43.2 | 3.8 |
| five-light sill · owner-edge p95 | 5.6 | 4.9 |
| roof ridge east · owner-edge p95 | 1.3 | 1.2 |
| fleche shoulder · owner-edge p95 | 30.7 | 3.2 |
| Cap front south corner · point distance | 4.25 | 0.03 |
| West sill anchor · point distance | 6.67 | 6.67 |
| Outer pier at y=2079 · point distance | 12.08 | 12.08 |
| Shoulder lip left end · point distance (9 px band) | 13.0 | 5.0 |
| Shoulder lip right end · point distance (9 px band) | 19.2 | 4.1 |
| Front lantern seat at (2259,800) · nearest roof contact (9 px band) | 25.6 | 1.0 |

The legacy combined eave and return statistic samples the original polyline against detected Hall creases at approximately 5 px spacing. The separate face measurements below use the lower visible slate boundary. The sill point retains its original world bearing. A narrow sill course makes the continuous sill readable beneath the five front lights.

## Reserved repeat

The western test uses the flyer centred at x = −51.8 m. Its western neighbour’s pinnacle closes the opening in projection. The reserved opening uses the identical flyer 4.8 m east. The section starts at the foreground pier and ends at the first visible pixel of the flyer or its supporting pier. At baseline the paired crossings are absent at these heights.

| Opening and height | Native row | Plate span | Model span | Width plate / model | Width error | Within both edge bands |
|---|---:|---|---|---:|---:|---|
| fit · shoulder | 1370 | 2311–2398 | 2314–2397 | 87 / 83 | -4 | Yes |
| fit · midway | 1334 | 2306–2372 | 2307–2371 | 66 / 64 | -2 | Yes |
| fit · below crown | 1302 | 2300–2342 | 2301–2339 | 42 / 38 | -4 | Yes |
| reserved · shoulder | 1272 | 2488–2562 | 2485–2577 | 74 / 92 | +18 | No |
| reserved · midway | 1240 | 2481–2537 | 2479–2555 | 56 / 76 | +20 | No |
| reserved · below crown | 1208 | 2472–2506 | 2473–2523 | 34 / 50 | +16 | No |

At the reserved shoulder, middle and upper sections the model’s right boundary lies 15, 18 and 17 px east of the paint respectively. The left boundary is within 3 px at all three rows. The held-out bay retains the repeated 3D profile.

## Individual contour errors

Distances are directed from evenly sampled plate polylines to visible component edges in the same crop. The slate eave uses the lower slate silhouette. The roof junction uses adjacent lantern and nave-roof pixels. Other measurements use detected edges and boundaries of the selected architectural solids, which can include adjacent creases on the same part. The maximum determines band membership. Occluded segments have no score.

| Contour | Band (px) | Before p95 | After p95 | After max | Inside |
|---|---:|---:|---:|---:|---|
| front eave | 9 | 5.9 | 4.0 | 4.5 | Yes |
| side return | 9 | 2.8 | 1.4 | 1.5 | Yes |
| return end | 24 | 2.6 | 1.9 | 2.2 | Yes |
| front cornice underside | 9 | 104.8 | 1.4 | 1.7 | Yes |
| return cornice underside | 9 | 54.9 | 1.4 | 1.5 | Yes |
| window head envelope | 24 | 20.5 | 15.5 | 18.1 | Yes |
| sill | 9 | 13.8 | 5.0 | 5.6 | Yes |
| north finial overlap | occluded | — | — | — | — |
| arm upper | 9 | 218.4 | 6.1 | 6.5 | Yes |
| arm lower | 9 | 183.5 | 3.6 | 3.9 | Yes |
| pier shoulder | 9 | 14.0 | 6.5 | 7.0 | Yes |
| pier setback | 24 | 17.3 | 16.1 | 19.0 | Yes |
| opening west edge | 24 | absent | 2.8 | 3.1 | Yes |
| repeat arm upper | 9 | 204.0 | 10.0 | 10.2 | No |
| repeat arm lower | 9 | 171.1 | 13.4 | 14.9 | No |
| repeat pier shoulder | 9 | 16.1 | 8.9 | 9.6 | No |
| repeat west edge | 24 | 128.3 | 2.9 | 3.2 | Yes |
| arm behind shoulder | occluded | — | — | — | — |
| lip upper | 9 | 21.6 | 6.4 | 7.5 | Yes |
| lip lower | 24 | 8.7 | 3.1 | 3.7 | Yes |
| left roof edge above lip | 24 | 7.7 | 10.1 | 10.2 | Yes |
| right roof edge above lip | 9 | 2.0 | 1.8 | 2.0 | Yes |
| lantern left | 24 | 2.5 | 4.3 | 5.9 | Yes |
| lantern right | 24 | 3.9 | 9.9 | 10.0 | Yes |
| roof junction | 9 | 28.7 | 3.0 | 4.2 | Yes |
| rear seat | occluded | — | — | — | — |

## Reopened build

Blender 5.2.1 passes mesh hygiene for 79 meshes and 32 structures, walkthrough and stairs for 15 waypoints and 668 capsule samples, shell and socket checks for 9/9 openings and seven interior volumes, and camera/render lock. Deleting the eight slate-cap vertices in a disposable copy makes the cap detector return absent after reopening. [Audit](../renders/phase1/audit_report.json) · [Before measurements](../renders/phase1/great_hall/before.json) · [After measurements](../renders/phase1/great_hall/after.json) · [Frozen contours and sections](../specs/phase1/great_hall.json)

## Reproduce

Use Blender 5.2.1 and host Python with NumPy and Pillow. From the repository root, rebuild the pinned before from tracked inputs, then regenerate and measure the current scene. The capture script reopens each saved build. The solid inspection cameras are transient.

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
root="$PWD"
old="$root/build/hall/source"
mkdir -p "$old" build/hall/before build/hall/after
git archive 2f198bf src/greybox specs/masterplan.json | tar -x -C "$old"
"$blender" -b --factory-startup --python-exit-code 1 -P "$old/src/greybox/build_greybox.py" -- --skip-renders --samples 8
"$blender" -b "$old/build/castle_greybox.blend" --python-exit-code 1 -P src/verify/capture_phase1.py -- before "$root/build/hall/before"
python3 src/verify/great_hall_review.py before build/hall/before

"$blender" -b --factory-startup --python-exit-code 1 -P src/greybox/build_greybox.py -- --samples 8
"$blender" -b build/castle_greybox.blend --python-exit-code 1 -P src/verify/audit_phase1.py -P src/verify/capture_phase1.py -P src/verify/great_hall_oblique.py -- after "$root/build/hall/after"
python3 src/verify/great_hall_review.py after build/hall/after
```

The turret crest, right belfry, garden and lower crag retain the previously recorded visual discrepancies. The previous reproduction command belongs to its pinned checkout. [Archived turret checkpoint](phase1_gate2_turret.md)
