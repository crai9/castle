# Linked camera reviews

A review file links one unmodified model and shares each external photograph among its views. Keep its sibling JSON, the exact model and the images together in the same relative layout. The JSON records Blender-relative paths, byte counts, SHA-256 values, camera identities, projection checks and the original scene selection.

## New review

From the project root use the normal Blender queue. This example takes the registered inspection views from the reference manifest, with their own native pixel grids and 35% overlays.

```sh
WORKERS=1 .venv/bin/python -m src.blender_queue -b --factory-startup --python-exit-code 1 \
  -P src/verify/linked_cameras.py -- build \
  --source build/lake/l3d/J/candidate.blend --output build/reference-cameras/J-linked.blend
```

Set `--images DIR` to use a frozen folder of verified originals. The default is `reference/`. To supply a private pose deck, repeat `--deck FILE` for disjoint sets and optionally select `--first KEY`. Each entry provides a unique scene name and camera ID, a 36 mm horizontal gate by default, location, camera-to-world rotation, lens, shifts, native dimensions, source basename, SHA-256, overlay flag and independent pixel/world checks. The host validates those checks before opening Blender.

## Packed private reviews

Pass the receipt for each R3 or R4 packed rig, its matching blend file or its directory. The host plan reads files without loading Blender. Use the same arguments for the queued migration.

```sh
.venv/bin/python -m src.verify.linked_cameras plan build/lake/recon3/review/cameras \
  --output-dir build/lake/recon3/review/linked
WORKERS=1 .venv/bin/python -m src.blender_queue -b --factory-startup --python-exit-code 1 \
  -P src/verify/linked_cameras.py -- migrate build/lake/recon3/review/cameras \
  --output-dir build/lake/recon3/review/linked
```

The migration reads the exact model named by the signed file hash, checks every packed background, retains the camera objects and reproduces each scene on the shared model. It preserves the starting view, source scene and cameras, names, lens settings, tags, original overlays and views without a photograph. A JSON receipt is written only after the saved file passes reopening. An identical pair is reverified before skipping. A changed or partial pair stops the run. Use a fresh output directory for a different version.

## Verification and relocation

```sh
.venv/bin/python -m src.verify.linked_cameras check build/lake/recon3/review/linked
WORKERS=1 .venv/bin/python -m src.blender_queue -b --factory-startup --python-exit-code 1 \
  -P src/verify/linked_cameras.py -- verify build/lake/recon3/review/linked
```

`check` validates live dependencies, hashes and stored test grids. `verify` also reopens each linked file, checks object sharing, model camera locks, startup scene, local cameras, active viewport, images and native projections. Maximum projection error must be under 0.01 native pixels. Matrix entries must agree within 0.000001. Verification is independent of archived packed inputs and pose decks. Keep the receipts for provenance. Update viewer links and check them before any approved archive change.

## Existing offline comparisons

The R3 and R4 comparison tools read their scene lists from the pages themselves. Work on the primary private study, preserve both current pages before changing them and leave frozen HTML inputs untouched. The host checks the model, ordered views, camera names, matrices, images and every live local link. The optional Node test exercises image selection, URL history and notes against the embedded JavaScript with file URLs.

```sh
.venv/bin/python -m src.verify.viewer_links plan --require-linked --exercise-js
.venv/bin/python -m src.verify.viewer_links apply --require-linked --exercise-js
make check-viewers
```

Only the explicit apply command updates the live R3 index and R4 comparison. Keep the original JSON receipts in `review/cameras/`. A regenerated historical page can reintroduce obsolete rig targets. Repeat the checks before using that export. Keep the J camera histories distinct and use the corrected Q clearance model. Never overwrite the frozen R3 pre-label source with a migrated page.

Use `make reference-cameras` for routine inspection, or `make reference-cameras-portable` for an intentional self-contained export. A [packed archive](packed_cameras.md) can retain older portable files while the daily viewers use linked cameras.
