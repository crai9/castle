"""Small synthetic tests, independent of the private castle study."""
from argparse import Namespace
from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from src.visual_score import runner
from src.visual_score.evidence import Marks, RASTER, ROOT, sha
from src.visual_score.metrics import (evaluate, first, layered_terrain, metric, profile,
                                      reduce_samples, terrain, trace, visibility)
from src.visual_score.native import (Camera, Scene, Visibility, apex, chimney_centres,
                                     corrected_q, pinhole, validate_mesh)
from src.visual_score.runner import fingerprint, plans, publish, slug, summary
from src.visual_score.sightlines import region, sightline


def example():
    # Same projected triangle twice, rear face stored first.
    g = validate_mesh(dict(v=np.array([[-2, 4, -2], [2, 4, -2], [0, 4, 2],
                                       [-1, 2, -1], [1, 2, -1], [0, 2, 1]], float),
                           f=np.arange(6).reshape(2, 3),
                           ids=np.array([0, 1]), names=np.array(["Roof", "Shore"])))
    return Scene(g, {"Roof": "NT", "Shore": "TR"})


def camera():
    return Camera("example", "Example", "example.png", (24, 18),
                  pinhole([0, 0, 0, 0, 0, 0, 18], (24, 18)), "locked")


class NativeTests(unittest.TestCase):
    def test_mesh_fails_before_unchecked_native_indexing(self):
        g = example().g
        for changes in (dict(f=[[0, -1, 0]]), dict(f=[[0, 6, 1]]), dict(ids=[1, 2]),
                        dict(v=g["v"] * np.nan), dict(ids=[0., 1.]), dict(names=["A", "A"])):
            with self.subTest(keys=list(changes)), self.assertRaises(ValueError):
                validate_mesh(dict(g, **changes))
        with self.assertRaisesRegex(ValueError, "unknown meshes"):
            Scene(g, {"Roof": "NT"})

    def test_rejects_invented_tip(self):
        roof = np.array([[0., 1., 2.], [2., 3., 2.]])
        self.assertIsNone(apex(roof))
        self.assertIsNone(apex(roof[:0]))
        roof[1, 2] = 3.
        np.testing.assert_array_equal(apex(roof), roof[1])

    def test_chimney_crowns(self):
        cap = np.array([[.1, 0, 4.], [0, -.1, 4.], [0, .1, 4.], [-.1, 0, 4.]])
        xy = np.arange(3)
        rings = np.vstack([cap + [i, i, 0.] for i in xy])
        centres = chimney_centres(rings[::-1])
        np.testing.assert_allclose(centres[np.argsort(centres[:, 0])],
                                   np.c_[xy, xy, [4.] * 3], atol=1e-10)
        self.assertIsNone(chimney_centres(rings[1:]))
        rings[:4] += .5
        self.assertIsNone(chimney_centres(rings))

    def test_historical_q_step_exactly_once(self):
        g = dict(v=np.zeros((64, 3)), ids=np.zeros(22, int), f=np.arange(66).reshape(-1, 3) % 64,
                 names=np.array(["R3_EastGable_Stooping"]))
        g["v"][:, 1] = 153.23 - .321 * (np.arange(64) % 8 + 1)
        corrected_q(g)
        self.assertAlmostEqual(g["v"][:, 1].min(), 153.23 - .266 * 8)
        with self.assertRaises(ValueError):
            corrected_q(g)

    def test_projection_and_drift_detection(self):
        cam = camera()
        np.testing.assert_allclose(cam.project([[0, 2, 0], [1, 2, 1]]), [[12, 9], [18, 3]])
        self.assertIsNone(cam.project([7, -2, 3]))
        pose = [0, 0, 0, 0, 0, 0, 18, 2, 1]
        shifted = replace(cam, matrix=pinhole(pose, cam.size))
        np.testing.assert_allclose(shifted.project([0, 2, 0]), [14, 10])
        record = dict(pose=pose, name="1 Test", view="Locked frame", source=cam.source,
                      matrix=shifted.matrix, size=cam.size, checks=[([14., 10.], [0, 2, 0])] * 15)
        self.assertEqual(Camera.checked("example", record).role, "locked")
        with self.assertRaisesRegex(ValueError, "Camera matrix"):
            Camera.checked("example", dict(record, matrix=cam.matrix))
        record["checks"][2] = ([14.02, 10.], [0, 2, 0])
        with self.assertRaisesRegex(ValueError, "projection failure"):
            Camera.checked("example", record)

    def test_radial_rays_pad_and_invert(self):
        cam = replace(camera(), radial=(.08, .02))
        _, w, h, dx, dy = cam.sensor()
        self.assertGreater(dx, 0)
        self.assertGreater(dy, 0)
        ideal = np.arange(w * h).reshape(h, w)
        image = cam.sample(ideal, dx, dy)
        self.assertEqual(image.shape, cam.size[::-1])
        for x, y in ((.5, .5), (10.5, 5.5), (23.5, 17.5)):
            r = ((x-12)**2 + (y-9)**2) / 12**2
            factor = 1 + .08 * r + .02 * r**2
            p = [factor * (x-12) / 12, 1, factor * (9-y) / 12]
            np.testing.assert_allclose(cam.project(p), [x, y], atol=1e-8)
            u, v = camera().project(p)
            self.assertEqual(image[int(y), int(x)], ideal[int(v+dy), int(u+dx)])

    @unittest.skipUnless(shutil.which("cc"), "Native checks require a C compiler")
    def test_first_visible_owner_and_hidden_landmark(self):
        scene, cam = example(), camera()
        with tempfile.TemporaryDirectory() as folder:
            visibility_engine = Visibility(RASTER, Path(folder))
            codes = visibility_engine.project(scene, cam)
            self.assertEqual(codes[9, 12], scene.code("TR"))
            self.assertEqual(codes[0, 0], 0)
            marks = Marks(tips=[("NT", (12, 6))], visible=[(["NT"], "tip", (12, 3), 2)])
            result = evaluate(cam, scene, codes, marks)
            self.assertEqual(result["tips"]["value"], 3.)
            self.assertEqual(result["visibility"]["value"], 100.)
            scene.g["v"][3:, 1] *= -1
            self.assertEqual(visibility_engine.project(scene, cam)[9, 12], scene.code("NT"))


