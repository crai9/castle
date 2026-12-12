# Blender and Unreal Engine environment

## Current runtime · 12 December 2026

The installed binary at `/Applications/Blender.app/Contents/MacOS/Blender` reports **Blender 5.3.1**, build `6dba84d904e6`, with Python 3.13.13 and NumPy. The working greybox was reopened and checked in that version. The [visual study](visual_study.md) also exercised Cycles on the 18-core M3 Pro Metal GPU, AgX, generated packed image channels, mesh UV layers, the mist pass and the compositor effects API (`scene.compositor_effects` with a `CompositorNodeTree`). It uses the same binary and macOS service access described below. Keep Pillow in the host interpreter.

The UE conventions remain the project contract. Exporters and round-trip behaviour still need a fresh probe on 5.3.1 before production export.

## Historical probe · Blender 5.2.1 LTS · 5 December 2026

## 1. Local Blender Binary & Runtime
- **Executable:** `/Applications/Blender.app/Contents/MacOS/Blender`
- **Version:** `Blender 5.2.1 LTS` (`(5, 2, 1)`, hash `9e2066aef7ef`, built `2026-08-25`)
- **Bundled Python:** `3.13.13` (`/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13`)
- **Available Python Libraries (bundled):** Standard library + `numpy` (`PIL`, `yaml`, `matplotlib` are **not** bundled).
  - **Architectural decision:** All machine-readable specs (`specs/masterplan.json`, `specs/kit_catalog.json`) use **JSON** so every Blender `bpy` script loads them with stdlib `json` and zero external pip dependencies.
- **CLI Execution Note (macOS):** Headless Blender requires Metal/macOS system service access; invoke with `--background --factory-startup` outside restricted sandboxes.

## 2. Verified Blender 5.2.1 `bpy` APIs
- **Render Engines (`scene.render.engine`):**
  - `BLENDER_EEVEE` (Note: `BLENDER_EEVEE_NEXT` from 4.x was removed in 5.x and raises `TypeError`.)
  - `BLENDER_WORKBENCH`
  - `CYCLES`
- **Cycles Hardware Acceleration:**
  - Verified device: `Apple M3 Pro (GPU - 18 cores)` (`METAL`, enabled).
  - Configure via `bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'METAL'` and `scene.cycles.device = 'GPU'` for fast Cycles renders and PBR texture baking.
- **Color Management (`scene.view_settings`):**
  - Verified `view_transform` options: `AgX`, `Khronos PBR Neutral`, `Standard`, `Filmic`.
  - Verified `AgX` looks: `None`, `AgX - Base Contrast`, `AgX - Medium High Contrast`, `AgX - High Contrast`, `AgX - Punchy`.
  - **Pipeline defaults:** `AgX` + `AgX - Medium High Contrast` for beauty/mood QA renders; `Khronos PBR Neutral` for albedo calibration verification.
- **Shader & Material Deprecations:**
  - `Material.use_nodes` emits a `DeprecationWarning` in 5.2.1 ("expected to be removed in Blender 6.0"). Materials have node trees enabled by default in 5.2.1—avoid setting `mat.use_nodes = True` unless needed for backwards compatibility.
  - Verified `BSDF_PRINCIPLED` key sockets: `Base Color`, `Metallic`, `Roughness`, `IOR`, `Alpha`, `Thin Wall`, `Normal`, `Diffuse Roughness`, `Specular IOR Level`, `Coat Weight`, `Coat Roughness`, `Emission Color`, `Emission Strength`.

## 3. Verified Exporters & Unreal Engine Conventions
All three target exporters are verified present in Blender 5.2.1:
- **glTF 2.0:** `bpy.ops.export_scene.gltf` (recommended primary modular & UE 5.4+ Interchange format; supports `export_vertex_color='MATERIAL'`, `export_all_vertex_colors=True`, `export_materials='EXPORT'`).
- **FBX:** `bpy.ops.export_scene.fbx` (recommended when bundling explicit `UCX_<MeshName>_XX` convex collision meshes alongside static meshes; use `mesh_smooth_type='FACE'`, `apply_unit_scale=True`, `global_scale=1.0`).
- **USD:** `bpy.ops.wm.usd_export` (recommended for full-campus instanced scene assembly into Unreal Engine's USD Stage; supports `use_instancing=True`, `export_mesh_colors=True`, `generate_materialx_network=True`).

### Unreal Engine Asset Standards
| Parameter | Convention |
|---|---|
| Unit Scale | `1 Blender unit = 1.0 meter = 100 UE cm` (applied scale `(1, 1, 1)` on all meshes) |
| Up / Forward Axes | Blender `Z-Up`, `-Y` South / `+Y` North (exporter converts cleanly to UE left-handed Z-Up) |
| Normal Map Channel | **DirectX (`-Y` green channel)** on all baked maps exported to UE (`assets/textures/*_N_DX.png`) |
| ORM Packed Maps | `R = Ambient Occlusion`, `G = Roughness`, `B = Metallic` (`Linear` color space) |
| Vertex Color Channels | `R = Moss / Lichen (upward normals)`, `G = Damp Grime / Runoff Streaks`, `B = Stone Tonal / Mortar Wear`, `A = Reserved / Foliage Wind Weight` |
| Collision Naming | `UCX_<StaticMeshName>_01`, `UCX_<StaticMeshName>_02`, ... (convex hulls only) |
| Texel Density | `10.24 px/cm` (`1024 px/m`) for hero & player-walkable surfaces; `5.12 px/cm` (`512 px/m`) for upper towers/roofs/distant cliffs |
| Playable Human Capsule | Height `1.80m`, Radius `0.34m` (UE Third-Person default `176cm–180cm` + camera margin) |
| Playable Clearances | Doorways `≥ 2.60m H × 1.40m W`; Corridors/Walkways `≥ 3.00m W`; Stairs riser `≤ 0.19m`, tread `≥ 0.30m` |
| Structural Wall Thickness | Exterior buildings `1.60m`; Major fortress/keep walls `2.00m` (watertight for future interiors) |
