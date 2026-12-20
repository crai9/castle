# Gothic Hilltop Castle

A walk from a sunken lawn to a Great Hall 64 metres above it. This 1:1 castle campus is built in Blender 5.3.1 from aerial, lawn and winter paintings and their detail studies. The long-term goal is an explorable environment in Unreal Engine 5.

**[Current project state](docs/current_state.md)** · 20 December audit, accepted scene, outstanding layout promotions and next work. The published images below are earlier reviews.

![The Great Hall, formal garden and courtyards in low western sunlight](renders/study/above.jpg)

**Second exterior study · 12 December 2026**  ·  [First study](renders/study/previous/above.jpg)  ·  [Original painting](reference/above.png)  ·  [Structural overlay](renders/study/above_edges.jpg)

Low sunlight reaches the Hall across the garden. Eleven shallow arches now span the west front between the belfries. Individual stone ribs frame the projecting bay, and the slates above it overlap in courses that narrow towards the ridge. Behind the garden, two tiers of open arches lead into a shaded gallery.

![The staircase climbing through woodland to the gatehouse, with the eastern towers above](renders/study/below.jpg)

**From the lawn**  ·  [First study](renders/study/previous/below.jpg)  ·  [Original painting](reference/below.png)  ·  [Structural overlay](renders/study/below_edges.jpg)

Gaps between mature trees and younger growth reveal the grand stair, exposed rock beds and the retaining arcade. Follow the switchback up to the gatehouse beneath the eastern towers and skybridge. Both plates show the same geometry in Cycles. The overcast valley and evening campus use different sun, sky and air settings.

## Along the route

| Grand stair | South court |
| --- | --- |
| ![The approach through the trees](renders/study/wp2.jpg) | ![Buttresses and aisle windows from the court](renders/study/court.jpg) |
| **Retaining arcade** | **Gatehouse** |
| ![The lower retaining arches on the ascent](renders/study/wp3.jpg) | ![At the entrance to the gatehouse](renders/study/wp6.jpg) |
| **Formal garden** | **Great Hall entrance** |
| ![Garden path and hedge opening](renders/study/garden.jpg) | ![Open oak doors under the west arch](renders/study/entry.jpg) |

Open [the comparison viewer](renders/study/index.html) **locally after cloning**. For a small checkout with the current images, use `git clone --depth 1 https://github.com/crai9/castle.git`. Drag the divider between the two studies, or select **Reference**, **Greybox** or **Structure**. Open any of the eight returning detail views and press **B** to switch between studies. Four new views follow the climb through the gatehouse.

## Rear campus · 18 December 2026

![Landscaped northern ranges, road and terraces from Rear A](renders/rear/landscape/A.jpg)

Open the [rear viewer](renders/rear/index.html) locally to compare the planting, materials and geometry with the winter painting. Use Rear B to check depth, then inspect the stair and road at eye level. The [rear study](docs/rear_study.md) records the camera assumptions and historical geometry. The latest accepted rear design is in the [current state](docs/current_state.md).

## What has been verified

The published December 12 seven-layer campus had **1,173 meshes and 6.86 million triangles**. The reopened Blender scene passed the route checks at 825 positions across 27 waypoints and three stair systems. All nine door sockets and seven reserved interior volumes remain clear. The study includes 74,000 individual roof slates. Additional probes check the opening into the Hall, the first ramp paving and glass on both eastern lantern towers.

**Phase 1, Gate 2 awaits visual approval of placement and proportions.** The latest owner-accepted detailed assembly defines the visual design for reviewed features. The lightweight greybox records the last promoted layout. See [pending layout changes](docs/rear_checklist.md#greybox-sync) and [how the two builds stay in sync](AGENTS.md#keep-the-greybox-current). The interiors remain reserved. Window backs, intersecting masonry and foliage close to the walk still need work before modular production, material baking, collision and Unreal import. See [the review and measurements](docs/visual_study.md) and [machine-readable results](renders/study/metrics.json).

## Rebuild the study

The [current state](docs/current_state.md#verified-and-outstanding) records the local verification and checkpoint blockers. The commands below describe the approved rebuild workflow.

Use Python 3.11 or newer for the host tools. The render workflow was tested on macOS with Blender 5.3.1, Apple Metal, Make and a C compiler. Run from the repository root. With uv, the first two commands can be replaced by `uv venv --python 3.12` and `uv pip install -r requirements.txt`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make reproduce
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
