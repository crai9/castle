# Castle Studio

Open [Castle Studio](http://127.0.0.1:8765/) once on the Mac. Start with the **Overview**. Drag the divider to check the reference against a model. Use the thumbnail strip to change camera, then **Open comparison** for the full set or **Identify buildings** for names. Use **Live** to check both GPU queues and the team from another view. Dismiss it with Escape to return to the same spot.

## Reviewing a pass

1. **Reviews** holds the questions the integrator has flagged. The current question is [High Lantern placement](http://127.0.0.1:8765/#review). Z and Z2 remain separate. **Mark viewed** clears the unread badge. Reopen the item with **Mark unread**. Only explicit owner decisions can accept geometry or advance a gate.
2. **Compare** opens the existing reconstruction viewer. Use **Names** to identify a feature beneath planting. The **Building atlas** supports views, plans, highlighting and building codes. Press Command K or Control K to find a building, job, page, task or camera. The search includes earlier models when a landmark has since been removed.
3. **Visual scores** shows measured errors and coverage across cameras. Expand a row for its source, sample counts and differences against corrected Q. When a source point is available, open it and select **Actual size**. Follow the [measurement guide](visual_scoring.md) when interpreting proxy or incomplete results.
4. **Feedback** saves a note with its view, model and any selected building or frame. Follow its title to return. Resolve and reopen notes in the drawer. Unsent drafts stay in browser storage. Saved notes stay locally under `build/studio/notes/`. They are readable with `make studio-notes` and are not sent to a chat. The integrator reads and confirms them during the next pass.
5. **Library** holds the original local studies and new comparisons. It excludes snapshots by default. Use the category selector to include older snapshots. **Refresh** picks up new evidence after generation. Old snapshots can refer to moved files, including [archived packed cameras](packed_cameras.md). Studio leaves their original bytes alone. A Blender link shows its path for opening in place so relative links survive.

## What is live

The visible app refreshes local records every four seconds and when the tab regains focus. Select a GPU or job in **Render queue**. The frame, side, sample count and saved-frame count come from queue records, staged recipes and worker logs. A waiting job can lack a known frame. During a remote render the preview is the reference when available. The result becomes available after collection and validation. Finished jobs support wipe, blend, side by side, difference, zoom, original files, full boards and frame logs in place.

Idle means the shared **project queue** is free. GPU utilisation, remote desktop pixels and network reachability are outside this display. **No recent heartbeat** describes the overnight runner. Use the [worker procedure](render_worker.md) to check a connection or recover a submitted job. Studio never contacts the worker, submits jobs or changes queue ownership.

**Workstreams** combines milestone reports, recorded worktree claims and investigation handoffs. Reports older than 90 minutes without another active update show as last reported. A claim can outlive the process doing the work. A team member with no claim, report or handoff is invisible. **Storage** shows free space and reservations, [incremental revisions](incremental.md) and the last [historical inventory](scene_archives.md). Use `make scene-inventory` after moving or creating scenes. The interface provides no removal controls.

## Agent workflow

Check `make sessions` and `make studio-notes` at the start of a batch. Use one short, unique work ID per assignment. Report a meaningful start, changes of state, evidence and completion. Reuse the ID. The integrator can report for independent agents whose assignment forbids writes outside a research directory. Keep sensitive paths, credentials and private conversation text out of work updates.

```sh
PY=.venv/bin/python
"$PY" -B -m src.studio work north-depth --owner "Geometry" --title "North gallery depth" \
  --state active --note "Measuring both oriel frames against the winter control."
"$PY" -B -m src.studio work north-depth --state done \
  --note "Saved the sightline checks and alternatives." --target build/investigations/north-depth/HANDOFF.md
```

These are examples. Use existing evidence paths relative to the primary checkout, including `build/sessions/<feature>/` for a worktree. Use the assigned interpreter from `build/session.mk` in a worktree. Permitted states are `active`, `waiting`, `blocked`, `ready` and `done`. Only the integrator requests owner feedback. Use one request per decision and supply the best comparison. Updating an item marks it unread again. Close it after a decision by updating its state to `done`.

```sh
"$PY" -B -m src.studio request north-depth --title "Check gallery depth" \
  --note "Which placement fits both oriel frames?" --target build/comparisons/north-depth.review.json
"$PY" -B -m src.studio request north-depth --state done
```

Routine [refinement](refinement.md) and [lake](render_worker.md#lake-pairs) runs write `solid.review.json` or `cycles.review.json` beside their checked images. Reuse those manifests directly. For an independent check with equally sized existing frames, use a fresh ID and repeat `--image` for each side. This creates only a small, exclusive manifest and prints a Studio link. Compare matched cameras, crops and render settings. Matching pixel dimensions alone cannot establish a valid comparison.

```sh
"$PY" -B -m src.studio board north-depth --title "North gallery" --view "Oriel" \
  --image Reference reference/ivy-turret.png \
  --image Before build/example/before.png --image After build/example/after.png
```

Multiple views may share one `.review.json`. Use the [comparison writer](../src/studio/boards.py). Schema 1 has `title`, `phase`, optional `checks` and `views`. Each view has a name, full size, crop bounds, optional samples and two or more images with labels and relative paths. Preserve the input files, their checks and [receipts](storage.md). No HTML generator is required. The local [closer Ivy Turret comparison](http://127.0.0.1:8765/#board?file=build/comparisons/ivy-depth.review.json) is a working example.

## Local service

| Command | Effect |
| --- | --- |
| `make studio-start` or `make studio` | Start Studio and enable the per-user login service on the Mac. |
| `make studio-status` | Check the local app and print its address. |
| `make studio-restart` | Reload the Python server after a change. Refresh an open tab after front-end updates. |
| `make studio-stop` | End this service and move its login definition to the ignored Studio folder. |
| `make studio-serve` | Run in a terminal on an available pair of ports. The default is 8765 and 8766. |
| `make check-tools` | Run offline unit tests for Studio and all three study tools. |
| `make check-studio-http` | Exercise the local HTTP boundary, feedback and live updates in temporary directories on random loopback ports. |

Use the project `.venv`. The service belongs to the primary checkout and binds only `127.0.0.1`. Port 8765 serves the interface and local APIs. The second origin hosts legacy pages in a sandbox. Studio blocks external page resources and serves selected project evidence. It is for the local user on this Mac. Avoid proxying either port to a network. Only notes and reversible view states can be changed from the browser.

The login definition is `~/Library/LaunchAgents/local.castle.studio.<checkout-id>.plist`. Its log is `build/studio/server.log`. Stop the service before moving the checkout. Keep `build/studio/{notes,seen,requests,work}` and `build/comparisons` with local evidence. Neither the local service nor a copy on this disk provides protection against loss of the Mac.
