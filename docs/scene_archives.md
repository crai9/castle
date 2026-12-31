# Historical scene archives

For old modelling trials, keep the original scenes and make an independent archive of their compressed Blender frames. The local tool only reads original paths. It has no pruning operation. Keep the [accepted assembly, layout and rollback](current_state.md#which-files-to-open), J, corrected Q, Z and Z2 in place. Follow the [separate camera procedure](packed_cameras.md) for portable camera rigs.

## Review storage

Run from the primary checkout with the host Python. No network, Blender or extra codec is needed.

```sh
make sessions
make disk
.venv/bin/python -B -m src.scene_archive inventory
```

The inventory refreshes two ignored files under `build/scene-archive/`. The review app reads `status.json`. Open `inventory.json` for exact scene paths, dependency records, counts of skipped aliases and per-file storage. A verification badge reports the previous full hash check, with its timestamp. Refreshing the inventory invalidates that badge if file identity, size, mtime or ctime changes. For a fresh byte check, run `verify`.

The scanner checks current state, session inputs, the older retention inventory if present, scene aliases, queue references, previous archives and [known consumers](storage.md#find-the-users-of-a-file). It counts regular Blender scenes and numbered backups under `build/`, excluding its own scratch and restored copies. Protected, referenced and unclassified files cannot be selected. **Reviewable** means eligible for a separate copy only. A candidate's own recipe labels its expected output. The recipe stays visible in the inventory. Other known consumers block the copy. Unknown computed paths, other checkouts and Blender-internal references can add further dependencies.

On APFS the inventory counts each inode once, adds the private blocks and estimates each clone group's shared portion once. The potential saving uses only the source files' private blocks minus the measured archive allocation. Refreshing the inventory rechecks sharing and suppresses that estimate if the sources have changed, are missing or sharing cannot be measured. Snapshots and other writes can affect free space. **While the originals stay in place this backup uses additional space.**

## Create a new batch

Choose explicit paths after inspection. New plans support seekable Blender Zstandard trial files named `candidate.blend` or `layout.blend` under `build/lake/<round>/<trial>/` with a historical record or a sibling recipe. An older uncompressed stream is left untouched. Use a fresh batch name for every plan. Replace the two example paths with actual reviewable files.

```sh
PY=.venv/bin/python
"$PY" -B -m src.scene_archive plan my-trial \
  build/lake/recon5/TrialA/candidate.blend build/lake/recon5/TrialA/layout.blend
```

Check `build/scene-archive/plans/my-trial.json` for the exact selection, source checksums, allocation and projected package size. Save the printed 64-digit `manifest_sha256` separately. Supply that digest as `PIN` in the next commands.

```sh
"$PY" -B -m src.scene_archive pack my-trial --expect "$PIN"
"$PY" -B -m src.scene_archive test-restore my-trial --expect "$PIN"
```

Packing repeats dependency and source checks, enforces the disk reserve and writes a fresh archive under `build/scene-archive/archives/`. It keeps one exact compressed copy of each distinct frame, then verifies every frame and the SHA-256 of each complete reconstruction. The hash includes the original seek table. A changed plan, altered source, unsupported stream or conflicting output stops the command. Interrupted writes can leave an incomplete folder. Use a fresh name for any subsequent attempt.

The restore test writes the selected files to disposable scratch space, checks the actual bytes, permissions and nanosecond modification times, then discards only those test outputs. The report in `build/scene-archive/proofs/` records which paths were successfully restored. The archive preserves file contents, mode and mtime. Keep original extended attributes, linked assets, external images, modelling recipes, numerical evidence and review pages separately. This process does not evaluate the model in Blender.

## Recover the local December pilot

The `r3-early-pairs` archive contains the nine early Court, Lantern and Shore designs, each with detail and layout. All 18 restored to scratch with matching bytes. Their 5,530,433,785 logical bytes occupy a 2,429,285,952-byte standalone package. All originals remain in place. The archive resides on the same Mac and cannot protect against a lost disk.

```sh
PY=.venv/bin/python
PIN=3fd63dc85878d353f42be2d3f17073c961bc3c38f27cc3dab33f6af39145b58c
"$PY" -B -m src.scene_archive verify r3-early-pairs --expect "$PIN"
"$PY" -B -m src.scene_archive restore r3-early-pairs recovered-court --expect "$PIN" \
  --only build/lake/recon3/Court/candidate.blend
```

Find the recovered path beneath `build/scene-archive/restores/recovered-court/`. Choose a new destination name each time. Omit `--only` for all scenes, or repeat it for multiple paths. The tool verifies the full archive before creating a recovery tree.

The standalone recovery set is `manifest.json`, `manifest.sha256` and `frames.bin` together, the separately saved digest and the [standard-library recovery script](../src/verify/blend_pack.py). The script can verify the package using a nonexistent source root. If the project is unavailable, use the saved script and a fresh destination, after checking available disk space manually.

```sh
A=build/scene-archive/archives/r3-early-pairs
"$PY" -B src/verify/blend_pack.py --root absent verify "$A" --expect "$PIN"
"$PY" -B src/verify/blend_pack.py --root absent restore "$A" recovered-trials --expect "$PIN"
```

Any future retirement must follow the [review and exact-list approval procedure](workflows.md#retain-rear-revisions). A passing verification or a potential storage saving gives no permission to move or delete originals.
