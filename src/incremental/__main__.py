"""Create and inspect local geometry revisions. Never overwrites a revision or launches a render."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from src import receipts, storage
from src.incremental.store import STEMS, Study, payloads, read, require


def check_outputs(db, name, mode, directory):
    folder = db.safe(directory)
    report = read(db.safe(folder / "result.json"))
    row = db.manifest(name)
    require(report["delta"] == row["sha256"] and report["mode"] == mode and set(report["models"]) == set(STEMS),
            f"Different or incomplete {mode} for {name}")
    for stem, entry in report["models"].items():
        scene = db.safe(folder / (stem + ".blend"))
        require(db.digest(scene) == entry["sha256"], f"Damaged {mode} at {scene}")
    return report


def blender(db, name, mode, compare=False, scratch=False):
    """Queue an isolated process. Publish only after the pair has reopened and both inputs rechecked."""
    require(os.environ.get("WORKERS") == "1", "Use WORKERS=1 for Blender")
    row = db.verify(name)
    chain = db.layers(name)
    require(not compare or not row["parent"], "Only R4 roots have a frozen visual oracle")
    inputs = [db.control(stem, "blend") for stem in STEMS]
    for part in chain:
        inputs.append(db.folder(part["name"]) / "delta.json")
        for layer in part["models"].values():
            inputs.extend(db.pool(k) for k in payloads(layer))
    if mode == "preview":
        for item in chain[:-1]:
            p = db.folder(item["name"]) / "preview"
            check_outputs(db, item["name"], mode, p)
            inputs.extend([p / "result.json", *(p / (s + ".blend") for s in STEMS)])
    target = db.safe(db.folder(name) / mode)
    if target.exists() and not scratch:
        report = check_outputs(db, name, mode, target)
        require(not compare or all(r.get("appearance_checked") for r in report["models"].values()),
                "Use --scratch --compare for a fresh comparison against the historical scenes")
        print(f"Reusing verified {target}")
        return
    storage.preflight(db.root, "incremental " + mode, storage.Estimate(copies=2 * sum(p.stat().st_size for p in inputs)))
    script = Path(__file__).with_name("blender.py")
    inputs.extend([script, script.with_name("store.py"), script.with_name("__main__.py"),
                   db.safe("src/greybox/plate_visibility.py"), db.safe("src/study/surfaces.py"),
                   db.safe("src/verify/linked_blender.py"), db.safe("studies/lake/reconstruction/landmarks.json")])
    stamp = receipts.describe(db.root, inputs)
    with tempfile.TemporaryDirectory(dir=db.folder(name), prefix=".stage-") as temp:
        args = [sys.executable, "-B", "-m", "src.blender_queue", "-b", "--factory-startup",
                "--disable-autoexec", "--python-exit-code", "1", "--python", str(script),
                "--", temp, name, mode, "compare" if compare else "normal"]
        subprocess.run(args, cwd=db.root, check=True)
        directory = Path(temp)
        check_outputs(db, name, mode, directory)
        require(stamp == receipts.describe(db.root, inputs), "Incremental inputs changed during Blender replay")
        if scratch:
            print(f"Temporary {mode} verified. No scene retained.")
            return
        outputs = [directory / "result.json", *(directory / (s + ".blend") for s in STEMS)]
        for p in outputs:
            p.chmod(0o444)
        require(not os.path.lexists(target), f"Unexpected existing directory {target}")
        os.rename(directory, target)
        receipts.record(db.root, db.folder(name), "build", inputs, [target / p.name for p in outputs])
        print("Ready", target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("build", "verify", "preview", "materialize"):
        cli = sub.add_parser(action)
        cli.add_argument("names", nargs="+")
        if action in ("preview", "materialize"):
            cli.add_argument("--compare", action="store_true", help="Check materials, visibility and UVs against R4")
            cli.add_argument("--scratch", action="store_true", help="Validate in temporary storage and discard")
    cli = sub.add_parser("derive", help="Read build/incremental/recipes/NAME.json")
    cli.add_argument("names", nargs="+")
    sub.add_parser("status")
    args = parser.parse_args()
    db = Study()
    for name in getattr(args, "names", []):
        db.folder(name)
        if args.action == "build":
            from src.incremental.reconstruction import bootstrap
            storage.preflight(db.root, "incremental import", storage.Estimate(arrays=250_000_000))
            bootstrap(db, name)
        elif args.action == "derive":
            from src.incremental.recipe import derive
            derive(db, name)
        elif args.action == "verify":
            db.verify(name)
            for mode in ("preview", "materialized"):
                folder = db.folder(name) / mode
                if folder.exists():
                    chain = db.layers(name)
                    for row in chain if mode == "preview" else chain[-1:]:
                        check_outputs(db, row["name"], mode, db.folder(row["name"]) / mode)
            print("Verified", name)
        else:
            mode = "preview" if args.action == "preview" else "materialized"
            blender(db, name, mode, args.compare, args.scratch)
    if args.action == "verify":
        return
    status = db.status()
    print(f"{len(status['variants'])} revisions, {status['delta_bytes']:,} bytes of shared geometry changes, "
          f"{status['preview_bytes']:,} bytes of previews")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Incremental build stopped. {exc}") from exc
