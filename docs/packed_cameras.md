# Exact packed camera archives

Use Python 3.11 or newer. Run from the checkout root. These examples assume the script lives in `src/verify/`. The camera receipts specify names and hashes. Each input must be a regular file with a standard Blender 5.3 seek table. The program reads original compressed frames and never decodes or recompresses them. It needs neither Blender nor a Zstandard installation.

## Self-contained backup of all 53 cameras

```sh
python3 src/verify/blend_pack.py measure --count 53
python3 src/verify/blend_pack.py pack --count 53 camera-backup
python3 src/verify/blend_pack.py verify camera-backup
python3 src/verify/blend_pack.py restore camera-backup recovered-cameras
```

Compare `manifest_sha256` from measure and pack and save it separately. To require that fingerprint during verification or restore, append `--expect` followed by the saved 64-digit hash. Only transfer a complete archive with all three files. Verify it again on the receiving disk. For one file add `--only build/lake/recon4/review/cameras/Z-candidate.blend` to the restore command.

## Smaller backup of 49 cameras using retained models

```sh
python3 src/verify/blend_pack.py measure --count 49 --use-models
python3 src/verify/blend_pack.py pack --count 49 --use-models camera-delta
python3 src/verify/blend_pack.py verify camera-delta
python3 src/verify/blend_pack.py restore camera-delta recovered-older-cameras
```

The 49-file selection leaves both Z and Z2 camera pairs separate. Omitting `--use-models` makes that selection self-contained. With `--use-models`, preserve **all** files listed in the manifest’s `sources` array with the same relative paths and original bytes. Verification and recovery need those files even when restoring a single camera. To choose a different model root supply `--root DIRECTORY` before the subcommand.

## Safeguards and limits

- Measure reads files only. Pack and restore each require a new directory in an existing parent. Neither overwrites or removes files. A failed write can leave an incomplete directory. Pick a new name for a subsequent run.
- The archive stores compressed frames in `frames.bin`. The ordered frame references, sizes, paths, permissions, nanosecond modification times and SHA-256 hashes live in `manifest.json`. Packing writes `manifest.sha256` last. Keep the separately recorded hash for independent verification.
- Verify checks the manifest, retained file hashes, unique frames and each complete reconstructed stream including the seek table. Restore runs that check first and reads back every written file. It checks the restored mode and modification time. Restore to a filesystem capable of representing both exactly, such as APFS.
- The archive covers camera Blender streams. Preserve receipts, source models, photos and project records separately. Restored files appear under the new destination at their recorded relative paths. The program never updates viewer links, verifies a Blender reopen or authorises removal.

Run `python3 src/verify/test_blend_pack.py` for small fixture tests.

## Local camera retirement

The December review uses a self-contained 53-file archive at `build/archives/camera-reviews-20261229/`. Its manifest SHA-256 is `a4415b8ee225bfab3ad0126c10094dd308b6856429ab013d316eba1d8cb998d3`. Keep the archive, its three files, and an independent copy of the recovery script. From the project root, choose a **new** recovery directory.

```sh
A=build/archives/camera-reviews-20261229
PIN=a4415b8ee225bfab3ad0126c10094dd308b6856429ab013d316eba1d8cb998d3
python3 src/verify/blend_pack.py verify "$A" --expect "$PIN"
python3 src/verify/blend_pack.py restore "$A" build/recovered-cameras --expect "$PIN" \
  --only build/lake/recon3/review/cameras/Lantern19-candidate.blend
```

The archive is under ignored local storage. Keep the four Z and Z2 portable files, linked rigs, receipts, models, images and viewers. The old R3 pre-label and version-ten HTML sources are frozen. Restore historical camera paths before replaying those pages.

Once the [live viewers](linked_cameras.md#existing-offline-comparisons) pass, stop Blender saves and builds. Use `make rear-clean REAR_GROUP=camera-packs` for a read-only comparison of the exact archived copies against current originals, retained models, linked proofs, photographs and viewer dependencies. This group is excluded from the default rear cleanup. Follow [the owner approval procedure](workflows.md#retain-rear-revisions). The explicit apply command adds `REAR_APPLY=<plan-id>` to the same group. A new selection requires new approval.
