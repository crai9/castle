"""Reserve a private worktree for one castle detail generator."""

import argparse
import fcntl
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from src.blender_queue import primary_checkout
from src import storage
from src.refinement.routing import queue_snapshot
from src.study.provenance import ROOT, digest

INPUTS = "specs/study/session_inputs.json"
MANIFEST = "specs/study/references.json"
# A working lake checkout may have newer instructions, intake and host tools
# than HEAD. Never carry over uncommitted geometry or arbitrary build files.
SETUP = (
    "AGENTS.md",
    "README.md",
    "Makefile",
    "docs/current_state.md",
    "docs/workflows.md",
    "docs/parallel.md",
    "docs/refinement.md",
    "docs/render_worker.md",
    "docs/visual_study.md",
    "docs/lake_study.md",
    "docs/blender_env.md",
    "src/sessions.py",
    "docs/studio.md",
    "docs/storage.md",
    "docs/scene_archives.md",
    "docs/visual_scoring.md",
    "docs/incremental.md",
    "src/studio/activity.py",
    "src/studio/service.py",
    "src/studio/test_studio.py",
    "src/studio/__init__.py",
    "src/studio/__main__.py",
    "src/studio/boards.py",
    "src/studio/library.py",
    "src/studio/records.py",
    "src/storage.py",
    "src/test_storage.py",
    "src/receipts.py",
    "src/test_receipts.py",
    "src/blender_queue.py",
    "src/thermal.py",
    "src/refinement/frame_cache.py",
    "src/refinement/dashboard.py",
    "src/refinement/farm.py",
    "src/test_sessions.py",
    "src/refinement/run.py",
    "src/refinement/remote.py",
    "src/refinement/projection.py",
    "src/refinement/routing.py",
    "src/refinement/metal_check.py",
    "src/refinement/lake_review.py",
    "src/refinement/render_worker.py",
    "src/refinement/test_remote.py",
    "src/refinement/test_farm.py",
    "src/study/jobs.py",
    "src/study/test_references.py",
    INPUTS,
    MANIFEST,
)


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).rstrip("\n")


def read(path):
    return json.loads(path.read_text())


def write(path, record):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(record, indent=2) + "\n")
    temp.replace(path)


def verify(root, hashes):
    root = root.resolve()
    for name, expected in hashes.items():
        path = root / name
        if not path.resolve().is_relative_to(root) or not path.is_file() or digest(path) != expected:
            raise ValueError(f"Missing or changed input: {path}")


def originals(manifest):
    paths = {}
    for name, row in manifest["images"].items():
        if Path(name).is_absolute() or ".." in Path(name).parts or Path(name).suffix.lower() != ".png":
            raise ValueError(f"Invalid reference path: {name}")
        paths[f"reference/{name}"] = row["sha256"]
    return paths


def check_module(root, module):
    path = Path(module)
    campus = path.parent == Path("src/study") and path.stem in {
        "hall",
        "court",
        "range",
        "ascent",
        "skyline",
    }
    rear = path.parent.as_posix() in {
        "src/rear/geometry",
        "src/rear/upper",
        "src/rear/approach",
        "src/rear/foreground",
    } and path.stem not in {"__init__", "common", "assemble", "survey", "render_views", "terrain"}
    if (
        not (campus or rear)
        or path.suffix != ".py"
        or not (root / path).is_file()
        or (root / path).is_symlink()
        or git(root, "ls-files", "--", module) != module
    ):
        raise ValueError("Specify a building generator, e.g. MODULE=src/study/hall.py")


