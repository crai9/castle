"""Inventory, copy and test standalone historical trial archives. No deletion command."""

import argparse
import json
from pathlib import Path
import struct

from src.storage import SpaceError
from . import archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("inventory", help="Refresh the local scene inventory and archive status")
    for action in ("plan", "pack", "verify", "test-restore", "restore"):
        command = actions.add_parser(action)
        command.add_argument("name", help="Batch name under build/scene-archive")
        if action == "plan":
            command.add_argument("paths", metavar="FILE", nargs="+", help="Exact project-relative scene paths")
            continue
        command.add_argument("--expect", required=True, help="Manifest SHA-256 from the measured plan")
        if action == "restore":
            command.add_argument("destination", help="New directory name under build/scene-archive/restores")
        if action in ("restore", "test-restore"):
            command.add_argument("--only", action="append", help="Exact file from the plan. Repeatable.")
    args = parser.parse_args()
    root = Path.cwd().resolve()
    if args.action == "inventory":
        report = archive.inventory(root)
    elif args.action == "plan":
        report = archive.plan(root, args.name, args.paths)
    else:
        if args.action == "pack":
            report = archive.pack(root, args.name, args.expect)
        else:
            report = archive.verify(root, args.name, args.expect, only=getattr(args, "only", None),
                                    destination=getattr(args, "destination", None),
                                    trial=args.action == "test-restore")
        archive.inventory(root)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, TypeError, KeyError, ValueError, SpaceError, struct.error) as error:
        raise SystemExit(f"Scene archive stopped. {error}") from None
