"""Plan or render isolated layer previews from the reviewed PNG routes.

python src/study/jobs.py --source enhanced_crops/garden-above-crop.png --plan
python src/study/jobs.py --layers hall court
"""

import argparse
import fcntl
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

from PIL import Image

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.blender_queue import blender_slot
from src.study import references


ROOT = references.ROOT
STUDY = ROOT / "build/study"
BRIEFS = STUDY / "references"
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
SCALE = 0.26


def plan(source, layers):
    """Revalidate the whole input set before consulting any generated queue."""
    if references.prepare(ROOT / "reference", BRIEFS):
        raise ValueError(f"Review the reference changes in {BRIEFS / 'report.json'} before rendering")
    spec = json.loads(references.MANIFEST.read_text())
    if source is not None and source not in spec["images"]:
        supplied = Path(source)
        if not supplied.is_absolute():
            supplied = ROOT / supplied
        if supplied.is_relative_to(ROOT / "reference"):
            source = supplied.relative_to(ROOT / "reference").as_posix()
    if source is not None and source not in spec["images"]:
        raise ValueError(f"No reviewed source named {source!r} under reference/")
    if source and not (ROOT / "reference" / source).is_file():
        raise ValueError(f"Install the local original reference/{source} and run make refs")
    jobs = {}
    for layer in spec["layer_zones"]:
        if layers and layer not in layers:
            continue
        rows = json.loads((BRIEFS / f"{layer}.json").read_text())
        views = {
            Path(row["plate"]).stem: tuple(
                round(n * SCALE) for n in spec["images"][row["plate"]]["size_px"]
            )
            for row in rows
            if source is None or row["source"] == source
        }
        if views:
            jobs[layer] = views
    if not jobs or (layers and set(layers) != jobs.keys()):
        raise ValueError(
            "Select layers with reviewed references from " + ", ".join(spec["layer_zones"])
        )
    return jobs


def preview(layer, views, timeout=75):
    from src.thermal import guard_local
    guard_local()
    folder = STUDY / f"preview_{layer}"
    folder.mkdir(parents=True, exist_ok=True)
    command = [
        BLENDER,
        "-b",
        "build/castle_greybox.blend",
        "--python-exit-code",
        "1",
        "-P",
        "src/study/build.py",
        "--",
        "--layers",
        layer,
        "--views",
        *views,
        "--name",
        folder.name,
        "--scale",
        str(SCALE),
        "--samples",
        "3",
        "--no-save",
    ]
    images = {folder / f"{view}.png": size for view, size in views.items()}
    previous = {p: p.stat().st_mtime_ns for p in images if p.exists()}
    log = folder / "blender.log"
    with log.open("w") as stream:
        print(shlex.join(command), file=stream, flush=True)
        result = subprocess.run(
            command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout
        )
    if result.returncode:
        raise RuntimeError(f"Blender exited with {result.returncode}. See {log}")
    for path, size in images.items():
        if not path.is_file() or path.stat().st_mtime_ns == previous.get(path):
            raise RuntimeError(f"Missing fresh {path.name}. See {log}")
        with Image.open(path, formats=["PNG"]) as image:
            if image.size != size:
                raise RuntimeError(f"Unexpected frame size {image.size} in {path}. Expected {size}")
            image.verify()
    print(f"Rendered {layer} in {folder}", flush=True)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--source", help="Reviewed path relative to reference/. Render only its plate view."
    )
    group.add_argument(
        "--layers", nargs="+", help="Render each named layer alone in its reviewed views."
    )
    parser.add_argument(
        "--plan", action="store_true", help="Refresh briefs and list jobs without Blender."
    )
    parser.add_argument("--workers", type=int, choices=(1,), default=1)
    args = parser.parse_args()
    STUDY.mkdir(parents=True, exist_ok=True)
    # Plans and previews in this checkout share the same reference briefs.
    with (STUDY / "previews.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("A preview batch is already running in this checkout")
        jobs = plan(args.source, args.layers)
        for layer, views in jobs.items():
            print(f"{layer:<9} {', '.join(views):<14} build/study/preview_{layer}/", flush=True)
        if args.plan:
            return 0
        with blender_slot():
            retry = []
            for layer, views in jobs.items():
                try:
                    preview(layer, views)
                except subprocess.TimeoutExpired:
                    retry.append(layer)
            for layer in retry:
                print(f"Retrying timed-out {layer} preview in isolation", flush=True)
                preview(layer, jobs[layer], timeout=180)
        return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error))
