# Lake reconstruction · Q, Z and Z2

Run `make check-reconstruction` from the repository root with [the study dependencies](../../../docs/health.md). It installs the archive into a temporary directory, checks the current host sources and replays both studies. Add `PRIVATE_ROOT=.` to check the local Q geometry and planting inputs. The [earlier host runner](upstream/run.py.txt) is retained byte for byte. The December runner added storage checks and receipts. Its fingerprint and the older fingerprint stay frozen in `requirements.json`, which also backs the private geometry receipts. [Studio host pins](studio-host.json) record the new comparison writer, the two changed host files and their exact predecessors at `3c25ea7`. The Studio check verifies every inherited dependency and rejects an incorrect predecessor. Never install the earlier file over the active runner.

This is the source record of the December 2026 placement study. **Start from J for the approved lake study baseline.** Q is a corrected experiment built from J. Z and Z2 each start from corrected Q. They test different positions of one High Lantern. Gate 2, the approved buildings, the promoted layout and the lawn route retain their existing status.

[Decisions and names](DECISIONS.md) · [Building keys](landmarks.json) · [Model measurements](measurements.json) · [Source mapping](mapping.json) · [Local prerequisites](requirements.json)

## Run the small checks

Use a fresh checkout of this repository, with CPython 3.12 and the packages in the root `requirements-study.lock`. The installer and its seven unit tests use only the standard library. The numerical checks also import the existing castle modules under `src/`. They need no Blender, media or private meshes.

From the checkout root, preview the exact destination list first.

```sh
export STUDY=studies/lake/reconstruction
export PYTHONDONTWRITEBYTECODE=1
.venv/bin/python "$STUDY/test_restore.py"
.venv/bin/python "$STUDY/restore.py" verify
.venv/bin/python "$STUDY/restore.py" plan .
.venv/bin/python "$STUDY/restore.py" install .
.venv/bin/python "$STUDY/check_study.py" .
```

The installer maps plain source and parameters into `build/lake/recon3/` and `build/lake/recon4/`. It verifies hashes and syntax, checks the entire plan for collisions, skips identical files and uses exclusive creation. It rejects symlinks along the destination path. Use a clean target if a path differs. An interrupted installation can resume by repeating the command. Existing derived files and older variants stay untouched.

The numerical checks start separate Python processes because both generations have a `packet4.py`. They recompute the Q terrain fit, six routes, the service correction, gallery and portal solids, both lantern transforms, the camera controls and final lamp arrays. The geometry fingerprints cover the actual vertex order at micrometre resolution, faces, material indices and slot names. The walk and channel counts in the archive are historical scene measurements. Rerun the geometry audits on any rebuilt pair.

## Local inputs for the next stage

Run these read-only checks against the checkout containing the working files. Use `--hash` to read complete files with known digests. The report distinguishes presence from measured identity.

```sh
.venv/bin/python "$STUDY/restore.py" needs . --group studio --hash
.venv/bin/python "$STUDY/restore.py" needs . --group packet
.venv/bin/python "$STUDY/restore.py" needs . --group cameras
.venv/bin/python "$STUDY/restore.py" needs . --group historical
```

| Group | Purpose |
|---|---|
| studio | Current host tools and inherited scene, walk, layout and raster dependencies. Used by `make check-reconstruction`. |
| upstream | Historical host tools at `3c25ea7`. Two host files differ intentionally in a Studio workspace. |
| packet | Corrected Q scenes, pre-correction Q arrays, raw object arrays and metadata, source tree pairs, J comparison arrays and the distant mountains. The J arrays and mountains support later audits. |
| cameras | The local image files for the 28 inspection views. Several views share a source. No image is embedded in this archive. |
| historical | Inputs for investigating the older Q pipeline, including J, terrain and planting measurements and precomputed Q edits. Additional source files and images can be needed by older fitting scripts. |

With Q's original `detail.npz` and `measure/six-pairs.npz` available under a private R4 tree, run the following in the clean checkout. `PRIVATE_ROOT` points to the directory containing that other checkout's `build/`. This hashes the two arrays, then recreates all options for both trials including tree transforms. It reads the arrays in place.