class MetricTests(unittest.TestCase):
    def test_same_clock_area_but_a_new_obstruction(self):
        scene = Scene(example().g, {"Roof": "CB", "Shore": "HL"})
        before = np.array([[1, 1, 1, 0], [0, 0, 0, 0]])
        after = np.array([[2, 1, 1, 1], [0, 0, 0, 0]])
        anchor = region("winter", scene, before)
        result = sightline("winter", scene, after, anchor)
        self.assertEqual(result["value"], 33.3333)
        self.assertEqual(result["worst"]["label"], "Now HL")
        self.assertEqual(result["expected"], 3)
        with self.assertRaisesRegex(ValueError, "Missing sightline control"):
            sightline("winter", scene, after, np.zeros_like(anchor))

    def test_protected_lawn_rows(self):
        before = np.zeros((200, 30), int)
        before[10, 0] = 1
        after = np.zeros_like(before)
        after[189:191, :10] = 1
        scene = example()
        result = sightline("below", scene, after, region("below", scene, before))
        self.assertEqual(result["value"], 10)
        self.assertEqual(result["expected"], 189 * 30 + 29)
        self.assertEqual(result["evidence"], "control")

    def test_native_skyline_gaps(self):
        x = np.arange(12)
        line = trace([(1, 2), (3, 4), (10, 4)], x)
        np.testing.assert_array_equal(np.flatnonzero(np.isfinite(line)), [1, 2, 3, 10])
        self.assertEqual(line[2], 3)
        mask = np.zeros((10, 12), bool)
        mask[3:, :5] = True
        self.assertEqual(first(mask)[10], 10)
        row = profile("k", "Line", line, x, first(mask), "")
        self.assertEqual(row["count"], 4)
        self.assertEqual(row["value"], 2.)
        self.assertEqual(row["worst"]["error"], 6.)

    def test_occlusion_radius_and_missing_family(self):
        scene = example()
        codes = np.zeros((18, 24), np.uint8)
        codes[4, 3] = scene.code("NT")
        marks = Marks(visible=[(["NT"], "tip", (.5, .5), 5),
                               (["NT"], "tip", (.5, .5), 4.99),
                               (["Unknown"], "tip", (.5, .5), 8),
                               (["Unknown", "NT"], "tip", (3, 4), 1)])
        row, = visibility(camera(), scene, codes, marks)
        self.assertEqual(row["value"], 50.)
        self.assertEqual(row["count"], 4)

    def test_exposed_bank_and_clipped_ridge(self):
        scene = Scene(example().g, {"Roof": "WA", "Shore": "TR"})
        codes = np.zeros((18, 24), np.uint8)
        codes[3:10, 0] = scene.code("TR")
        codes[10:16, 0] = scene.code("WA")
        codes[16:, 0] = scene.code("TR")
        marks = Marks(shore=[(0, 15, "bank"), (1, 8, "blocked")], ridge=[(0, 6, "sky")])
        bank, hidden, ridge, missed = terrain(camera(), scene, codes, marks, None)
        self.assertEqual((bank["value"], bank["count"], hidden["value"]), (1, 1, 50))
        self.assertEqual((ridge["value"], missed["value"]), (3, 0))
        marks.ridge = [(0, 2, "arch"), (1, 8, "neck"), (2, 2, "sky"), (3, 4, "sky")]
        arch, neck, ridge = layered_terrain(camera(), marks, [[5, 4, 0, 18], [6, 10, 5, 2]])
        self.assertEqual((arch["value"], neck["value"]), (3, 2))
        self.assertIsNone(ridge["value"])

    def test_coverage_prevents_false_improvements(self):
        spec = metric("tips", "landmark", "Roof tips", "")
        p = (7, "West", (1, 1), None)
        q = (1, "East", (2, 2), None)
        records = {k: reduce_samples(spec, samples, 2) for k, samples in
                   {"J": [None, q], "Q": [p, None], "Z": [None, None], "Z2": [q, None]}.items()}
        result = summary(records, "Q")
        self.assertEqual(result["delta"], {"J": None, "Q": 0., "Z": None, "Z2": -6.})
        self.assertIsNone(result["values"]["Z"])
        self.assertEqual(reduce_samples(spec, [p, q], 2, rms=True)["value"], 5.)
        with self.assertRaises(ValueError):
            reduce_samples(spec, [None], 2)


