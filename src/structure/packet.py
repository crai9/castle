"""Content-addressed geometry shared by Blender's two representation builders.

Both profiles consume the same neutral R4 study and paired change recipe.
A structural solid is emitted once. Its actual buffers are reused in detail.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess

from src.incremental.store import ROOT, STEMS, Study, publish, read, require, split
from src.study.provenance import digest as digest

from . import spatial

BASE = "CommonZ"


def sources():
    paths = [
        ROOT / "specs/masterplan.json",
        ROOT / "specs/study/structure.json",
        ROOT / "requirements-study.lock",
        ROOT / "src/study/surfaces.py",
        ROOT / "src/study/portal.py",
        ROOT / "src/study/check.py",
        ROOT / "src/verify/audit_phase1.py",
        ROOT / "src/verify/walk_evidence.py",
        ROOT / "src/verify/structure_inputs.py",
        ROOT / "studies/lake/reconstruction/landmarks.json",
        ROOT / "studies/lake/reconstruction/r4/code/channel4.py",
        ROOT / "studies/lake/reconstruction/r4/code/planting.py",
    ]
    for prefix in (
        "src/structure",
        "src/incremental",
        "src/greybox",
        "src/rear",
        "specs/rear",
    ):
        paths.extend(
            p
            for p in (ROOT / prefix).rglob("*")
            if p.suffix in (".py", ".json") and not p.name.startswith("test_")
        )
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(paths)}


def version(inputs):
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def geometry():
    """The remaining masses, full terrain, water and oval are already in CommonZ."""
    from . import supports

    yield "Skybridge", supports.bridge(), "both"
    yield "Keep", supports.keep(), "both"
    yield "Skybridge", supports.returns(), "layout"


def records(groups):
    from .mason3 import Store

    seen = set()
    for label, store, kind in groups:
        for name, parts in store.data.items():
            for decor in (False, True):
                elements = [p for p in parts if p[-1] == decor]
                if not elements:
                    continue
                role = "detail" if decor else kind
                key = name + "_Dress" if decor and len(elements) < len(parts) else name
                if key in seen or len(key.encode()) > 63:
                    raise ValueError(
                        f"Conflicting or truncated Blender object name {key}"
                    )
                seen.add(key)
                part = Store(False)
                part.data[key] = elements
                _, a = next(part.arrays())
                yield key, role, label, a


def child(db, name, parent, edits):
    from src.incremental.recipe import derive

    recipe = dict(parent=parent, parent_sha256=db.manifest(parent)["sha256"], **edits)
    path = db.output / "recipes" / (name + ".json")
    if not path.exists():
        publish(path, (json.dumps(recipe, indent=2) + "\n").encode())
    require(read(path) == recipe, f"Conflicting recipe for {name}")
    if not (db.folder(name) / "delta.json").exists():
        derive(db, name)
    revision = db.verify(name)
    require(revision["parent_sha256"] == recipe["parent_sha256"], "Parent changed")
    return revision


def validate_parents(db):
    from src.incremental.reconstruction import bootstrap

    controls = read(spatial.CONTROL)
    require(controls["schema"] == 2, "Unsupported promotion control")
    for name in spatial.OPTIONS:
        if not (db.folder(name) / "delta.json").exists():
            bootstrap(db, name)
        require(
            db.verify(name)["sha256"] == controls["parents"][name],
            f"Changed {name} parent",
        )
    edits = {stem: dict(remove=spatial.inventory(stem)[1]) for stem in STEMS}
    revision = child(db, BASE, "Z", edits)
    require(
        revision["sha256"] == controls["parents"][BASE], "Incorrect shared inventory"
    )
    return revision


def prepare():
    """Host entry point. Derive both profiles together from one verified neutral layer."""
    from . import interfaces, plan

    require(
        spatial.ARCHIVE == ROOT,
        "Only stage shared structural edits from the primary checkout",
    )
    db = Study()
    inputs = sources()
    base = validate_parents(db)
    groups = {}
    for stem in STEMS:
        model = db.arrays(BASE, stem)
        spatial.measure(model, stem)
        groups[stem] = split(model)
    changes = interfaces.compile_meshes(db, records(geometry()), groups)
    for stem, moves in interfaces.translations(plan.TRANSLATIONS).items():
        if moves:
            changes[stem]["move"] = moves
    revision = base
    if any(changes.values()):
        revision = child(db, "Structure" + version(inputs)[:16], BASE, changes)
    require(inputs == sources(), "Structural inputs changed during preparation")
    stamp = ROOT / "build/structure/packets" / version(inputs) / "pair.json"
    publish(
        stamp,
        (
            json.dumps(
                dict(sources=inputs, name=revision["name"], sha256=revision["sha256"]),
                sort_keys=True,
            )
            + "\n"
        ).encode(),
    )
    return revision


def prepared(db):
    """Load the matching packet. Use host NumPy to compile missing revisions."""
    inputs = sources()
    path = db.root / "build/structure/packets" / version(inputs) / "pair.json"
    if not path.exists():
        require(db.root == ROOT, "Missing primary geometry packet")
        host = os.environ.get("CASTLE_HOST_PYTHON") or ROOT / ".venv/bin/python"
        subprocess.run(
            [os.fspath(host), "-B", "-m", "src.structure.packet"], cwd=ROOT, check=True
        )
    revision = read(path)
    require(revision["sources"] == inputs, "Stale structural plan")
    chain = db.layers(revision["name"])
    control = read(spatial.CONTROL)["parents"]
    require(
        len(chain) in (2, 3)
        and [r["sha256"] for r in chain[:2]] == [control["Z"], control[BASE]],
        "Wrong root",
    )
    require(
        chain[-1]["sha256"] == revision["sha256"]
        and revision["name"] in (BASE, "Structure" + version(inputs)[:16]),
        "Changed build recipe",
    )
    return chain


if __name__ == "__main__":
    result = prepare()
    print("Shared revision", result["name"], result["sha256"])
