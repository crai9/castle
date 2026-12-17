"""Publish matched landscape comparisons without changing the material review."""

import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/study/rear_landscape"
PUBLIC = ROOT / "renders/rear/landscape"
VIEWS = "A B road stair descent terraces middle above below".split()


def publish():
    saved = (OUT / "landscape.blend").stat().st_mtime_ns
    for name in ["checks.json", "verification.json"] + [v + ".png" for v in VIEWS]:
        assert (OUT / name).stat().st_mtime_ns >= saved, name
    checks = json.loads((OUT / "checks.json").read_text())
    assert checks["overall_pass"] and checks["gates"]["study_renders"]["passed"]
    for name in VIEWS:
        with (
            Image.open(PUBLIC.parent / "textured" / (name + ".jpg")) as source,
            Image.open(OUT / (name + ".png")) as im,
        ):
            divisor = 2 if name in ("A", "B") else 1
            assert im.size == tuple(k // divisor for k in source.size)
            im.convert("RGB").save(PUBLIC / (name + ".jpg"), quality=95, subsampling=0)
    summary = json.loads((OUT / "verification.json").read_text())
    summary["checks"] = {name: g["passed"] for name, g in checks["gates"].items()}
    (PUBLIC / "report.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    publish()
