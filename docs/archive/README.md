# December 2026 review archive

These pages preserve measurements, decisions and older review images. Use [current state](../current_state.md) for the accepted assembly and [the lake plan](../lake_study.md) for the next task.

| Question | Record |
| --- | --- |
| What did the public viewers show? | [December gallery](gallery.md) |
| How were the Hall, lawn and courtyards measured? | [Campus review and Hall approvals](campus_review.md), [plate measurements](../../specs/phase1/README.md) |
| Which rear cameras and generators own each feature? | [Rear study](rear_study.md) |
| Which rear changes were approved and promoted? | [Checklist and greybox register](rear_checklist.md#greybox-sync) |
| What evidence led to the decisions? | [Feature studies and original audit](rear_priorities.md), [finish review](finish_review.md) |
| Which checks and rollback scenes belong to each revision? | [December verification](december_verification.md) |

For active procedures use [reference registration](../visual_study.md), [refinement](../refinement.md) and [workflows](../workflows.md). Archived instructions and old priorities describe their original revision.

## Pre-lake maintenance

Four approved trial scenes were removed under plan `5d43434889fb9f91` (2,360,272,425 logical bytes). The [cleanup register](../../src/verify/rear_clean.py) pins both trial and retained hashes. W6–W8 and H5–H12 retain their final assemblies, masonry and slate their accepted candidates. No frozen baselines, review evidence or generators were removed.

The source audit traced 117 Python files from Make targets, including tests and dynamically loaded layers. Six package initializers and two standalone Blender tools complete the Python inventory. The [flythrough](../../src/greybox/render_flythrough.py) and [garden inspections](../../src/verify/garden_views.py) remain available for separate review. The visibility code compiles the [C rasteriser](../../src/verify/visible_faces.c). Local audit reports live under ignored `build/lake/planning/`.
