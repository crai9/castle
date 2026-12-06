# Gothic Hilltop Castle

A human-scale Gothic castle for Unreal Engine 5, built from two concept paintings with deterministic Python scripts in Blender 5.2.1. The route starts on a sunken lawn, climbs the crag beneath a stone arcade, and ends at the Great Hall’s west doors.

![Blender greybox render of the Great Hall, with twin spires above its projecting west bay and the courtyard stairs to the right](renders/phase1/ref_above_greybox.png)

**Phase 1 is in progress.** The playable greybox contains 32 structures across three zones. All four automated checks pass, including clearance along the 15-waypoint route and through all nine openings reserved for future interiors. Visual approval is still pending for Gate 2. The north turret silhouette, garden edges and parts of the crag still differ from the paintings.

## From painting to greybox

The aerial painting guides the Great Hall and courtyards. The lower painting guides the ascent and eastern skyline. In the lower view, follow the stair from the lawn, then look for the patch of sky framed by the bridge between the two tallest towers.

| Lower reference painting | Current Blender render |
| --- | --- |
| ![Painted view from the sunken lawn toward the wooded ascent and castle skyline](reference/below.png) | ![Greybox from the lower reference camera showing the three stair flights and open skybridge](renders/phase1/ref_below_greybox.png) |

![South aisle roof and both tiers of windows projected over the aerial painting](renders/phase1/hall_section/aisle_after_edges.png)

The cyan edges show the low aisle roof and its two window tiers. The corrected buttress bay matches the painted opening width at all three measured heights. The independent bay is within 4 px in width, with individual crossings up to 13 px east of the painting.

[Aerial reference painting](reference/above.png) · [Eye-level walkthrough](renders/phase1/walkthrough_strip.png) · [Campus plan](renders/phase0_plan.png) · [Gate 2 review and rebuild instructions](docs/phase1_gate2.md)