class PlanTests(unittest.TestCase):
    def test_reserved_studies_and_names(self):
        for name in ("", "../study", ".", "Z/2", "A" * 49, "Q "):
            with self.subTest(name=name), self.assertRaises(ValueError):
                slug(name)
        for args in ((["J"], [], []), (["J", "Z"], [], []), (["J", "Q"], ["Q"], []),
                     (["Q", "Z"], [], ["Z=build/c.npz"]), (["Q"], [], ["A=../c.npz"]),
                     (["Q"], [], ["A=reference/c.npz"]), (["Q", "q"], [], [])):
            with self.subTest(args=args), self.assertRaises(ValueError):
                plans(*args)
        revision = plans(["J", "Q"], ["Z"], [f"A={ROOT}/build/experiment.npz"])
        self.assertEqual(revision["Z"][0], "delta")
        self.assertEqual(revision["A"][0], "packet")

    def test_atomic_report_and_cache_proof(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "one" / "latest.json"
            publish(path, {"ok": True})
            with self.assertRaises(ValueError):
                publish(path, {"oops": float("nan")})
            self.assertEqual(json.loads(path.read_text()), {"ok": True})
        self.assertEqual(fingerprint({"b": 2, "a": 1}), fingerprint({"a": 1, "b": 2}))
        self.assertNotEqual(fingerprint(["Q", 1]), fingerprint(["Q", 2]))

    def test_cached_run_rejects_changed_measurement_and_keeps_last_report(self):
        cam = camera()
        source = Path(__file__).resolve()
        record = dict(path=str(source.relative_to(ROOT)), sha256=sha(source), geometry_sha256="same")
        args = Namespace(models=["Q", "Trial"], delta=[], candidate=[], views=[cam.key],
                         run="Trial", labels=None, fresh=False)
        marks = Marks(tips=[("NT", (11, 3))])
        with (tempfile.TemporaryDirectory() as temp,
              patch.object(runner, "OUTPUT", Path(temp)),
              patch.object(runner, "preflight"),
              patch.object(runner, "inputs", return_value=({cam.key: cam}, {})),
              patch.object(runner, "geometry", return_value=(example().g, record)),
              patch.object(runner, "taxonomy", return_value={"Roof": "NT", "Shore": "TR"}),
              patch.object(runner, "observations", return_value={cam.source: marks}),
              patch.object(runner, "Visibility") as engine,
              redirect_stdout(StringIO())):
            engine.return_value.project.return_value = np.zeros(cam.size[::-1], np.uint8)
            first_run = runner.calculate(args)
            self.assertEqual(first_run["views"][0]["metrics"][0]["values"], {"Q": 1, "Trial": 1})
            self.assertFalse((Path(temp) / "latest.json").exists())
            self.assertEqual(runner.calculate(args)["views"], first_run["views"])
            engine.return_value.project.assert_called_once()
            cache, = Path(temp).glob("cache/*/example.json")
            cache.write_text('{"data":{},"proof":"damaged"}')
            report = Path(temp) / "runs/Trial/latest.json"
            before = report.read_bytes()
            with self.assertRaisesRegex(ValueError, "Invalid measurement cache"):
                runner.calculate(args)
            self.assertEqual(report.read_bytes(), before)
            args.fresh = True
            self.assertEqual(runner.calculate(args)["views"], first_run["views"])


if __name__ == "__main__":
    unittest.main()