def start(root, folder, feature, module, records):
    check_module(root, module)
    target = folder / feature
    if target.exists() or feature in records:
        raise ValueError(f"{feature} already exists. Inspect make sessions or use a fresh name.")
    for other, record in records.items():
        if record["status"] != "released" and record["module"] == module:
            raise ValueError(f"{module} is reserved by {other}")
    base = git(root, "rev-parse", "HEAD")
    branch = f"detail/{feature}"
    if git(root, "branch", "--list", branch):
        raise ValueError(f"Branch already exists: {branch}")
    if git(root, "diff", "--name-only", base, "--", module):
        raise ValueError(f"Resolve pending primary changes to {module} before assigning it")

    # Check the accepted scenes and registered originals before creating a branch.
    files = {name: digest(root / name) for name in SETUP}
    files.update(read(root / INPUTS))
    manifest = read(root / MANIFEST)
    files.update(originals(manifest))
    verify(root, files)
    storage.preflight(root, "new worktree and frozen inputs",
                      storage.Estimate(copies=sum((root / name).stat().st_size for name in files)))
    receipt = folder / f"{feature}.json"
    record = dict(
        status="starting", module=module, base=base, branch=branch, inputs=files, manifest=manifest
    )
    git(root, "worktree", "add", "-b", branch, str(target), base)
    # Record a successful checkout before copying, so an interrupted copy
    # remains visible but a failed Git command can be retried.
    write(receipt, record)
    check_module(target, module)
    for name, expected in files.items():
        dest = target / name
        if dest.is_file() and digest(dest) == expected:
            continue
        if not dest.resolve().is_relative_to(target) or dest.is_symlink():
            raise ValueError(f"Unsafe destination: {dest}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            # Only a file from the branch just created can already be present.
            shutil.copy2(root / name, dest)
        else:
            storage.freeze(root / name, dest, expected=expected)
        if dest.suffix == ".blend":
            dest.chmod(0o444)
    verify(target, files)
    (target / "build/session.mk").write_text(f"PYTHON ?= {sys.executable}\n")
    record["status"] = "active"
    write(receipt, record)
    print(f"Ready: {target}\nBranch: {branch}\nClaim: {module}\nRecord: {receipt}")
    print("Leave inherited setup changes alone. Hand off the generator and any new reference proposals.")
    print(f"Run make session-check and make refs from {target}")
    print(f"Suggested recipe feature: {feature.replace('-', '_')}_r1")


def check(target, record):
    if record["status"] != "active" or git(target, "branch", "--show-current") != record["branch"]:
        raise ValueError("Inactive claim or wrong branch")
    # A new close-up can be routed locally while one integrator controls the
    # shared manifest. Existing routes, registrations and originals stay fixed.
    manifest = read(target / MANIFEST)
    proposed = manifest["images"].keys() - record["manifest"]["images"].keys()
    files = record["inputs"].copy()
    if proposed:
        files.update(originals(manifest))
        for name in sorted(proposed):
            print(f"Proposed reference for integration: {name}")
            manifest["images"].pop(name)
        if manifest != record["manifest"]:
            raise ValueError("Existing reference registration changed")
        files[MANIFEST] = digest(target / MANIFEST)
    verify(target, files)
    # Include committed, staged, unstaged and untracked work. Inherited setup
    # differences from HEAD have already been compared to the recorded bytes.
    changed = git(target, "diff", "--no-renames", "--name-only", "-z", record["base"])
    extra = git(target, "ls-files", "--others", "--exclude-standard", "-z")
    paths = set((changed + extra).split("\0")) - {""}
    unexpected = paths - files.keys() - {record["module"]}
    if unexpected:
        raise ValueError(f"Outside the assigned module: {sorted(unexpected)}")
    check_module(target, record["module"])
    print(f"Verified inputs and scope for {record['branch']} at base {record['base']}")
    print("Generator changed" if record["module"] in paths else "Generator unchanged")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("session", "sessions", "session-check", "release-session"))
    parser.add_argument("--feature", default="")
    parser.add_argument("--module", default="")
    args = parser.parse_args()
    root = primary_checkout()
    folder = root / "build/sessions"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        records = {p.stem: read(p) for p in sorted(folder.glob("*.json"))}
        if args.action == "sessions":
            print(f"Primary  {root}  lake, placement, shared code, reference intake and integration")
            for name, record in records.items():
                print(record["status"], record["branch"], record["module"], folder / name)
            from src.studio import HOME
            print("Castle Studio ·", HOME, "· make studio-start · make studio-notes")
            if ROOT == root:
                print("Here: primary. Keep lake work here. Claim a building before editing it.")
                review = root / "build/lake/recon4/review.html"
                if review.is_file():
                    print("Private Z and Z2 review:", HOME + "#review")
            storage.preflight(root, "workspace", enforce=False)
            if ROOT.parent == folder and ROOT.name in records:
                print("Here:", ROOT, "·", records[ROOT.name]["status"], "· run make session-check")
            elif ROOT != root:
                print("Here: unclaimed worktree. Start new assignments from the primary checkout.")
            print(queue_snapshot(root), "· local snapshot only. make render-status checks connectivity.")
            farm = root / "build/render-farm"
            if (farm / "index.html").exists():
                from src.refinement.farm import ACTIVE, visible_jobs

                pending = sum(j["state"] in (*ACTIVE, "local", "waiting") for j in visible_jobs())
                print(
                    "Render queue:",
                    HOME + "#renders",
                    "·",
                    pending,
                    "active or waiting · make render-jobs",
                )
            return
        if args.action == "session-check":
            if ROOT.parent != folder or ROOT.name not in records:
                parser.error("Run make session-check inside the claimed worktree")
            check(ROOT, records[ROOT.name])
            return
        if ROOT != root:
            parser.error(f"Manage claims from the primary checkout at {root}")
        feature = args.feature
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", feature):
            parser.error("Choose a lowercase feature name, e.g. FEATURE=hall-entrance")
        if args.action == "session":
            start(root, folder, feature, Path(args.module).as_posix(), records)
        else:
            if feature not in records:
                parser.error("Unknown feature")
            record = records[feature]
            record["status"] = "released"
            write(folder / f"{feature}.json", record)
            print(f"Released {feature}. Worktree, branch and evidence retained.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
