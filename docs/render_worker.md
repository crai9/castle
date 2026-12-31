# Windows render worker

The Mac owns the checkout, generator changes, camera locks, geometry checks and review. Windows runs private Blender 5.3.1 Cycles jobs on the RTX 4080. Keep both sides of a comparison on the same GPU. Stop and report GPU errors, trust failures or an interrupted transfer or render. Never use CPU.

**The home worker is commissioned.** For routine work start with `make sessions`. Use [lake batches](#lake-pairs) or [building reviews](#send-a-matched-review). For unattended work use the [overnight queue](#overnight-queue). Skip setup and pilots unless diagnosing the worker itself.

## Run in parallel

Start sessions from the Mac's primary checkout. Keep the lake there. Each independent detail writer claims a [private worktree](parallel.md). New claims inherit the current host tools. Run the normal commands from each assigned tree. No Windows chat or manual file copying is needed.

- Leave `RENDER_HOST=auto`. A lake pair or large review waits for the RTX. A smaller review prefers the RTX but can take an idle Mac when the RTX queue is occupied. If both are busy, it waits for the first free machine.
- Small means at most 77,760,000 cropped pixels multiplied by samples, summed across views on one side. That fits two 2400 × 1350 views at 12 samples. This is a workload estimate. The Mac also checks thermal pressure before taking overflow.
- Keep `WORKERS=1` per machine. Overlap a lake review on Windows with Mac diagnostics, a short building review or preparation for the next candidate. A single comparison never splits across machines.
- Run `make render-status` for a snapshot of project locks and pinned SFTP connectivity. GPU validation happens inside Blender. Run with LAN and local Metal access. Do not hold a Mac lock while submitting a PC job.
- To keep all supported reviews off the laptop, add `RENDER_HOST=rtx` to review commands. Use `RENDER_HOST=mac` for an explicitly requested local comparison. Builds, solid diagnostics, previews and custom Blender commands still run locally.

## Overnight queue

Use the ordinary foreground command to see evidence during the current pass. For a prepared overnight backlog, replace `lake-review` with `lake-queue`, or use `make refine-queue RECIPE=...` for a building. Only submit after inspecting both solids and resolving geometry checks. Run the queue targets with network and macOS user service access. Use one submission per ready comparison. Keep the scene files, worktree and frozen scripts intact.

```sh
make lake-queue BEFORE=build/lake/l2d/N/foot.blend AFTER=build/lake/l2d/P/candidate.blend \
  ALSO="build/lake/l2d/Q/candidate.blend build/lake/l2d/R/candidate.blend" LAKE_MODE=clear
make render-jobs
```

The first queued submission starts a per-login Mac LaunchAgent. It checks the shared queue about once a minute and drains it in submission order, one RTX job at a time. Jobs remain in the primary checkout under `build/render-farm/jobs`. Only the checked rendering bundle goes to the PC. The runner rechecks the staged scripts, scene digests and reference hashes before sending. A changed input stops that job. Identical pending requests are rejected. Inspect the receipt and board before accepting a visual result.

Leave the Mac logged in, on power, lid open and connected to the home network. The runner uses `caffeinate -i` during a pass. Keep Windows awake too. No open Codex chat or Windows session of Codex is needed. After a logout or restart run `make render-start` on the Mac. A paused queue stays paused. The unattended retry window is 12 hours from submission. Older pending work is held for inspection. No automatic scene cleanup, geometry edits, promotion or publication occur.

| Command | Purpose |
| --- | --- |
| `make render-jobs` | List jobs, states and IDs across sessions without probing the PC. |
| `make render-dashboard` | Print the [Studio queue](http://127.0.0.1:8765/#renders) and refresh the fallback snapshot at `build/render-farm/index.html`. [Studio](studio.md) reads local jobs and frame logs directly every four seconds in the visible tab. |
| `make render-pause` / `make render-resume` | Pause new background dispatch after the active job or resume the queue. Foreground work remains independent. |
| `make render-cancel JOB=job-...` | Cancel one waiting background request. Retain its evidence. |
| `make render-stop` / `make render-start` | Unload the idle runner for this login or enable it again. Leave running work alone. |
| `make render-recover JOB=job-...` | Request download-only recovery of an already submitted job. Use the full ID. |

**Recovery.** New RTX reviews mark submission before launching Blender. The worker publishes its archive only after completion. If the connection drops or the client exits, the enabled runner checks for that exact job, downloads the finished archive and validates the request fingerprint, device, scene, profile, cameras and PNGs. It never reissues an ambiguous render. A partial upload, a worker that stopped before finishing or a failed GPU requires inspection. A trust or GPU failure can pause the background queue. Inspect `build/render-farm/runner.log`, the job's `worker.log` and `make render-jobs` before resuming. Keep older pilot and custom jobs separate.

**Reuse.** The PC indexes verified frame sets by scene, view recipe, camera matrices, lighting mode, script hashes, Blender build and device. Cache hits read the earlier job archive and verify image hashes. Changing any of these inputs renders the affected set again. This works across sessions and when a candidate becomes a baseline. A hit still opens Blender and checks OptiX. The Mac keeps separate, fingerprinted Metal refinement frames under `build/render-farm/metal`. Neither machine substitutes output from the other.

**Laptop heat.** macOS reports thermal pressure, not degrees. Only nominal pressure permits automatic Metal overflow. At fair pressure short automatic reviews stay on the RTX or defer if offline. Explicit local work can still run at fair pressure. Serious, critical or unavailable readings defer new local render batches. Checks happen at scheduling boundaries. They do not terminate an in-flight frame. Use the shared commands so the guards apply.

## Away from home

Run `make render-away` once before travelling to skip the PC entirely. Run `make render-home` once on return, then `make render-status` to check connectivity. The setting lives in the primary checkout under `build/refinements/.away` and covers new review requests in all linked sessions using the updated tools. It persists until switched back. Let active jobs finish before disconnecting. Changing modes does not cancel running work.

- **Unexpected outage.** A read-only connection check runs when the RTX queue is acquired. A refused connection, connection timeout or unreachable network before submission has the same scheduling effect as away mode. The next request checks again automatically unless away mode is on.
- **Offline.** Small automatic reviews can use the Mac queue under nominal thermal pressure. Foreground lake pairs, large reviews and explicit RTX requests stop before upload. Explicit overnight jobs stay queued. Away mode suspends background dispatch and retrieval until home mode returns. Preserve the inputs and report the exact review command to rerun later. Continue independent modelling and checks. Only use `RENDER_HOST=mac` for a heavy job if the owner explicitly asks.
- **Interrupted job.** A disconnect can end the foreground command. Check the [overnight runner](#overnight-queue) for download-only recovery before taking any further action. Keep the job ID, logs and both scenes. Never assume a partial result is complete or restart on a second GPU.
- **Trust or device failure.** Stop and report host-key mismatches, login failures, ambiguous errors and GPU problems. Never change a pinned key to get past a failure on another network.

## Lake pairs

From the primary checkout, compare all ready variants sharing the same baseline, light and sampling in one job. Inspect solids and geometry checks for every scene first. Use `make lake-plan` for an optional offline input check. It verifies scene and reference hashes, poses, frame settings and the recorded walk, sockets and joins. It does not reserve hardware or run Blender.

The L2d example below validates four existing scenes. For a new pass use its own paths, then change `lake-plan` to `lake-review` to render. Omit `ALSO` for one candidate.

```sh
make lake-plan BEFORE=build/lake/l2d/N/foot.blend \
  AFTER=build/lake/l2d/P/candidate.blend \
  ALSO="build/lake/l2d/Q/candidate.blend build/lake/l2d/R/candidate.blend" LAKE_MODE=clear
```

One batch renders each view of the baseline once. The output directory contains `inputs.json`, `receipt.json` and a labelled `review/cycles.review.json`. Use `review/before`, `review/after`, `review/after_2` and so on in input order. Read the receipt for backend, scene hashes, timings and projection bounds. Historical L2 scripts expect Metal log lines and a different directory structure. Preserve them for their original evidence. In new viewers consume the new job outputs and keep geometry, reference and camera checks intact. Never mix archived Metal frames into an OptiX comparison.

A single-candidate review uses the same interface.

```sh
make lake-review BEFORE=build/lake/l2c/N/thickets.blend AFTER=build/lake/l2c/N/foot.blend LAKE_MODE=clear
```

Use `clear` for daylight, `air` for the L2 atmosphere or `bare` to hide planting while keeping mountain ranges. All scenes use the same mode and the two L0 projections with a 32 km far clip. [Studio](studio.md) reads the private comparison from `build/lake-reviews/job-.../review/cycles.review.json`. Compare with both original paintings separately.

Use the L2 directory format under `build/lake/`. Each folder needs `recipe.json`, `after/solid-cameras.json`, `after/checks.json` and the scene's `<stem>-edits.json` with its SHA-256. Variants other than `candidate.blend` also need `<stem>-checks.json`. Preserve the pose, size, light, crop, reference hashes, sampling and checks. Inspect the variant itself before submitting. The old daylight scripts remain local. The fixed F pilot is for commissioning only.

## Connect once

Use the approved LAN worker and a dedicated standard account. Store a single JSON object such as `{"target":"worker@192.0.2.10"}` in the **primary** checkout at `build/render-farm/worker.json`. Use the actual account and reserved IPv4 address from the verified local setup. Keep this file private. All worktrees use the same endpoint. The account needs a writable `C:\CastleRender` folder, Windows-native Blender at the path in [remote.py](../src/refinement/remote.py), SFTP and non-interactive commands. Restrict Windows OpenSSH to the Mac's address on private Ethernet with public-key authentication only. Keep the default broad inbound rule disabled. Reserve the LAN addresses in DHCP if needed. If either address changes, check the firewall scope and destination again.

Keep the Mac key at `~/.ssh/castle_render` with mode 600. Only its public half belongs on Windows. Verify the Windows Ed25519 host public key and SHA256 fingerprint through the PC console or the owner's separate setup report before pinning the server. Store a single OpenSSH known-hosts record in `~/.ssh/castle_render_known_hosts` with the worker's IPv4 address, key type and public key. Never accept an unknown network key automatically. On a mismatch, stop and reconcile the two machines.

The Windows account can run commands under its own permissions. Keep its files private. No credentials, checkout metadata, or other worktrees are part of a job. Revoking access means disabling this account's SSH access on the worker and retiring the dedicated Mac key. Retain scenes and evidence under the normal project retention rules.

## Commission the worker

Run from the primary checkout. Test SSH identity and SFTP access to the job folder first. Run the pilot only with the local Lake F baseline inventory and the exact reviewed L2 inputs available.

```sh
make render-pilot RENDER_HOST=mac
make render-pilot RENDER_HOST=rtx
```

Each run uses a new directory in `build/rtx-pilot/`. The paired low and higher daylight views use the same wooded Lake F scene, first without valley air, then with scattering. The 32 km clip range applies only to these inspection cameras. The pilot verifies the retained input hashes and recreates the 2400 px, 12-sample framing. Keep the original L2 evidence untouched.

Check `worker.log`, `receipt.json`, `review/differences.json` and `review/index.html`. Inspect the full images at native size for clipping, lighting, changed silhouettes, missing textures and foliage. The difference report compares each run to the retained Metal frames in 8-bit RGB. Numerical differences alone cannot establish acceptable visual agreement.

Blender may round camera transforms differently on Apple Silicon and Windows. The worker and the Mac check each projection against the Mac evidence before rendering and after retrieval, respectively. The [projection check](../src/refinement/projection.py) allows float32 rounding and bounds displacement to 0.25 native pixels per axis across the frame at depths of one metre and beyond. The original strict before/after comparison still applies on the rendering machine. No saved camera is moved.

The receipt separates render times, load times and submission and retrieval overhead. Compare end-to-end time as well as tracing time. A repeat dispatch with zero scene bytes sent measures cache reuse. A sampled GPU memory peak includes other applications and may miss short spikes. A null value means unavailable.

## Lake F results · 26 December 2026

The Mac submitted both complete four-frame jobs to the Windows account and retrieved all eight images. Both machines used Blender 5.3.1 build `6dba84d904e6`. The local comparison and three run receipts are under `build/rtx-pilot/`.

| Frame or job | M3 Pro | RTX 4080 first run | RTX 4080 repeat |
| --- | ---: | ---: | ---: |
| Wooded low | 17.8 s | 115.0 s | 15.9 s |
| Wooded higher | 14.1 s | 15.6 s | 15.6 s |
| Atmospheric low | 28.7 s | 16.2 s | 16.4 s |
| Atmospheric higher | 43.4 s | 16.1 s | 16.4 s |
| Whole job including startup and output | 120.1 s | 180.9 s | 82.1 s |

An earlier camera check stopped before rendering, after uploading the 500 MB scene. Both completed Windows jobs reused it. Mac time includes the local queue. Windows times exclude about 0.02 s of queueing each. The repeat job used 0.81 s for submission and 0.55 s for retrieval. Device-wide sampled usage peaked at about 5.6 GiB. Allow additional time for new scene uploads and cold starts.

The low camera displacement bound was below 0.036 px at one metre. The higher matrices matched. On each repeat frame fewer than 0.08% of pixels differed from Metal by over eight levels in any RGB channel. The skyline, foliage and atmospheric layers agreed visually. Use the PC for atmospheric review pairs and larger batches. Short daylight jobs can stay on Metal, especially when a scene needs transferring. This test covers the Lake F workflow. Other scenes and overnight reliability need their own checks.

### Two-scene lake test

The L2c N daylight comparison used automatic routing. The PC took 103.4 s including 17.6 s to submit two uncached scenes totalling 1.06 GB. All four frames rendered in 15.6–16.2 s each. Fewer than 0.08% of pixels in each frame differed from retained Metal evidence by more than eight RGB levels in any channel. A short review reserved the Mac queue independently during the PC render without running local Blender.

## Send a matched review

After the usual [prepare, build and diagnose steps](refinement.md), inspect both solid views and the walk. Use a self-contained scene and the recipe from the assigned worktree.

```sh
make refine RECIPE=build/terraces.json REFINE_PHASE=review WORKERS=1
```

The supported review targets offload building pairs and lake batches. The preparation, candidate hashes, checks and review gates stay on the Mac. The host sends the rendering scripts, masterplan, view settings, camera matrices and any uncached scenes via SFTP. SHA-256 names enable reuse across worktrees. The worker verifies scene bytes before opening, disables automatic script execution, and rejects linked libraries and unpacked render images. Only submit trusted castle scenes with self-contained assets. Camera-only viewport references can stay local.

The host serialises PC jobs through the primary checkout's `build/refinements/.rtx.lock`. The worker also takes a Windows file lock. Local Blender uses its existing independent queue. Never delete a lock to clear a wait. Keep the Mac awake and on the LAN for the entire SSH transfer, render and retrieval.

Windows refinement results stay in `build/refinements/<feature>/rtx/job-.../`. Use the printed Studio link to `review/cycles.review.json` after validation. Each attempt keeps a separate job, receipt and log. The Mac's existing Metal images and reuse stamps remain separate. If a job fails, inspect the job ID and log on both machines before retrying. Check available disk space before large batches. There is no automatic scene deletion.
