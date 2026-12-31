"""Offline transport and evidence checks for the optional Windows worker."""

import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import numpy as np
from PIL import Image

from src.refinement import remote


class RemoteTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.scene = self.root / "private scene.blend"
        self.scene.write_bytes(b"sample")
        self.sha = remote.digest(self.scene)
        self.scenes = {self.sha: self.scene}
        self.views = [{"name": "west", "size": [2400, 1097], "crop": [3, 4, 5, 6], "samples": 24}]
        self.recipe = {"views": self.views, "baseline": "/private/path"}
        self.cameras = {"west": [[1, 0, 0, 116], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 1, 200]]}
        self.batches = {
            key: remote.batch(self.recipe, self.sha, self.cameras) for key in ["before", "after"]
        }

    def stage(self):
        return remote.stage(self.root, self.batches, self.scenes, "OPTIX", False)

    def result(self, *, device="NVIDIA GeForce RTX 4080", offset=0, size=2, receive=None):
        work = self.stage()
        report = dict(
            job=work.name,
            request_sha256=remote.digest(work / "bundle/job.json"),
            device=device,
            version="5.3.1",
            backend="OPTIX",
            batches={side: dict(scene=self.sha, render_s=[1.0]) for side in self.batches},
        )
        png = io.BytesIO()
        Image.new("RGB", (size, size)).save(png, "PNG")
        with zipfile.ZipFile(work / "results.zip", "w") as archive:
            archive.writestr("report.json", json.dumps(report))
            for side in self.batches:
                matrix = np.array(self.cameras["west"], dtype=float)
                matrix[0, 3] += offset
                archive.writestr(side + "/cycles-cameras.json", json.dumps({"west": matrix.tolist()}))
                archive.writestr(side + "/cycles-profile.txt", "rear\n")
                archive.writestr(side + "/cycles-west.png", png.getvalue())
        return (receive or remote.receive)(work, {})

    def test_staging_omits_private_paths(self):
        remote.stage(self.root, self.batches, self.scenes, "METAL", False)
        work = self.stage()
        self.assertNotIn("/private/path", (work / "bundle/job.json").read_text())
        self.assertNotIn(str(self.scene), (work / "bundle/job.json").read_text())
        self.assertFalse(list((work / "bundle").rglob("*.blend")))
        self.assertFalse((work / "bundle/provenance").exists())
        proof, = (work / "provenance").glob("stage-*.json")
        self.assertEqual(remote.read(proof)["inputs"][str(self.scene)]["sha256"], self.sha)
        self.assertNotEqual(work, self.stage())

    def test_reject_untrusted_filename(self):
        self.views[0]["name"] = "../bad"
        with self.assertRaises(ValueError):
            self.stage()

    @patch("pathlib.Path.home")
    def test_no_connection_without_trusted_host_key(self, home):
        home.return_value = self.root
        (self.root / ".ssh").mkdir()
        (self.root / ".ssh/castle_render").touch()
        with self.assertRaises(RuntimeError):
            remote.ssh_options()
        (self.root / ".ssh/castle_render_known_hosts").touch()
        options = remote.ssh_options()
        self.assertIn("IdentitiesOnly=yes", options)
        self.assertIn("StrictHostKeyChecking=yes", options)
        self.assertIn("BatchMode=yes", options)

    def test_windows_roundoff_and_real_drift(self):
        self.result(offset=2.29e-5)
        ref = np.array(self.cameras["west"], dtype=float)
        shifted = ref.copy()
        shifted[0, 2] = 8e-6
        # Under the old element-wise absolute tolerance, but more than a pixel at 1 m.
        with self.assertRaisesRegex(ValueError, "shift"):
            remote.check_projection(shifted, ref, [2400, 1097])

    def test_validate_native_pair(self):
        output = self.result()
        for side in self.batches:
            self.assertTrue((output / side / "cycles-west.png").is_file())

    def test_building_review_returns_gpu_before_unpacking(self):
        from src.refinement import routing, run, farm

        self.views[0].update(camera="CAM_REAR_A", light="below")
        recipe = dict(self.recipe, feature="hall_r1", baseline=str(self.scene), build="candidate")
        source = self.root / "recipe.json"
        source.write_text(json.dumps(recipe))
        work = self.root / "build/hall_r1"
        work.mkdir(parents=True)
        (work / "recipe.json").write_text(
            json.dumps(dict(recipe, reference_sha256={}, baseline_sha256=self.sha))
        )
        for side, scene in [("before", "baseline"), ("after", "candidate")]:
            (work / (scene + ".blend")).write_bytes(self.scene.read_bytes())
            (work / side).mkdir()
            (work / side / "solid-cameras.json").write_text(json.dumps(self.cameras))
        (work / "candidate.sha256").write_text(self.sha)
        (work / "solid.html").touch()
        (work / "after/checks.json").write_text(
            json.dumps({k: {"passed": True} for k in ("route", "sockets", "joins")})
        )

        def submit(folder, scenes, waited):
            self.assertIn("rtx queue busy", routing.queue_snapshot(self.root))
            self.assertIn("mac queue free", routing.queue_snapshot(self.root))
            return {}

        original_receive = remote.receive

        def receive(folder, timing):
            self.assertIn("rtx queue free", routing.queue_snapshot(self.root))
            with patch.object(self, "stage", return_value=folder):
                return self.result(receive=original_receive)

        with (
            patch.object(run, "OUT", self.root / "build"),
            patch.object(farm, "ROOT", self.root),
            patch.object(farm, "BASE", self.root),
            patch.object(farm, "FARM", self.root / "farm"),
            patch.object(farm, "JOBS", self.root / "farm/jobs"),
            patch.object(farm, "dashboard"),
            patch.object(routing, "primary_checkout", return_value=self.root),
            patch.object(remote, "worker_reachable", return_value=True),
            patch.object(remote, "_send", side_effect=submit),
            patch.object(remote, "receive", side_effect=receive),
            patch("sys.argv", ["run", "review", "--recipe", str(source)]),
        ):
            run.main()
        self.assertEqual(len(list((work / "rtx").glob("job-*/review/cycles.review.json"))), 1)

    def test_three_way_lake_board(self):
        from src.refinement.run import comparison

        self.batches["after_2"] = self.batches["after"]
        with self.assertRaises(ValueError):
            self.stage()
        with patch.object(
            self,
            "stage",
            side_effect=lambda: remote.stage(
                self.root, self.batches, self.scenes, "OPTIX", False, lake_mode="clear"
            ),
        ):
            output = self.result()
        recipe = dict(self.recipe, feature="Three lake variants")
        labels = {"before": "Baseline", "after": "P", "after_2": "Q"}
        comparison(output, "cycles", recipe, labels=labels)
        board = json.loads((output / "cycles.review.json").read_bytes())
        self.assertFalse((output / "cycles.html").exists())
        self.assertEqual([v["name"] for v in board["views"]], ["west"])
        images = board["views"][0]["images"]
        self.assertEqual([i["label"] for i in images], list(labels.values()))
        self.assertEqual([i["path"] for i in images], [f"{s}/cycles-west.png" for s in labels])

    def test_reject_cpu_or_misregistered_return(self):
        for changes in (dict(device="CPU"), dict(offset=0.02), dict(size=1)):
            with self.subTest(changes=changes), self.assertRaises((ValueError, AssertionError)):
                self.result(**changes)

    @patch.object(remote, "worker_target", new=lambda: "worker@192.0.2.10")
    @patch.object(remote, "worker_reachable", return_value=True)
    @patch("src.refinement.routing.primary_checkout")
    @patch.object(remote, "ssh_options", return_value=[])
    @patch.object(remote.subprocess, "run")
    @patch.object(remote, "transfer")
    def test_cached_and_uncached(self, transfer, run, options, primary, probe):
        primary.return_value = self.root
        run.return_value.returncode = 0
        for cache in (False, True):
            transfer.reset_mock()
            transfer.return_value = self.sha + ".blend\n" if cache else ""
            folder = self.stage()
            (folder / "results.part").touch()
            details = remote.windows(folder, self.scenes)
            self.assertEqual(details["scene_bytes_sent"], 0 if cache else 6)
            commands = transfer.call_args_list[1].args[1:]
            self.assertEqual(sum(c.startswith("rename ") for c in commands), 0 if cache else 1)
            self.assertTrue(transfer.call_args_list[-1].args[1].startswith("get "))


