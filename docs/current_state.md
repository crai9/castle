# Castle · Current working state

20 December 2026. Update this handover after each owner-approved batch.

## Accepted scenes

- Combined rear and campus reference assembly: `build/h512/final/approach.blend` (SHA-256 prefix `d4b6a93030d7690a`).
- Rear rollback: `build/h14/final/approach.blend` (`ecc5e27861baf7df`).
- Rear H5–H12 review: `build/h512/index.html`. See [measurements and accepted differences](rear_priorities.md#high-range-study).
- Great Hall: `build/hall2/GreatHall.blend` and `build/study/hall_roses/castle_study.blend`. [West front and recessed windows](visual_study.md#great-hall-approved-study--19-december-2026) approved. Glass is 240 mm behind the wall face.
- Camera-equipped rear generator input: `build/study/rear/rear.blend`. Confirm it matches the accepted campus before rebuilding.
- Tracked layout: `build/castle_greybox.blend` (`0a918695540b0741`). Phase 1 Gate 2 awaits explicit approval. The published checkpoint still expects the previous layout (`556250bc6229`), so `make check` reports that known mismatch.

## Next work and outstanding issues

- Rear checklist: 36 of 63 approved. U1–U4, L1–L3, W1–W8, M1–M9 and H1–H12 are resolved for this study.
- Next candidate: T1–T6 terraces. See [targets and acceptance tests](rear_priorities.md#terraces). F1–F8 foreground, R1–R8 landscape and S1–S5 finishes remain open.
- Existing skyline discrepancy: five belfry pixels against the refreshed campus mask (plus the prior 38-pixel EastLanterns difference). Reconcile before publication. Preserve the existing zero-loss test.
- Keep deck pinch point is 1.56 m at parapet caps. Stepped rear-deck circulation still needs design.
- Greybox promotion pending for W6–W8, M1–M9, H1–H3, H5–H11. Great Hall west bay and tower stations, paired aisles, nave and lantern also await layout promotion. See [layout table](rear_checklist.md#greybox-sync).
- Latest reopened checks: 11 rear strips, 825 lawn-route samples, 1,850 bridge daylight pixels and four aerial crown masks. See `build/h512/checks.log`.

## Start a pass

- Read the relevant [checklist](rear_checklist.md), [priority section](rear_priorities.md), [original study review](visual_study.md) and [ownership table](rear_study.md).
- Use [the refinement command](refinement.md). Freeze the accepted assembly before changing source. Inspect the original reference and mark native-pixel targets. Keep the locked cameras, planting when practical, and a reverse/depth view.
- Rear A: `reference/rear-winter.png`, 6356 × 3256. Rear B checks depth. Original campus: `reference/above.png` and `reference/below.png`.
- One render process at a time. 2400 px / 12 samples for reviews, native borders / 16–32 samples for detail. 1280 px / 4 samples is composition only.
- Stop for visual feedback after matched comparisons and local geometry checks. Full publication, reproduction and layout promotion require separate owner approval.

Keep this file concise. Record detailed measurements, inferred forms and structural promotion status in the linked study notes.
