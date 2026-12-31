"""Reject layout-only edits to the older, separately dressed source assembly."""

import json

from src.structure.packet import ROOT, sources, version


def inheritance(inputs):
    return version({k: v for k, v in inputs.items()
                    if k.startswith(("src/greybox/", "src/rear/", "specs/rear/"))
                    or k == "specs/masterplan.json"})


def check():
    record = json.loads((ROOT / "specs/study/structure.json").read_bytes())
    if inheritance(sources()) != record["inheritance"]:
        raise ValueError("The legacy layout changed independently of its frozen detail source. "
                         "Move structural changes into src/structure for both models or reconcile "
                         "the legacy inputs before rebasing the pair.")


if __name__ == "__main__":
    check()
