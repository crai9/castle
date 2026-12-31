# Incremental geometry

Use this workflow for a private edit based on either [R4 placement](../studies/lake/reconstruction/DECISIONS.md). J remains the approved lake control. Q is the common experimental input. Keep the winter Z and eastern Z2 branches separate.

## Choose the smallest output

| Need | Action | Additional data |
| --- | --- | --- |
| Test geometry or score a new idea | Derive a revision and run a named score | One manifest and any new object arrays |
| Inspect in Blender on this Mac | Build a linked preview | Two small Blender files and a receipt |
| Send through normal remote review or test a standalone scene | Materialize only the selected revision | A full standalone pair |
| Return to the previous version | Select the parent revision | None |

Run [host checks](health.md), `make sessions`, `make disk` and `make refs-complete` first. All outputs live under ignored `build/incremental/`. A linked preview depends on the entire chain of parent previews and Q. Keep it local. Only send a verified standalone file through the existing [review queue](render_worker.md). These commands never render, publish or promote.

## Start from a frozen pair

The current local workspace already has Z and Z2. Verify them with the first command. Use the second command only to import the original R4 records in a workspace with the private inputs and target scenes available.

```sh
.venv/bin/python -B -m src.incremental verify Z Z2
.venv/bin/python -B -m src.incremental build Z Z2
```

Import compares the byte pins for corrected Q, the R4 edit reports, their recorded Blender files, packet arrays and designs. It keeps one compressed payload per distinct change. The measured geometry exports must reconstruct exactly from the saved arrays including the original vertex order, triangle owners and names. The Q array snapshot predates the service stair correction. The root changeset carries the corrected triangles. Q in Blender already has the correction.

## Generate one change

Choose a fresh name. Generate a JSON recipe under `build/incremental/recipes/` with the same name. The example below is a **technical test only**. It moves one mesh by 125 mm in a new revision. It does not position the rest of a building or request review.

```sh
.venv/bin/python -B - <<'PY'
import json
from pathlib import Path
from src.incremental import Study

parent = Study().manifest("Z")
plan = {"move": {"R4_HighLantern": [0.125, 0, 0]}}
path = Path("build/incremental/recipes/OffsetTest.json")
path.parent.mkdir(exist_ok=True, parents=True)
with path.open("x") as stream:
    json.dump({"parent": "Z", "parent_sha256": parent["sha256"],
               "candidate": plan, "layout": plan}, stream)
PY
.venv/bin/python -B -m src.incremental derive OffsetTest
.venv/bin/python -B -m src.incremental verify OffsetTest
.venv/bin/python -B -m src.visual_score --models Q Z --delta OffsetTest --run OffsetTest
```

Supply both `candidate` and `layout` keys. Use `{}` when a model is unchanged. A generator may emit any combination of the following edits, once per object. The two models can have different object names. Include dependent slates, glazing, stair supports and other parts explicitly. The generator owns these choices.

| Key | Input |
| --- | --- |
| `move` | Object names mapped to world-space translations in metres. Mesh data and UVs stay shared. |
| `remove` | List of mesh names to omit from this revision. No object is removed from the parent file. |
| `replace` | Existing structural mesh names mapped to fresh geometry records. Supply the complete regenerated mesh and material slots. |
| `add` | New structural mesh names mapped to the same type of record. |

For example, a building generator can save just one mesh under the recipe directory.

```python
with (path.parent / "arches.npz").open("xb") as stream:
    np.savez_compressed(stream, v=np.asarray(vertices, dtype="f"),
                        f=np.asarray(triangles, dtype="i"), mi=np.asarray(material_slots, dtype="i"))
edit = {"replace": {"R4_HighLantern": {"file": "arches.npz",
        "materials": ["MAT_Greybox_Stone_Warm", "MAT_Greybox_Stone_Trim"],
        "landmark": "HL", "solids": 1}}}
```

Use world-space vertices of shape (N, 3), outward-facing triangle indices of shape (M, 3) and one zero-based material slot per triangle. Use the matching Q model's actual material names. The optional `landmark` key is an atlas code. Supply the scorer's `--labels` map for newly introduced names. Do not treat moves as automatic changes to routes, lighting, cameras or landscape contacts. Only triangle meshes without parenting, modifiers or constraints are supported by this edit path.

In Python, `from src.incremental import triangles` and `triangles("OffsetTest", "candidate")` return the structural `v`, `f`, `ids` and `names` arrays in memory. Use `"layout"` for the structural greybox. No fresh full-scene arrays are written. The same detail exclusions as the existing structural measurements apply. Check planting and detail separately.

## Open or materialize

```sh
WORKERS=1 .venv/bin/python -B -m src.incremental preview Z Z2 --compare
WORKERS=1 .venv/bin/python -B -m src.incremental preview OffsetTest
WORKERS=1 .venv/bin/python -B -m src.incremental materialize OffsetTest --scratch
```

These commands acquire the local Blender queue and require Metal. Open `build/incremental/OffsetTest/preview/candidate.blend` or its sibling `layout.blend`. Build preview ancestors first. Materialization replays from Q without requiring any preview. Omit `--scratch` only to retain the standalone pair in `materialized/`. Outputs are read-only. Repeating the same command validates the existing files. Use a fresh name for a different revision.

The queued builder reopens both files, checks model fingerprints, camera locks, scale, structural triangles and expected sharing. Host and Blender translations can differ by at most 0.1 mm from rounding. R4 roots require exact structural matches. The optional `--compare` mode for Z and Z2 also checks material assignment, UVs, visibility and landmark properties against the original scenes. Use `--scratch --compare` for a fresh test without retaining files.

## Local replay results

The four Z and Z2 previews reproduced 11,505,070 structural triangles with zero measured displacement. Appearance checks passed for all 8,437 object instances and all 36 camera locks held. The shared changes took 29.92 MB and the optional linked previews took 107.53 MB. The four original files total 1,311.97 MB and remain intact. These figures exclude Q, recipes and receipts. A separate temporary 125 mm move on one object in each Z model took an 887-byte manifest and 332 KB of linked previews.

The first Z preview receipt pins four earlier Python sources. Their exact versions are in `build/incremental/Z/preview-builder.zip`. A comparison with today's source tree will report that difference. The local `build/incremental/verification.json` records which inputs matched the archived sources. Every output matched its original receipt. Run `make check-incremental` to verify the geometry and repeat the receipt audit. It reports each Python input matched against the archive and still requires exact current bytes for every model, geometry array and output. It never extracts or executes archived code.

## Recovery and review

The immutable `delta.json` files pin the parent and reference the shared `objects/` pool. Retain the pool, ancestor manifests, Q models, raw signatures, Q arrays and [study pins](../studies/lake/reconstruction/requirements.json) together. Keep the source recipes and generated mesh inputs as provenance. `status.json` is a derived summary. Its shared byte count includes unique payloads and manifests once, excludes existing inputs and receipts, and reports linked previews separately. New edits have zero standalone reference bytes until independently measured.

Use [receipts and dependency checks](storage.md) before moving any dependency. Keep accepted scenes, trials and evidence intact. Switching to a parent has no side effects on descendants. A verified geometry replay does not check the walk, new contacts, appearance against the references or architectural plausibility. Follow the ordinary [iteration and review rules](workflows.md) for each new proposal.
