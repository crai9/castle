"""Freeze a study baseline and produce matched local refinement evidence."""
import argparse
from contextlib import contextmanager, nullcontext, ExitStack
import fcntl
import hashlib
import html
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image

from src.blender_queue import blender_slot, primary_checkout
from src import receipts, storage

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/refinements"
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def finite_vector(value, length):
    return isinstance(value, list) and len(value) == length and all(
        type(n) in (int, float) and math.isfinite(n) for n in value
    )


def validate_fit(view, fit):
    """Validate the pose and the gate before Blender sees them."""
    from src.verify.plate_camera import PlateCamera

    pose = view.get("pose")
    if not (isinstance(pose, list) and len(pose) == 3
            and finite_vector(pose[0], 3) and finite_vector(pose[1], 3)
            and finite_vector(pose[2:], 1) and 1 <= pose[2] <= 5000):
        raise ValueError("Supply an inspection pose with an origin, target and focal length")
    if not (isinstance(fit, dict) and set(fit) == {"roll_deg", "principal_offset_px"}
            and finite_vector([fit["roll_deg"]], 1) and finite_vector(fit["principal_offset_px"], 2)):
        raise ValueError("Use a finite roll and two native pixel offsets")
    PlateCamera.from_inspection(dict(view, inspection=fit))


def validate_inspection(view):
    """Keep candidate plate fits separate from the three registered camera locks."""
    validate_fit(view, view["inspection"])
    images = json.loads((ROOT / "specs/study/references.json").read_text())["images"]
    plate = view.get("reference")
    independent = {
        f"reference/{name}": meta for name, meta in images.items()
        if "inspection_camera" in meta or name in ("lake.png", "lake-higher.png")
    }
    if not isinstance(plate, str) or plate not in independent:
        raise ValueError("Inspection poses require an independent original plate")
    if not (ROOT / plate).is_file():
        raise ValueError(f"Missing local original {plate}. Install the registered file and run make refs.")
    if independent[plate]["sha256"] != digest(ROOT / plate):
        raise ValueError(f"Inspection plate changed: {plate}")


def validate_lighting(view):
    """Night rigs are matched world-space tests on private photographic fits."""
    if view["light"] in ("above", "below"):
        if "lamps" in view:
            raise ValueError("Point lamps require dusk, night, moonlit, moonfog or lowmist lighting")
        return
    if view["light"] not in ("dusk", "night", "moonlit", "moonfog", "lowmist"):
        raise ValueError("Choose above, below, dusk, night, moonlit, moonfog or lowmist lighting")
    if "inspection" not in view:
        raise ValueError("Dusk and night lighting require an independent inspection")
    lamps = view.get("lamps", [])
    if not isinstance(lamps, list) or any(
        not finite_vector(lamp, 5) or lamp[3] <= 0 or lamp[4] <= 0 for lamp in lamps
    ):
        raise ValueError("Each lamp requires XYZ in metres, positive watts and a positive radius in metres")


def load_recipe(path):
    recipe = json.loads(path.read_text())
    if not recipe["feature"].isidentifier():
        raise ValueError("Recipe feature must be a Python identifier, e.g. hall_pintles_r1. Replace claim hyphens with underscores.")
    baseline = ROOT / recipe["baseline"]
    if baseline.suffix != ".blend" or not baseline.is_file():
        raise ValueError(f"Missing baseline: {baseline}")
    if recipe.get("build") not in ("rear", "campus", "candidate"):
        raise ValueError("Choose rear, campus or candidate build")
    for field in ("baseline_east_translation_m", "candidate_east_translation_m"):
        if field in recipe and (recipe["build"] != "candidate" or not finite_vector(recipe[field], 3)):
            raise ValueError(f"East translation in {field} needs three measured metres and a candidate build")
    if recipe["build"] != "candidate":
        source = ROOT / recipe["source"]
        if not source.is_file() or source.suffix != ".blend":
            raise ValueError(f"Missing generator input: {source}")
    if recipe.get("render_profile", "campus") not in ("rear", "campus"):
        raise ValueError("Render profile must be rear or campus")
    views = recipe["views"]
    if not views or len({v["name"] for v in views}) != len(views):
        raise ValueError("Select uniquely named views")
    for view in views:
        if not view["name"].isidentifier():
            raise ValueError("View names must be identifiers")
        w, h = view["size"]
        box = view.setdefault("crop", [0, 0, w, h])
        x, y, right, bottom = box
        if not all(type(n) is int for n in (w, h, *box)) or not (
            0 <= x < right <= w and 0 <= y < bottom <= h
        ):
            raise ValueError(f"Invalid pixel bounds in {view['name']}")
        if ("camera" in view) == ("pose" in view):
            raise ValueError("Supply one saved camera or inspection pose")
        if view.get("planting", "scene") not in ("scene", "bare"):
            raise ValueError("Planting must be scene or bare")
        validate_lighting(view)
        reference = view.get("reference")
        if "pose_roll_deg" in view:
            if "pose" not in view or reference or "inspection" in view:
                raise ValueError("Only a free centred pose accepts pose_roll_deg")
            validate_fit(view, {"roll_deg": view["pose_roll_deg"], "principal_offset_px": [0, 0]})
        if "inspection" in view:
            validate_inspection(view)
        elif reference:
            if view.get("camera") not in ("CAM_REF_ABOVE", "CAM_REF_BELOW", "CAM_REAR_A"):
                raise ValueError("A registered plate requires its locked camera")
            expected = {"CAM_REF_ABOVE": "above.png", "CAM_REF_BELOW": "below.png",
                        "CAM_REAR_A": "rear-winter.png"}[view["camera"]]
            if (ROOT / reference).resolve() != (ROOT / "reference" / expected).resolve():
                raise ValueError("Use the original plate for the selected locked camera")
        if reference:
            with Image.open(ROOT / reference) as image:
                if image.size != (w, h):
                    raise ValueError("Registered crops must use the plate's native frame")
        detail = bool(view.get("detail")) or (box != [0, 0, w, h] and bool(reference))
        minimum = 16 if detail else 12
        view.setdefault("samples", 24 if detail else 12)
        if type(view["samples"]) is not int or view["samples"] < minimum:
            raise ValueError(f"{view['name']} needs at least {minimum} Cycles samples")
        if not reference and w < 2400:
            raise ValueError("Review framing must be at least 2400 pixels wide")
    return recipe


