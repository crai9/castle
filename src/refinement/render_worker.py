"""Run inside Blender on a private job copy. Never save the source scene."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import threading
import time
import zipfile

import bpy
from mathutils import Vector


def check_device(scene, backend):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    devices = [d for d in prefs.devices if d.use]
    if (
        scene.render.engine != "CYCLES"
        or scene.cycles.device != "GPU"
        or prefs.compute_device_type != backend
        or len(devices) != 1
        or devices[0].type != backend
        or (backend == "OPTIX" and devices[0].name != "NVIDIA GeForce RTX 4080")
    ):
        raise RuntimeError(f"Expected only {backend}/GPU, got {[(d.type, d.name) for d in devices]}")
    print(f"CYCLES {backend} GPU {devices[0].name}", flush=True)
    return devices[0].name


def lake_cameras(scene, views):
    """Recreate the two temporary inspection cameras with L2's longer clip range."""
    for view in views:
        pos, target, lens = view.pop("pose")
        camera = bpy.data.objects.new("Pilot", bpy.data.cameras.new("Pilot"))
        scene.collection.objects.link(camera)
        camera.location = pos
        camera.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = lens
        camera.data.clip_end = 32000
        view["camera"] = camera.name


def lake_daylight(scene, mode):
    # Match build/lake/l2/code/daylight.py after study.view resets the atmosphere.
    air = scene.objects["STUDY_ValleyAir"]
    air.hide_render = mode != "air"
    if mode == "air":
        air.scale = (58, 57, 22)
        air.location = (0, 0, 0)
        air.active_material.node_tree.nodes["Moisture"].inputs["Density"].default_value = 0.000075
    for material in bpy.data.materials:
        if material.name.startswith("Study • Outer") and material.node_tree:
            tree = material.node_tree
            for node in tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    strength = node.inputs["Emission Strength"]
                    for link in list(strength.links):
                        tree.links.remove(link)
                    strength.default_value = 0
    bpy.context.view_layer.update()


def sample_memory(stop, readings):
    """Device-wide sampled usage, including other applications."""
    while not stop.is_set():
        try:
            result = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", "0"],
                timeout=4,
                text=True,
            )
            readings.append(int(result.strip()))
        except (OSError, ValueError, subprocess.SubprocessError):
            return
        stop.wait(1)