class WorkerProbeTests(unittest.TestCase):
    def test_worker_setting_is_local_and_single_target(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(remote, "primary_checkout", return_value=Path(tmp)):
            settings = Path(tmp) / "build/render-farm/worker.json"
            with self.assertRaisesRegex(RuntimeError, "Missing local"):
                remote.worker_target()
            settings.parent.mkdir(parents=True)
            for target in ("-oOption@192.0.2.10", "worker@bad", "worker@1.2.3.999", "user@1.2.3.4 extra"):
                settings.write_text(json.dumps({"target": target}))
                with self.assertRaises(ValueError):
                    remote.worker_target()
            settings.write_text(json.dumps({"target": "worker@192.0.2.10"}))
            self.assertEqual(remote.worker_target(), "worker@192.0.2.10")

    @patch.object(remote, "worker_target", new=lambda: "worker@192.0.2.10")
    @patch.object(remote, "ssh_options", return_value=[])
    @patch.object(remote.subprocess, "run")
    def test_probe_distinguishes_unreachable_and_untrusted(self, run, options):
        run.return_value.returncode = 255
        for reason in ["Connection refused", "Operation timed out", "No route to host"]:
            run.return_value.stderr = (
                f"ssh: connect to host {remote.worker_target().split('@')[1]} port 22: {reason}\r\nConnection closed"
            )
            self.assertFalse(remote.worker_reachable())
        for reason in ["Host key verification failed", "Permission denied", "Operation not permitted"]:
            run.return_value.stderr = reason
            with self.assertRaisesRegex(RuntimeError, "preflight"):
                remote.worker_reachable()
        run.return_value.returncode = 0
        self.assertTrue(remote.worker_reachable())


class RoutingTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        for module in ("src.refinement.routing", "src.blender_queue"):
            primary = patch(module + ".primary_checkout", return_value=self.root)
            primary.start()
            self.addCleanup(primary.stop)
        thermal = patch("src.refinement.routing.thermal_state", return_value="nominal")
        self.thermal = thermal.start()
        self.addCleanup(thermal.stop)
        probe = patch.object(remote, "worker_reachable", return_value=True)
        self.probe = probe.start()
        self.addCleanup(probe.stop)
        self.view = {"crop": [100, 150, 2500, 1500], "samples": 12}

    def test_independent_recipes_overlap_same_revision_is_exclusive(self):
        from src.refinement.run import recipe_slot

        with recipe_slot(self.root / "hall_r1"), recipe_slot(self.root / "hall_r2"):
            with self.assertRaisesRegex(SystemExit, "already running"), recipe_slot(self.root / "hall_r1"):
                self.fail("same recipe acquired twice")
        with recipe_slot(self.root / "hall_r1"):
            pass

    def test_offline_small_only_then_reconnect(self):
        from src.refinement.routing import review_slot

        self.probe.return_value = False
        with review_slot("auto", [self.view]) as (host, _, _):
            self.assertEqual(host, "mac")
        for request, count, lake in [("auto", 3, False), ("auto", 1, True), ("rtx", 1, False)]:
            with self.assertRaisesRegex(SystemExit, "Nothing submitted"):
                with review_slot(request, [self.view] * count, lake=lake):
                    self.fail("offline heavy or pinned review started")
        self.probe.return_value = True
        with review_slot("auto", [self.view]) as (host, _, _):
            self.assertEqual(host, "rtx")

    def test_away_no_network_and_manual_metal(self):
        from src.refinement.routing import away_file, review_slot, status

        away_file().touch()
        status()
        with review_slot("auto", [self.view]) as (host, _, _):
            self.assertEqual(host, "mac")
        with review_slot("mac", [self.view], lake=True) as (host, _, _):
            self.assertEqual(host, "mac")
        with self.assertRaisesRegex(SystemExit, "deferred"):
            with review_slot("rtx"):
                self.fail("away mode contacted home")
        self.probe.assert_not_called()

    def test_no_fallback_on_trust_or_inflight_errors(self):
        from src.refinement.routing import review_slot

        self.probe.side_effect = RuntimeError("host key")
        with self.assertRaisesRegex(RuntimeError, "host key"):
            with review_slot("auto", [self.view]):
                self.fail("ignored host key")
        self.probe.side_effect = None
        seen = []
        with self.assertRaises(ConnectionError):
            with review_slot("auto", [self.view]) as (host, _, _):
                seen.append(host)
                raise ConnectionError("interrupted after submission")
        self.assertEqual(seen, ["rtx"])

    def test_review_budget_and_pins(self):
        from src.refinement.routing import routes

        self.assertEqual(routes("auto", [self.view] * 2), ("rtx", "mac"))
        self.assertEqual(routes("auto", [self.view] * 3), ("rtx",))
        self.assertEqual(routes("auto", [self.view], lake=True), ("rtx",))
        self.assertEqual(routes("mac", [self.view], lake=True), ("mac",))
        self.assertEqual(routes("rtx", [self.view]), ("rtx",))
        with self.assertRaises(ValueError):
            routes("cpu", [self.view])

    def test_overlap_and_contention(self):
        from src.blender_queue import blender_slot
        from src.refinement.routing import review_slot

        with review_slot("auto", [self.view]) as (first, _, _):
            self.assertEqual(first, "rtx")
            with review_slot("auto", [self.view]) as (second, _, _):
                self.assertEqual(second, "mac")
            with blender_slot(render=False) as diagnostic:
                with patch(
                    "src.refinement.routing.time.sleep", side_effect=lambda _: diagnostic.close()
                ) as wait:
                    with review_slot("auto", [self.view]) as (third, _, _):
                        self.assertEqual(third, "mac")
                wait.assert_called_once()

    def test_release_on_failure(self):
        from src.refinement.routing import review_slot

        with self.assertRaises(RuntimeError):
            with review_slot("rtx"):
                raise RuntimeError("connection lost")
        with review_slot("auto", [self.view]) as (host, _, _):
            self.assertEqual(host, "rtx")
        with patch.dict("os.environ", WORKERS="2"), self.assertRaises(ValueError):
            with review_slot("auto", [self.view]):
                self.fail("parallel workers on one host")


class LakeReviewTests(unittest.TestCase):
    def setUp(self):
        from src.refinement import lake_review

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        lake = patch.object(lake_review, "LAKE", root)
        lake.start()
        self.addCleanup(lake.stop)
        self.check = lake_review.checked_scene
        self.scene = root / "variant.blend"
        self.scene.write_bytes(b"private")
        (root / "variant-edits.json").write_text(json.dumps({"sha256": remote.digest(self.scene)}))
        self.checks = {
            "route": {"passed": True, "samples_checked": 825},
            "joins": {"passed": True},
            "sockets": {"passed": True},
        }
        (root / "after").mkdir()
        self.report = root / "variant-checks.json"
        self.report.write_text(json.dumps(self.checks))
        (root / "after/checks.json").write_text(json.dumps(self.checks))
        self.recipe = {"views": [], "reference_sha256": {}}
        matrices = {}
        for name, (survey, size) in lake_review.CAMERAS.items():
            (root / survey).mkdir()
            pose = [[0, 1, 2], [1, 2, 3], 30]
            camera = {"camera": {"pose": pose}, "source": name, "sha256": "original"}
            (root / survey / "lake-camera.json").write_text(json.dumps(camera))
            self.recipe["reference_sha256"][name] = "original"
            self.recipe["views"].append(
                dict(name=name, pose=pose, light="below", size=size, crop=[0, 0, *size], samples=12)
            )
            matrices[name] = np.eye(4).tolist()
        self.file = root / "recipe.json"
        self.file.write_text(json.dumps(self.recipe))
        (root / "after/solid-cameras.json").write_text(json.dumps(matrices))

    def test_frozen_views_and_change_detection(self):
        for mode, planting in (("bare", "bare"), ("air", "scene"), ("clear", "scene")):
            batch = self.check(self.scene, mode)
            self.assertEqual([v["planting"] for v in batch["recipe"]["views"]], [planting] * 2)
        self.scene.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "scene changed"):
            self.check(self.scene, "clear")

    @patch("src.refinement.lake_review.primary_checkout")
    @patch.object(remote, "stage")
    def test_plan_checks_all_scenes_without_upload(self, stage, primary):
        from src.refinement import lake_review

        primary.return_value = lake_review.ROOT
        more = []
        for name in ("first", "second"):
            scene = self.scene.with_name(name + ".blend")
            scene.write_bytes(name.encode())
            scene.with_name(name + "-edits.json").write_text(json.dumps({"sha256": remote.digest(scene)}))
            scene.with_name(name + "-checks.json").write_text(self.report.read_text())
            more.append(scene)
        with patch.object(
            lake_review,
            "digest",
            side_effect=lambda p: remote.digest(p) if p.suffix == ".blend" else "original",
        ):
            lake_review.run(self.scene, more[0], "clear", "auto", more[1:], plan=True)
            with self.assertRaisesRegex(ValueError, "Duplicate lake"):
                lake_review.run(self.scene, more[0], "clear", "auto", more, plan=True)
            more[1].write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "scene changed"):
                lake_review.run(self.scene, more[0], "clear", "auto", more[1:], plan=True)
        stage.assert_not_called()

    def test_reject_changed_lake_camera(self):
        self.recipe["views"][1]["pose"][2] += 1
        self.file.write_text(json.dumps(self.recipe))
        with self.assertRaisesRegex(ValueError, "higher30"):
            self.check(self.scene, "air")

    def test_reject_short_walk_on_variant(self):
        self.checks["route"]["samples_checked"] = 824
        self.report.write_text(json.dumps(self.checks))
        with self.assertRaisesRegex(ValueError, "route"):
            self.check(self.scene, "clear")
