"""Check the local GPU in the same Blender process that will run the frozen review."""

import os
from pathlib import Path
import sys

import bpy

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root), str(root / "src")]

from src.refinement.render_worker import check_device
from study.build import configure_render_engine

os.environ["CYCLES_DEVICE_TYPE"] = "METAL"
scene = bpy.context.scene
configure_render_engine(scene, "CYCLES", 12, require_gpu=True)
check_device(scene, "METAL")
