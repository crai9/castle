# Gothic Hilltop Castle

A walk from a sunken lawn to a Great Hall 64 metres above it. This 1:1 castle campus is built in Blender 5.3.1 from aerial, lawn and winter paintings and their detail studies. The long-term goal is an explorable environment in Unreal Engine 5.

**Working baseline · Z2**

Run `make check-z2` on the study Mac for the two working files and camera links. For a clean machine use the [private rebuild instructions](docs/z2.md). The installed greybox remains a separate comparison.

**[Current project state](docs/current_state.md)** · [Accepted geometry](docs/current_state.md#accepted-geometry), [lake surveys](docs/lake_study.md#l0--survey-the-unchanged-castle), [L1 hillside decision](docs/lake_study.md#l1--test-hillside-depth) and [L2 lake and mountain study](docs/lake_study.md#l2--land-and-water). The image below is from an earlier review.

![The Great Hall, formal garden and courtyards in low western sunlight](renders/study/above.jpg)

The December [campus](renders/study/index.html) and [rear](renders/rear/index.html) viewers predate the accepted assembly. See the [review archive](docs/archive/README.md) for the gallery, measurements and approval history.

## Review in one tab

Run `make studio-start` on the Mac and open [Castle Studio](http://127.0.0.1:8765/). It brings comparisons, building names, review notes, GPU queues, team updates and storage together. See the [local guide](docs/studio.md) for controls, login settings and reporting work. Use [incremental geometry](docs/incremental.md), [visual scoring](docs/visual_scoring.md) and [historical archives](docs/scene_archives.md) for the next private study.

## Resume the reconstruction

The [lake archive](studies/lake/README.md) and [reconstruction decisions](studies/lake/reconstruction/DECISIONS.md) record the control model J, repaired Q and two High Lantern placements. See [health checks](docs/health.md), [linked cameras](docs/linked_cameras.md) and [storage and recovery](docs/storage.md). The private review files and camera originals stay on the working machine.

## Work on a building while the lake study continues

Start a fresh chat in the main castle folder, name one building and attach its close-ups. You can use this prompt.

> Refine the Great Hall entrance stonework from these close-ups in a parallel detail session. Keep the opening and silhouette fixed. Show me the matched comparisons before integration.

The agent [reserves a private worktree](docs/parallel.md), checks the accepted inputs and queues renders with the lake session. Run `make sessions` to see active assignments. The [two-machine workflow](docs/render_worker.md) routes eligible reviews automatically. Use `make render-status` to check both queues. The [Render desk](docs/render_worker.md) at `build/render-farm/index.html` shows the [overnight backlog and recovery status](docs/render_worker.md#overnight-queue).

## Rebuild the study

Start with the [current inputs](docs/current_state.md#which-files-to-open). The published checkpoints predate the promoted layout. Full verification, publication and reproduction require separate [owner approval](AGENTS.md#finalise-only-after-owner-approval).

For the tested host environment use Python 3.12 and the pinned dependencies below. Blender 5.3.1 has its own interpreter. The local render workflow uses macOS, Apple Metal, Make and a C compiler. The larger study lock includes the tools for numerical reconstruction.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-study.lock
make health-study check-studies refs
make check-reconstruction
```

`make reproduce` runs the offline checks, builds the landscaped castle from the [tracked layout](build/castle_greybox.blend) and verifies the reopened scenes. It compares cameras, geometry, structural masks, material assignments, planting counts and walk probes against the recorded review. It leaves the published images alone. Open **`build/study/rear_landscape/landscape.blend`** in Blender. Use the render commands for the lighting of each view.

| Task | Command |
| --- | --- |
| Run tests and validate evidence without Blender | `make check` |
| Find campus layers for a reference | `make plan SOURCE="reference/enhanced_crops/garden-above-crop.png"` |
| Preview selected campus layers | `make preview LAYERS="hall court"` |
| Assemble the seven-layer campus without rendering | `make draft` |
| Rebuild the original campus with all 14 renders | `make study` |
| Check its saved scene or publish inspected images | `make verify` or `make review` |
| Build the landscaped castle after editing rear features | `make rear` |
| Preview edits against the saved camera copy | `make rear-preview REAR_VIEWS="stair road"` |
| Compare saved rear scenes with the published checkpoint | `make rear-verify` |
| Render the textured and planted views locally | `make rear-render` |
| Publish inspected rear images and reports | `make rear-review` |
| Preview disposable reference grids and previews | `make clean` |

The original scene lives at `build/study/campus/castle_study.blend`. The rear build creates its own campus copy, so either workflow can start from a fresh checkout. Run one Metal queue at a time. The rear build generates structural comparisons locally. Re-rendering all 23 rear colour images is separate and takes longer. The published geometry comparisons are a fixed December baseline.

## Add a reference

A new checkout can verify seven distributed originals. The complete working set adds the higher lake frame and the six inspection frames. `make refs-complete` checks all fourteen and their existing registrations.

Drop a PNG anywhere under `reference/`, or attach a close-up to its building chat for [private intake](docs/parallel.md#close-up-references). Run `make refs` to generate labelled grids. A new or changed image pauses jobs in that checkout until reviewed. The agent handling [reference intake](docs/visual_study.md#reference-intake) assigns visible features to the right layers.

[Agent guide](AGENTS.md)  ·  [Blender and Unreal conventions](docs/blender_env.md)  ·  [Study source](src/study/build.py)