def run_blender(scene, phase, work, log_name, lease=None):
    log_path = work / log_name
    preflight = ["-P", str(ROOT / "src/refinement/metal_check.py")]
    with log_path.open("w") as log:
        result = subprocess.run(
            [BLENDER, "-b", str(scene), "--python-exit-code", "1", *preflight, "-P",
             str(ROOT / "src/refinement/scene.py"), "--", phase, str(work)],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
            pass_fds=(lease.fileno(),) if lease is not None else (),
        )
    if result.returncode:
        raise RuntimeError(f"Blender {phase} failed ({result.returncode}); see {log_path}")


def prepare(recipe, work):
    # Unique revision directories preserve prior baselines and review evidence.
    baseline = ROOT / recipe["baseline"]
    copies = baseline.stat().st_size
    if recipe["build"] != "candidate":
        copies += (ROOT / recipe["source"]).stat().st_size
    storage.preflight(primary_checkout(), "freeze", storage.Estimate(copies=copies))
    work.mkdir(parents=True, exist_ok=False)
    recipe["baseline_sha256"] = storage.freeze(baseline, work / "baseline.blend")
    if recipe["build"] != "candidate":
        source = ROOT / recipe["source"]
        # The campus generator requires the greybox filename.
        frozen = work / "inputs" / source.name
        frozen.parent.mkdir()
        recipe["source_sha256"] = storage.freeze(source, frozen)
        recipe["frozen_source"] = str(frozen)
    recipe["reference_sha256"] = {
        view["reference"]: digest(ROOT / view["reference"])
        for view in recipe["views"] if view.get("reference")
    }
    (work / "recipe.json").write_text(json.dumps(recipe, indent=2) + "\n")
    # Different recipes share one set of intake boards in this worktree.
    with (OUT / ".refs.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        subprocess.run([sys.executable, "src/study/references.py"], cwd=ROOT, check=True,
                       stdout=subprocess.DEVNULL)
    inputs = [baseline, ROOT / "specs/study/references.json", Path(__file__)]
    inputs.extend(ROOT / ref for ref in recipe["reference_sha256"])
    outputs = [work / "baseline.blend", work / "recipe.json"]
    if recipe["build"] != "candidate":
        inputs.append(source)
        outputs.append(frozen)
    receipts.record(ROOT, work, "prepare", inputs, outputs)
    print(f"Frozen baseline: {work / 'baseline.blend'}")


def build(recipe, work, candidate, lease=None):
    dest = work / "candidate.blend"
    if dest.exists():
        raise ValueError("Candidate already exists. Use a new feature revision.")
    if recipe["build"] == "candidate":
        if not candidate or not candidate.is_file():
            raise ValueError("Pass CANDIDATE=path/to/assembled.blend")
        storage.preflight(primary_checkout(), "copy candidate", storage.Estimate(copies=candidate.stat().st_size))
        storage.freeze(candidate, dest)
    else:
        storage.preflight(primary_checkout(), "build candidate",
                          storage.Estimate(copies=2 * (work / "baseline.blend").stat().st_size))
        run_blender(Path(recipe["frozen_source"]), "build", work, "build.log", lease)
    (work / "candidate.sha256").write_text(digest(dest) + "\n")
    sources = [Path(__file__), work / "recipe.json"]
    if recipe["build"] == "candidate":
        sources.append(candidate)
    else:
        sources.extend([Path(recipe["frozen_source"]), ROOT / "src/refinement/scene.py",
                        ROOT / "specs/masterplan.json"])
        for folder in ("study", "greybox", "rear"):
            sources.extend(p for p in (ROOT / "src" / folder).rglob("*.py")
                           if not p.name.startswith("test_"))
    receipts.record(ROOT, work, "build", sources, [dest, work / "candidate.sha256"])
    print(f"Candidate: {dest}")


