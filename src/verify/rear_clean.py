"""Review a narrow allowlist of redundant rear scenes. Dry run by default."""

import argparse
from dataclasses import dataclass
import hashlib
import subprocess

from src.study.provenance import ROOT, digest

# Paths relative to build/. Register only disposable copies, never frozen inputs.
# A match must survive in a separate, retained revision.
COPIES = {
    "crossings/before.blend": "rear_audit/audit.blend",
    "meadow/base.blend": "details/after/study.blend",
}


# Pin unique experiments to both their exact bytes and their reviewed successor.
# A new export at the same path must never inherit an earlier decision.
@dataclass(frozen=True)
class Trial:
    sha: str
    keep: str
    keep_sha: str


TRIALS = {
    "crossings/trial/crossings.blend": Trial(
        "4a380d3c784b5a160dc226571d9035617f5d86f967f9dbebfa7e2f29f6657f6c",
        "crossings/working/crossings.blend",
        "7f16fbe9fb86df79c08d02c3971aa921bbef8e13471ed5c2528dd0ef978d350c",
    ),
    "crossings/after/crossings.blend": Trial(
        "047faa9cbb0b881d4b8c9b4f3b7879208d72cf60dbda92581bf14cd61b596616",
        "crossings/working/crossings.blend",
        "7f16fbe9fb86df79c08d02c3971aa921bbef8e13471ed5c2528dd0ef978d350c",
    ),
    "w678/trial1/approach.blend": Trial(
        "e27866c2dfc893c09414dd0cf31a89e1a86bcd9adf3d0408f980fe541dcd208a",
        "w678/final/approach.blend",
        "4fa21b9174d16c1a43517e2f7edbf64ca58b6d9cff7768f8e021ee258003519d",
    ),
    "h512/trial/approach.blend": Trial(
        "f6237829fb32e4324010f4b6b24bcce6ade67802201ca5a8274f0c2728dc36e4",
        "h512/final/approach.blend",
        "d4b6a93030d7690ad8169f10c563a939e5a9a41172fb7736518b44492397a086",
    ),
    "masonry/trial/approach.blend": Trial(
        "b5f2a3c7ca61d0b14930e80ae58088ae9795137062bacda53586efc4f536457d",
        "masonry/candidate/approach.blend",
        "48453a2b6d53650b8a2811a007350861b8553476135a157546fa23f0154d0a7b",
    ),
    "slate/trial_mat/approach.blend": Trial(
        "9572fbb09cf35df93f78e09acce4956008d21283882eb64aa75d6eabd8ff3e0b",
        "slate/candidate/approach.blend",
        "a6b339db6fc898176198286de3faf100eeaab8631fd28bb9265b2fa0b8d45c0e",
    ),
}


@dataclass(frozen=True)
class Candidate:
    name: str
    keep: str
    reason: str
    size: int
    sha: str
    keep_sha: str


def regular_scene(build, name):
    path = build / name
    return (
        path.suffix == ".blend"
        and path.is_relative_to(build)
        and path.resolve() == path
        and path.is_file()
    )


def stamp(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def plan(build, tracked, group, snapshots):
    """Ignore unknown files and refuse links, tracked scenes and changed copies."""
    candidates = []
    protected = {*COPIES.values(), *tracked}
    protected.update(trial.keep for trial in TRIALS.values())
    rules = []
    if group in ("all", "duplicates"):
        rules.extend((name, keep, None) for name, keep in COPIES.items())
    if group in ("all", "trials"):
        rules.extend((name, trial.keep, trial) for name, trial in TRIALS.items())

    checksums = {}

    def checksum(name):
        if name not in checksums:
            snapshots[name] = stamp(build / name)
            checksums[name] = digest(build / name)
        return checksums[name]

    for name, keep, expected in rules:
        if name in protected or not regular_scene(build, name):
            continue
        path = build / name
        if not regular_scene(build, keep) or path.samefile(build / keep):
            print(f"Skip build/{name} (no independent retained file)")
            continue
        if expected is None:
            reason = "exact duplicate"
            matches = path.stat().st_size == (build / keep).stat().st_size and (
                checksum(name) == checksum(keep)
            )
        else:
            reason = "superseded trial"
            matches = (
                checksum(keep) == expected.keep_sha and checksum(name) == expected.sha
            )
        if not matches:
            print(f"Skip build/{name} (content mismatch)")
            continue
        candidates.append(
            Candidate(
                name, keep, reason, path.stat().st_size, checksum(name), checksum(keep)
            )
        )
    return candidates


def review(build, tracked, group="all", apply=None):
    snapshots = {}
    candidates = plan(build, tracked, group, snapshots)
    # Hashing large scenes takes time. Recheck the entire batch before acting.
    for name, initial in snapshots.items():
        if not regular_scene(build, name) or stamp(build / name) != initial:
            raise SystemExit(f"Scene changed during inspection: build/{name}")
    total = sum(c.size for c in candidates)
    token = hashlib.sha256(repr((group, candidates)).encode()).hexdigest()[:16]
    print("DRY RUN" if apply is None else "Checking approved plan")
    for c in candidates:
        print(f"  {c.size / 1e6:7.1f} MB  build/{c.name} ({c.reason})")
        print(f"              keep build/{c.keep}")
    print(f"{len(candidates)} scenes, {total:,} logical bytes ({total / 1e9:.3f} GB)")
    if apply is None:
        print("Nothing removed.")
        if candidates:
            print(f"Plan ID {token}  /  group {group}")
        return token
    if not candidates or apply != token:
        raise SystemExit("No matching plan. Run make rear-clean again.")
    for c in candidates:
        (build / c.name).unlink()
        print(f"Removed build/{c.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", metavar="PLAN_ID")
    parser.add_argument(
        "--group", choices=("all", "duplicates", "trials", "camera-packs"), default="all"
    )
    args = parser.parse_args()
    # Fail closed outside a checkout. Never clean the tracked production greybox.
    files = subprocess.check_output(["git", "ls-files", "-z", "--", "build/"], cwd=ROOT)
    tracked = {p.removeprefix("build/") for p in files.decode().split("\0") if p}
    if args.group == "camera-packs":
        from src.verify import camera_retention
        camera_retention.review(ROOT, tracked, args.apply)
        return
    review(ROOT / "build", tracked, args.group, args.apply)


if __name__ == "__main__":
    main()
