# Plate measurements

These are measurements from the paintings and previous fitting passes. Use native pixels from the top left. Check a pick against its original image before reusing it. Historical commit IDs, guessed depths and earlier world coordinates describe how a measurement was obtained. Read current placement from [the saved campus](../../build/castle_greybox.blend).

| Evidence | Use |
| --- | --- |
| [Plate traces](plate_traces.json) and [landmarks](landmarks.json) | Structure ownership, visible edges, independent check points and uncertainty bands on both plates |
| [Great Hall](great_hall.json), [aisle and pier sections](hall_section.json), [east check](hall_section_east_check.json), [turret](north_turret.json) | Native Hall edges, occlusion and control features |
| [Garden registration](garden_pass.json) and [paired garden traces](garden_v2_targets.json) | Coordinates and uncertainty of the enlarged aerial crop, hedge, paths, parapets and beds |
| [Tree inventory](below_trees.json) | Native roots and crown envelopes. The study audit uses this file for the meadow anchors. |

[Reference routes](../study/references.json) own image fingerprints, crop transforms and layer assignments. The garden fit has 1.41 px local drift at the 95th percentile. Recheck the fit if either image changes.
