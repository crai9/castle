# Gothic Hilltop Castle

A walk from a sunken lawn to a Great Hall 64 metres above it. This 1:1 castle campus is built in Blender 5.3.1 from aerial, lawn and winter paintings and their detail studies. The long-term goal is an explorable environment in Unreal Engine 5.

**[Current project state](docs/current_state.md)** · Accepted scene, promoted layout and [lake study plan](docs/lake_study.md). The image below is from an earlier review.

![The Great Hall, formal garden and courtyards in low western sunlight](renders/study/above.jpg)

The December [campus](renders/study/index.html) and [rear](renders/rear/index.html) viewers predate the accepted assembly. See the [review archive](docs/archive/README.md) for the gallery, measurements and approval history.

## Rebuild the study

Start with the [current inputs](docs/current_state.md#which-files-to-open). The published checkpoints predate the promoted layout. Full verification, publication and reproduction require separate [owner approval](AGENTS.md#finalise-only-after-owner-approval).

Use Python 3.11 or newer for the host tools. The render workflow was tested on macOS with Blender 5.3.1, Apple Metal, Make and a C compiler. Run from the repository root. With uv, the first two commands can be replaced by `uv venv --python 3.12` and `uv pip install -r requirements.txt`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
make refs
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
| Clear draft, reference and preview outputs | `make clean` |

The original scene lives at `build/study/campus/castle_study.blend`. The rear build creates its own campus copy, so either workflow can start from a fresh checkout. Run one Metal queue at a time. The rear build generates structural comparisons locally. Re-rendering all 23 rear colour images is separate and takes longer. The published geometry comparisons are a fixed December baseline.

## Add a reference

Drop a PNG anywhere under `reference/`. Run `make refs` to generate labelled grids. A new or changed image pauses the queue until someone reviews it. The agent working on the pass registers the image and assigns its visible features to the right layers. [Reference intake](docs/visual_study.md#reference-intake) explains how.

[Agent guide](AGENTS.md)  ·  [Blender and Unreal conventions](docs/blender_env.md)  ·  [Study source](src/study/build.py)
