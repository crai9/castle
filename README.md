# Gothic Hilltop Castle

A modular, 1:1 human-scale Gothic hilltop castle campus for **Unreal Engine 5**, built deterministically in **Blender 5.2.1 LTS** (`bpy`) from two daylight concept paintings (`reference/above.png` and `reference/below.png`). The unbroken walkable route starts on the sunken lawn (`Z = 0.0 m`), climbs the grand staircase, blind-arched retaining arcade, crag watch pavilion, and fortified hillside gatehouse, and arrives at the Great Hall’s west doors (`Z = 64.0 m`).

![Cycles golden-hour greybox render of the Great Hall, twin westwork spires, flying buttresses, and courtyard stairs](renders/phase1/ref_above_greybox.png)

## Reference Plates vs. Current Cycles Renders

Both views are rendered from frozen photogrammetric cameras using **Cycles (Apple Metal GPU, `AgX`)** under calibrated golden-hour (`LIGHT_GOLDEN_HOUR`) and overcast (`LIGHT_OVERCAST_DAY`) daylight rigs.

### Aerial View (`Z01_GreatHall_Courtyards` — Golden Hour)

| Aerial reference painting | Current Blender Cycles render |
| --- | --- |
| ![Golden-hour aerial painting of the Great Hall and courtyards](reference/above.png) | ![Golden-hour Cycles greybox render from CAM_REF_ABOVE](renders/phase1/ref_above_greybox.png) |

### Lower Approach & Skyline (`Z02_SunkenLawn_CragAscent` & `Z03_GrandTowers_EastSkyline` — Overcast Day)

| Lower reference painting | Current Blender Cycles render |
| --- | --- |
| ![Overcast painting from the sunken lawn looking up the wooded ascent and castle skyline](reference/below.png) | ![Overcast Cycles greybox render from CAM_REF_BELOW with grounded hillside trees and open skybridge](renders/phase1/ref_below_greybox.png) |

## Project Progress

| Phase | Milestone | Status | Summary |
| --- | --- | --- | --- |
| **Phase 0** | Environment Probe & Masterplan *(Gate 1)* | **Complete (Plan Stale)** | Probed Blender 5.2.1 Metal GPU & UE5 exporters; anchored 1:1 scale from 24 `1.75 m` figures; locked 32 structures across 3 zones (`Z01`–`Z03`), 9 interior sockets, 15 walkthrough waypoints, and 2 frozen cameras. **Note:** `renders/phase0_plan.png` and `docs/reference_reconciliation.md` are stale/non-authoritative during active Phase 1 edits and should not be relied upon currently; treat `build/castle_greybox.blend` and the Phase 1 orthos as the source of truth. |
| **Phase 1** | Playable Greybox & Reference Match *(Gate 2)* | **In Progress** | **4/4 automated audit gates pass** (`135` meshes, `146,982` tris, `0` mesh/scale/normal errors, `668` walkthrough capsule samples & 3 stairs passing, `9/9` interior sockets & `7` reserved volumes). Visual sign-off open. |
| **Phase 2** | Modular Architectural Kit (`Z01` Hero #1) *(Gate 3)* | Pending Gate 2 | Grid-snapping modular libraries (`LOD0`–`LOD2`), UVs at `10.24 px/cm`, and `UCX_` collision hulls for `Z01`. |
| **Phase 3** | Baked UE5 PBR Trim Sheets & Lighting *(Gate 4)* | Pending | Procedural limestone, slate, carved trim, and foliage baked to tileable PBR/ORM/DirectX normal maps with calibrated LookDev. |
| **Phase 4** | Automated UE5 Export & Round-Trip QA *(Gate 5)* | Pending | Export to glTF 2.0, FBX (`UCX_`), and USD with automated re-import verification. |
| **Phase 5** | Outer Zones (`Z02`, `Z03`) & Walkable Interiors | Pending | Detail `Z02`/`Z03` and snap full interiors into the 9 verified `interior_sockets` and `Interior_Volumes`. |

### Recent Phase 1 Refinements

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