def render_stamp(scene, recipe):
    # Only reuse pipeline output with the same scene bytes, lighting code,
    # view recipe, references, renderer and executable.
    from src.refinement.remote import FILES
    scripts = (*FILES, "src/refinement/metal_check.py")
    executable = Path(shutil.which(BLENDER) or BLENDER).resolve()
    blender = executable.stat()
    return {
        "scene": digest(scene),
        "backend": "METAL",
        "views": recipe["views"],
        "profile": recipe.get("render_profile", "auto"),
        "references": recipe["reference_sha256"],
        "scripts": {name: digest(ROOT / name) for name in scripts},
        "blender": [str(executable), blender.st_size, blender.st_mtime_ns],
    }


def render_pair_side(work, side, scene, recipe, lease):
    dest = work / side
    stamp = render_stamp(scene, recipe)
    files = ["cycles-cameras.json", "cycles-profile.txt"] + [f"cycles-{view['name']}.png" for view in recipe["views"]]
    cache_key = hashlib.sha256(json.dumps(stamp, sort_keys=True).encode()).hexdigest()
    shared = primary_checkout() / "build/render-farm/metal" / cache_key
    sources = [dest, shared]
    if side == "before" and recipe.get("reuse_before"):
        sources.append(ROOT / recipe["reuse_before"])
    for source in sources:
        proof = source / "cycles-stamp.json"
        if not proof.is_file():
            continue
        try:
            prior = json.loads(proof.read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(prior, dict) or prior.get("settings") != stamp or not isinstance(prior.get("files"), dict) or any(
            not (source / name).is_file() or digest(source / name) != prior["files"].get(name)
            for name in files
        ):
            continue
        if source != dest:
            for name in files + ["cycles-stamp.json"]:
                shutil.copy2(source / name, dest / name)
        print(f"Reused matched {side} Cycles evidence from {source}")
        return len(recipe["views"])
    from src.thermal import guard_local
    guard_local()
    run_blender(scene, f"cycles-{side}", work, f"cycles-{side}.log", lease)
    (dest / "cycles-stamp.json").write_text(json.dumps({
        "settings": stamp, "files": {name: digest(dest / name) for name in files}
    }, indent=2) + "\n")


    # Only one Metal writer owns the local queue. Keep worktree files private
    # and publish the verification stamp last, so a partial copy cannot match.
    shared.mkdir(parents=True, exist_ok=True)
    for name in files + ["cycles-stamp.json"]:
        shutil.copy2(dest / name, shared / name)
    return 0


def comparison(work, phase, recipe, *, labels=None):
    from src.refinement.evidence import evidence
    evidence(work, phase, recipe)
    labels = labels or {"before": "Before", "after": "After"}
    rows = []
    for v in recipe["views"]:
        name = v["name"]
        files = []
        if v.get("reference"):
            label = "Reference · fitted camera" if "inspection" in v else "Reference · original"
            files.append((label, f"reference/{name}.png"))
        for side, label in labels.items():
            files.append((label, f"{side}/{phase}-{name}.png"))
            if phase == "solid" and v.get("reference"):
                files.append((f"{side.title()} · edges", f"{side}/trace-{name}.png"))
        cards = "".join(
            f'<figure><figcaption>{html.escape(label)}</figcaption>'
            f'<a href="{file}"><img src="{file}"></a></figure>'
            for label, file in files
        )
        rows.append(f"<section><h2>{html.escape(name)}</h2><p>"
                    f"Frame {v['size']} · crop {v['crop']} · {v['samples']} samples for Cycles"
                    f"</p><div>{cards}</div></section>")
    (work / f"{phase}.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>Castle refinement</title>'
        '<style>body{font:16px system-ui;margin:24px;background:#17191c;color:#eee}'
        'section{margin-bottom:40px}section div{display:flex;gap:12px;flex-wrap:wrap}'
        'figure{margin:0;flex:1;min-width:240px}img{width:100%;height:auto}'
        'a{color:#9de3ef}figcaption{padding:8px 0}</style>'
        f"<h1>{html.escape(recipe['feature'])} · {phase}</h1>"
        "<p>Open each image for its original pixel size. Review geometry and reference targets before approval.</p>"
        + ('<p><a href="before/checks.json">Before geometry checks</a> · '
           '<a href="after/checks.json">After geometry checks</a></p>' if phase == "solid" else "")
        + ('<p><a href="protected-skyline.json">Protected skyline comparison</a></p>'
           if phase == "solid" and recipe.get("rear_probes") else "")
        + "".join(rows)
    )
    print(f"Review: {work / (phase + '.html')}")


@contextmanager
def recipe_slot(work):
    """A frozen revision has a single writer, including while waiting for a GPU."""
    with (work.parent / f".phase-{work.name}.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(f"{work.name} is already running. Follow that job or use another revision.") from None
        yield


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "build", "diagnose", "review"))
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--queue", action="store_true")

    parser.add_argument("--render-host", choices=("auto", "mac", "rtx"), default="auto")
    args = parser.parse_args()
    if args.queue and (args.phase != "review" or args.render_host == "mac"):
        parser.error("Queue only checked RTX reviews")
    if args.render_host == "rtx" and args.phase != "review":
        parser.error("The Windows worker accepts review pairs only")
    recipe = load_recipe(args.recipe)
    work = OUT / recipe["feature"]
    OUT.mkdir(parents=True, exist_ok=True)
    with recipe_slot(work):
        if args.phase == "prepare":
            prepare(recipe, work)
            return
        frozen = json.loads((work / "recipe.json").read_text())
        if any(frozen[key] != value for key, value in recipe.items()):
            raise ValueError("Recipe changed after baseline freeze. Create a new revision.")
        if digest(work / "baseline.blend") != frozen["baseline_sha256"]:
            raise ValueError("Frozen baseline changed")
        if frozen.get("frozen_source") and digest(Path(frozen["frozen_source"])) != frozen["source_sha256"]:
            raise ValueError("Frozen generator input changed")
        for path, sha in frozen["reference_sha256"].items():
            if digest(ROOT / path) != sha:
                raise ValueError(f"Reference changed: {path}")
        if args.phase == "build":
            with (blender_slot(render=False) if frozen["build"] != "candidate" else nullcontext()) as lease:
                build(frozen, work, args.candidate, lease)
            return
        candidate = work / "candidate.blend"
        if not candidate.is_file():
            raise ValueError("Build a candidate first")
        if digest(candidate) != (work / "candidate.sha256").read_text().strip():
            raise ValueError("Candidate changed after build. Create a new revision.")
        phase = "solid" if args.phase == "diagnose" else "cycles"
        if phase == "cycles" and not (work / "solid.html").is_file():
            raise ValueError("Run diagnose and inspect its evidence before review")
        if phase == "cycles":
            checks = json.loads((work / "after/checks.json").read_text())
            if not all(checks[key]["passed"] for key in ("route", "sockets", "joins")):
                raise ValueError("Resolve candidate geometry checks before review")
        scenes = (("before", work / "baseline.blend"), ("after", candidate))
        peak = storage.images(frozen["views"], len(scenes), remote=args.render_host != "mac", solid=phase == "solid")
        storage.preflight(primary_checkout(), f"refinement {phase}", peak)
        if phase == "cycles":
            from src.refinement import farm, remote
            if args.queue:
                remote.submit_review(work, frozen, queue=True)
                return
            with ExitStack() as stack:
                frames = 2 * len(frozen["views"])
                with farm.foreground_slot(frozen["feature"], args.render_host, frozen["views"], frames) as (host, lease, waited):
                    if host == "rtx":
                        folder, timing = remote.submit_review(work, frozen, waited)
                    else:
                        local = stack.enter_context(farm.local_review(work, frozen["feature"], frames, peak.total))
                        local["cached"] = sum(
                            render_pair_side(work, side, scene, frozen, lease) for side, scene in scenes
                        )
                if host == "rtx":
                    farm.complete_now(folder, timing)
                else:
                    comparison(work, phase, frozen)
            return
        with blender_slot(render=False) as lease:
            for side, scene in scenes:
                (work / side).mkdir(exist_ok=True)
                run_blender(scene, f"{phase}-{side}", work, f"{phase}-{side}.log", lease)
        comparison(work, phase, frozen)
        if phase == "solid":
            receipts.record(ROOT, work, phase, [work / "recipe.json", ROOT / "src/refinement/scene.py",
                                                *(scene for _, scene in scenes)],
                            [work / "solid.html", *(work / side / "checks.json" for side, _ in scenes)])
            for side in ("before", "after"):
                checks = json.loads((work / side / "checks.json").read_text())
                print(side, {key: checks[key]["passed"] for key in ("route", "sockets", "joins")})
            if not checks["route"]["passed"] or not checks["sockets"]["passed"] or not checks["joins"]["passed"]:
                raise RuntimeError("Candidate geometry checks failed; read after/checks.json")


if __name__ == "__main__":
    main()
