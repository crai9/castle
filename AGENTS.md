# AGENTS.md — Gothic Hilltop Castle (Blender 5.2.1 → Unreal Engine 5)

## Objective
Build a modular, 1:1 human-explorable, photorealistic Gothic castle campus for **Unreal Engine 5** using deterministic Python (`bpy`) scripts in **Blender 5.2.1 LTS**, grounded strictly in two reference plates: `reference/above.png` and `reference/below.png`.

The project evolves incrementally: lock the full exterior campus layout first, detail one zone at a time starting with Hero Zone #1 (`Z01_GreatHall_Courtyards`), and reserve watertight exterior shells (`1.6m–2.0m` wall thickness) and portal sockets so full walkable interiors snap in later without rebuilding exteriors.

## Context Pointers (Load on Demand)
- Before a Phase 1 modeling pass or Gate 2 review, read the [current checkpoint, frozen-camera measurements and reproduction command](docs/phase1_gate2.md).
- **Before writing any `bpy` script or export code:** read `docs/blender_env.md` (probed Blender 5.2.1 APIs, Apple M3 Pro Metal GPU setup, UE5 axis/normal/collision/ORM/texel conventions).
- **Before editing layout, building placement, or zone ownership:** read `docs/reference_reconciliation.md` and `specs/masterplan.json` (single source of truth for coordinates, terrain tiers, 32 structures, 9 interior sockets, 15 walkthrough waypoints, and reference cameras).
- **Before creating modular assets, LODs, or baked PBR materials:** read `specs/kit_catalog.json` (shared tileable/trim-sheet material IDs, module dimensions, LOD0–LOD2 triangle budgets, `UCX_` collision specs).
- **Before running or editing automated QA:** read `src/verify/audit_phase1.py` and `renders/phase1/audit_report.json`.

## Core Invariants & Gotchas
- **Strict 2-Reference Scope:** All geometry, cameras, and lighting derive solely from `reference/above.png` and `reference/below.png` across 3 zones (`Z01_GreatHall_Courtyards`, `Z02_SunkenLawn_CragAscent`, `Z03_GrandTowers_EastSkyline`). Exclude `reference/night.png` and omit any unreferenced wings (Curved Rotunda, North Curtain Wall, invented rear cloisters).
- **Single-Plate Ownership per Zone:** `above.png` and `below.png` are concept plates, not CAD renders of one identical mesh. Treat `above.png` as the authoritative proportion/placement source for `Z01`, and `below.png` as the authoritative source for `Z02` ascent and `Z03` skyline. Resolve transitions cleanly at zone seams rather than warping `Z01` proportions to chase minor concept differences in `below.png`.
- **Measure with Grids & Edge Overlays:** Before setting or adjusting building proportions, overlay a labeled pixel coordinate grid on cropped regions of `reference/above.png` / `reference/below.png`. Verify alignment using high-contrast wireframe/edge overlays on the reference plates (muddy 50% translucent fills mask placement drift).
- **Blender 5.2.1 Runtime:** Binary is `/Applications/Blender.app/Contents/MacOS/Blender` (Python `3.13.13` + `numpy` only; no `PIL`/`yaml`/`matplotlib`). Use JSON for specs, `BLENDER_EEVEE` or `CYCLES` (Metal GPU), `AgX` color management, and omit deprecated `Material.use_nodes = True`. On macOS, invoke headless Blender and `qlmanage` with `BypassSandbox: true` (sandbox blocks Metal/QuickLook).
- **Unreal Engine 5 Contract:** `1 Blender unit = 1.0m = 100 UE cm`, applied `(1,1,1)` scale, outward manifold normals, DirectX (`-Y`) baked normal maps, ORM maps (`R=AO, G=Roughness, B=Metallic`), `UCX_<Mesh>_XX` convex collisions, `1.80m × 0.34m` player capsule clearance, stair risers `≤ 0.19m`, treads `≥ 0.30m`, and `10.24 px/cm` texel density on walkable surfaces.
- **Git Discipline:** Commit specs, Python generators, and curated QA renders cleanly; keep `build/*` (generated `.blend`/`.glb`/`.fbx`/`.usd`) ignored and reproducible from code.

## Phased Roadmap & Completion Gates

Every phase ends at a **Human Approval Gate**. Advance only after every automated check passes and the user signs off visually.