```sh
.venv/bin/python "$STUDY/check_study.py" . --private "$PRIVATE_ROOT"
```

## Reconstructing a private model

Use the current session, queue, GPU and review rules in the repository. Run only in a separate experiment with empty Z and Z2 output directories. The installer protects source paths. The historical generators themselves can write diagnostic and intermediate files. Keep the original trial directories frozen. Review disk space first.

1. Supply the `packet` inputs at the paths in `requirements.json`. The original corrected Q sources are `build/lake/recon3/Lantern19/clearance/{candidate,layout}.blend`. Their hashes appear in the installed R4 `inputs/sources.json`. Pair them with the *uncorrected* `Lantern19/after/geometry.npz` and `Lantern19/layout.npz` as `inputs/Q/detail.npz` and `inputs/Q/grey.npz`. The stair is corrected once on reading those arrays.
2. When the raw extracts are absent, the R4 Blender entry points `collect4.py` and then `sixfetch4.py` rebuild the object arrays and the six tree pairs from corrected Q. They write into `measure/`. Preserve any existing extracts. The original scripts check local Metal and require `WORKERS=1`. Use the shared queue and confirm the device. Stop if it fails.
3. Generate both edit packets from the clean root. This writes expected meshes and independent detail and layout edits. Keep assertions enabled.

   ```sh
   export R3=build/lake/recon3 R4=build/lake/recon4
   export PYTHONPATH=".:$R4/code:$R3/code"
   .venv/bin/python "$R4/code/packet4.py" Z Z2
   ```

4. Run the local Blender script `$R4/code/bake4.py` with arguments `Z Z2` after the script delimiter. Use the repository's custom Blender queue with one worker. Each output starts from its corresponding Q file. It reopens the saved scene and checks object signatures, locks, the walk, sockets, passage samples and stairs. Never merge scenes. The current `src/refinement/scene.py` diagnostic boundary must be compatible with `bake4.module`.
5. With the reopened meshes available, run the independent host tests. Repeat the channel test for each detail and layout array.

   ```sh
   .venv/bin/python "$R4/code/audit4.py" Z Z2
   .venv/bin/python "$R4/code/gardencheck4.py" Z
   .venv/bin/python "$R4/code/channel4.py" "$R4/Z2/grey.npz"
   ```

6. For an optional camera rebuild, `rig4.py` accepts `Z/candidate Z/layout Z2/candidate Z2/layout`. The historical packed rig produces camera receipts. `linkreview4.py` uses those receipts for the small linked versions, for example `Z/candidate/ivynear/-link`. These Blender scripts require the local sources and queued GPU checks. Preserve verified receipts if the packed rigs have been archived. Use the two installed review recipes to compare lighting settings.

## What the portable version changes

- The source mapping marks unchanged, selected and adapted records as `original`, `subset` and `portable`. Repeated bytes share one payload. The flat parameter filenames avoid the older archive's ignore rules. Table payloads use LF and install as CSV.
- The R4 helper uses relative paths and verified J/Q identifiers. It omits machine captures. The section helper resolves the repository root from its installed location. Camera helpers create missing output parents. The support test targets Z/Z2, the channel test takes an explicit mesh, and the final light adjustment is a pure function.
- R3 reads the original field image dimensions as numbers. It defers a historical camera-track refit and native probe compilation until requested. Historical viewer menus, optional refit tracks and third-party packages are excluded. The C++ source is in `r3/code/probe3.cpp`. The original native loader targets macOS.
- R3's `live19.py` and `finish19.py` retain the original geometry and edit logic. The historical `assess11.py` requires an exact match to its saved `versions/matching17/scene.py`, which differs from the current repository. Earlier diagnostics use separate versions. Preserve these snapshots under the study. Never overwrite the shared renderer to satisfy an old assertion. A complete J-to-Q scene regeneration requires the historical dependencies and a compatible isolated checkout.

No private scene, array, photograph, viewer, package cache or native library is shipped. The small checks verify source recovery and measured geometry. They cannot establish scene-level passage clearance, visual acceptance or release readiness by themselves.
