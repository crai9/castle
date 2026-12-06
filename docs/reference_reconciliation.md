# Reference Plate Analysis, Empirical Scale & Zone Reconciliation (Masterplan v2)

Z01 takes its proportions from the aerial plate. Z02 and Z03 take the ascent and skyline from the lower plate. The current masterplan records the working coordinates, dimensions and frozen cameras. Phase 1 remains incomplete and Gate 2 is open. [Current masterplan](../specs/masterplan.json) · [Gate 2 measurements and visual review](phase1_gate2.md)

## Historical baseline before the Phase 1 rebuild

The following inventory, camera solves, dimensions and residuals describe the original greybox. The Phase 1 rebuild superseded those measurements. The original camera poses and geometry are available together in the [archived Blender scene](../fixtures/phase1/original_greybox.blend).

## 1. Original two-plate inventory

Masterplan v2 is anchored **exclusively** on the two daylight reference plates below. All non-referenced or explicitly excluded elements from v1 (the Curved Rotunda in the upper-left background of `above.png`, the North Curtain Wall, the unreferenced East Cloister Quad, and all night-plate zones/cameras/lighting) are **completely removed**.

| Plate | Resolution | Aspect | Vantage & Mood | Primary Ownership |
|---|---|---|---|---|
| `reference/above.png` | `4280 × 2148` | `1.9926:1` | Elevated SSW aerial (`Z = 96.0m`, `33.3mm` lens), warm golden-hour sunlight | **`Z01_GreatHall_Courtyards`** (Hero Milestone #1) + upper-right **`STR_RoundGrandTower`** & far-right **`STR_TallGrandTower`** |
| `reference/below.png` | `1683 × 935` | `1.8000:1` | South terrace ground vantage (`Z = 7.2m`, `26.5mm` lens), cool overcast daylight | **`Z02_SunkenLawn_CragAscent`** (Milestone #2), **`Z03_GrandTowers_EastSkyline`** (Milestone #3), + upper-left **`Z01`** skyline |

---

## 2. Empirical 1:1 Scale & Dual-Camera Photogrammetry

### Primary Ruler: Sunken Lawn & Figures (`reference/below.png`)
- **24 standing robed figures** (`1.75m` adult height; 23 dark-robed in a `~21.0m` diameter ring + 1 gold-robed central figure) anchor datum **`Z = 0.0m`**.
- Vanishing-point reconstruction of the sunken lawn side walls (`u_vp ≈ 0.59, v_vp ≈ 0.69`) combined with front-row (`Δv = 0.040`) vs. back-row (`Δv = 0.027`) figure heights led to the initial estimate that `CAM_REF_BELOW` stands on an elevated south lawn terrace at **`Z = 7.2m`** (looking gently up across the `1.5m` front boxwood hedge, `lens = 26.5mm`).
- **Sunken Lawn Interior Footprint:** **`48.0m (E–W) × 32.0m (N–S)`** centered at `(1.5, -140.0, 0.0)`, enclosed by **`1.30m`** dressed ashlar retaining walls and **`1.50m`** clipped boxwood hedges (`2.80m` total edge height).
- **Left-Hand Lawn Steps (`STR_SunkenLawnLeftSteps`):** `2.8m` wide, 7 risers (`0.186m` rise / `0.32m` tread) at `(-13.0, -124.0)` ascending through the NW hedge rim.
- **Grand Approach Staircase (`STR_GrandStaircase`):** `6.0m` wide, 60 risers (`0.187m` rise / `0.32m` tread + 2 landings) at `(17.5, -112.0)` rising straight north from `Z = 0.0m` (`Y = -124m`) to `Z = 11.2m` (`Y = -100m`).
- **Mid-Hillside Crag Terrace (`Z = 14.0m → 24.0m`):** Curved **Crag Retaining Wall** with **4 recessed blind semicircular arches** (`X = -25m → +36m`, `Y ≈ -82m`), topped by the circular conical-roofed **Crag Watch Pavilion** (`6.4m` dia., `Z = 24.0 → 34.5m`) and **Fortified Hillside Gatehouse** (`11×10m`, pointed arch `4.2m W × 5.4m H`, gabled parapet `Z = 28.5 → 33.5m`), flanked/crowned by the **Stepped Double Round Drum Bastion** (`12.8m` dia. primary machicolated drum to `Z = 57.5m` + `9.6m` dia. attached east drum to `Z = 60.0m`).
- **Upper Campus Plateau Elevation (`Z = 64.0m`) & Lower Courtyard Terrace (`Z = 60.6m`):**
  - Dual-camera photogrammetry locks the hilltop plateau cleanly at **`Z = 64.0m`** (`Lower Courtyard / Formal Gardens` at **`Z = 60.6m`**, connected by the 18-riser **`STR_CourtyardStairs`** at `0.189m` rise / `0.32m` tread).
  - The unbroken 15-waypoint walkable path from Sunken Lawn (`Z = 0.0m`) up Grand Staircase → Retaining Arcade → Crag Pavilion → Hillside Gatehouse → Upper Crag Switchback → Wisteria Gateway → South Court → Courtyard Stairs → Great Hall stays **strictly ≤ `27.5°`** everywhere (well inside UE5's `32.0°` max walkable slope) with full obstacle clearance around every tower and bastion.

### Secondary Ruler: Great Hall Architectural Counts (`reference/above.png`)
- **Great Hall (`STR_GreatHall`):** **`34.0m (E–W) × 18.0m (N–S)`** centered at `(-40.0, 20.0, 64.0)`:
  - **6 flying-buttress structural bays** (`4.8m` bay spacing = `28.8m` nave) + **`5.2m` twin-spire westwork** = `34.0m` total length; `18.0m` exterior width (`14.8m` clear interior width with `1.60m` load-bearing stone walls) giving exact **`15.6m`** twin westwork spire center spacing (`Y = 12.2m` & `Y = 27.8m`).
  - **Vertical Profile (above `Z = 64.0m` plateau):** Wall eave `+15.0m` (`79.0m`), steep slate gable ridge `+23.5m` (`87.5m`), 9-arch upper westwork gallery (`79.0 → 85.0m`), twin western square belfry spires `+32.8m` (`96.8m`), central octagonal ridge flèche `+35.0m` (`99.0m` at `X = -39.5m`).
  - **West Gable:** 5 tall perpendicular lancet lights + paired circular cheek oculus windows.

---

## 3. Exhaustive 32-Building Inventory & Cross-View Mapping Table

Every single visible building, tower, turret, wing, bastion, staircase, arcade, gatehouse, and garden in `reference/above.png` and `reference/below.png` (excluding only the Curved Rotunda) is locked into 3D space below:

| # | Structure ID | Zone | Shape & Crown | Center XY (m) | Footprint (m) | Elev. Z (Base → Eave → Peak) | Visible In | Key Architectural Features |
|---|---|---|---|---|---|---|---|---|
| 1 | `STR_GreatHall` | `Z01` | `rect` · gable + twin spires + flèche | `(-40.0, 20.0)` | `34.0 × 18.0` | `64.0 → 79.0 → 99.0` | `above`, `below` | 6 flying-buttress bays w/ pinnacles, 5-lancet west window, 9-arch upper gallery, twin west spires (`15.6m` spacing, `96.8m`), ridge `87.5m`, central octagonal flèche (`99.0m`) |
| 2 | `STR_IvyCourtyardWing` | `Z01` | `rect` · crenellated + recessed slate | `(-21.0, 8.5)` | `8.0 × 11.0` | `64.0 → 78.5 → 80.5` | `above`, `below` | 2-story ivy/autumn-creeper Gothic wing joining Great Hall east end south to `STR_IvyOctagonalTurret` (clear of Keep south lancets) |
| 3 | `STR_IvyOctagonalTurret` | `Z01` | `octagon` · crenellated | `(-20.8, 1.5)` | `Ø 6.6` (`r=3.3`) | `64.0 → 86.5 → 88.0` | `above`, `below` | Tall 8-sided corbeled crenellated corner turret; dual-ray locked cleanly left of Keep (`u=0.447`) in `below.png` and right foreground (`u=0.844`) in `above.png` |
| 4 | `STR_EastCourtTurret` | `Z01` | `circle` · crenellated | `(0.9, 8.1)` | `Ø 6.0` (`r=3.0`) | `64.0 → 87.5 → 89.0` | `above`, `below` | Rear crenellated turret dual-ray locked to `u=0.920` in `above.png` and `u=0.526` cleanly east of Keep's right edge in `below.png` |
| 5 | `STR_MachicolatedKeep` | `Z01` | `rect` · machicolated + 4 pinnacles | `(-11.5, 27.0)` | `16.0 × 16.0` | `64.0 → 96.5 → 103.5` | `above`, `below` | Heavy square Gothic keep NE of Great Hall; deep corbeled machicolations (`96.5m`), 4 corner pinnacles (`103.5m` locking `u=0.456/0.509`), unobstructed south Gothic lancets, west blind arcade |
| 6 | `STR_SkylitCorridor` | `Z01` | `rect` · glazed skylight ridge | `(-32.0, 35.5)` | `24.0 × 6.0` | `64.0 → 85.0 → 88.5` | `above` | Long crenellated gallery directly north of Great Hall nave with continuous blue-teal glazed skylight ridge (`88.5m`) |
| 7 | `STR_NorthRoundTurret` | `Z01` | `circle` · crenellated | `(-48.5, 31.5)` | `Ø 7.0` (`r=3.5`) | `64.0 → 87.5 → 89.0` | `above` | Cylindrical crenellated watch turret directly behind Great Hall west-center (centered between twin west spires in `above.png`) |
| 8 | `STR_NWConnectingWing` | `Z01` | `rect` · gable slate | `(-51.0, 58.0)` | `14.0 × 9.0` | `64.0 → 81.5 → 86.0` | `above` | 2-story Gothic NW wing cleanly behind formal gardens & Great Hall westwork (`u=0.19–0.28` in `above.png`); terminates cleanly (no rotunda) |
| 9 | `STR_FormalGardens` | `Z01` | `rect` · tiered terrace + parapet | `(-72.0, 38.0)` | `22.0 × 34.0` | `60.6 → 62.6 → 63.6` | `above`, `below` | SW/NW formal cloister gardens spanning `Y=21–55m` (clipped hedges, topiaries, walkways, NW garden wall) + stepped crenellated cliff rim on far-left of `below.png` |
| 10 | `STR_HollowRoundTurret` | `Z01` | `circle` · hollow crenellated ring | `(-71.0, 18.5)` | `Ø 7.6` (`r=3.8`) | `60.6 → 68.1 → 69.1` | `above`, `below` | Low hollow cylindrical watch turret with arrow slits anchored at SW foreground corner of `above.png` & far-left cliff rim of `below.png` |
| 11 | `STR_CourtyardStairs` | `Z01` | `rect` · 18-riser staircase | `(-33.5, 1.5)` | `4.8 × 7.0` | `60.6 → 64.0 → 65.2` | `above` | 18-riser stone stair (`0.189m` rise / `0.32m` tread) with carved Gothic pierced balustrades |
| 12 | `STR_LionShieldBastion` | `Z01` | `rect` · two-tier crenellated | `(-31.0, -7.0)` | `9.0 × 9.0` | `60.6 → 68.0 → 69.0` | `above`, `below` | Two-tier crenellated square bastion with carved blue/red lion shield on SW merlon + lower SE crenellated parapet wing |
| 13 | `STR_WisteriaGateway` | `Z01` | `rect` · crenellated arch + tall pier | `(-6.5, 3.5)` | `7.5 × 5.5` | `60.6 → 69.5 → 75.5` | `above`, `below` | Wisteria-draped `4.0×4.6m` arched courtyard gate + flanking slender square corner turret pier (`(-2.4, 1.1)`, `75.5m`, cleanly east of Keep in `below.png`) |
| 14 | `STR_SunkenLawn` | `Z02` | `rect` · open court + hedges | `(1.5, -140.0)` | `48.0 × 32.0` | `0.0 → 1.3 → 2.8` | `below` | Flat `48×32m` manicured lawn at `Z=0m`, `1.3m` ashlar walls, `1.5m` boxwood hedges, west opening, 24 robed `1.75m` figures |
| 15 | `STR_SunkenLawnLeftSteps` | `Z02` | `rect` · 7-riser staircase | `(-13.0, -124.0)` | `2.8 × 3.0` | `0.0 → 1.3 → 1.8` | `below` | Recessed stone steps on NW lawn edge ascending through north boxwood hedge |
| 16 | `STR_GrandStaircase` | `Z02` | `rect` · 60-riser staircase | `(17.5, -112.0)` | `6.0 × 24.0` | `0.0 → 11.2 → 12.4` | `below` | Monumental right-hand stone staircase with stepped cheek walls, finial piers & 2 landings |
| 17 | `STR_RetainingArcade` | `Z02` | `polyline` · blind-arched wall | `(6.0, -82.0)` | `62.0 × 2.4` | `14.0 → 23.0 → 24.0` | `below` | Curved mid-cliff retaining wall with 4 recessed blind semicircular arches centered at `X=+10m` |
| 18 | `STR_CragWatchPavilion` | `Z02` | `circle` · conical slate | `(-5.0, -72.0)` | `Ø 6.4` (`r=3.2`) | `24.0 → 29.5 → 34.5` | `below` | Circular stone watch pavilion with 8 arched lookout windows perched left-of-center on the crag |
| 19 | `STR_UpperCragSwitchbackWall` | `Z02` | `rect` · crenellated wall | `(28.0, -52.0)` | `18.0 × 4.0` | `34.0 → 43.8 → 45.0` | `below` | Upper cliff switchback crenellated retaining wall between crag arcade and upper bastion |
| 20 | `STR_HillsideGatehouse` | `Z02` | `rect` · gabled stepped parapet | `(35.0, -74.0)` | `11.0 × 10.0` | `22.0 → 28.5 → 33.5` | `below` | Fortified pointed-arch doorway (`4.2×5.4m`) with gabled parapet (`28.5–33.5m`) stepping eastward into Drum Bastion |
| 21 | `STR_HillsideDrumBastion` | `Z02` | `circle` · machicolated drum | `(45.0, -62.0)` | `Ø 12.8` (`r=6.4`) | `24.0 → 55.5 → 57.5` | `below` | Primary tall machicolated round drum bastion immediately crowning/flanking the Hillside Gatehouse |
| 22 | `STR_HillsideDrumBastionEast` | `Z02` | `circle` · machicolated drum | `(54.0, -58.0)` | `Ø 9.6` (`r=4.8`) | `30.0 → 58.0 → 60.0` | `below` | Secondary attached round crenellated bastion on the east/right flank of primary drum bastion |
| 23 | `STR_CliffsideArchedConnector` | `Z03` | `rect` + front round turret | `(2.5, 22.0)` | `10.0 × 8.0` | `64.0 → 78.0 → 79.5` | `below` | Recessed triple-arch cliff connector between Square Keep & Round Grand Tower + low front cliff parapet turret (`(9.5, 16.0)`, `r=3.2m`) |
| 24 | `STR_RoundGrandTower` | `Z03` | `circle` · conical spire + 2 bartizans | `(11.0, 26.0)` | `Ø 17.6` (`r=8.8`) | `64.0 → 108.0 → 128.0` | `below`, `above` | Colossal cylindrical main tower with machicolated crown, 2 closely clinging bartizans (`±6.5m`, `r=2.2m`, peak `114.5m`), steep conical slate spire (`128m`) |
| 25 | `STR_SkybridgeArch` | `Z03` | `rect` · flying bridge arch | `(26.5, 27.0)` | `15.0 × 4.4` | `100.0 → 106.0 → 107.5` | `below` | Monumental high-altitude stone skybridge arch spanning `13.6m` clear open void (`arch spring 84m → deck 106m`) |
| 26 | `STR_TallGrandTower` | `Z03` | `octagon` · buttressed polygonal | `(41.5, 28.0)` | `Ø 17.2` (`r=8.6`) | `64.0 → 138.0 → 142.0` | `below`, `above` | Tallest skyline tower (rises past top of `below.png` & frames far upper-right edge `u=0.92–0.99` of `above.png`), vertical buttress pilasters & recessed twin lancets |
| 27 | `STR_ArchedGalleryWing` | `Z03` | `rect` · gable slate | `(56.0, 24.0)` | `26.0 × 10.0` | `64.0 → 82.0 → 87.5` | `below` | Long elevated 7-bay Gothic arched gallery wing with slate roof (`87.5m` ridge) atop crenellated cliff base |
| 28 | `STR_ClockBellTower` | `Z03` | `rect` · open Gothic belfry | `(65.0, 16.0)` | `9.8 × 9.8` | `64.0 → 118.5 → 120.0` | `below` | Slender square clock/belfry tower with circular clock face (`Z=103m`), tall open Gothic bell arch (`107–117m`), hanging bronze bell |
| 29 | `STR_BellTowerTurret` | `Z03` | `circle` · conical slate | `(60.5, 10.0)` | `Ø 6.0` (`r=3.0`) | `64.0 → 91.0 → 101.5` | `below` | Smaller cylindrical conical-roofed stair turret attached directly to lower-left (SW) flank of `STR_ClockBellTower` |
| 30 | `STR_EastConicalTower` | `Z03` | `circle` · conical slate | `(90.0, 20.0)` | `Ø 8.0` (`r=4.0`) | `64.0 → 96.0 → 107.5` | `below` | Conical-roofed round flanking tower on west end of East Gothic Wing |
| 31 | `STR_EastGothicWing` | `Z03` | `rect` · gable + west cross-gable | `(106.0, 20.0)` | `26.0 × 14.0` | `64.0 → 84.5 → 96.5` | `below` | 2-story arched Gothic east wing with tall west cross-gable (`96.5m`) and 4 east clerestory arched bays |
| 32 | `STR_EastSpireTower` | `Z03` | `octagon` · spire + lantern cupola | `(123.0, 20.0)` | `Ø 9.2` (`r=4.6`) | `64.0 → 99.0 → 115.0` | `below` | Far-right tall octagonal spire tower with arched lantern cupola tier terminating the east skyline |

---

## 4. Historical camera calibration and residuals

All 32 structures were projected through exact Blender full-frame camera math (`sensor_width = 36.0mm`, `sensor_fit = AUTO`, `to_track_quat('-Z', 'Y')`) onto both `reference/below.png` (`1.8000:1`) and `reference/above.png` (`1.9926:1`):

- **`CAM_REF_BELOW` (`loc=[4.0, -193.0, 7.2]`, `tgt=[-6.0, 0.0, 34.0]`, `lens=26.5mm`):**
  - All silhouette & foreground landmarks align within **`|Δu| ≤ 0.008`** (mean `0.003`) and **`|Δv| ≤ 0.020`**:
    - `GreatHall` West Spire `pred=(0.339, 0.135)` vs `ref=(0.341, 0.155)` (`Δu = -0.002`)
    - `GreatHall` Flèche `pred=(0.394, 0.139)` vs `ref=(0.397, 0.145)` (`Δu = -0.003`)
    - `IvyOctagonalTurret` `pred=(0.447, 0.156)` vs `ref=(0.446, 0.155)` (`Δu = +0.001, Δv = +0.001` — cleanly left of Keep)
    - `MachKeep` Pinnacles `pred=(0.461 / 0.510, 0.109)` vs `ref=(0.456 / 0.509, 0.095)` (south lancet windows completely unobstructed)
    - `EastCourtTurret` `pred=(0.526, 0.163)` & `WisteriaGate` Pier `pred=(0.513, 0.231)` (both cleanly east of Keep's right edge `0.509`)
    - `RoundGrandTower` `pred=(0.558, 0.022)`, `SkybridgeArch` `pred=(0.608, 0.109)`, `TallGrandTower` `pred=(0.654, -0.009)`
    - `ArchedGallery` Ridge `pred=(0.708, 0.202)`, `ClockBellTower` `pred=(0.742, 0.035)`, `BellTowerTurret` `pred=(0.734, 0.086)`
    - `EastConicalTower` `pred=(0.824, 0.074)`, `EastSpireTower` `pred=(0.936, 0.027)`
    - `WatchPavilion` `pred=(0.484, 0.389)`, `HillsideGatehouse` `pred=(0.728, 0.390)`, `DrumBastion1/2` `pred=(0.761, 0.183)/(0.803, 0.173)`
    - `GrandStairs` Top `pred=(0.647, 0.625)`, `LeftLawnSteps` `pred=(0.356, 0.799)`
- **`CAM_REF_ABOVE` (`loc=[-87.5, -44.5, 96.0]`, `tgt=[-40.5, 22.5, 76.0]`, `lens=33.3mm`):**
  - Re-calibrated with widened `34×18m` Great Hall (`15.6m` twin-spire spacing) and dual-ray triangulated turrets/wings (zero pitch tilt, tight lock across all 17 landmarks):
    - `GH_WestSpireS` `err=(-0.006, +0.001)`, `GH_FlecheTip` `err=(+0.005, -0.029)`, `GH_EastRidge` `err=(+0.005, +0.010)`
    - `NorthRoundTurret` `err=(+0.009, -0.012)`, `SkylitCorridor` `err=(-0.005, +0.017)`, `NWConnectingWing` `err=(+0.001, +0.002)`
    - `IvyOctagonalTurret` `err=(-0.014, -0.005)`, `EastCourtTurret` `err=(-0.002, -0.002)`
    - `WisteriaGateway` Arch `err=(-0.003, +0.014)`, `WisteriaGateway` Pier `err=(-0.002, +0.009)`, `LionShieldBastion` `err=(+0.001, -0.034)`
    - `RoundGrandTower` (`u=0.835`) & `TallGrandTower` edge (`u=0.964`) frame the upper-right background exactly as seen in `reference/above.png`.

---

## 5. Original reconciliation decisions

| # | Ambiguity | Resolution (Locked Spec) | Rationale |
|---|---|---|---|
| **R1** | `above.png` is golden-hour warm limestone; `below.png` is cool overcast grey-taupe. | **Single unified limestone albedo palette** (`M_Stone_Limestone_Ashlar_A`, warm weathered buff/honey, sRGB `0.36–0.48`). | All color temperature shift comes purely from calibrated lighting (`LIGHT_GOLDEN_HOUR` vs `LIGHT_OVERCAST_DAY`). |
| **R2** | `above.png` upper-left background shows a Curved Rotunda, explicitly excluded by user mandate. | **`STR_NWConnectingWing` terminates cleanly** on the NW cliff rim behind the formal gardens and Great Hall westwork; zero Curved Rotunda, zero North Curtain Wall, zero unreferenced north/east megawings. | Strictly honors the user's scope mandate while keeping every visible foreground/midground wing of `above.png` intact. |
| **R3** | Great Hall (`above.png`), Ivy Octagonal Turret, East Court Turret, Machicolated Keep, Round Grand Tower, and Tall Grand Tower appear in BOTH plates from ~45° different vantage angles. | Dual-ray triangulated 3D placement: `GreatHall` `(-40, 20, 64)`, `IvyOctagonalTurret` `(-20.8, 1.5, 64)`, `MachKeep` `(-11.5, 27, 64)`, `EastCourtTurret` `(0.9, 8.1, 64)`, `RoundGrandTower` `(11, 26, 64)`, `TallGrandTower` `(41.5, 28, 64)`. | Verified simultaneously on BOTH `CAM_REF_BELOW` and `CAM_REF_ABOVE` with zero occlusion of Keep windows and tight silhouette lock. |
| **R4** | The pedestrian climb between `STR_HillsideGatehouse` (`Z = 24m`) and `STR_WisteriaGateway` (`Z = 60.6m`) is screened by hillside foliage & crags. | **Switchback Stone Climb-Way:** A `4.0m`-wide stone stair/ramp climbs behind `STR_UpperCragSwitchbackWall` (`Z = 24 → 36 → 48.5 → 60.6m`, max grade `27.5°`), emerging cleanly through `STR_WisteriaGateway`, circling south of `STR_IvyOctagonalTurret` to `STR_CourtyardStairs`, and reaching `STR_GreatHall`. | Guarantees an unbroken 1:1 playable journey from `Z = 0m` Sunken Lawn to `Z = 64m` Great Hall doors under UE5 `32°` slope rules with zero obstacle clipping. |

---

## 6. Incremental Build Order (3 Reference-Grounded Milestones)
1. **Phase 1 (Full Campus Greybox):** All 3 zones (`Z01`, `Z02`, `Z03` — 32 structures) + rocky hillside terrain + 15-waypoint walkable path + 9 interior portal sockets + 2 locked reference cameras (`CAM_REF_ABOVE`, `CAM_REF_BELOW`).
2. **Phase 2–3 Hero Milestone #1:** **`Z01_GreatHall_Courtyards`** (13 structures — detailed modular geometry, baked 4K/2K PBR textures, DirectX normal maps, ORM packs, `UCX_*` collision, Golden Hour & Overcast lighting).
3. **Subsequent Milestones:**
   - Milestone #2: **`Z02_SunkenLawn_CragAscent`** (9 structures — sunken lawn, left steps, grand staircase, blind-arched retaining arcade, watch pavilion, switchback walls, hillside gatehouse, stepped double drum bastion, cliff trees).
   - Milestone #3: **`Z03_GrandTowers_EastSkyline`** (10 structures — cliffside arched connector, Round Grand Tower + bartizans, Skybridge Arch, Tall Polygonal Grand Tower, Arched Gallery Wing, Open Clock/Bell Tower + bronze bell + attached conical turret, East Conical Tower, East Gothic Wing, East Spire Tower) + walkable interiors snapping into the 9 `interior_sockets`.
