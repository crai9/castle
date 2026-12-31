"""Immutable R4 cameras and reviewed annotations. Never execute study scripts."""
from collections import defaultdict
import csv
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path

from PIL import Image

from .native import Camera, pinhole

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "build/lake/recon4"
OUTPUT = ROOT / "build/visual-score"
ARCH = ROOT / "build/investigations/architecture-independent"
TERRAIN = ROOT / "build/investigations/terrain-independent"
RASTER = ROOT / "src/verify/visible_faces.c"

# Pin the fixed comparison separately from every future candidate.
MOUNTAINS = ROOT / "build/lake/recon3/measure/J-mountains.npz"
PINS = {
    MOUNTAINS: "8fe94cc2f61c92ee8c1ebe62d4b713d2b9e64da8022e264c2160c81618d45ca1",
    BASE / "inputs/poses.json": "345f0f974a73d581a404209bcf23df452e9f4c690a35cdeac718a7b75b705680",
    BASE / "measure/closer.json": "c1909130984ed23ca505bdcfb88dac48444947eaea83d4b6a6e83291de69feb3",
    BASE / "measure/auxiliary-poses.json": "b4450eb446b45a0a7e0018f7491fc9ef98cc096abb3510c07f97db4df95a1d50",
    BASE / "measure/J-solid-pins.json": "38aaddecb3a96e1daca5d836533e2e8b98ecad13f0ad2ed7f46dde0c4e322e8f",
    BASE / "measure/Q-solid-pins.json": "1e9ddc65882576dfe73ef7049f4819d226824b3b4bb50d1e28b72d174345e53e",
    BASE / "measure/Z-solid-pins.json": "74d425f3f4c43bf1804181ba79943fe7d52dbab1a3f1e629e3ba4a058abe3a2b",
    BASE / "measure/Z2-solid-pins.json": "cb5fa2eebb34171e7d6815e5e7589675b57114b87c248cb499b000d9c8d1fe0b",
    BASE / "code/pair.json": "a1ef3c6dc0a8c354f8789a2d986dbb56d9b7f00f82fbae4f166e50c31ddb3b9b",
    ARCH / "landmarks.csv": "c2245308fa47f7392eb0e6bf049b5e3072f753fd9e7038a07085a871505591ea",
    ARCH / "identity_review.csv": "e90e697426dcbc751dd2c719359bafa6740c79bb8e33dd046a6f0def7ad311b6",
    ARCH / "silhouettes.csv": "0608f005a7e110e4a73117505301df028463fde57d70100f7773d5cc9c8b938a",
    TERRAIN / "contours.csv": "a95cc17caddd88753b5f0d21fd5e423ef758497d886586468fa874f508041a8f",
    BASE / "evidence/ridge-lines.csv": "14055a6aadde553363380821fb0a495731e2a8ed439e5bbf05aacefd639b0eb1",
    BASE / "evidence/garden.csv": "84f897504cf18125c0220a9ef14a38413578b1c5858bc78974e8b65ea088e43d",
}

FROZEN = {
    "J": "227cc46cce468c26d8b694822bb9c8c37c3df81e0ac14a6602eb01880dd15a37",
    "Q": "0f53b2ce2eb57d4348493dbd4891b9bdbe044545d80ebfdd1139a68b0281f047",
    "Z": "b9aa06a5588d6e704a4f729d522614f1b7ae45abc53d09a3ed0536d80394c935",
    "Z2": "15e8ed3907111214f4b33a074b48cce738af8fa71fca95572fb00a7147a871a0",
}

# Secure architecture survey identities mapped to the current atlas. E03/WT
# is disputed. Never silently turn it into a control for fitting the High Lantern.
PARTS = {
    "D01": "NT", "D02": "NT", "D03": "DS", "D04": "LC",
    "P01": "CH", "P02": "OB", "P03": "CL", "P05": "RO", "P06": "MC", "P08": "SC",
    "G04": "LG", "G08": "CR", "K01": "TT", "K02": "TT", "K03": "SB", "K04": "RT",
    "M01": "GH", "M02": "HF GH", "M03": "GH", "M04": "HR GH", "M05": "MK",
    "M07": "CS WI", "M08": "NW", "E01": "CB", "E04": "SR", "Q03": "S1",
    "Q04": "S2", "Q05": "S7", "Q12": "SU", "F01": "OV", "F02": "OV",
    "F06": "OR PH WG FH", "B01": "LA", "B02": "GS", "B03": "GT VA",
    "B04": "DR DE GT", "B05": "AS RA", "B06": "WP GT",
    "R12": "MR", "R14": "LH BG2", "R15": "BD FB", "R16": "FB PR",
}
TIPS = {"D02", "D03", "D04", "P01", "P02", "P05", "P06", "P08", "K04", "M04", "E01",
        "Q03", "Q04", "Q05", "B06"}

