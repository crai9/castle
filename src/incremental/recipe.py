"""Create a child revision from object edits only. No full output scene or numerical dump."""

from pathlib import Path
from zipfile import BadZipFile, ZipFile

import numpy as np

from src import storage
from src.incremental.store import DETAIL_ONLY, STEMS, geometry_hash, join, mesh_checked, read, require, split


def array_path(db, field):
    require(isinstance(field, str), "Expected a local mesh filename")
    path = Path(field)
    require(path.name == field and path.suffix == ".npz", f"Expected a recipe-local .npz file, got {field}")
    return db.safe(db.output / "recipes" / path)


def inventory(db, chain, stem):
    raw = read(db.control(stem, "raw"))
    keys = set(raw["signature"])
    for row in chain:
        model = row["models"][stem]
        keys.difference_update(model["remove"])
        keys.update(model["write"])
    return raw, keys


def compile_model(db, chain, stem, spec):
    require(isinstance(spec, dict) and spec.keys() <= {"move", "remove", "replace", "add"},
            f"Unknown {stem} recipe field")
    require(isinstance(spec.get("remove", []), list) and
            all(isinstance(spec.get(k, {}), dict) for k in ("move", "replace", "add")),
            "Expected a removal list and named mesh edits")
    raw, names = inventory(db, chain, stem)
    parent = chain[-1]
    groups = split(db.arrays(parent["name"], stem))
    requested = [k for rows in spec.values() for k in rows]
    require(all(isinstance(k, str) for k in requested), "Object names must be strings")
    require(len(requested) == len(set(requested)), f"Multiple edits to the same {stem} object")
    add = set(spec.get("add", {}))
    require(not add.intersection(names), f"Existing {stem} object. Use replace")
    require(set(requested) - add <= names - set(raw["locks"]), f"Unknown or protected {stem} object")
    require(all(k in groups or k.startswith(DETAIL_ONLY) for k in set(requested) - add),
            "Only structural meshes and their detail objects may be edited")
    drop = sorted(spec.get("remove", []))
    write, meshes = {}, {}
    for key, delta in spec.get("move", {}).items():
        d = np.asarray(delta)
        require(d.shape == (3,) and d.dtype.kind in "fiu" and np.isfinite(d).all() and np.any(d),
                f"Expected a nonzero XYZ translation in metres for {key}")
        write[key] = dict(op="move", source=key, delta=d.astype(float).tolist())
    for op in ("replace", "add"):
        for key, item in spec.get(op, {}).items():
            require(key.strip() == key and 0 < len(key.encode()) <= 63 and key.isprintable(), "Invalid mesh name")
            require(stem != "candidate" or not key.startswith(DETAIL_ONLY), "Expected a structural mesh name")
            require(op == "add" or key in groups, "Replace only scored structural objects")
            require("materials" in item and item.keys() <= {"file", "materials", "landmark", "solids"},
                    "Supply materials and supported mesh fields")
            materials = item["materials"]
            require(isinstance(materials, list) and materials and all(isinstance(m, str) for m in materials)
                    and set(materials) <= set(raw["materials"]),
                    f"Use material slots from the Q {stem}")
            landmark = item.get("landmark")
            require(landmark is None or isinstance(landmark, str) and
                    landmark in read(db.safe("studies/lake/reconstruction/landmarks.json")),
                    f"Unrecognised landmark for {key}")
            with np.load(array_path(db, item["file"]), allow_pickle=False) as data:
                require(sorted(data.files) == ["f", "mi", "v"], "Expected vertices, faces and slot indices")
                arrays = dict(data)
            mesh_checked(arrays, len(materials))
            require(arrays["f"].min() == 0 and arrays["f"].max() == len(arrays["v"]) - 1,
                    "Unused first or last vertex")
            point_set = arrays["v"].astype(np.float32)
            triangles = point_set[arrays["f"]]
            a, b, c = triangles.transpose(1, 0, 2)
            require(np.isfinite(point_set).all() and np.all(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 0),
                    f"Degenerate triangle in {key}")
            solids = item.get("solids", 1)
            require(type(solids) is int and solids > 0, "Expected a positive solid count")
            meshes[key] = db.put(**arrays)
            write[key] = dict(op="mesh", blob=meshes[key], group="Incremental geometry", materials=materials,
                              landmark=landmark, solids=solids, decor=False)
    change = dict(base_sha256=raw["scene"], remove=drop, write=write, structure=meshes,
                  reused=len(names - set(requested)), scene_bytes=0)
    db.update(groups, change)
    change["geometry_sha256"] = geometry_hash(join(groups))
    return change


def derive(db, name):
    """Resolve a pinned recipe and store only edits, never a fresh copy of a parent."""
    db.folder(name)
    path = db.safe(db.output / "recipes" / f"{name}.json")
    request_hash = db.digest(path)
    recipe = read(path)
    require(isinstance(recipe, dict) and set(recipe) == {"parent", "parent_sha256", *STEMS},
            "Supply the parent pin and both model edits")
    parent = recipe["parent"]
    db.folder(parent)
    require(parent.lower() != name.lower() and name.upper() not in ("Z", "Z2"), "Use a new child name")
    chain = db.layers(parent)
    require(chain[-1]["sha256"] == recipe["parent_sha256"], "Changed parent revision")
    require(all(isinstance(recipe[s], dict) for s in STEMS), "Each model must be an object")
    require(any(value for s in STEMS for value in recipe[s].values()), "Empty revision")
    inputs = [path, db.folder(parent) / "delta.json"]
    byte_count = 0
    for stem in STEMS:
        for op in ("replace", "add"):
            require(isinstance(recipe[stem].get(op, {}), dict), "Expected named mesh records")
            for item in recipe[stem].get(op, {}).values():
                require(isinstance(item, dict) and "file" in item, "Expected a mesh record with a file")
                f = array_path(db, item["file"])
                inputs.append(f)
                try:
                    with ZipFile(f) as archive:
                        byte_count += sum(a.file_size for a in archive.infolist())
                except BadZipFile as exc:
                    raise ValueError(f"Invalid mesh archive {f}") from exc
    storage.preflight(db.root, "new geometry changeset", storage.Estimate(arrays=2 * byte_count + 1_000_000))
    stamps = [db.digest(p) for p in inputs]
    require(stamps[0] == request_hash, "Recipe changed during preflight")
    db.verify(parent)
    models = {stem: compile_model(db, chain, stem, recipe[stem]) for stem in STEMS}
    require(stamps == [db.digest(p) for p in inputs], "Recipe changed while compiling")
    return db.save(name, models, inputs, chain[-1])
