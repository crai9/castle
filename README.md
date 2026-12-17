# Gothic Hilltop Castle

A walk from a sunken lawn to a Great Hall 64 metres above it. This 1:1 castle campus is built in Blender 5.3.1 from two concept paintings and their detail studies. The long-term goal is an explorable environment in Unreal Engine 5.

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

The [rear planting viewer](renders/rear/landscape/index.html) compares the landscaped slopes and approaches with the [textured buildings](renders/rear/textured/index.html). The [winter comparison](renders/rear/revision/index.html) shows the revised rear massing against Pass 5 and the original painting. See the [plan](renders/rear/revision/plan.png) and [build notes](docs/rear_study.md).

The separate [rear layout viewer](renders/rear/layout/index.html) compares three proposals against the winter painting and both original views. See the [Pass 2 findings](docs/rear_pass2.md) for the recommended arrangement and remaining uncertainties.

## What has been verified

The detailed exterior has **1,173 meshes and 6.86 million triangles**. The reopened Blender scene passed the route checks at 825 positions across 27 waypoints and three stair systems. All nine door sockets and seven reserved interior volumes remain clear. The study includes 74,000 individual roof slates. Additional probes check the opening into the Hall, the first ramp paving and glass on both eastern lantern towers.

**Phase 1, Gate 2 awaits visual approval of placement and proportions.** The authoritative greybox is unchanged. The interiors remain reserved. Window backs, intersecting masonry and foliage close to the walk still need work before modular production, material baking, collision and Unreal import. See [the review and measurements](docs/visual_study.md) and [machine-readable results](renders/study/metrics.json).

## Rebuild the study

Use Python 3.11 or newer for the host tools. The render workflow was tested on macOS with Blender 5.3.1, Apple Metal, Make and a C compiler. Run from the repository root. With uv, the first two commands can be replaced by `uv venv --python 3.12` and `uv pip install -r requirements.txt`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make check
make study
```

`make check` runs without Blender. It validates the reference assignments, published inputs, recorded checks, images and links. `make study` starts with the small [layout checkpoint](build/castle_greybox.blend), builds all seven layers, renders both native plates and twelve 1920 × 1080 views, then reopens the new file for verification. Open `build/study/campus/castle_study.blend` in Blender. Press **F12** to see the rendered materials and foliage. The generated file stays local.

| To do this | Run |
| --- | --- |
| See which layers use a reference | `make plan SOURCE="reference/enhanced_crops/garden-above-crop.png"` |
| Preview two layers in parallel | `make preview LAYERS="hall court"` |
| Assemble and check geometry without rendering | `make draft` |
| Recheck the saved full study | `make verify` |
| Refresh the gallery and write ten paired images to `build/study/campus/comparisons/` | `make review` |

## Add a reference

Drop a PNG anywhere under `reference/`. Run `make refs` to generate labelled grids. A new or changed image pauses the queue until someone reviews it. The agent working on the pass registers the image and assigns its visible features to the right layers. [Reference intake](docs/visual_study.md#reference-intake) explains how.

[Agent guide](AGENTS.md)  ·  [Blender and Unreal conventions](docs/blender_env.md)  ·  [Study source](src/study/build.py)
