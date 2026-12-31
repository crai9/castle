"""One-time bridge from the two frozen R4 edit packets. Never write to those studies."""

import numpy as np

from src.incremental.store import CONTROL, STEMS, fingerprint, geometry_hash, join, mesh_checked, read, require, split
from studies.lake.reconstruction.r4.code.planting import affine

# Saved Blender edit reports include the packet, design, full file and all object fingerprints.
REPORTS = {
    ("Z", "candidate"): "380a452c8d60bd7131bff5d5c35f6aeb7e4fa296655825a585da59693c43b5d8",
    ("Z", "layout"): "7a960be501be6f9a14658d80d81170d17012c0d8694f4a2d7dce89830e79d831",
    ("Z2", "candidate"): "58c52a42135ab9efbf09100a439c9d58c892d95517b02e6239ca28ce25a882c7",
    ("Z2", "layout"): "38b1f86bcb233cff9cd12ecf1a6227d5a4722e98829c408b45bff26a2996758b",
}
GEOMETRY = {
    ("Z", "candidate"): "98af331710aca1d31a1345ab0df6a07df035ff786f06e70c730987ec0af6a172",
    ("Z", "layout"): "ca6376bf8932004fa56c37f266ecb4e377b0819e031283f695b6435fe0383062",
    ("Z2", "candidate"): "fa9c43a1db22bc0da7dde4493530e96f4e2cfe2c2a2aad240e28b265eeaaef1a",
    ("Z2", "layout"): "45b15fcbf1fa08d41150f94553c63fedca1f2710fd3c3103894a64e497723dde",
}


def slots(keys, available, detail):
    names = dict(wall="MAT_Greybox_Stone_Warm", trim="MAT_Greybox_Stone_Trim", dark="MAT_Greybox_Stone_Dark",
                 stone="MAT_Greybox_Paving", glass="MAT_Greybox_Glass_Window", slate="MAT_Greybox_Roof_Slate",
                 wood="Arena_wood", oak="Arena_oak", crag="MAT_GB_CragOutcrop", coping="Rear_Coping",
                 lead="Rear_RoofLead", recess="Rear_Recess", iron="Rear_WroughtIron")
    if not detail:
        names.update(coping=names["trim"], lead="MAT_Greybox_Metal_Bronze", iron="MAT_Greybox_Metal_Bronze",
                     recess=names["dark"])
    result = [("R3 • " + k) if detail and ("R3 • " + k) in available else names[k] for k in keys]
    require(set(result) <= set(available), "Missing material in Q")
    return result


def meshes(db, stem, source, spec, design, files):
    detail = stem == "candidate"
    write = {}
    for index, kind in enumerate(("edits", "new")):
        artifact = spec["artifacts"][index]
        path = source / "packet" / f"{stem}-{kind}.npz"
        require(artifact["file"] == path.name and artifact["sha256"] == db.digest(path),
                f"Wrong frozen geometry {path}")
        files.append(path)
        with np.load(path, allow_pickle=False) as arrays:
            if kind == "edits":
                for original, op in spec["edits"].items():
                    if op["op"] == "retire":
                        continue
                    require(op["op"] == "put", "Unknown R4 edit")
                    data = {key: arrays[op[key]] for key in ("v", "sel") if key in op}
                    require(data["v"].shape == (op["baseCount"], 3) and np.isfinite(data["v"]).all(),
                            f"Invalid displacement {original}")
                    if "sel" in data:
                        require(data["sel"].shape == (op["baseCount"],) and data["sel"].dtype == bool,
                                f"Invalid selection {original}")
                    write[op["name"]] = dict(op="put", source=original, blob=db.put(**data))
            else:
                materials = read(db.control(stem, "raw"))["materials"]
                for name, info in spec["additions"].items():
                    data = {key: arrays[info[key]] for key in ("v", "f", "mi")}
                    mesh_checked(data, len(info["mats"]))
                    require(name not in write, f"Ambiguous edit {name}")
                    group = ("Oval" if name.startswith("R3_Field_") else
                             "Eastern court" if name.startswith("R3_OpenBell_") else "North ward")
                    write[name] = dict(op="mesh", blob=db.put(**data), group="R3 • " + group,
                                       materials=slots(info["mats"], materials, detail),
                                       solids=info["solids"], decor=info["decor"])
    if detail:
        for tree in design["r4"]["trees"]:
            for part in ("Wood", "Leaves"):
                name = f"STUDY_Foliage_{part}_R4_Slope_{tree['code']}"
                write[name] = dict(op="instance", source=tree[part.lower()], matrix=affine(tree).tolist(),
                                   anchor=tree["surface_xyz"])
    return write


def bootstrap(db, name):
    """Archive only delta arrays and measured differences. Replaying needs no Z or Z2 scene."""
    require(name in ("Z", "Z2"), "Expected Z or Z2")
    source = db.safe(db.study / name)
    models, files = {}, [source / "design.json"]
    for stem, field in STEMS.items():
        report = source / f"{stem}-edits.json"
        plan = source / "packet" / f"{stem}.json"
        reference = source / f"{stem}.blend"
        model = source / f"{field}.npz"
        files.extend([report, plan, reference, model])
        require(db.digest(report) == REPORTS[name, stem], f"Unrecognised R4 report {report}")
        record = read(report)
        require(db.digest(plan) == record["packet"] and db.digest(reference) == record["sha256"],
                f"Changed R4 study {reference}")
        spec = read(plan)
        raw = read(db.control(stem, "raw"))
        require(record["source"] == spec["source"] == raw["scene"]
                and spec["design"] == record["design"] == db.digest(files[0])
                and record["locks"] == raw["locks"], f"Inconsistent inputs for {report}")
        write = meshes(db, stem, source, spec, read(files[0]), files)
        old = set(raw["signature"])
        expected = {**record["unchanged"], **record["new"]}
        remove = record["removed"]
        require(set(expected) == (old - set(remove)) | set(write)
                and set(remove) == old - set(expected) and set(record["new"]) <= set(write),
                "R4 object inventory mismatch")
        layer = dict(base_sha256=raw["scene"], reference_sha256=record["sha256"],
                     signature=fingerprint(expected), scene_bytes=reference.stat().st_size,
                     reused=len(old - set(remove) - set(write)), remove=remove, write=write, structure={})
        with np.load(db.control(stem, "arrays"), allow_pickle=False) as a:
            original = split(a)
        with np.load(model, allow_pickle=False) as b:
            target = dict(b)
        layer["geometry_sha256"] = geometry_hash(target)
        require(layer["geometry_sha256"] == GEOMETRY[name, stem], f"Changed structural data {model}")
        for key, (v, f) in split(target).items():
            if key in original and all(np.array_equal(x, y) for x, y in zip((v, f), original[key])):
                continue
            # Q's frozen triangle dump predates its corrected service step. Blender Q already has it.
            require(key in write or key == CONTROL, f"Unexplained structural change at {key}")
            op = write.get(key, {})
            if op.get("op") == "mesh":
                layer["structure"][key] = op["blob"]
            else:
                layer["structure"][key] = db.put(v=v, f=f)
        db.update(original, layer)
        require(geometry_hash(join(original)) == layer["geometry_sha256"], "Structural delta failed to replay")
        models[stem] = layer
        print(f"{name} {stem} · {len(write)} local objects, {len(remove)} retired, {layer['reused']} shared")
    return db.save(name, models, files)
