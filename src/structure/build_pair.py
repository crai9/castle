"""Stage two standalone scenes. Never overwrite an installed or reviewed file."""

# ruff: noqa: E402
import gc
import json
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "src/verify")]

from src import receipts
from src.incremental import blender as replay
from src.incremental.store import STEMS, Study, fingerprint, require
from src.structure import blender, packet, release, spatial
from study import check


def gates(scene, stem):
    result = {"mesh": check.audit.audit_gate1_mesh_hygiene(check.SPEC)}
    rc = check.audit.SceneRaycaster(exclude_humans=True)
    result["route"] = check.audit.audit_gate2_walkthrough(check.SPEC, rc)
    result["sockets"] = check.audit.audit_gate3_interior_sockets(check.SPEC, rc)
    if stem == "candidate":
        layers = scene["study_layers"].split(",")
        result["legacy_east_positions"] = check.exterior_joins(rc, layers)
        result["exterior_joins"] = check.exterior_joins(
            rc, layers, east_translation=spatial.EAST_TRANSLATION
        )
        result["west_approach"] = check.portal.check(rc)
    del rc
    gc.collect()
    release.verify_gates(stem, result)
    return result


def stage(db, chain, folder, stem, version):
    path = folder / (release.FILES[stem] + ".blend")
    layout = folder / "castle_greybox.blend"
    print("Building", stem, version[:16], flush=True)
    scene = blender.assemble(stem, db=db, chain=chain, layout=layout)
    before = blender.inventory(scene)
    bpy.context.preferences.filepaths.save_version = 0
    require(not path.exists(), "Existing staging output")
    result = bpy.ops.wm.save_as_mainfile(
        filepath=str(path), copy=True, compress=True, relative_remap=False
    )
    require("FINISHED" in result, f"Cannot save {path}")
    scene = replay.open_file(path)
    revision = chain[-1]
    report = blender.inventory(scene)
    role = "detail" if stem == "candidate" else "layout"
    require(
        report == before
        and scene.get("structure_packet") == revision["sha256"]
        and scene.get("structure_role") == role
        and scene.get("structure_version") == version,
        f"Saved {stem} differs from memory",
    )
    inspected = replay.validate(
        db, scene, revision, stem, False, fingerprint(report["signatures"])
    )
    if stem == "candidate":
        require(
            scene["study_source"] == packet.digest(layout),
            "Detail points at a different layout",
        )
    viewport = blender.verify_overview()
    viewport["lake_shader"] = blender.water(scene)
    arrays = path.with_suffix(".npz")
    np.savez_compressed(arrays, **replay.structural(scene, stem))
    print("Reopened", stem, inspected, flush=True)
    checks = gates(scene, stem)
    controls = release.survey(arrays, stem, report["reserves"], db, revision)
    payload = dict(
        sha256=packet.digest(path),
        stem=stem,
        role=role,
        layout=packet.digest(layout),
        version=version,
        revision=revision["sha256"],
        export_sha256=packet.digest(arrays),
        replay=inspected,
        inventory=report,
        viewport=viewport,
        gates=checks,
        controls=controls,
    )
    path.with_suffix(".json").write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n"
    )
    print("Checked", stem, controls["spatial"], controls["channel"], flush=True)


def record(folder, db, chain):
    originals = [
        db.study / name / file
        for name in spatial.OPTIONS
        for stem, field in STEMS.items()
        for file in (stem + "-edits.json", field + ".npz", stem + ".blend")
    ]
    source = [ROOT / path for path in packet.sources()]
    source.extend(ROOT / path for path in release.inputs()["routes"])
    source.extend(
        db.control(stem, kind) for stem in STEMS for kind in ("blend", "raw", "arrays")
    )
    source.extend(db.folder(row["name"]) / "delta.json" for row in chain)
    receipts.record(
        ROOT,
        folder,
        "build",
        source + originals,
        [f for f in folder.iterdir() if f.is_file()],
    )


def main():
    replay.gpu()
    db = Study()
    chain = packet.prepared(db)
    version = packet.version(packet.sources())
    out = ROOT / "build/structure/pairs" / version[:16]
    if out.exists():
        release.check_pair(out)
        print("Reused checked pair", out)
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(
        tempfile.mkdtemp(prefix=".stage-" + version[:16] + "-", dir=out.parent)
    )
    print("Staging", staging, flush=True)
    for stem in STEMS:
        stage(db, chain, staging, stem, version)
    release.check_pair(staging, repeat=False)
    require(
        packet.version(packet.sources()) == version,
        "Structural inputs changed during build",
    )
    require(not out.exists(), "Concurrent pair build")
    staging.rename(out)
    record(out, db, chain)
    print("Ready for local review", out)


if __name__ == "__main__":
    main()