### Phase 0 — Environment Probe, Reference Analysis & Masterplan *(Gate 1)*
- **Work:** Probe local Blender APIs; measure 1:1 scale from `below.png` (~24 `1.75m` figures) and `above.png`; author `docs/reference_reconciliation.md`, `specs/masterplan.json`, `specs/kit_catalog.json`, and 2D schematic `renders/phase0_plan.png`.
- **Completion Criterion:** Every building visible in `above.png` and `below.png` (within scope) is catalogued with exact shape, height, zone ownership, and non-overlapping plan/elevation placement, and approved by the user.

### Phase 1 — Playable Greybox Massing & Reference Match *(Gate 2 — Current)*
- **Work:** Generate terrain (`T0`–`T5`), playable ascent (`Z02`), campus massing (`Z01`, `Z03`), watertight `Interior_Volumes`, and locked QA cameras into `build/castle_greybox.blend`; render reference edge/silhouette overlays, orthos, and `1.65m` eye-level walkthrough strip (`renders/phase1/`).
- **Required Greybox Accuracy:** Lock exact building placement, primary massing ratios (width : length : eave : ridge, spire/tower heights, roof pitches), major facade projections/recesses (e.g., Great Hall projecting west bay, 5-lancet window envelope, 9-arch gallery depth), and playable clearances. Defer carved ornament, tracery, masonry joints, UVs, and textures to Phases 2–3.
- **Completion Criterion:** `src/verify/audit_phase1.py` passes all 4 gates (`0` mesh/normal/scale errors, `0` walkthrough capsule/stair failures, `9/9` unobstructed interior sockets with `1.6–2.0m` walls, exact camera/render lock) **and** user confirms building placement and primary proportions match `above.png` and `below.png` on high-contrast overlays.

### Phase 2 — Modular Architectural Kit (One Zone at a Time, Hero #1: `Z01`) *(Gate 3)*
- **Work:** Build grid-snapping modular libraries (`build/libs/kit_*.blend`) with LOD0–LOD2 meshes, clean UVs at target texel density, and `UCX_` collision proxies for `Z01_GreatHall_Courtyards` first; assemble `build/castle_master.blend` via Collection Instances / Library Linking while keeping `Z02`/`Z03` in greybox.
- **Completion Criterion:** All `Z01` hero silhouettes, Gothic tracery, flying buttresses, pinnacles, stairs, gardens, and bastion details match `above.png` under close-up QA renders; instancing ratios, triangle budgets, LOD transitions, and `UCX_` collisions pass automated audit.

### Phase 3 — Baked UE5 PBR Trim Sheets, Weathering & Environment Lighting *(Gate 4)*
- **Work:** Author procedural weathered limestone, slate, carved Gothic trim, timber, iron, glass, and foliage in Blender 5.2.1; bake deterministic tileable PBR maps and 4K Gothic trim sheets (`BaseColor`, `ORM`, DirectX `Normal_DX`) to `assets/textures/`; drive moss/grime/tone variation via vertex colors (`R/G/B`); validate albedos in a calibrated `LookDev` scene (18% grey, chrome, Macbeth chart under `AgX` / `Khronos PBR Neutral`) across `LIGHT_GOLDEN_HOUR` (`above.png`) and `LIGHT_OVERCAST_DAY` (`below.png`).
- **Completion Criterion:** Zero Blender-only unbaked shader nodes on exportable materials; stone/slate albedos fall within physically valid sRGB ranges; beauty renders match reference lighting moods and material breakup.

### Phase 4 — Automated UE5 Export & Round-Trip Verification *(Gate 5)*
- **Work:** Export modular kits and assembled `Z01` to glTF 2.0 (`.glb`), FBX (with `UCX_` hulls), and USD (instanced campus); run `src/verify/` round-trip re-import audit confirming intact PBR maps, preserved pivots, texel density (`±15%`), draw-call budgets, and zero unbaked nodes.
- **Completion Criterion:** Exported assets pass round-trip audit and import cleanly into Unreal Engine 5 at 1:1 scale with working collisions and materials.

### Phase 5 — Incremental Expansion (Outer Zones & Walkable Interiors)
- **Work:** Repeat Phases 2–4 for `Z02_SunkenLawn_CragAscent` (Milestone #2) and `Z03_GrandTowers_EastSkyline` (Milestone #3), then author walkable room modules (Great Hall interior, Keep, Gatehouse, Towers) snapping directly into the pre-verified `interior_sockets` and `Interior_Volumes`.
- **Completion Criterion:** Each new zone or interior passes the same playability, socket-continuity, PBR, and UE5 export gates without regressing completed zones.
