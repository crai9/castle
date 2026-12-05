# Reference Plate Analysis, Empirical Scale & Zone Reconciliation

## 1. Raw Reference Plate Inventory
| Plate | Resolution | Aspect | Vantage & Mood | Primary Ownership |
|---|---|---|---|---|
| `reference/above.png` | `4280 × 2148` | `1.99:1` | Elevated SSW aerial (~32° pitch), warm golden-hour sunlight | **`Z01_GreatHall_Courtyards`** (Hero Zone #1) & **`Z04_CurvedRotunda_NorthWing`** |
| `reference/below.png` | `1683 × 935` | `1.80:1` | Low South ground vantage (~2.2m eye height), cool overcast daylight | **`Z02_SunkenLawn_CragAscent`** & **`Z03_TwinTowers_BellTower_Skyline`** |
| `reference/night.png` | `6284 × 3252` | `1.93:1` | Low NW dramatic approach, night volumetric mist + warm interior emissives | **`Z05_NightCitadel_Keep`** & **Night Lighting / Atmospheric Look-Dev Key** |

---

## 2. Empirical 1:1 Scale Derivations (Human-Anchored)

### Primary Ruler: The Sunken Lawn Figures in `reference/below.png`
- `reference/below.png` contains a ring of **~24 standing robed figures** (`1.75m` average adult human height) inside the foreground sunken grass courtyard.
- Measuring directly against figure height (`1.75m`):
  - **Low Ashlar Retaining Wall** surrounding the lawn: `~0.75×` human height → **`1.30m`**.
  - **Clipped Boxwood Hedges** atop the retaining wall: `~0.85×` human height → **`1.50m`** (total edge height `~2.80m` above lawn datum `Z = 0.0m`).
  - **Ring Diameter of Figures:** `~13×` human height → **`~23.0m`**.
  - **Sunken Lawn Interior Footprint:** `~48.0m (E–W) × 32.0m (N–S)` (exact playable flat court at `Z = 0.0m`).
  - **Grand Approach Staircase** (right-of-center ascending north): Width `~6.0m` (~3.5 human heights), vertical rise from `Z = 0.0m` to first hillside terrace `Z = 14.0m` → **76 risers** at `0.184m` rise / `0.30m` tread (`22.8m` horizontal run + two `2.4m` intermediate landings).
  - **Crag Switchback & Retaining Arcade:** Climbs westward from `Z = 14.0m` to `Z = 24.0m` beneath the circular **Crag Watch Pavilion** (`5.5m` dia., eaves at `Z = 26m`), then reverses eastward up to the **Fortified Hillside Gatehouse** (`Z = 30.0m`, pointed arch opening `4.2m W × 5.4m H`), flanked east by the **Hillside Round Drum Bastion** (`11.0m` dia., parapet `Z = 52.0m`).
  - **Upper Campus Plateau Elevation:** `Z = 44.0m` above sunken lawn (matching the dramatic rocky crag cliff height visible in `below.png`).

### Secondary Ruler: Architectural Counts in `reference/above.png`
- **Great Hall (`Z01_GreatHall_Courtyards`):**
  - **6 flying-buttress structural bays** along the south/north flanks at `4.8m` bay spacing → nave length `28.8m` + `4.8m` western twin-spire narthex = **`33.6m` total length** (aligned on a `4.0m / 4.8m` modular grid; we normalize structural bays to **`4.8m`** or **`4.0m` × 7 bays = `28.0m` + `6.0m` westwork = `34.0m`**; **decision: 6 bays × `4.8m` = `28.8m` nave + `5.2m` twin-spire westwork = `34.0m` total**, preserving the exact 6 flying-buttress bay count from `above.png`!).
  - **Width:** **`16.0m`** exterior (`12.8m` clear interior hall width with `1.6m` load-bearing stone walls).
  - **Vertical Profile (above `Z = 44.0m` plateau):**
    - Main wall eave / parapet: `+16.0m` (`Z = 60.0m`)
    - Steep slate gable ridge: `+24.0m` (`Z = 68.0m`)
    - Upper 9-arch blind gallery between twin west spires: `+16.0m → +22.0m` (`Z = 60.0m → 66.0m`)
    - Twin western square spires (with corner pinnacles & lancet belfry): tips at `+34.0m` (`Z = 78.0m`)
    - Central hexagonal/octagonal slate ridge flèche: tip at `+36.0m` (`Z = 80.0m`)
  - **West Gable Window:** 5 tall perpendicular lancet lights (`~7.5m W × 11.5m H`), flanked by paired small circular rose/oculus windows (`1.8m` dia.) on the westwork cheek walls.
  - **Courtyard Foreground Anchors:**
    - South courtyard stone stairs: `4.4m` wide, ~18 risers connecting lower terrace (`Z = 40.6m`) to Great Hall courtyard (`Z = 44.0m`).
    - **Lion-Shield Bastion:** `9.0m × 9.0m` crenellated square bastion guarding the SE entry ramp.
    - **Wisteria Arched Gateway:** `4.0m W × 4.6m H` segmental/pointed archway linking the SE ramp to the lower hillside approach.
    - **Hollow Round Watch Turret (SW):** `7.6m` outer diameter, hollow parapet walkway overlooking the south cliff drop.

### Tertiary Ruler: Skyline & Citadel Towers (`below.png` & `night.png`)
- **Round Grand Tower (`Z03`):** `15.0m` diameter, plateau `Z = 44.0m` → machicolated parapet `Z = 82.0m` → conical slate spire tip `Z = 96.0m`.
- **High Skybridge Arch (`Z03`):** Spans `14.0m` clear gap at `Z = 72.0m` deck height (`28m` above plateau) between Round Grand Tower and Tall Octagonal Astronomy Tower.
- **Tall Octagonal Astronomy Tower (`Z03`):** `13.0m` diameter, rising to `Z = 104.0m` (tallest peak of the south skyline).
- **Open Clock / Bell Tower (`Z03`):** `9.5m × 9.5m` square shaft rising to `Z = 90.0m` with a `4.2m` open arched belfry housing a bronze bell.
- **Curved Library / Gallery Rotunda (`Z04`):** Outer radius `26.0m` (inner courtyard radius `17.5m`), `120°` sweeping arc, 3 stories of arched windows over deep ground-level vaulted loggia arches (`Z = 44.0m → 68.0m`).
- **Massive Cylindrical Citadel Keep (`Z05` ← `night.png`):** `18.0m` outer diameter on the `Z = 48.0m` North-West upper crag, parapet at `Z = 90.0m`, steep conical slate spire reaching `Z = 108.0m`, flanked by attached `4.2m` cylindrical bartizan stair turrets.

---

## 3. Reference Reconciliation & Conflict Resolution Log

Because the three plates are concept/cinematic angles rather than orthographic CAD drawings, five structural reconciliations are locked in here before any 3D geometry is built:

| # | Conflict / Ambiguity | Resolution (Locked Spec) | Rationale |
|---|---|---|---|
| **R1** | `night.png` shows a massive conical round keep + rose-window chapel + domed octagonal chapel not visible in the close-up `above.png`. | Place as **`Z05_NightCitadel_Keep`** on the **North-West high crag (`Y = +44m to +94m`, `Z = 48m`)** behind `Z04_CurvedRotunda` & the Machicolated Keep. | `CAM_REF_NIGHT` looks SE from the NW crag across the ravine—capturing every landmark in `night.png` with `Z03`'s tall tower glowing behind it, without contradicting `above.png` or `below.png`. |
| **R2** | `above.png` has warm honey/buff limestone in golden sunlight; `below.png` looks cooler grey-taupe under overcast sky; `night.png` looks dark slate-grey in moonlight. | **Single unified limestone albedo palette** (warm weathered buff/honey ashlar, sRGB luminance `0.36–0.48`, subtle block tonal variation). | All visual color shift between the 3 plates comes from physically calibrated lighting (`LIGHT_GOLDEN_HOUR`, `LIGHT_OVERCAST_DAY`, `LIGHT_NIGHT_MIST`)—never separate contradictory stone textures per zone. |
| **R3** | In `below.png`, the Great Hall sits on the upper-left skyline while `above.png` shows formal terraced gardens and a lion-shield bastion right in front of it. | Align **`Z01_GreatHall_Courtyards`** on the **West-Southwest upper plateau (`X = -78m to -16m, Y = -38m to +18m`, `Z = 44.0m`)** with the formal cloister garden terrace stepping down to `Z = 40.6m` along the cliff rim. | Matches both the `below.png` upper-left silhouette (twin spires + flèche + crenellated keep to the right) and the `above.png` elevated SSW camera angle seamlessly. |
| **R4** | The exact pedestrian transition from the **Hillside Gatehouse** (`below.png`, `Z = 30m`) into the **Wisteria Gateway / Courtyard** (`above.png`, `Z = 40.6m → 44.0m`) is hidden behind trees and the bastion. | **Inferred Ramp & Switchback Tunnel:** A vaulted stone climb-way (`4.0m` wide, gentle 10% ramp + two short landings) ascends westward behind the Hillside Gatehouse cliff terrace (`Z = 30m → 40.6m`), emerging directly through the **Wisteria Arched Gateway** beside the Lion-Shield Bastion. | Gives the player an unbroken, 1:1 walkable journey from the sunken lawn (`Z = 0m`) to the Great Hall doors (`Z = 44m`) with zero teleportation or dead ends. |
| **R5** | North-East and Far-East back elevations (`Z06_EastWings_Perimeter`) are out of frame in all 3 plates. | **Inferred Watertight Perimeter:** Extend the `Z03` arched gallery wing eastward into a Gothic cloister quadrangle, crenellated curtain wall (`12m` high, `2.0m` thick) wrapping the northern cliff rim to join `Z05_NightCitadel_Keep`, with a northern service postern gate and vaulted stables arcade. | Ensures a 360° explorable game campus with no "movie-set flat backs" when players explore freely or fly cameras around the fortress. |

---

## 4. Campus Zone Priority & Build Order (Incremental Delivery)
1. **Phase 1 (Full Campus Greybox):** All 6 zones (`Z01`–`Z06`) + full cliff terrain + playable route + locked reference cameras & interior bounding volumes.
2. **Phase 2–3 Hero Milestone #1 (Detailed + Baked PBR + 3-Mood Lighting):** **`Z01_GreatHall_Courtyards`** (Great Hall, twin spires, 6 flying buttresses, flèche, formal terraced cloister gardens, hollow SW round turret, lion-shield bastion, wisteria gateway, adjacent machicolated keep facade). Outer zones remain clean greybox until `Z01` passes Gate verification.
3. **Subsequent Milestones (Evolving Project):**
   - Milestone #2: `Z02_SunkenLawn_CragAscent` (Sunken lawn, grand staircase, crag retaining arcade, watch pavilion, hillside gatehouse & drum bastion, cliffside trees).
   - Milestone #3: `Z03_TwinTowers_BellTower_Skyline` (Round Grand Tower, Skybridge Arch, Octagonal Astronomy Tower, Clock/Bell Tower, Arched Gallery).
   - Milestone #4: `Z04_CurvedRotunda_NorthWing` (Curved multi-story library drum & skylit corridor).
   - Milestone #5: `Z05_NightCitadel_Keep` (Conical Citadel Keep, Rose-Window Hall, Domed Chapter House).
   - Milestone #6: `Z06_EastWings_Perimeter` + **Walkable Interiors** snapping into the pre-reserved `interior_sockets`.
