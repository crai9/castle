"""Plan, build, migrate or verify camera review files. Only plan and check use host Python."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "src/verify/plate_camera.py").is_file())
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(Path(__file__).resolve().parent)]
from src.verify.plate_camera import PlateCamera, inspection_views

FORMAT = "castle-linked-review-v1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return Path(path).read_text(encoding="utf-8")


def load(path):
    def unique(entries):
        result = {}
        for k, v in entries:
            require(k not in result, f"Duplicate key {k} in {path}")
            result[k] = v
        return result

    return json.loads(read(path), object_pairs_hook=unique)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(value):
    data = json.dumps(value, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def relative(path, directory):
    return "//" + Path(os.path.relpath(Path(path).resolve(), directory.resolve())).as_posix()


def resolve(value, directory):
    require(value.startswith("//") and not Path(value[2:]).is_absolute(), f"Expected Blender relative path, got {value}")
    return (directory / value[2:]).resolve()


def asset(path, out, expected=None):
    digest = sha(path)
    require(not expected or digest == expected, f"SHA-256 mismatch for {path}")
    return dict(file=relative(path, out.parent), sha256=digest, bytes=path.stat().st_size)


def verify_asset(row, directory):
    path = resolve(row["file"], directory)
    require(path.stat().st_size == row["bytes"] and sha(path) == row["sha256"], f"Changed file {path}")
    return path


def registered():
    """Use the same local axes and signed principal-point shifts as PlateCamera."""
    result = {}
    for i, (name, spec) in enumerate(inspection_views().items(), 1):
        cam = PlateCamera(name)
        w, h = spec["resolution_px"]
        dx, dy = spec.get("principal_offset_px", (0, 0))
        checks = []
        for xy in ([0, 0], [w, 0], [w, h], [0, h], cam.centre):
            checks.append([list(xy), (cam.origin + 100 * cam.ray(xy)).tolist()])
        result[name] = dict(
            name=f"{i:02}  {name.replace('-', ' ').title()}", id=spec["id"], source=name + ".png",
            sha256=spec["sha256"], size=[w, h], location=cam.origin.tolist(),
            inspection_target=spec["target_xyz"], inspection_roll=spec["roll_deg"],
            rotation=(cam.axes * np.array([[1], [-1], [-1]])).T.tolist(),
            lens=spec["lens_mm"], shift=[-dx / w, dy / w], with_background=True,
            checks=checks, alpha=.35, view="Inspection", sensor=spec["sensor_width_mm"],
        )
    return result


def matrix_check(points, matrix, size):
    xy, xyz = zip(*points)
    w, h = size
    world = np.column_stack((xyz, np.ones(len(xyz))))
    projected = world @ np.array(matrix, dtype=float).T
    require(np.isfinite(projected).all() and np.all(projected[:, 3] > 0), "Invalid camera test points")
    image = (1 + projected[:, :2] / projected[:, 3, None] * [1, -1]) * [w / 2, h / 2]
    error = float(np.max(np.linalg.norm(image - xy, axis=1)))
    require(error < .01, f"Camera matrix misses its test grid by {error:.5f} px")
    return error


def validate_view(view, old=None):
    w, h = view["size"]
    require(isinstance(w, int) and isinstance(h, int) and min(w, h) > 0, "Invalid resolution")
    require(view["id"] and view["name"] and view["source"] == Path(view["source"]).name, "Invalid view names")
    require(isinstance(view["with_background"], bool), "Invalid plate flag")
    require(len(view["checks"]) >= 5, "Missing camera test grid")
    rot = np.array(view["rotation"])
    require(rot.shape == (3, 3) and abs(np.linalg.det(rot) - 1) < 1e-6 and
            np.allclose(rot.T @ rot, np.eye(3), atol=1e-6), f"Invalid orientation {view['name']}")
    if "inspection_target" in view or "inspection_roll" in view:
        require("inspection_target" in view and "inspection_roll" in view, "Incomplete inspection orientation")
        pose = PlateCamera.from_inspection(dict(
            pose=[view["location"], view["inspection_target"], view["lens"]], size=view["size"],
            inspection=dict(roll_deg=view["inspection_roll"], principal_offset_px=[0, 0])))
        expected = (pose.axes * np.array([[1], [-1], [-1]])).T
        require(np.max(np.abs(expected - rot)) <= 1e-8, f"Conflicting target or roll for {view['name']}")
    xy, xyz = zip(*view["checks"])
    local = (np.array(xyz) - view["location"]) @ rot
    require(np.all(local[:, 2] < 0) and view["lens"] > 0, "Invalid camera direction or lens")
    centre = np.array([w / 2, h / 2]) + np.array(view["shift"]) * [-w, w]
    focal = view["lens"] * w / view.get("sensor", 36)
    native = centre + local[:, :2] / (-local[:, 2, None]) * [focal, -focal]
    require(np.max(np.linalg.norm(native - xy, axis=1)) < .01, f"Pose mismatch {view['name']}")
    if old is not None:
        for original, field in (("scene", "name"), ("camera", "id"), ("size", "size"),
                                ("has_plate", "with_background")):
            require(old[original] == view[field], f"Legacy {field} mismatch for {view['name']}")
        require(old["max_error_px"] < .01 and old["samples"] == len(view["checks"]), "Invalid legacy audit")
        matrix_check(view["checks"], old["matrix"], view["size"])


def private_decks(proof, views):
    """Prefer the precise historical deck. Never add a camera absent from the receipt."""
    folder = proof.parent
    study = folder.parent.parent
    if (study / "inputs/poses.json").is_file():
        options = [study / "inputs/poses.json", study / "measure/closer.json",
                   study / "measure/study-cameras.json", study / "measure/auxiliary-poses.json"]
        return [f for f in options if f.is_file() and set(load(f)).intersection(views)]
    choices = []
    for path in sorted(folder.glob("poses*.json")):
        keys = set(load(path))
        if keys.issuperset(views):
            choices.append((len(keys), path))
    require(choices, f"Cannot find a matching pose deck for {proof}, supply --deck")
    return [min(choices)[1]]


def source_for(proof, metadata):
    """Old R3 source paths start at the study. Rebase R4 paths after relocation."""
    folder = proof.parent.parent.parent
    name = metadata["source"].replace("\\", "/")
    if name.startswith("//"):
        return resolve(name, proof.parent)
    parts = name.split("/")
    if folder.name in parts and (name.startswith("/") or ":" in parts[0]):
        return folder.joinpath(*parts[parts.index(folder.name) + 1:]).resolve()
    return (folder / name).resolve()


def make_plan(output, *, source=None, proof=None, decks=None, images=None, first=None):
    output = Path(output).resolve()
    require(output.suffix == ".blend", "Output must end in .blend")
    inputs, previous = {}, None
    if proof:
        proof = Path(proof).resolve().with_suffix(".json")
        previous = load(proof)
        require("linked_objects" in previous and "sha256" in previous and "source_sha256" in previous,
                f"Expected a packed private camera receipt, got {proof}")
        require(previous["file"] == proof.with_suffix(".blend").name, f"Mismatched sidecar {proof}")
        source = Path(source).resolve() if source else source_for(proof, previous)
        decks = decks or private_decks(proof, previous["views"])
        inputs["legacy"] = asset(proof.with_suffix(".blend"), output, previous["sha256"])
        inputs["receipt"] = asset(proof, output)
        require(first is None, "Migration preserves the selected legacy scene")
    require(source, "A source model is required")
    source = Path(source).resolve()
    require(source.suffix == ".blend" and output != source, "Input and output must be separate .blend files")
    inputs["model"] = asset(source, output, previous["source_sha256"] if previous else None)
    deck = {}
    if decks:
        inputs["decks"] = []
        for path in map(Path, decks):
            data = load(path)
            require(not set(data).intersection(deck), f"Duplicate view in {path}")
            deck.update(data)
            inputs["decks"].append(asset(path, output))
    else:
        inputs["decks"] = [asset(ROOT / "specs/study/references.json", output)]
        deck = registered()
    views = previous["views"] if previous else deck
    require(views and set(views).issubset(deck), "Pose deck is incomplete")
    deck = {k: deck[k] for k in views}
    for field in ("name", "id"):
        require(len({v[field] for v in deck.values()}) == len(deck), f"Duplicate {field} in camera deck")
    images = Path(images or ROOT / "reference").resolve()
    inputs["images"] = {}
    for k, v in deck.items():
        validate_view(v, previous["views"][k] if previous else None)
        if v["with_background"]:
            name = v["source"]
            if name not in inputs["images"]:
                inputs["images"][name] = asset(images / name, output, v["sha256"])
            require(v["sha256"] == inputs["images"][name]["sha256"], f"Conflicting source {name}")
    require(first is None or first in deck, f"Missing initial camera {first}")
    start = None if previous else first or next(iter(deck))
    return dict(output=output, inputs=inputs, deck=deck, previous=previous, first=start,
                request=fingerprint([FORMAT, inputs, list(deck), deck, start]))


def output_state(plan):
    path = plan["output"]
    sidecar = path.with_suffix(".json")
    present = [os.path.lexists(f) for f in (path, sidecar)]
    if not any(present):
        return "new"
    require(all(present), f"Incomplete output pair at {path}, choose a new name")
    record = load(sidecar)
    require(record.get("format") == FORMAT and record.get("request") == plan["request"]
            and record.get("inputs") == plan["inputs"], f"Existing output differs at {path}")
    check(sidecar)
    return "verify-existing"


def check(sidecar):
    """A linked review needs only its model and unique images after construction."""
    sidecar = Path(sidecar).resolve().with_suffix(".json")
    report = load(sidecar)
    require(report["format"] == FORMAT and report["file"] == sidecar.with_suffix(".blend").name,
            f"Wrong linked receipt {sidecar}")
    path = sidecar.with_suffix(".blend")
    require(path.stat().st_size == report["bytes"] and sha(path) == report["sha256"], f"Changed rig {path}")
    inputs = report["inputs"]
    require(report["source"] == inputs["model"]["file"] and
            report["source_sha256"] == inputs["model"]["sha256"], "Source receipt mismatch")
    verify_asset(inputs["model"], sidecar.parent)
    for image in inputs["images"].values():
        verify_asset(image, sidecar.parent)
    require(report["first"] in report["views"], "Missing initial view")
    require(set(report["views"]) == set(report["signatures"]), "Incomplete camera signatures")
    for k, row in report["views"].items():
        require(row["max_error_px"] < .01 and row["samples"] == len(row["checks"]), f"Invalid checks {k}")
        require(row["has_plate"] == (row["image"] is not None), f"Wrong overlay flag {k}")
        require(not row["image"] or row["image"] in inputs["images"], f"Missing photograph {k}")
        matrix_check(row["checks"], row["matrix"], row["size"])
    return report


def receipts(paths):
    for path in map(Path, paths):
        if path.is_dir():
            items = sorted(p for p in path.glob("*.json") if p.with_suffix(".blend").is_file())
            require(items, f"No matching camera files under {path}")
            yield from items
        else:
            yield path.with_suffix(".json")


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="mode", required=True)
    for command in ("plan", "migrate", "build"):
        p = commands.add_parser(command)
        p.add_argument("--images", type=Path, help="Folder of original images. Default: project reference/")
        p.add_argument("--source", type=Path, required=command == "build")
        p.add_argument("--deck", type=Path, action="append", help="Pose JSON. Repeat to merge disjoint sets.")
        if command == "build":
            p.add_argument("--output", type=Path, required=True)
            p.add_argument("--first", help="Initial view key")
        else:
            p.add_argument("files", nargs="+", type=Path)
            p.add_argument("--output-dir", type=Path, required=True)
    for command in ("verify", "check"):
        commands.add_parser(command).add_argument("files", nargs="+", type=Path)
    return cli


def main(args):
    spec = parser().parse_args(args)
    if spec.mode not in ("plan", "check"):
        from linked_blender import build, reopen
    if spec.mode in ("verify", "check"):
        for f in receipts(spec.files):
            record = check(f)
            if spec.mode == "verify":
                reopen(f.with_suffix(".blend").resolve(), record)
            print("VERIFIED", f, len(record["views"]), flush=True)
        return
    jobs = [(None, spec.output)] if spec.mode == "build" else [
        (proof, spec.output_dir / (proof.stem + "-link.blend")) for proof in receipts(spec.files)]
    require(not spec.source or len(jobs) == 1, "--source only applies to a single review")
    require(len({out.resolve() for _, out in jobs}) == len(jobs), "Repeated output name")
    for f, out in jobs:
        job = make_plan(out, source=spec.source, proof=f, decks=spec.deck,
                        images=spec.images, first=getattr(spec, "first", None))
        state = output_state(job)
        if spec.mode == "plan":
            print(json.dumps(dict(file=str(out), state=state, inputs=job["inputs"], views=list(job["deck"]))))
        elif state == "verify-existing":
            reopen(job["output"], load(out.with_suffix(".json")))
            print("VERIFIED EXISTING", out, flush=True)
        else:
            build(job)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
