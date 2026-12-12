# Gothic Hilltop Castle

A 1:1 Gothic castle campus for **Unreal Engine 5**, generated in Python with **Blender 5.3.1**. The player route climbs 64 metres from the sunken lawn to the Great Hall, then continues through the formal gardens.

![Cycles study from the locked aerial camera](renders/study/above.jpg)

[Compare the paintings, greybox and study locally](renders/study/index.html) · [Review and rebuild](docs/visual_study.md) · [Measurements](renders/study/metrics.json)

## Phase 1 visual study · 12 December 2026

Open `renders/study/index.html` in a browser from this checkout. Drag the divider, switch to **Greybox**, or select **Structure** for the visible architectural edges. Eight additional views cover the walk, entrance, tracery and skyline.

The [derived Blender scene](build/study/campus/castle_study.blend) combines seven independent layers on a copy of the saved campus. The [greybox](build/castle_greybox.blend) remains the layout authority. **Gate 2 is awaiting visual review.** The study includes an open west entrance, a measured correction to the west meadow, weathered stone, slate, planted terraces and improved architectural detail across all three zones. Its shaders and foliage are for Blender review. The production kit and Unreal export are pending.

| From the lawn | Through the new west entrance |
| --- | --- |
| ![Approach from the lower reference camera](renders/study/below.jpg) | ![View from the west plaza into the empty Hall shell](renders/study/entry.jpg) |