def main():
    start = time.monotonic()
    root = Path(__file__).resolve().parents[2]
    work = root.parent
    job = json.loads((root / "job.json").read_bytes())
    backend = "OPTIX" if sys.platform == "win32" else "METAL"
    if bpy.app.version != (5, 3, 1) or job["backend"] != backend:
        raise RuntimeError(f"Unexpected Blender version or platform: {bpy.app.version}, {backend}")
    if backend == "OPTIX":
        import msvcrt

        # The OS releases this lock even if a worker exits unexpectedly.
        lock = (work.parent / "render.lock").open("a+b")
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    os.environ.update(WORKERS="1", CYCLES_DEVICE_TYPE=backend)
    sys.path[:0] = [str(root), str(root / "src")]
    from study import build
    from src.refinement.projection import check_projection
    from src.refinement import frame_cache

    configure = build.configure_render_engine
    configure(bpy.context.scene, "CYCLES", 12, require_gpu=True)
    device = check_device(bpy.context.scene, backend)
    readings, stop = [], threading.Event()
    if backend == "OPTIX":
        threading.Thread(target=sample_memory, args=(stop, readings), daemon=True).start()

    report = dict(
        job=job["id"],
        backend=backend,
        device=device,
        version=bpy.app.version_string,
        build=bpy.app.build_hash.decode(),
        batches={},
    )
    for name, expected in job["scripts"].items():
        if frame_cache.sha((root / name).read_bytes()) != expected:
            raise RuntimeError(f"Changed render script: {name}")
    report["request_sha256"] = frame_cache.sha((root / "job.json").read_bytes())
    outputs = []
    publish = []
    timings = []

    def begin(*_):
        timings.append({"start": time.monotonic()})

    def finish(*_):
        timings[-1] = round(time.monotonic() - timings[-1]["start"], 3)

    def checked_configure(scene, *args, **kwargs):
        configure(scene, *args, **kwargs)
        check_device(scene, backend)
        view = recipe["views"][len(timings)]
        width, height = view["size"]
        deps = bpy.context.evaluated_depsgraph_get()
        cam = scene.camera
        matrix = cam.calc_matrix_camera(deps, x=width, y=height) @ cam.matrix_world.inverted()
        shifts[view["name"]] = check_projection(matrix, batch["cameras"][view["name"]], view["size"])
        if lake_mode:
            lake_daylight(scene, lake_mode)

    # The unmodified refinement script calls this immediately before each render.
    build.configure_render_engine = checked_configure
    verified = set()
    for index, (side, batch) in enumerate(job["batches"].items()):
        recipe = batch["recipe"]
        digest = batch["digest"]
        scene_path = work.parent / (digest + ".blend") if backend == "OPTIX" else Path(batch["local"])
        if digest not in verified:
            with scene_path.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                    raise RuntimeError(f"Scene checksum mismatch: {digest}")
            verified.add(digest)
        pair = work / "pair"
        phase = "after" if index else "before"
        dest = pair / phase
        names = ["cycles-cameras.json", "cycles-profile.txt"] + [
            f"cycles-{v['name']}.png" for v in recipe["views"]
        ]
        cache = None
        if backend == "OPTIX" and not job["pilot"]:
            cache = work.parent / "frame-cache" / (frame_cache.key(job, batch, report) + ".json")
        hit = frame_cache.restore(cache, dest, names) if cache else None
        print(f"Starting {side} ({'cache' if hit else 'render'})", flush=True)
        if hit:
            report["batches"][side] = dict(
                scene=digest,
                load_s=0,
                render_s=[0] * len(recipe["views"]),
                projection_bound_px_at_1m=hit["projection"],
                cache_from=hit["origin"],
            )
        else:
            t = time.monotonic()
            bpy.ops.wm.open_mainfile(filepath=str(scene_path), load_ui=False, use_scripts=False)
            load = time.monotonic() - t
            scene = bpy.context.scene
            # Viewport plates are not render dependencies. Any other use still fails.
            owners = bpy.data.user_map(subset=list(bpy.data.images))
            external = {
                im.name: [o.name for o in users]
                for im, users in owners.items()
                if im.source in {"FILE", "SEQUENCE", "TILED", "MOVIE"}
                and not im.packed_file
                and any(not isinstance(o, bpy.types.Camera) for o in users)
            }
            if external or bpy.data.libraries:
                raise RuntimeError(
                    f"Use a self-contained scene. External images: {external}, libraries: {len(bpy.data.libraries)}"
                )
            timings = []
            bpy.app.handlers.render_init.append(begin)
            bpy.app.handlers.render_complete.append(finish)
            lake_mode = side if job["pilot"] else job.get("lake_mode")
            if lake_mode:
                lake_cameras(scene, recipe["views"])
                # L2 keeps this range visible in bare views despite its collection name.
                if lake_mode == "bare":
                    planting = bpy.data.collections.get("Study • Rear planting")
                    ranges = scene.objects.get("Rear mountain ranges")
                    if planting and ranges and ranges.name in planting.objects:
                        if ranges.name not in scene.collection.objects:
                            scene.collection.objects.link(ranges)
                        planting.objects.unlink(ranges)
            # Both passes use the same native worker. scene.py enforces the original
            # strict before/after comparison independently of the cross-host bound.
            shifts = {}
            dest.mkdir(parents=True)
            (pair / "recipe.json").write_text(json.dumps(recipe))
            sys.argv = ["blender", "--", "cycles-" + phase, str(pair)]
            runpy.run_path(str(root / "src/refinement/scene.py"), run_name="__main__")
            if len(timings) != len(recipe["views"]) or not all(isinstance(v, float) for v in timings):
                raise RuntimeError(f"Incomplete render timings: {timings}")
            report["batches"][side] = dict(
                scene=digest, load_s=round(load, 3), render_s=timings, projection_bound_px_at_1m=shifts
            )
        if cache:
            report["batches"][side]["cache_key"] = cache.stem
        # scene.py expects the same before/after layout for every candidate.
        # Preserve each completed candidate and keep the baseline for the next.
        if phase == "after" and len(job["batches"]) > 2:
            dest = dest.rename(pair / f"candidate-{index}")
        outputs.extend((dest / name, side + "/" + name) for name in names)
        if cache and not hit:
            publish.append((cache, job["id"], side, dest, names, shifts))
        print(f"Completed {side}", flush=True)
    stop.set()
    report.update(worker_s=round(time.monotonic() - start, 3), peak_gpu_mib=max(readings, default=None))
    with zipfile.ZipFile(work / "results.part", "x") as archive:
        for path, name in outputs:
            archive.write(path, name)
        archive.writestr("report.json", json.dumps(report, indent=2))
    os.replace(work / "results.part", work / "results.zip")
    for entry in publish:
        try:
            frame_cache.publish(*entry)
        except OSError as exc:
            print(f"Cache update skipped: {exc}", flush=True)
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
