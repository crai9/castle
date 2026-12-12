# Gothic Hilltop Castle

A walk from a sunken lawn to a Great Hall 64 metres above it. This 1:1 castle campus is built in Blender 5.3.1 from two concept paintings and their detail studies. The long-term goal is an explorable environment in Unreal Engine 5.

![The Great Hall, formal garden and courtyards in low western sunlight](renders/study/above.jpg)

**Aerial view · 12 December 2026**  ·  [Original painting](reference/above.png)  ·  [Structural overlay](renders/study/above_edges.jpg)

The twin belfries frame the west bay. Along the south aisle, flying buttresses rise over a nine-arch gallery. The garden paths meet the courtyards below. Stone coursing, slate, ironwork and glass use the same material system across the buildings.

![The staircase climbing through woodland to the gatehouse, with the eastern towers above](renders/study/below.jpg)

**From the lawn**  ·  [Original painting](reference/below.png)  ·  [Structural overlay](renders/study/below_edges.jpg)

The lower view follows the ascent through planted slopes, rock outcrops and a gatehouse to the eastern towers and skybridge. Both views are Cycles renders of the same geometry, with daylight and atmosphere set for each painting.

## Along the route

| Grand stair | South court |
| --- | --- |
| ![The approach through the trees](renders/study/wp2.jpg) | ![Buttresses and aisle windows from the court](renders/study/court.jpg) |
| **Formal garden** | **Great Hall entrance** |
| ![Garden path and hedge opening](renders/study/garden.jpg) | ![Open oak doors under the west arch](renders/study/entry.jpg) |

Open [the comparison viewer](renders/study/index.html) **locally after cloning**. For a small checkout with the current images, use `git clone --depth 1 https://github.com/crai9/castle.git`. Drag the divider to compare the model with either painting or the measured greybox. Switch on **Structure** to check the outlines. The viewer also includes close views of the [west bay](renders/study/lancets.jpg), [flying buttresses](renders/study/flyers.jpg), [courtyard stair](renders/study/wp12.jpg) and [skybridge](renders/study/bridge.jpg).

## What has been verified

The detailed exterior has **629 meshes and 5.24 million triangles**. The reopened Blender scene passed the route checks at 825 positions across 27 waypoints and three stair systems. All nine door sockets and seven reserved interior volumes remain clear. A separate crossing test follows the west entrance from the plaza through the doorway.

**Phase 1 is open for visual review.** The next comparisons are the rear arcade, eastern roof junctions and right-hand cliff silhouette. The interiors remain empty. The dense foliage, intersecting masonry and window backs still need work before modular production, material baking, collision and Unreal import. See [the review and measurements](docs/visual_study.md) and [machine-readable results](renders/study/metrics.json).

## Rebuild the study

Use Python 3.11 or newer for the host tools. The render workflow was tested on macOS with Blender 5.3.1, Apple Metal, Make and a C compiler. Run from the repository root. With uv, the first two commands can be replaced by `uv venv --python 3.12` and `uv pip install -r requirements.txt`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make check
make study
```

`make check` runs without Blender. It validates the reference assignments, published inputs, recorded checks, images and links. `make study` starts with the small [layout checkpoint](build/castle_greybox.blend), builds all seven layers, renders the full set and reopens the new file for verification. Open `build/study/campus/castle_study.blend` in Blender. Press **F12** to see the rendered materials and foliage. The generated file stays local.

| To do this | Run |
| --- | --- |
| See which layers use a reference | `make plan SOURCE="reference/enhanced_crops/garden-above-crop.png"` |
| Preview two layers in parallel | `make preview LAYERS="hall court"` |
| Assemble and check geometry without rendering | `make draft` |
| Recheck the saved full study | `make verify` |
| Refresh the gallery after inspecting the new renders | `make review` |

## Add a reference

Drop a PNG anywhere under `reference/`. Run `make refs` to generate labelled grids. A new or changed image pauses the queue until someone reviews it. The agent working on the pass registers the image and assigns its visible features to the right layers. [Reference intake](docs/visual_study.md#reference-intake) explains how.

[Agent guide](AGENTS.md)  ·  [Blender and Unreal conventions](docs/blender_env.md)  ·  [Study source](src/study/build.py)
