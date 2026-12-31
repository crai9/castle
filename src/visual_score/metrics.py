"""View-local error measures. No aggregate score, camera optimisation or auto-acceptance."""
import hashlib

import numpy as np
from PIL import Image

from .evidence import CHIMNEYS, ROOT


def number(n):
    return round(float(n), 4)


def metric(key, category, label, note, evidence="annotation", unit="px"):
    return dict(id=key, category=category, label=label, note=note, evidence=evidence, unit=unit)


def reduce_samples(spec, samples, expected, *, rms=False, scale=1):
    """An error, native pick and measured XY or None per observation."""
    if len(samples) != expected:
        raise ValueError("Skipped sample without a coverage record")
    good = [s for s in samples if s is not None]
    # Equal counts can hide disjoint subsets. Compare only the same observations.
    mask = bytes(int(s is not None) for s in samples)
    data = dict(**spec, count=len(good), expected=expected,
                mask=hashlib.sha256(mask).hexdigest(), value=None, worst=None)
    if good:
        a = np.asarray([s[0] for s in good], dtype=float)
        data["value"] = number((np.sqrt(np.mean(a*a)) if rms else a.mean()) * scale)
        error, name, (x, y), q = max(good, key=lambda s: s[0])
        if error > 0:
            data["worst"] = dict(label=name, x=number(x), y=number(y), error=number(error * scale))
            if q is not None:
                data["worst"].update(model_x=number(q[0]), model_y=number(q[1]))
    return data


def area(spec, count, expected, xy=None):
    """Count occupied pixels in a fixed sensor region, or explicitly lack coverage."""
    worst = None
    if count and xy is not None:
        worst = dict(label=spec["label"], x=number(xy[0]), y=number(xy[1]), error=int(count))
    return dict(**spec, value=None if count is None else int(count),
                count=0 if count is None else expected, expected=expected, mask="area", worst=worst)


def point(label, observed, model):
    if model is None:
        return None
    return float(np.linalg.norm(np.subtract(observed, model))), label, observed, model


def project_landmarks(camera, scene, marks):
    if marks.tips:
        samples = []
        for key, xy in marks.tips:
            apex = scene.tips.get(key)
            samples.append(point(f"{key} tip", xy, camera.project(apex) if apex is not None else None))
        yield reduce_samples(metric("tips", "landmark", "Roof tips · RMS",
            "Measured spire and lantern centres against model top vertices, including hidden tips. "
            "Missing or broad tops have no reading."), samples, len(samples), rms=True)
    if marks.lantern:
        apex = scene.tips.get("lantern")
        tip = camera.project(apex) if apex is not None else None
        yield reduce_samples(metric("lantern", "landmark", "High Lantern hypothesis",
            "One lantern tested at the disputed source tip, even if hidden. Q uses its compressed west "
            "lantern. The eastern tip may represent another structure.", "proxy"),
            [point("Lantern tip", marks.lantern, tip)], 1)
    if camera.source in CHIMNEYS:
        targets = CHIMNEYS[camera.source]
        q = camera.project(scene.chimneys) if scene.chimneys is not None else None
        if q is not None:
            q = q[np.argsort(q[:, 0])]
        samples = [point(f"Pot {i+1}", xy, q[i] if q is not None else None)
                   for i, xy in enumerate(targets)]
        yield reduce_samples(metric("pots", "landmark", "Chimney crowns · RMS",
            "Three cowl centres, left to right, projected from the actual crown vertices. "
            "These observations informed the roof design."), samples, len(targets), rms=True)


