"""Preview edits on the frozen camera copy without touching verified scenes."""

# ruff: noqa: E402
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from src.rear import finish, landscape
from src.rear.foreground import assemble

out = ROOT / "build/study/preview_rear"
names = sys.argv[sys.argv.index("--") + 1 :]
if Path(bpy.data.filepath) != assemble.SOURCE:
    raise ValueError("Run make rear first to prepare the camera copy")
if not names or set(names) - {"A", "B", "above", "below", *finish.views()}:
    raise ValueError("Select rear cameras with REAR_VIEWS")
out.mkdir(exist_ok=True)
scene = bpy.context.scene
assemble.build_shells(scene, out)
finish.finish(scene, out)
finish.build.lights(scene, True)
landscape.plant(scene, out)
finish.render(scene, names, True, out=out)
