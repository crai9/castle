"""Run the workspace, report a task, submit an explicit review request, or read notes."""

import argparse
import os
import sys
from pathlib import Path
from . import HOME, PORT, records
from src.blender_queue import primary_checkout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("serve").add_argument("--port", type=int, default=PORT)
    for name in ("start", "stop", "status", "restart", "notes"):
        sub.add_parser(name)
    board = sub.add_parser(
        "board", help="Create a comparison from existing, equally sized images"
    )
    board.add_argument("id")
    board.add_argument("--title", required=True)
    board.add_argument("--view", default="Frame")
    board.add_argument(
        "--image", action="append", nargs=2, metavar=("LABEL", "PATH"), required=True
    )
    for name in ("work", "request"):
        command = sub.add_parser(name)
        command.add_argument("id")
        for field in ("title", "owner", "note", "target"):
            command.add_argument("--" + field, default="")
        command.add_argument("--state", choices=records.STATES)
    args = parser.parse_args()
    root = primary_checkout()
    if root != Path(__file__).resolve().parents[2]:
        # Worktree clients share the primary app and records. Prefer the checkout’s interpreter.
        os.chdir(root)
        os.execv(
            sys.executable, [sys.executable, "-B", "-m", "src.studio", *sys.argv[1:]]
        )
    if args.action == "serve":
        from .server import serve

        return serve(root, args.port)
    if args.action == "board":
        from .boards import compose, studio_link

        try:
            path = compose(root, args.id, args.title, args.view, args.image)
        except FileExistsError:
            parser.error("Comparison already exists. Choose a new ID.")
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        print(studio_link(path, root))
        return
    if args.action in ("work", "request"):
        try:
            record = records.report(
                root,
                "work" if args.action == "work" else "requests",
                args.id,
                title=args.title,
                owner=args.owner,
                note=args.note,
                target=args.target,
                state=args.state,
            )
        except ValueError as exc:
            parser.error(str(exc))
        print(HOME, record["id"], record["state"], record["title"])
    elif args.action == "notes":
        for row in records.items(root, "notes"):
            if not row["resolved"]:
                print(
                    f"{row['id']} · {row['title']} · {HOME}{row['route']}\n{row['note']}\n"
                )
    else:
        from .service import manage

        manage(root, args.action)


if __name__ == "__main__":
    main()
