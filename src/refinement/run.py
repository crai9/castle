"""Freeze a study baseline and produce matched local refinement evidence."""
import argparse
import fcntl
import hashlib
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/refinements"
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_recipe(path):
    recipe = json.loads(path.read_text())
    if not recipe["feature"].isidentifier():
        raise ValueError("Feature must be a simple identifier")
    baseline = ROOT / recipe["baseline"]
    if baseline.suffix != ".blend" or not baseline.is_file():
        raise ValueError(f"Missing baseline: {baseline}")
    if recipe.get("build") not in ("rear", "campus", "candidate"):
        raise ValueError("Choose rear, campus or candidate build")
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
        if view["light"] not in ("above", "below"):
            raise ValueError("Choose above or below lighting")
        reference = view.get("reference")
        if reference:
            if view.get("camera") not in ("CAM_REF_ABOVE", "CAM_REF_BELOW", "CAM_REAR_A"):
                raise ValueError("A registered plate requires its locked camera")
            expected = {"CAM_REF_ABOVE": "above.png", "CAM_REF_BELOW": "below.png",
                        "CAM_REAR_A": "rear-winter.png"}[view["camera"]]
            if (ROOT / reference).resolve() != (ROOT / "reference" / expected).resolve():
                raise ValueError("Use the original plate for the selected locked camera")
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


def run_blender(scene, phase, work, log_name):
    log_path = work / log_name
    with log_path.open("w") as log:
        result = subprocess.run(
            [BLENDER, "-b", str(scene), "--python-exit-code", "1", "-P",
             str(ROOT / "src/refinement/scene.py"), "--", phase, str(work)],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
        )
    if result.returncode:
        raise RuntimeError(f"Blender {phase} failed ({result.returncode}); see {log_path}")


def prepare(recipe, work):
    # Unique revision directories preserve prior baselines and review evidence.
    work.mkdir(parents=True, exist_ok=False)
    baseline = ROOT / recipe["baseline"]
    shutil.copy2(baseline, work / "baseline.blend")
    if digest(baseline) != digest(work / "baseline.blend"):
        raise RuntimeError("Baseline changed during copy")
    recipe["baseline_sha256"] = digest(work / "baseline.blend")
    if recipe["build"] != "candidate":
        source = ROOT / recipe["source"]
        # The campus generator requires the greybox filename.
        frozen = work / "inputs" / source.name
        frozen.parent.mkdir()
        shutil.copy2(source, frozen)
        if digest(source) != digest(frozen):
            raise RuntimeError("Generator input changed during copy")
        recipe["frozen_source"] = str(frozen)
        recipe["source_sha256"] = digest(frozen)
    recipe["reference_sha256"] = {
        view["reference"]: digest(ROOT / view["reference"])
        for view in recipe["views"] if view.get("reference")
    }
    (work / "recipe.json").write_text(json.dumps(recipe, indent=2) + "\n")
    subprocess.run([sys.executable, "src/study/references.py"], cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL)
    print(f"Frozen baseline: {work / 'baseline.blend'}")


def build(recipe, work, candidate):
    dest = work / "candidate.blend"
    if dest.exists():
        raise ValueError("Candidate already exists. Use a new feature revision.")
    if recipe["build"] == "candidate":
        if not candidate or not candidate.is_file():
            raise ValueError("Pass CANDIDATE=path/to/assembled.blend")
        shutil.copy2(candidate, dest)
        if digest(dest) != digest(candidate):
            raise RuntimeError("Candidate changed during copy")
    else:
        run_blender(Path(recipe["frozen_source"]), "build", work, "build.log")
    (work / "candidate.sha256").write_text(digest(dest) + "\n")
    print(f"Candidate: {dest}")


def render_stamp(scene, recipe):
    # Only reuse pipeline output with the same scene bytes, lighting code,
    # view recipe, references, renderer and executable.
    scripts = ("src/refinement/scene.py", "src/study/build.py", "src/greybox/build_greybox.py")
    executable = Path(shutil.which(BLENDER) or BLENDER).resolve()
    blender = executable.stat()
    return {
        "scene": digest(scene),
        "views": recipe["views"],
        "profile": recipe.get("render_profile", "auto"),
        "references": recipe["reference_sha256"],
        "scripts": {name: digest(ROOT / name) for name in scripts},
        "blender": [str(executable), blender.st_size, blender.st_mtime_ns],
    }


def render_pair_side(work, side, scene, recipe):
    dest = work / side
    stamp = render_stamp(scene, recipe)
    files = ["cycles-cameras.json", "cycles-profile.txt"] + [f"cycles-{view['name']}.png" for view in recipe["views"]]
    sources = [dest]
    if side == "before" and recipe.get("reuse_before"):
        sources.append(ROOT / recipe["reuse_before"])
    for source in sources:
        proof = source / "cycles-stamp.json"
        if not proof.is_file():
            continue
        prior = json.loads(proof.read_text())
        if prior["settings"] != stamp or any(
            not (source / name).is_file() or digest(source / name) != prior["files"].get(name)
            for name in files
        ):
            continue
        if source != dest:
            for name in files + ["cycles-stamp.json"]:
                shutil.copy2(source / name, dest / name)
        print(f"Reused matched {side} Cycles evidence from {source}")
        return
    run_blender(scene, f"cycles-{side}", work, f"cycles-{side}.log")
    (dest / "cycles-stamp.json").write_text(json.dumps({
        "settings": stamp, "files": {name: digest(dest / name) for name in files}
    }, indent=2) + "\n")


def comparison(work, phase, recipe):
    from src.refinement.evidence import evidence
    evidence(work, phase, recipe)
    rows = []
    for v in recipe["views"]:
        name = v["name"]
        files = []
        if v.get("reference"):
            files.append(("Reference · original", f"reference/{name}.png"))
        for side in ("before", "after"):
            files.append((side.title(), f"{side}/{phase}-{name}.png"))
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "build", "diagnose", "review"))
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    recipe = load_recipe(args.recipe)
    work = OUT / recipe["feature"]
    OUT.mkdir(parents=True, exist_ok=True)
    # Shared across all invocations of this pipeline, including different features.
    with (OUT / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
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
            build(frozen, work, args.candidate)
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
        for side, scene in (("before", work / "baseline.blend"), ("after", candidate)):
            (work / side).mkdir(exist_ok=True)
            if phase == "cycles":
                render_pair_side(work, side, scene, frozen)
            else:
                run_blender(scene, f"{phase}-{side}", work, f"{phase}-{side}.log")
        comparison(work, phase, frozen)
        if phase == "solid":
            for side in ("before", "after"):
                checks = json.loads((work / side / "checks.json").read_text())
                print(side, {key: checks[key]["passed"] for key in ("route", "sockets", "joins")})
            if not checks["route"]["passed"] or not checks["sockets"]["passed"] or not checks["joins"]["passed"]:
                raise RuntimeError("Candidate geometry checks failed; read after/checks.json")


if __name__ == "__main__":
    main()