def visibility(camera, scene, codes, marks):
    if marks.visible:
        samples = []
        h, w = codes.shape
        for keys, feature, (x, y), radius in marks.visible:
            a = slice(max(0, int(y - radius)), min(h, int(y + radius + 1)))
            b = slice(max(0, int(x - radius)), min(w, int(x + radius + 1)))
            yi, xi = np.ogrid[a, b]
            local = codes[a, b][(xi + .5 - x)**2 + (yi + .5 - y)**2 <= radius**2]
            found = any(np.any(local == scene.code(key)) for key in keys)
            label = f"{'/'.join(keys)} · {feature}"
            samples.append((int(not found), label, (x, y), None))
        yield reduce_samples(metric("visibility", "occlusion", "Missed landmark families",
            "No visible atlas family within the survey reading radius. Includes absence and displacement "
            "as well as obstruction. A family hit cannot verify exact placement.", "proxy", "%"),
            samples, len(samples), scale=100)
    if marks.garden:
        samples = [(int(codes[round(y), round(x)] != scene.code("GA")), "Garden Arcade", (x, y), None)
                   for x, y in marks.garden]
        yield reduce_samples(metric("garden", "occlusion", "Garden Arcade misses",
            "Fraction of the 34 measured heads, sills and arches where the first visible family "
            "is not the Garden Arcade.", "annotation", "%"), samples, len(samples), scale=100)
    if camera.key == "below":
        box = codes[140:190, 1005:1042]
        yield area(metric("bridge", "occlusion", "Bridge opening lost",
            "Occupied pixels in the protected 37 × 50 lawn opening. This is a fixed geometry check.",
            "control", "px²"), np.count_nonzero(box), box.size)
    if camera.source in CHIMNEYS:
        # The observed far-left sky and hills must be free of the High Lantern.
        left = codes[:, :codes.shape[1] // 10]
        label = scene.code("lantern")
        count = None if label < 0 else np.sum(left == label)
        yield area(metric("left", "occlusion", "Lantern at left edge",
            "Visible lantern in the left 10% of the oriel frame, where the photo has open background. "
            "Tests the one-lantern reading.", "proxy", "px²"), count, left.size)


def first(mask):
    """First hit in each column. No hit stays outside the image, never at the top."""
    y = mask.argmax(axis=0)
    y[~mask.any(axis=0)] = mask.shape[0]
    return y


def trace(outline, x):
    """Match the frozen source survey with its >6 px gaps left unmeasured."""
    u, v = np.asarray(outline).T
    line = np.interp(x, u, v, left=np.nan, right=np.nan)
    for i in np.flatnonzero(np.diff(u) > 6):
        line[(x > u[i]) & (x < u[i+1])] = np.nan
    return line


def profile(key, label, line, columns, actual, note, evidence="annotation"):
    x = columns
    good = np.isfinite(line[x])
    observed = line[x[good]]
    y = actual[x[good]]
    err = np.abs(y - observed)
    result = dict(**metric(key, "silhouette", label, note, evidence), count=len(y),
                  expected=len(y), mask="trace", value=None, worst=None)
    if len(y):
        result["value"] = number(err.mean())
        i = err.argmax()
        if err[i] > 0:
            col = number(x[good][i] + .5)
            result["worst"] = dict(label=label, x=col, y=number(observed[i]), model_x=col,
                                   model_y=int(y[i]), error=number(err[i]))
    return result


def skyline(camera, scene, codes, marks):
    if not marks.outline:
        return
    x = np.arange(codes.shape[1])
    target = trace(marks.outline, x + .5)
    arch = np.ones(len(scene.codes), bool)
    for k in ("sky", "WA", "TR", "PL", "HU"):
        if scene.code(k) >= 0:
            arch[scene.code(k)] = False
    yield profile("roofline", "Visible roofline · MAE", target, x, first(arch[codes]),
                  "Mean vertical error at the traced architectural outline. No visible building "
                  "in a traced column places that edge at the frame bottom.")
    if camera.key == "winter":
        yield profile("winter", "Central winter outline · MAE", target, x[3880:4130], first(codes != 0),
                      "First surface in columns 3880–4129 against the lantern trace. A mountain may "
                      "supply this edge, so check the visible roofline too.", "proxy")
    if camera.source == "lake-autumn.png":
        top = first(codes[280:760] != 0) + 280
        for key, title, start, end in (("hall", "Autumn Hall outline", 150, 356),
                                       ("east", "Eastern outline", 795, 866)):
            yield profile(key, title + " · MAE", target, x[start:end], top,
                          f"First solid surface in columns {start}–{end-1} against the hand trace. "
                          "The original study uses the strip y280–759, assigning y760 to empty columns.",
                          "proxy")


def layered_terrain(camera, marks, layers):
    # Separate the hazy eastern strip and the mountain visible through the
    # Skybridge from clean flanks. They answer different placement questions.
    groups = {}
    for x, y, strip in marks.ridge:
        key = strip if strip in {"neck", "east_haze", "arch"} else "ridge"
        data = groups.setdefault(key, [])
        line = layers[1 if key == "neck" else 0]
        v = line[int(x)]
        missing = v == camera.size[1] or v == 0
        data.append(None if missing else point(strip, (x, y), (x, v)))
    labels = {"ridge": "Mountain silhouette", "neck": "Snow neck",
              "east_haze": "Eastern haze", "arch": "Mountain under arch"}
    for key, samples in groups.items():
        surface = "Rear range alone" if key == "neck" else "Rear and southern ranges"
        yield reduce_samples(metric(key, "terrain", labels[key] + " · MAE", surface +
            " without foreground buildings. The inherited rear mountains are restored for this "
            "profile. Clipped columns are excluded. Haze is a weaker cue.", "proxy"),
            samples, len(samples))


def terrain(camera, scene, codes, marks, layers):
    if layers is not None:
        yield from layered_terrain(camera, marks, layers)
    for key, label, samples in (("shore", "Shoreline", marks.shore), ("ridge", "Mountain skyline", marks.ridge)):
        if not samples or (key == "ridge" and layers is not None):
            continue
        readings, unavailable = [], []
        for x, y, strip in samples:
            col = codes[:, min(int(x), codes.shape[1] - 1)]
            if key == "shore":
                land = col == scene.code("TR")
                water = col == scene.code("WA")
                hits = (land[:-1] & water[1:]) | (water[:-1] & land[1:])
            else:
                hits = (col[:-1] == 0) & (col[1:] == scene.code("TR"))
            lines = np.flatnonzero(hits) + 1
            nearest = (x, lines[np.abs(lines-y).argmin()]) if len(lines) else None
            readings.append(point(strip, (x, y), nearest))
            unavailable.append((int(nearest is None), strip, (x, y), None))
        note = ("Closest vertical land–water transition" if key == "shore"
                else "Closest vertical sky–ground transition")
        yield reduce_samples(metric(key, "terrain", label + " · MAE", note +
            " in each measured source column. Only visible transitions enter the average. "
            "Multiple banks, foliage or haze can make correspondence ambiguous.", "proxy"),
            readings, len(readings))
        yield reduce_samples(metric(key+"-missing", "occlusion", label + " unavailable",
            "Source columns with no matching visible transition. Includes covered or absent "
            "terrain. Check together with the distance.", "proxy", "%"), unavailable, len(unavailable), scale=100)


def lantern_on_sky(camera, scene, codes, marks):
    """Native mask test from the frozen site comparison, with source-specific limits."""
    source = camera.source
    if source not in {"lake.png", "lake-higher.png", "lake-autumn.png", "rear-winter.png"}:
        return
    w, h = camera.size
    lantern = scene.code("lantern")
    y, x = np.nonzero(codes == lantern)
    hit = None
    if source == "rear-winter.png":
        line = trace(marks.outline, np.arange(w) + .5)
        mask = y + .5 < line[x]
        area_px = np.nansum(np.floor(line + .5))
        note = "Above the traced winter architecture, including mountain background."
    elif source == "lake-autumn.png":
        with Image.open(ROOT / "reference" / source) as image:
            rgb = np.asarray(image.crop((0, 290, w, 700)).convert("RGB"))
        line = first(rgb.mean(2) < 195) + 290
        mask = y < line[x]
        area_px = line.sum()
        note = "Autumn open background above the first dark edge in rows 290–699 (mean RGB below 195)."
    else:
        threshold = 35 if source == "lake.png" else 70
        with Image.open(ROOT / "reference" / source) as image:
            # Source sky proxy from the two independently thresholded lake plates.
            sky = np.empty((h, w), bool)
            for j in range(0, h, 200):
                rgb = np.asarray(image.crop((0, j, w, min(h, j+200))).convert("RGB"))
                sky[j:j+len(rgb)] = rgb[:, :, 2].astype(np.int16) - rgb[:, :, 0] > threshold
        mask = sky[y, x]
        area_px = sky.sum()
        note = f"Blue minus red above {threshold} identifies likely sky. Water and atmospheric haze can also qualify."
    if mask.any():
        i = np.flatnonzero(mask)[0]
        hit = (x[i] + .5, y[i] + .5)
    yield area(metric("sky", "occlusion", "Lantern on source sky", note +
        " Counts the visible lantern only, including its supports. An invisible lantern scores zero here.",
        "proxy", "px²"), mask.sum() if lantern >= 0 else None, int(area_px), hit)


def evaluate(camera, scene, codes, marks, layers=None):
    if camera.key == "reverse":
        return {}  # No independent photograph. The exact sightline test runs separately.
    items = [*project_landmarks(camera, scene, marks), *visibility(camera, scene, codes, marks),
             *skyline(camera, scene, codes, marks), *terrain(camera, scene, codes, marks, layers),
             *lantern_on_sky(camera, scene, codes, marks)]
    return {item["id"]: item for item in items}
