# Parallel building sessions

Start a new conversation in the primary castle checkout for each building. Name the feature and attach any close-ups. The lake session can keep measuring terrain and testing placements throughout.

| Session | Owns | Leaves fixed |
| --- | --- | --- |
| Lake · primary checkout | Terrain and water, placement, dimensions, supports, stairs and route tests in lake candidates | Accepted assembly, active detail generators and the original L0 evidence |
| Building · private worktree | Local detail on one physical feature in one generator, close-up measurements and private comparisons | Placement, massing, silhouette, structural openings, neighbouring joins and shared systems |
| Integrator · primary checkout | Assignment conflicts, shared helpers, roofing, surfaces, planting, lights, cameras, canonical references and the combined rebuild | Accepted files and rollback until the owner approves a replacement |

The primary session can also act as integrator. Keep one writer for shared files. Use [Studio work reports](studio.md#agent-workflow) for each assignment. Update its ID when evidence is available or a decision is needed. The integrator records progress for sessions with restricted write access. The [live queue](http://127.0.0.1:8765/#renders) reads both GPU histories from the primary checkout.

## Independent analysis

Assign one question per investigation with its own ignored `build/investigations/<name>/` folder. Use the integrator's frozen inputs in place and return small evidence files and a `HANDOFF.md` with reproduction commands, constraints, measured errors and alternatives. Only the integrator changes the combined scene or submits shared renders. Validate each numerical proposal against independent views and record the decision. The [decision register](../studies/lake/reconstruction/DECISIONS.md) preserves the completed reconstruction reviews.

## Start or resume

Read [current state](current_state.md), then check `git status --short --branch`, `git worktree list` and `make sessions`. Find the generator in the [campus](visual_study.md#parallel-work) or [rear](archive/rear_study.md#feature-ownership-and-constraints) table. Inspect its callers and check for existing claims on the same physical structure, even from another viewpoint.

**Resuming a batch?** Enter the listed worktree for that assignment and verify its branch and scope. Never take over another writer's tree or bypass a conflict by renaming the same building.

A building claim needs the local accepted scenes and all registered originals. Run `make refs-complete` and `make disk` before creating the worktree. Safe APFS copies share unchanged storage while preserving separate writable files. See [storage and recovery](storage.md).

**New assignment?** The agent runs **one** command in the primary checkout. These examples each belong in a separate conversation.

```sh
make session FEATURE=hall-entrance MODULE=src/study/hall.py
make session FEATURE=garden-windows MODULE=src/study/court.py
make session FEATURE=clock-dial MODULE=src/study/skyline.py
```

Use the printed worktree for **all** subsequent commands and edits, including patches and Blender script paths. In a chat rooted at the primary checkout, set the working directory explicitly on each command. The Hall example starts from the primary checkout.

```sh
cd build/sessions/hall-entrance
git rev-parse --show-toplevel
git status --short --branch
make session-check
make refs
```

Follow [pass setup](workflows.md#start-a-modelling-pass) and [refinement](refinement.md). Record the brief, physical boundary, neighbours, picks, controlling plate and second inspection angle under the worktree's ignored `build/`. Read historical evidence from the primary checkout if needed.

### What setup does

- `make session` creates branch `detail/<feature>` from the primary HEAD under `build/sessions/<feature>/`. It records the base commit, branch, module, status and hashes in the primary checkout's `build/sessions/<feature>.json`. Reservations are serialised. Duplicate names and simultaneous claims on one generator are rejected.
- Setup verifies the [accepted inputs](../specs/study/session_inputs.json) before and after copying. Each worktree has its own greybox, masterplan, accepted combined scene and clean rear input. It reuses the host Python interpreter via `build/session.mk`. Never share a writable `build/` tree.
- The [helper](../src/sessions.py) carries over current instructions, host tools, the manifest and registered PNGs, including uncommitted changes. These can appear in Git status. Leave inherited differences alone. Never stage the entire tree, stash the primary session or import a lake candidate. Uncommitted geometry stays out. Pending edits to the assigned generator in the primary checkout block that assignment.
- A missing or changed input requires reconciliation against [current state](current_state.md#which-files-to-open). Never substitute a published or experimental scene. If setup stops at `starting`, inspect the receipt, branch and partial tree with the integrator. Retain them and use a fresh name after releasing the incomplete claim.

## Close-up references

For a new attachment, put the original PNG in the assigned worktree under `reference/<feature>/`. For an unregistered original already in the primary checkout, copy only the assigned file with its relative path intact. Follow [reference intake](visual_study.md#reference-intake) locally. Run `make refs`, inspect the report and grids, propose **additions only** to the local manifest, then rerun `make refs` and `make plan SOURCE="reference/hall-entrance/door.png"` with the actual path.

A new viewpoint keeps its own pixel grid. Use a plate transform only where measured. Return the original path, hash, routes and registration evidence separately. One integrator reconciles proposals into the primary manifest and runs `make refs` and `make check`. Never overwrite an existing plate or replace the shared manifest with a worktree copy.

## Model and inspect

- Anchor tracery, carvings, clock details and ironwork to existing building dimensions and local axes. Use existing material roles. Protect approved details, mesh names, material recovery order, openings, stairs, foundations, cameras and the lawn-to-Hall walk. If a close-up implies a different tower height, opening or footprint, record measured evidence for the lake session and continue independent details.
- Compare against the worktree copy of the accepted combined scene. Freeze it with a unique recipe such as `hall_entrance_r1`. Use [candidate mode](refinement.md#2-build-and-diagnose) for a local replacement that preserves the rest of the assembly. Use the clean rear input for rear rebuilds. A standalone layer preview cannot establish combined-scene agreement.
- Inspect both sides in solid views first. Check joins, sightlines, sockets and walking clearance. Then inspect matched native detail borders at 1:1 and a neighbouring or eye-level view under the [render rules](../AGENTS.md#match-render-quality-to-the-decision). Record measurements, inferred depth and remaining misses separately.

## One Blender queue

`make sessions` is a local snapshot. The locks indicate work in this checkout and its linked worktrees. A free RTX lock does not verify the network. No advance reservation is necessary. Submit ready work once, even to a busy queue. Do not poll for a free GPU before launching.

For an [overnight queue](render_worker.md#overnight-queue), submit a checked batch once and use `make render-jobs` to find it again. For foreground work, keep the terminal command running with a short initial wait and retain its handle. Use the time to measure other landmarks, check contacts, prepare a different frozen revision or draft the handoff. A new revision must have a distinct recipe ID. Collect the original command and inspect its evidence. If a decision depends on the image, wait for it. Do not begin another assignment or change submitted inputs.

Each machine has one queue shared by all linked worktrees. The [Windows worker](render_worker.md) has a separate RTX 4080 OptiX queue. Leave matched reviews on `RENDER_HOST=auto`. Run independent sessions concurrently so a building diagnosis or small crop can use the Mac during a lake review. Run `make render-status` to check both queues and the connection. Never wrap a review target in the Mac queue. The following rules apply to local Blender jobs.

All linked worktrees use the primary checkout's `build/refinements/.lock`. The [queue](../src/blender_queue.py) waits for the lock and releases it on exit. `make preview`, local Blender phases of `make refine` and Make's direct Blender commands participate automatically. Keep `WORKERS=1`. Reference intake, measurement and coding can continue while another session renders.

For a custom Blender command, replace the Blender executable with `python3 -m src.blender_queue` from the worktree root, keeping all Blender arguments. Run outside a sandbox that hides Metal. Confirm Cycles METAL/GPU before each render batch. Stop and notify the owner if unavailable or initialisation fails. Never use CPU. Existing primary lake scripts that acquire this exact lock themselves already participate and can report busy. Wait and retry those scripts directly. Double wrapping would contend with their own lock.

Separate clones, old unmodified worktrees, GUI renders and raw Blender launches cannot be assumed to share the queue. Coordinate those explicitly and never remove the lock file to clear a wait.

## Review and integration

1. The writer runs `make session-check` and `make refs` again, plus [iteration checks](workflows.md#checks-during-iteration) as applicable. The scope check compares the worktree with the reservation, including committed and untracked paths. It allows the claimed module and additive reference proposals. It cannot judge physical overlap or ignored evidence.
2. Hand back the worktree, branch, base commit, changed module, reference proposals, recipe, candidate and review paths, measured deltas, walk results and outstanding seam or placement risks. Stop for visual feedback. Keep the claim through revisions.
3. After approval, the integrator compares the recorded inputs with current state. If a placement or baseline changed, reapply the local detail and compare again. Transfer only the reviewed generator change and reconciled reference additions, one assignment at a time. Rebuild a combined candidate, check both studies, relevant lake views, protected cameras, joins and the walk. Never merge binary scenes or overwrite another writer's work.
4. Record accepted detail separately from structural promotions. Keep [approval boundaries](workflows.md#finalise-only-after-owner-approval) intact. When a batch is integrated or explicitly retired, the integrator runs `make release-session FEATURE=hall-entrance` in the primary checkout using the actual name. This releases the module and retains the record, branch, worktree and evidence. Use a new feature name for the next batch. Follow [retention rules](workflows.md#retain-rear-revisions) for any later cleanup.
