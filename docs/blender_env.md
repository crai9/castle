# Blender and Unreal conventions

## Tested environment

On 12 December 2026 the project ran in Blender **5.3.1** (build `6dba84d904e6`) on an Apple M3 Pro with an 18-core GPU. The app lives at `/Applications/Blender.app/Contents/MacOS/Blender`. Override the path with `BLENDER="/path/to/Blender"` on Make commands. All sessions use [one Blender queue per machine](parallel.md#one-blender-queue), including custom invocations. Headless Blender needs macOS services and Metal access. **Use Metal for all Mac renders** — in a restricted sandbox use the approved external execution path. Do not silently fall back to CPU; if Metal/GPU is unavailable or fails to initialize, stop and tell the owner there is a problem.

- Blender bundles Python 3.13.13 and NumPy. Use JSON, the standard library and Blender modules for scene scripts. The separate host environment supplies Pillow and NumPy for image intake and publishing. See [setup](../README.md#rebuild-the-study). Override the host with `PYTHON=/path/to/python` on Make commands.
- [Assembly](../src/study/build.py) uses Cycles on Metal, three diffuse bounces, AgX with Medium High Contrast and a procedural world. A finite volume called `STUDY_ValleyAir` scatters light through the scene. The volume displays as wire and has no surface shader. Use the scripted views to switch the sun, cloud field, exposure and air density together. Selecting a camera in Blender alone leaves the current lighting in place.
- [Materials](../src/study/surfaces.py) use four generated swatches and a separate foliage atlas. [The roof builder](../src/study/roofing.py) clips individual slates to eligible sloping faces and keeps the deck below. The solid viewport shows the underlying geometry. Render in Cycles to evaluate masked leaves, bevels, grime, relief and reflections. EEVEE uses `BLENDER_EEVEE`. Materials already have node trees. Omit the deprecated `Material.use_nodes` assignment.
- [Visibility](../src/greybox/plate_visibility.py) compiles [the rasteriser](../src/verify/visible_faces.c) with `cc` into `build/` as needed. The cyan overlay shows visible boundaries, creases and depth changes. It omits dense planting, the air boundary and individual slates for legibility. The roof decks and architectural edges remain visible.
- On this Mac, CPU Cycles can produce black patches at coplanar greybox faces and runs several times slower than Metal. Use Metal for all working and reference renders. Stop if Metal is unavailable.

## Windows render worker

The [automatic review workflow](render_worker.md) prefers Windows Blender 5.3.1 on the RTX 4080 with OptiX only. It stops on device mismatch or failure. Keep both images of each review pair on one backend.

## Unreal contract

| Area | Project convention |
| --- | --- |
| Scale and axes | 1 Blender unit = 1 metre = 100 UE cm. Apply scale (1, 1, 1). Z up, +Y north, +X east. Lawn at Z = 0. |
| Construction | Closed outward-facing solids. Exterior walls 1.6 m, fortress walls up to 2.0 m. Protect portal sockets and reserved volumes. Only tagged leaf and grass cards receive the study's open-surface exception. |
| Traversal | Capsule height 1.80 m, radius 0.34 m, eye height 1.65 m. Doors at least 2.60 m high by 1.40 m wide. Walkways at least 3 m wide. Rise ≤ 0.19 m, tread ≥ 0.30 m. |
| Modules | Follow the [kit catalogue](../specs/kit_catalog.json) for pivots, material IDs, LOD0–LOD2 triangle budgets and convex `UCX_<StaticMeshName>_XX` hulls. |
| UV density | 10.24 px/cm on hero and walkable surfaces, 5.12 px/cm on distant roofs, towers and cliffs. Tolerance ±15%. |
| Baked maps | Base colour, DirectX normals (−Y green) and linear ORM with ambient occlusion in R, roughness in G and metallic in B. Bake procedural effects before export. |
| Vertex colour | R for moss, G for grime, B for stone variation, A reserved for foliage wind. |

Before production export, verify the installed glTF, FBX and USD operators on this Blender build. Test pivots, axes, hierarchy, materials, normals, collision, UVs and scale by reimporting the assets and inspecting them in UE5. The exterior study has no production export certification.