For new PNGs under `reference/`, start with `build/qa-python src/study/references.py`. The [parallel workflow](docs/visual_study.md#work-in-parallel-on-the-next-references) assigns the affected layers, builds isolated previews and tests the merged scene.

## Reference plates and baseline greybox

Both reference views use frozen cameras, Cycles, Apple Metal and AgX. The aerial painting controls the Hall and courtyards. The lawn painting controls the ascent and skyline.

### Aerial View (`Z01_GreatHall_Courtyards` — Golden Hour)

| Aerial reference painting | Baseline greybox render |
| --- | --- |
| ![Golden-hour aerial painting of the Great Hall and courtyards](reference/above.png) | ![Golden-hour Cycles greybox render from CAM_REF_ABOVE](renders/phase1/ref_above_greybox.png) |

### Lower Approach & Skyline (`Z02_SunkenLawn_CragAscent` & `Z03_GrandTowers_EastSkyline` — Overcast Day)

| Lower reference painting | Baseline greybox render |
| --- | --- |
| ![Overcast painting from the sunken lawn looking up the wooded ascent and castle skyline](reference/below.png) | ![Overcast Cycles greybox render from CAM_REF_BELOW with grounded hillside trees and open skybridge](renders/phase1/ref_below_greybox.png) |

## Project Progress

| Phase | Milestone | Status | Summary |
| --- | --- | --- | --- |
| **Phase 0** | Environment Probe & Masterplan *(Gate 1)* | **Complete (Plan Stale)** | Probed Blender 5.2.1 Metal GPU & UE5 exporters; anchored 1:1 scale from 24 `1.75 m` figures; locked 32 structures across 3 zones (`Z01`–`Z03`), 9 interior sockets, 15 walkthrough waypoints, and 2 frozen cameras. **Note:** `renders/phase0_plan.png` and `docs/reference_reconciliation.md` are stale/non-authoritative during active Phase 1 edits and should not be relied upon currently; treat `build/castle_greybox.blend` and the Phase 1 orthos as the source of truth. |
| **Phase 1** | Playable Greybox & Reference Match *(Gate 2)* | **In progress** | All four automated checks passed on the working greybox. The derived study also passed 825 route samples, three stairs, nine sockets and 45 additional samples crossing the west entrance. Visual sign-off is open. |
| **Phase 2** | Modular Architectural Kit (`Z01` Hero #1) *(Gate 3)* | Pending Gate 2 | Grid-snapping modular libraries (`LOD0`–`LOD2`), UVs at `10.24 px/cm`, and `UCX_` collision hulls for `Z01`. |
| **Phase 3** | Baked UE5 PBR Trim Sheets & Lighting *(Gate 4)* | Pending | Procedural limestone, slate, carved trim, and foliage baked to tileable PBR/ORM/DirectX normal maps with calibrated LookDev. |
| **Phase 4** | Automated UE5 Export & Round-Trip QA *(Gate 5)* | Pending | Export to glTF 2.0, FBX (`UCX_`), and USD with automated re-import verification. |
| **Phase 5** | Outer Zones (`Z02`, `Z03`) & Walkable Interiors | Pending | Detail `Z02`/`Z03` and snap full interiors into the 9 verified `interior_sockets` and `Interior_Volumes`. |

### Earlier greybox refinements

- **Great Hall Pass 2 detail pass (`above.png`):** Completed all 8 visual checklist items on `STR_GreatHall` (`9,696 → 14,950` tris) with zero regressions on `below.png` ([Pass 2 spec](specs/phase1/great_hall_pass2.json), [Pass 2 metrics](renders/phase1/great_hall_pass2/after/metrics_after.json)):
  - Replaced diagonal westwork shoulder wedges with slender stepped NW & SW corner turrets (two stacked open pointed-lancet stages + 5-spire clusters) and flat coped aisle cheeks.
  - Recounted and rebuilt the projecting west bay with **3** broad pointed lancets (thick stone piers, slim mullions, 2 transoms) plus a **4th** pointed lancet on its south return (`specs/masterplan.json` updated), and replaced the north cheek round oculi with a single slim pointed lancet while keeping the two stacked south oculi.
  - Added the flat bay parapet, 4 corner pinnacles, recessed lower slate hip roof, and 2+2 flanking blind arches underneath the 9-arch gallery.
  - Added continuous battlements along both nave roof edges (preserving the locked `Z = 86.95 m` ridge) and 3-merlon/bay battlements along the south aisle wall.
  - Replaced ground block bases and chamfered piers with compact-Y stepped square buttress piers running straight to `Z = 64.0 m`, tall 5-spire clustered pinnacles, and straight sloping flying buttress struts landing on stone nave wall ledges across all 8 south bays.
  - Added 4 corner base pinnacles around both twin west spires, two-centered pointed Gothic heads on all aisle windows, and the sunlit gabled arched porch beside the balustraded south cloister stairs.
- **Great Hall westwork, south aisle & flying buttresses (Pass 1):** Refined the projecting west bay, ridge lantern, belfry reveals, low aisle roof, two-tier window openings, and repeated transverse flyers ([Gate 2 Great Hall review](docs/phase1_gate2.md), [previous Great Hall checkpoint](docs/phase1_gate2_great_hall.md)).
- **North round turret:** Repositioned east between the west spires with reduced shaft radius and flared crenellated parapet ([turret checkpoint](docs/phase1_gate2_turret.md)).
- **Lower-plate hillside woodland (`below.png`):** Replaced uncalibrated random scatter with deterministic, surface-grounded meshes for all **24 distinguishable trees (`T01`–`T24`)** and **5 inseparable wooded clusters (`C01`–`C05`)** — `22/24` trees and `2/5` clusters match within plate uncertainty with `0` changed pixels in `CAM_REF_ABOVE` ([tree metrics](renders/phase1/below_trees/metrics_after.json)).
- **Remaining before Gate 2 sign-off:** North turret crest/roof contact, formal garden paving edge, crag rock boundaries, and remaining lower-plate west-meadow/cluster offsets (`T01`/`T02` flat west meadow elevation, `C01`/`C04`/`C05` local contour steps).

![Reference vs. before vs. after Great Hall Pass 2 greybox render comparison](renders/phase1/great_hall_pass2/compare/00_overview_before_after_render.png)

![Reference vs. before vs. after Great Hall Pass 2 visible-edge overlay on reference/above.png](renders/phase1/great_hall_pass2/compare/00_overview_before_after_edges.png)

![Before-and-after visible-edge overlay of lower-plate hillside trees](renders/phase1/below_trees/overlay_before_after.png)

## Quick Links

[Blender greybox scene (`build/castle_greybox.blend`)](build/castle_greybox.blend) · [30s campus flythrough (`MP4`)](renders/phase1/castle_flythrough_30s.mp4) · [Great Hall Pass 2 before/after edges](renders/phase1/great_hall_pass2/compare/00_overview_before_after_edges.png) · [Great Hall Pass 2 metrics](renders/phase1/great_hall_pass2/after/metrics_after.json) · [Eye-level walkthrough strip](renders/phase1/walkthrough_strip.png) · [Top-down ortho](renders/phase1/ortho_top.png) · [South elevation ortho](renders/phase1/ortho_south.png) · [Campus plan (stale schematic — do not rely upon)](renders/phase0_plan.png) · [Phase 1 audit report](renders/phase1/audit_report.json) · [Gate 2 review & rebuild instructions](docs/phase1_gate2.md)
