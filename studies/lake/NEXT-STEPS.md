# Castle next steps — L3f proposal and RTX 4090 handoff

Historical study notes · [Decision index](README.md) · Links into `build/` open the local study.

**Resume from [L3d J](L3d-turrets-decision.md).** The owner [kept J after L3e](L3e-western-drum-decision.md). J retains [T](L3c-hillside-decision.md) for the split hillside and lookout and [E2](L3b-arena-decision.md) for the arena. L2e W remains provisional. The [proposed L3f prompt](L3f-lawn-silhouette-prompt.md) is ready for a fresh conversation. Sections 1 and 4 are historical. The separate PC handoff below does not change the [current render workflow](../../docs/render_worker.md#lake-pairs).

## 1. Western slope review history · T selected

The western ascent comparison (`../../build/lake/l3c/index.html`) shows T's separate terraces and L's six stepped bays over the crag. Both designs lose 3,127 lawn sky pixels relative to E2, all below row 190. The owner retained the 24 m break in T and subsequently approved J for the lower turrets. The arena approach remains open.

| Role | Working file |
| --- | --- |
| Visually approved arena on provisional W landscape | E2 (`../../build/lake/l3b/E2/candidate.blend`) |
| Visually approved hillside | T (`../../build/lake/l3c/T/candidate.blend`) |
| Visually approved lower turrets and current lake baseline | J (`../../build/lake/l3d/J/candidate.blend`) |
| Alternative, saved last | L (`../../build/lake/l3c/L/candidate.blend`) |
| Accepted castle and promoted layout | Assembly (`../../build/greybox_zfight/rear_candidate/approach.blend`) and [greybox](../../build/castle_greybox.blend) |

See [current state](../../docs/current_state.md) and the [L3c notes](l3c/README.md). J already includes the hillside, arena and provisional landscape. Never merge these scenes.

## 2. Use the 4090 PC without losing the Mac project

**For visual review only**, copy the entire `build/lake/l3c` folder (about 3.1 GB) to the PC and open `index.html`. It contains its own E2, W, T and L scene copies, images and viewer. The earlier studies and job board links require the surrounding project folders. Open a working copy of the chosen scene in Blender 5.3.1. Leave the originals untouched.

**For development**, keep the Mac as the primary writer until these checks pass.

- [ ] Check available space, active claims and both queues. Freeze a copy while no saves or submissions are running. Retain the Mac checkout as rollback.
- [ ] Prepare a separate Windows checkout at the same Git revision. Transfer the working tree changes, untracked source, references, specifications and local studies, including ignored build inputs, accepted files, rollbacks and review evidence. A Git clone alone omits the latest studies. Keep the directory structure, including `build/lake-reviews`. Recreate the Python environment from [requirements](../../requirements.txt). Leave Mac worktree metadata, live locks, queue state, virtual environment and credentials on the Mac.
- [ ] Verify the L3c manifest (`../../build/lake/l3c/measure/artifacts.json`), L3b manifest (`../../build/lake/l3b/measure/artifacts.json`) and [accepted input pins](../../specs/study/session_inputs.json). Resolve any missing or changed input before rebuilding. Test both viewers and open a scene copy without saving over it.

This read-only PowerShell check covers the eight L3c Blender files. Run from the PC project root.

```powershell
$study = 'build/lake/l3c'
$manifest = Get-Content -Raw "$study/measure/artifacts.json" | ConvertFrom-Json
foreach ($design in 'W', 'E2', 'T', 'L') {
    foreach ($file in 'candidate.blend', 'layout.blend') {
        $key = "$design/$file"
        $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath "$study/$key").Hash
        if ($actual -ne $manifest.$key) { throw "Check failed for $key" }
        Write-Output "Verified $key"
    }
}
```

## 3. Validate Windows rendering before switching the primary checkout

- [ ] Identify whether the 4090 is a separate PC or a replacement for the commissioned 4080. Confirm Blender reports exactly one enabled RTX 4090 OptiX GPU. Stop on any device or identity mismatch. Keep the existing 4080 configuration intact until the intended machine is verified.
- [ ] In a dedicated tooling batch, make the expected device specific to the chosen worker. Update both [worker validation](../../src/refinement/render_worker.py) and [receipt validation](../../src/refinement/remote.py). Test that the wrong GPU, CPU fallback and mismatched receipts still fail. Keep one Blender process per machine and `WORKERS=1`.
- [ ] If Windows will run the whole project, port Mac paths, Unix file locks, shell launchers, the native visibility library and Metal-only diagnostic checks. Start with [queue](../../src/blender_queue.py), [routing](../../src/refinement/routing.py), [sessions](../../src/sessions.py) and [the L3c diagnostics](l3c/code/inspect3.py). Keep the frozen study scripts intact. A Windows render worker alone does not provide these host functions.
- [ ] Run the project tests, reference intake and `make check` or their Windows equivalents. Report the known publication checkpoint drift separately. Preserve the checkpoints. Validate one private matched comparison on the new device, including scene hashes, camera poses, crop, render settings and receipt. Use a separate cache for the 4090. No duplicate submissions.
- [ ] Choose one primary writer after validation. If the native workflow is incomplete, continue modelling on the Mac and use the existing verified render workflow.

## 4. Original L3d brief · J selected

Start a fresh lake session after visual feedback. Freeze E2 and the owner-selected comparison under a new ignored `build/lake/l3d/` directory. Keep the arena, W terrain, water, planting controls, approved buildings and both L0 poses fixed.

1. **Test S01 and S02 first.** Sweep position, elevation and radius separately. Current low tip errors are 277 and 225 px left, 176 and 159 px high. Preserve the higher overlap and measure exposed shafts, eave widths and first-hit objects. Reject hidden tips. Leave S07 fixed as a control.
2. **Check competing identities.** Use field views 36 and 37 independently. In 37, S07's eave misses by 386 px left and 103 px high. Test whether the field tower is distinct before adding a mass or moving the arena.
3. **Isolate the lawn change.** Compare S07 alone and the S09–11 return alone in solids. Identify which height or endpoint changes recover sky without hiding the lake features. Keep the upper drum, lookout link and wall gaps provisional.
4. **Stop at a matched comparison.** Show the original, E2, selected study and best revision in both lake views, a field view, reverse section and lawn overlay. Recheck 825 lawn samples, 16 wet arches, 4,400 water samples, 12,674 arena probes, 236/240 clear seat rays and unchanged water masks. If no placement improves both eyes, document the trade-off and leave the question open.

## 5. Later decisions

- [ ] Study access separately. The north landing ends 13.3 m above ground. The lookout is 113.45 m away in plan and 9.2 m higher, almost opposite the landing direction. Keep the socket open until a supported route passes capsule checks. Preserve the independent gallery.
- [ ] Continue the remaining [L3 architecture, L4 landscape and L5 lighting studies](../../docs/lake_study.md) in approved batches.
- [ ] Reconcile approved structural changes with the greybox only after explicit promotion approval. Gate 2, full verification, publication, reproduction and UE5 production remain separate owner decisions.