# Native-grid cowl-centre picks from the two oriel frames (R4 roof survey).
CHIMNEYS = {
    "ivy-turret.png": [(788, 903), (831, 901), (874, 899)],
    "ivy-turret-close.png": [(545, 622), (579, 620), (613, 618)],
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def inputs():
    hashes = {}
    for path, pin in PINS.items():
        if sha(path) != pin:
            raise ValueError(f"Fixed measurement input changed: {path.relative_to(ROOT)}")
        hashes[str(path.relative_to(ROOT))] = pin
    records = {**read(BASE / "inputs/poses.json"), **read(BASE / "measure/closer.json"),
               **read(BASE / "measure/auxiliary-poses.json")}
    cameras = {key: Camera.checked(key, record) for key, record in records.items()}
    for key, cam in cameras.items():
        file = ROOT / "reference" / cam.source
        path = str(file.relative_to(ROOT))
        if path not in hashes:
            hashes[path] = sha(file)
        with Image.open(file) as im:
            if im.size != cam.size or hashes[path] != records[key]["sha256"]:
                raise ValueError(f"Changed reference grid or photograph for {key}")
    pair = read(BASE / "code/pair.json")
    for source, key in (("ivyring", "lensfar"), ("ivynear", "lensnear")):
        cam = cameras[source]
        if list(cam.size) != pair[source]["size"]:
            raise ValueError("Lens experiment changed pixel grid")
        cameras[key] = Camera(key, cam.label + " · radial", cam.source, cam.size,
                              pinhole(pair[source]["pose"], cam.size), "diagnostic",
                              tuple(pair["undistort_k1k2"]))
    return cameras, hashes


@dataclass
class Marks:
    tips: list = field(default_factory=list)
    visible: list = field(default_factory=list)
    lantern: tuple | None = None
    outline: list = field(default_factory=list)
    shore: list = field(default_factory=list)
    ridge: list = field(default_factory=list)
    garden: list = field(default_factory=list)


def observations():
    """Retain one copy of each photographed observation across repeated fits."""
    obs = defaultdict(Marks)
    source, secure = {}, set()
    for row in rows(ARCH / "identity_review.csv"):
        source[row["view"]] = Path(row["source"]).name
        if row["revised"] == "secure" and row["identity"] == "observed":
            secure.add((row["id"], row["view"]))
    for row in rows(ARCH / "landmarks.csv"):
        feature, view, point = row["id"], row["view"], row["landmark"]
        record = obs[source[view]]
        pixel = (float(row["x"]), float(row["y"]))
        if point == "tip" and ((feature == "R01" and view == "W")
                               or (feature == "E03" and view in ("A", "L", "H"))):
            record.lantern = pixel
        if (feature, view) not in secure or feature not in PARTS or row["identity"] != "observed":
            continue
        keys = PARTS[feature].split()
        record.visible.append((keys, point, pixel, float(row["reading_px"])))
        if point == "tip" and feature in TIPS:
            record.tips.append((keys[0], pixel))
    for row in rows(ARCH / "silhouettes.csv"):
        if row["model"] == "J":  # other rows repeat the same source curve
            obs[source[row["view"]]].outline.append((float(row["x"]), float(row["reference"])))
    for row in rows(TERRAIN / "contours.csv"):
        if row["confidence"] in ("H", "M") and row["use_v4"] != "discarded_trial":
            point = (float(row["x"]), float(row["y"]), row["curve"])
            if row["kind"] == "water":
                obs[row["file"]].shore.append(point)
            elif row["kind"] == "sky":
                obs[row["file"]].ridge.append(point)
    # Use the native measured ridge instead of the sparse terrain picks for these views.
    dense = defaultdict(list)
    for row in rows(BASE / "evidence/ridge-lines.csv"):
        if row["mode"] == "native":
            dense[row["view"]].append((float(row["x"]), float(row["source"]), row["strip"]))
    for name, view in [("night-towers-wide.png", "wide"), ("night-towers-close.png", "close"),
                       ("ivy-turret.png", "ivyring"), ("ivy-turret-close.png", "ivynear"),
                       ("rear-winter.png", "winter")]:
        if dense.get(view):
            obs[name].ridge = dense[view]
    for row in rows(BASE / "evidence/garden.csv"):
        if row["stage"] == "seat" and row["layer"] in ("a", "d", "h", "H", "s", "b"):
            obs["above.png"].garden.append((float(row["observed_x"]), float(row["observed_y"])))
    return obs
