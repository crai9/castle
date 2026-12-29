"""A Windows-local, content-addressed index of immutable Cycles output sets."""

import hashlib
import json
import os
import re
import uuid
import zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def key(job, batch, report):
    # Side, feature, local paths and submission time do not affect rendering.
    settings = dict(
        schema=1,
        scene=batch["digest"],
        recipe=batch["recipe"],
        cameras=batch["cameras"],
        mode=job.get("lake_mode"),
        scripts=job["scripts"],
        renderer={k: report[k] for k in ("backend", "device", "version", "build")},
    )
    return sha(json.dumps(settings, sort_keys=True, allow_nan=False).encode())


def publish(index, origin, side, dest, names, projection):
    """Index the retained result archive. No second copy of the frames."""
    index.parent.mkdir(exist_ok=True)
    manifest = dict(
        origin=origin,
        side=side,
        projection=projection,
        files={n: sha((dest / n).read_bytes()) for n in names},
    )
    temp = index.with_suffix("." + uuid.uuid4().hex + ".part")
    temp.write_text(json.dumps(manifest))
    os.replace(temp, index)


def restore(index, dest, names):
    """Treat a damaged or incomplete cache as a miss, never as a partial hit."""
    try:
        manifest = json.loads(index.read_bytes())
        origin = manifest["origin"]
        if not re.fullmatch(r"job-[0-9a-f]{32}", origin) or set(names) != set(manifest["files"]):
            return None
        with zipfile.ZipFile(index.parent.parent / origin / "results.zip") as archive:
            report = json.loads(archive.read("report.json"))
            side = manifest["side"]
            if report["job"] != origin or report["batches"][side]["cache_key"] != index.stem:
                return None
            if report["batches"][side]["projection_bound_px_at_1m"] != manifest["projection"]:
                return None
            contents = {name: archive.read(side + "/" + name) for name in names}
        if any(sha(data) != manifest["files"][name] for name, data in contents.items()):
            return None
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile):
        return None
    dest.mkdir(parents=True)
    for name, data in contents.items():
        (dest / name).write_bytes(data)
    return manifest
