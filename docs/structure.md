# Working structural pair · 31 December

The owner authorised a local correction of the working pair. Visual acceptance, Phase 1 Gate 2, publication and Unreal integration remain open.

[Compare the previous and corrected campus in Castle Studio](http://127.0.0.1:8765/#board?file=build/comparisons/common-z.review.json). The second view shows a north-up plan with the entire lake in the inset. The other views cover the opening overview, the arena, both lake heights and the winter skyline. Reopen the file from disk to pick up the saved viewport.

| Role | Local file | SHA-256 prefix |
| --- | --- | --- |
| Installed greybox | `build/castle_greybox.blend` | `086248879685ec36` |
| Working detail | `build/structure/pairs/1ffbac5ba1a9f97e/candidate.blend` | `d972b045ef9cd985` |
| Previous greybox | `build/structure/pairs/15fc6863ee9b3871/castle_greybox.blend` | `a108a8b2248a7033` |
| Previous detail | `build/structure/pairs/15fc6863ee9b3871/candidate.blend` | `32ab6adf5d55137d` |
| Accepted visual baseline | `build/greybox_zfight/rear_candidate/approach.blend` | `97437106af3e85d5` |

## What changed

The previous pair agreed internally because both builds used J's oval with a small rectangular basin and the older valley. The new pair replays the corrected Q profiles and the common R4 changes. Each file stands alone. The builder checks the shared result against the two frozen original inventories, Blender exports and camera records.

| Survey | Previous | Common Z and Z2 |
| --- | ---: | ---: |
| Arena centre X, Y in metres | −163.00, 104.00 | −71.44, 247.58 |
| Turf elevation | 16.10 m | 21.54 m |
| Pitch axes | 74 × 34 m | 111 × 51 m |
| Long axis east of south | 18° | 1.708° |
| Water surface triangles | 2 | 4,992 |
| Visible water in the plotted 540 m square | 1,832 m² | 82,046 m² |

The lake runs from Y −565 to 11,815 m at Z −0.18 m. This is the mesh extent. The measured channel is a shorter path through it. Both models retain the full valley, campus cliff, stone beds, quay, six goalposts, raised hillside stand and waterfront arches. The layout uses the detailed water shader so it stays blue in Cycles. Its solid viewport keeps the original blue swatch. The loose bedding mesh now belongs to the lake collection.

The common model preserves the Ivy Turret, curved gallery, North Tower, recessed Chimney Range, shared Clock Tower and its stair reserve. Both High Lantern placements, their attached roofs, and the winter-only saddle and transfer pieces stay out. The old object names `STR_RearHighLantern` and `P3_HighLantern` now denote the shared low gallery landing. The actual tower is `R4_HighLantern`. The Garden Arcade keeps its underlying drum. Only Z2 has the optional window and belt experiment. No forward Watch Tower is included.

Keep `build/lake/recon4/Z/` (winter) and `build/lake/recon4/Z2/` (east), their camera studies, corrected Q, J and the L0 surveys untouched. Both placement decisions remain available in [Studio](http://127.0.0.1:8765/#review).

## Make one structural edit

1. From the primary checkout, follow the [pass setup](workflows.md#start-a-modelling-pass). The private study files and host environment are required. Use [shared dimensions](../src/structure/plan.py) for support sizes and paired movements. List attached finishes with their owner. Add shared solids through [packet.geometry](../src/structure/packet.py) with role `both`. A generator emits one mesh payload for both representations. Use `decor=True` for finishes and preserve documented proxy exceptions such as the layout-only portal jambs.
2. Use [incremental geometry](incremental.md) and a named [score run](visual_scoring.md) to test hypotheses. The neutral parent is `CommonZ` with digest prefix `fe8dc994c46c8e2b`. The compiler can recover it from the two frozen edit packets. Later changes form a child. Do not reapply the provisional western basin or old terrain cuts.
3. Run `make structure`. This prepares both profiles, opens each of its own source files, replays the common edits, then stages and reopens two standalone files. It saves the pair, numerical exports, inventories, guards and build receipt together under a source fingerprint. An unchanged build rechecks the existing pair. Changes to only a legacy generator halt for reconciliation. A staged pair never installs itself.
4. Compare both sides and the affected references in Studio. For an intentional placement change, independently review and revise any spatial controls it supersedes. Keep prior evidence and wait for an explicit promotion decision. After approval, update the working layout, [release](../specs/study/structure_release.json), [worktree pins](../specs/study/session_inputs.json) and current state together. Run `make check-structure` on the installed pair. Campus layer previews are a separate workflow. Use the working detail above for structural comparisons.

## Verification and open issues

- `make check-structure` checks both Blender hashes, the two original studies, mesh and camera inventories, transforms, material slots, UVs, light placement, visibility and world triangles. It recomputes geometry controls from the saved exports. The installed layout reproduced all 790 meshes. The two representations agree on 698 identical source objects. All 5 layout and 13 detail camera locks survived.
- Both files passed the 825-point walk, three main stairs, nine sockets, seven reserves, 11 rear routes, 33 additional passages, four additional stair flights, garden and gallery sweeps, 27 foundation groups and 22,344 arena floor probes. The 4,400 samples under 16 arches found at least 4.54 m of water. The 402-point route clears 21.63 m horizontally at a 2 m draft against an 18 m requirement. Legacy eastern window probes miss the moved tower. Both probes hit glass at the measured R4 offset. Both results are retained.
- The detail mesh audit stays open with 12 foliage scale records, four open-edge meshes and one inverted chimney flashing island. The check compares the complete inherited findings and fails on drift. The greybox mesh audit passed. A second recast found no duplicate shells or new contact or reserve changes. The former J outshot is absent in both R4 detailed sources.
- `build/visual-score/runs/promotion-difference/latest.json` compares 30 camera controls. The corrected detail hits 34 of 38 arena landmarks across 34, 36 and 37. It finds 65 of 65 Low and 76 of 82 Higher shoreline samples, with respective mean errors of 59.8 and 67.8 native pixels. Both original studies share those residual errors.
- **Review winter next.** The Clock Tower tip error increased from 7.1 to 322.7 px in the fitted winter view. The central outline improved from 612.0 to 192.9 px mean error. Reconcile the clock across winter, lake and autumn before moving its mass or stair reserve. Check the triangular inlet below the gallery and the hard edge of the mountain backdrop. Maintain both High Lantern options.
- `make check-walk`, `make check-r4` and `make check-reconstruction PRIVATE_ROOT=.` passed. The latter reproduced 420 projection controls across 28 cameras. A repeat `make structure` rechecked and reused the installed pair. `make check-studies check-viewers` passed, including the offline controls for both comparison viewers.
- `make check` reaches the older publication checkpoint and stops. `make check-checkpoints` reports both campus and rear drift. Keep the published files and seven QA images until separately authorised.

## Rollback

The verified snapshot is `build/promotion/20261231-common/rollback-a108a8b2248a7033/manifest.json`. It covers the previous installed layout, code, pins, documents, original studies and protected evidence. Large retained originals are hashed in place. Keep the previous pair directory intact. For rollback verify the relevant hashes, restore the old layout, generators and pins together, and preserve intervening unrelated changes. The earlier snapshot at `build/promotion/rollback-357b7a660913caed/` remains available.
