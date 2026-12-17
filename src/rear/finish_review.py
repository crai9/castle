"""Publish the rear review only after verifying the reopened copy and all views."""

from pathlib import Path
import json
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "build/study/rear_finish"
PUBLIC = ROOT / "renders/rear/textured"
VIEWS = "A B lantern terraces middle roofs slates road stair walk descent join above below".split()


def publish():
    blend = (SOURCE / "rear_finish.blend").stat().st_mtime_ns
    checks = json.loads((SOURCE / "checks.json").read_text())
    assert checks["overall_pass"] and checks["gates"]["study_renders"]["passed"]
    coverage = json.loads((SOURCE / "coverage.json").read_text())
    for name in [*VIEWS, "checks", "coverage"]:
        path = SOURCE / (name + (".png" if name in VIEWS else ".json"))
        assert path.stat().st_mtime_ns >= blend, path
        if name in VIEWS:
            size = {
                "A": (6356, 3256),
                "B": (6356, 3256),
                "above": (4280, 2148),
                "below": (1683, 935),
            }.get(name, (1920, 1080))
            with Image.open(path) as image:
                assert image.size == size, path
                image.verify()
    for name in VIEWS:
        with Image.open(SOURCE / (name + ".png")) as image:
            image.convert("RGB").save(
                PUBLIC / (name + ".jpg"), quality=96, subsampling=0
            )
    coverage["checks"] = {key: gate["passed"] for key, gate in checks["gates"].items()}
    coverage["objects"] = json.loads((SOURCE / "parts.json").read_text())
    (PUBLIC / "coverage.json").write_text(json.dumps(coverage, indent=2) + "\n")


if __name__ == "__main__":
    publish()
