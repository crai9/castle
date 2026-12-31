"""Compile one shared plan into a child of the neutral R4 model."""

from hashlib import sha256
from io import BytesIO

import numpy as np

from src.incremental.reconstruction import slots
from src.incremental.store import STEMS, publish, read, require
from .spatial import alternative


def translations(rows):
    edits = {stem: {} for stem in STEMS}
    for layout, detail, delta in rows:
        require(layout and detail, "Pair every translation across both scenes")
        xyz = np.asarray(delta, dtype=float)
        require(
            xyz.shape == (3,) and np.isfinite(xyz).all() and np.any(xyz),
            "Invalid translation",
        )
        for stem, names in zip(STEMS, (layout, detail), strict=True):
            require(
                isinstance(names, (tuple, list)),
                "List all affected objects for each profile",
            )
            for name in names:
                require(
                    not alternative(name) and name not in edits[stem],
                    f"Duplicate or optional mesh {name}",
                )
                edits[stem][name] = xyz.tolist()
    return edits


def compile_meshes(db, records, profiles):
    """Only issue a replacement when the live generator differs from the parent.

    Unchanged supports keep the reviewed UVs, material slots and collections.
    Changed structural solids use a single payload in both representations.
    """
    palette = {stem: read(db.control(stem, "raw"))["materials"] for stem in STEMS}
    changes = {stem: {} for stem in STEMS}
    for name, role, _, mesh in records:
        require(
            role in ("both", "layout", "detail") and not alternative(name),
            f"Unknown or optional solid {name}",
        )
        arrays = {
            k: np.ascontiguousarray(mesh[k], dtype=t)
            for k, t in (("v", "<f4"), ("f", "<i4"), ("mi", "<i4"))
        }
        data = BytesIO()
        np.savez_compressed(data, **arrays)
        raw = data.getvalue()
        for stem in STEMS:
            if role not in ("both", "detail" if stem == "candidate" else "layout"):
                continue
            initial = profiles[stem].get(name)
            if initial and all(
                np.array_equal(arrays[key], a) for key, a in zip(("v", "f"), initial)
            ):
                continue
            filename = sha256(raw).hexdigest() + ".npz"
            publish(db.output / "recipes" / filename, raw)
            op = "replace" if initial else "add"
            changes[stem].setdefault(op, {})[name] = dict(
                file=filename,
                materials=slots(mesh["mats"], palette[stem], stem == "candidate"),
                solids=int(mesh["solids"]),
            )
    return changes
