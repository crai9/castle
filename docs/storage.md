# Keep the working study small and recoverable

Run `make sessions`, `make disk` and `make refs` in the assigned checkout. Use [offline health checks](health.md) before a new batch. Keep private scenes, local originals, research workspaces, machine settings and rendered evidence under the existing ignore rules. The only versioned Blender file is the promoted greybox.

See [Studio storage](http://127.0.0.1:8765/#storage) for live free space and the most recent inventory. Keep [shared geometry](incremental.md) and its parents together. Use [historical scene archives](scene_archives.md) for eligible old trials. A successful restore provides evidence for a separate retention decision.

## Forecast a batch

`make disk` reports free space and the active or waiting jobs in the primary checkout. Supply bytes for a custom job. For example, a 1.5 GB scene, a 2 GB array and a 600 MB result can be checked with this command.

```sh
make disk COPY_BYTES=1500000000 ARRAY_BYTES=2000000000 DOWNLOAD_BYTES=600000000
```

The forecast also accepts `FRAME_BYTES` and `ARCHIVE_BYTES`. The host estimates the simultaneous cost of crops, buffers, plates and downloads. The estimate is conservative for shared scene copies. Memory use, other processes and filesystem snapshots can affect actual free space.

- `CASTLE_WARN_GB` defaults to 60. `CASTLE_RESERVE_GB` defaults to 30. Forecasts use decimal GB. A proposed write with outstanding reservations of at least 250 MB in total must leave the reserve. A forecast below zero blocks even a small new write.
- Refinement preparation, candidate builds, review jobs and new worktrees check space before large writes. The dispatcher rechecks admission and recovery, excluding the current job's own reservation. A deferred download remains eligible for retrieval. Look up the job before retrying. Custom scripts should use `src.storage.preflight` before writing large outputs.
- Use `src.storage.freeze` for an independent model snapshot. On APFS it uses copy-on-write when available. It verifies source and copy hashes, rejects an existing destination, and falls back to a separate copy on unsupported filesystems. Never edit a frozen file. Never hard-link a live generator input to an editable scene.

## Find the users of a file

```sh
make inventory
make consumers FILE=build/lake/recon4/Z/candidate.blend
make check-receipt RECEIPT=build/refinements/example/provenance/build-<digest>.json
```

Replace the example receipt path with an actual file. `make inventory` replaces only the derived `build/consumers.json` index. `make consumers` scans live records again and follows products to downstream consumers. It can trace a missing file. The scan covers the current checkout's build receipts, local viewer paths, Studio comparison frames and checks, camera metadata, freeze records, queue records and archive manifests. It skips independent investigation folders, maintenance snapshots and libraries. Other checkouts and dynamically computed paths can have additional consumers. A lookup never authorises removal.

New refinement preparation, builds, diagnostics and staged job bundles have read-only, content-addressed JSON receipts in the corresponding local `provenance/` directory. The render worker receives only `bundle/`. Old reviews keep their existing receipts. Rechecking a historical build can legitimately report a changed generator. Compare the recorded version before interpreting that as a damaged output.

## Which files to keep

| Keep | Reason |
| --- | --- |
| Accepted assembly, clean rear input, rollback, promoted layout and review evidence | The [accepted state](current_state.md#accepted-geometry) and published checkpoints are independent of trials. |
| J, corrected Q, Z and Z2 in detail and layout, original photographs, numerical packets and calibration | These preserve the control, the repaired input, the competing sites and the ability to test the fit. |
| Linked review files, sibling JSON, their models and image directories | Each [camera review](linked_cameras.md) shares a model and refers to the photographs by relative path. Keep all dependencies together. |
| Portable Z and Z2 pairs, older camera receipts and verified archive | The [archive](packed_cameras.md) restores the original compressed bytes. Old HTML snapshots can require the original packed paths. |
| Generators, parameters, tests, terminology and research decisions | The [reconstruction sources](../studies/lake/reconstruction/README.md) permit numerical checks in a scratch directory. They do not replace the private model inputs. |
| Active job inputs, staged requests and results | Keep the exact scene and scripts until the review is complete and verified. |

Run `make clean` for a **dry run** listing disposable grids and preview files. It excludes Blender scenes, draft checks and the reference inventory marker. After approval of that exact list use `make clean CLEAN_APPLY=<plan-id>`. An environment variable alone cannot activate removal.

Use the [reviewed retention procedure](workflows.md#retain-rear-revisions) for scenes. `make rear-clean` covers registered rear copies and trials. Camera retirement has its own explicitly selected group. Never infer removal permission from a matching checksum or a large file size. A second copy on the same volume covers overwrite and recovery mistakes. It cannot protect against loss of the volume.
