"""Compare checked lake candidates without writing into the study evidence."""

import argparse
import json
import shlex
from pathlib import Path

from src.blender_queue import primary_checkout
from src import storage
from src.refinement import remote
from src.refinement.routing import routes
from src.refinement.run import comparison
from src.study.provenance import ROOT, digest

LAKE = ROOT / "build/lake"
CAMERAS = {"lake26": ("l0", [2400, 1097]), "higher30": ("l0_higher", [2400, 1091])}


def checked_scene(path, mode):
    path = path.resolve()
    if not path.is_relative_to(LAKE.resolve()) or path.suffix != ".blend":
        raise ValueError("Use a checked .blend candidate under build/lake/")
    folder = path.parent
    sha = remote.read(path.with_name(path.stem + "-edits.json"))["sha256"]
    if digest(path) != sha:
        raise ValueError(f"Lake scene changed: {path}")
    checks = folder / ("after/checks.json" if path.stem == "candidate" else path.stem + "-checks.json")
    for report in {checks, folder / "after/checks.json"}:
        result = remote.read(report)
        if (
            not all(result[k]["passed"] for k in ("route", "sockets", "joins"))
            or result["route"]["samples_checked"] != 825
        ):
            raise ValueError(f"Failed route, socket or join checks in {report}")
    recipe = remote.read(folder / "recipe.json")
    matrices = remote.read(folder / "after/solid-cameras.json")
    views = []
    for key, (survey, size) in CAMERAS.items():
        camera = remote.read(LAKE / survey / "lake-camera.json")
        (view,) = [v for v in recipe["views"] if v["name"] == key]
        if (
            view.get("pose") != camera["camera"]["pose"]
            or "camera" in view
            or view["size"] != size
            or view["crop"] != [0, 0, *size]
            or view["light"] != "below"
            or type(view["samples"]) is not int
            or view["samples"] < 12
            or recipe["reference_sha256"][camera["source"]] != camera["sha256"]
        ):
            raise ValueError(f"Unmatched lake frame: {key}")
        view["planting"] = "bare" if mode == "bare" else "scene"
        views.append(view)
    return remote.batch({"views": views, "render_profile": "rear"}, sha, {k: matrices[k] for k in CAMERAS})


def run(before, after, mode, host, also=(), *, plan=False, queue=False):
    if ROOT != primary_checkout():
        raise ValueError("Use the primary lake checkout")
    paths = {"before": before.resolve(), "after": after.resolve()}
    paths.update({f"after_{i}": path.resolve() for i, path in enumerate(also, 2)})
    batches = {side: checked_scene(path, mode) for side, path in paths.items()}
    recipe = batches["before"]["recipe"]
    for side, batch in batches.items():
        if batch["recipe"] != recipe:
            raise ValueError(f"Match the lake view settings in {paths[side]}")
        for name in CAMERAS:
            if batches["before"]["cameras"][name] != batch["cameras"][name]:
                raise ValueError(f"Lake cameras differ: {name} in {paths[side]}")
    refs = {}
    for survey, _ in CAMERAS.values():
        camera = remote.read(LAKE / survey / "lake-camera.json")
        refs[camera["source"]] = camera["sha256"]
        try:
            measured = digest(ROOT / camera["source"])
        except FileNotFoundError:
            raise ValueError(f"Missing local original {camera['source']}. Run make refs-complete.") from None
        if measured != camera["sha256"]:
            raise ValueError("Lake reference changed")
    scenes = {batches[side]["digest"]: path for side, path in paths.items()}
    if len(scenes) != len(paths):
        raise ValueError("Duplicate lake scene. Include the baseline and each distinct variant only once.")
    (device,) = routes(host, recipe["views"], lake=True)
    local = device == "mac"
    if local and queue:
        raise ValueError("Overnight jobs require the RTX")
    print(
        f"Lake {mode} → {device} ({host}), {len(paths) * len(CAMERAS)} frames with one baseline", flush=True
    )
    labels = {}
    for side, path in paths.items():
        role = "Baseline" if side == "before" else "Candidate"
        labels[side] = f"{role} · {path.relative_to(LAKE)}"
        print(labels[side], flush=True)
    peak = storage.batches(batches, remote=not local)
    storage.preflight(ROOT, "lake comparison", peak, enforce=not plan)
    if plan:
        print("Plan only. No network, queue or render. Inspect solids and checks before lake-review.")
        return
    work = remote.stage(
        ROOT / "build/lake-reviews", batches, scenes, "METAL" if local else "OPTIX", False, lake_mode=mode
    )
    (work / "inputs.json").write_text(
        json.dumps({k: str(v.relative_to(ROOT)) for k, v in paths.items()}, indent=2)
    )
    print(f"Lake review: {work}", flush=True)
    from src.refinement import farm

    title = f"Lake · {mode} · " + " / ".join(path.parent.name for path in paths.values())
    if queue:
        return farm.register(work, scenes, title, labels, queue=True, refs=refs)
    if local:
        with farm.local_review(work, title, len(paths) * len(CAMERAS), peak.total, labels=labels):
            output = remote.receive(work, remote.mac(work))
            comparison(output, "cycles", dict(recipe, feature=title), labels=labels)
        return
    with farm.foreground_slot(title, "rtx", recipe["views"], len(paths) * len(CAMERAS)) as (_, _, waited):
        timing = farm.submit_now(work, scenes, waited, title, labels, refs)
    farm.complete_now(work, timing)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--also", default="", help="Additional candidates with the same baseline")
    parser.add_argument("--queue", action="store_true")
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--mode", choices=("clear", "air", "bare"), default="clear")
    parser.add_argument("--host", choices=("auto", "mac", "rtx"), default="auto")
    args = parser.parse_args()
    run(
        args.before,
        args.after,
        args.mode,
        args.host,
        map(Path, shlex.split(args.also)),
        plan=args.plan,
        queue=args.queue,
    )
