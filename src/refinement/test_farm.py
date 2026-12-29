"""Private temporary queue, fake transport and thermal readings. Never start launchd."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from src.refinement import farm, frame_cache, remote, routing
from src import storage, thermal


class QueueTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        folder = self.root / "build/render-farm"
        self.src = self.root / "build/lake/frozen.blend"
        self.src.parent.mkdir(parents=True)
        self.src.write_bytes(b"original")
        self.sha = remote.digest(self.src)
        self.scenes = {self.sha: self.src}
        self.mock(farm, "BASE", self.root)
        self.mock(farm, "ROOT", self.root)
        self.mock(farm, "FARM", folder)
        self.mock(farm, "JOBS", folder / "jobs")
        self.mock(farm, "dashboard")
        self.start = self.mock(farm, "start")
        self.mock(routing, "primary_checkout", return_value=self.root)
        self.online = self.mock(remote, "worker_reachable", return_value=True)
        self.send = self.mock(remote, "_send", return_value={})
        self.fetch = self.mock(remote, "fetch")
        self.ls = self.mock(remote, "transfer")
        self.finish = self.mock(farm, "finish")
        self.finish.side_effect = lambda j, t: farm.record(j, "done")
        self.thermal = self.mock(routing, "thermal_state", return_value="nominal")
        self.view = {"name": "A", "samples": 12, "size": [2400, 1100], "crop": [0, 0, 2400, 1100]}
        self.batch = remote.batch({"views": [self.view]}, self.sha, {"A": []})
        for name in remote.FILES:
            path = self.root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes((remote.ROOT / name).read_bytes())

    def mock(self, target, attr, *args, **kwargs):
        m = patch.object(target, attr, *args, **kwargs)
        self.addCleanup(m.stop)
        return m.start()

    def enqueue(self, samples=12):
        self.view["samples"] = samples
        path = remote.stage(
            self.root / "build/lake-reviews",
            {"before": self.batch, "after": self.batch},
            self.scenes,
            "OPTIX",
            False,
            lake_mode="clear",
        )
        return farm.register(path, self.scenes, "Example", queue=True)

    def test_enqueue_twice_and_fresh_runner(self):
        first = self.enqueue()
        with self.assertRaisesRegex(SystemExit, "Identical"):
            self.enqueue()
        second = self.enqueue(24)
        self.start.assert_called()
        self.send.assert_not_called()
        farm.drain()
        self.assertEqual(
            [call.args[0].name for call in self.send.call_args_list], [first["id"], second["id"]]
        )
        farm.drain()
        self.assertEqual(self.send.call_count, 2)
        self.assertTrue(all(j["state"] == "done" for j in farm.entries()))

    def test_offline_away_and_pause_keep_work_waiting(self):
        self.enqueue()
        self.online.return_value = False
        farm.drain()
        self.assertEqual(farm.entries()[0]["state"], "queued")
        self.online.reset_mock()
        self.online.return_value = True
        routing.away_file().touch()
        farm.drain()
        routing.away_file().unlink()
        (farm.FARM / "paused").touch()
        farm.drain()
        self.online.assert_not_called()
        (farm.FARM / "paused").unlink()
        farm.drain()
        self.send.assert_called_once()

    def test_low_space_blocks_new_work_and_preserves_waiting_job(self):
        with patch("src.storage.shutil.disk_usage") as space:
            space.return_value.free = 1
            with self.assertRaises(storage.SpaceError):
                self.enqueue()
            self.assertFalse(farm.entries())
            self.start.assert_not_called()
        job = self.enqueue()
        self.assertEqual(storage.reservations(self.root), {job["id"]: job["peak_bytes"]})
        with patch("src.storage.shutil.disk_usage") as space:
            space.return_value.free = 1
            farm.drain()
        self.assertEqual(farm.entries()[0]["state"], "queued")
        self.send.assert_not_called()
        farm.drain()
        self.send.assert_called_once()
        self.assertFalse(storage.reservations(self.root))

    def test_low_space_during_recovery_never_resubmits(self):
        job = self.enqueue()
        farm.record(job, "retrieving")
        with patch("src.storage.shutil.disk_usage") as space:
            space.return_value.free = 0
            farm.drain()
        self.assertEqual(farm.entries()[0]["state"], "retrieving")
        self.ls.assert_not_called()
        self.send.assert_not_called()
        self.fetch.assert_not_called()

    def test_untrusted_host_stops_queue(self):
        self.enqueue()
        self.enqueue(24)
        self.online.side_effect = RuntimeError("host key mismatch")
        farm.drain()
        self.assertTrue((farm.FARM / "paused").exists())
        self.send.assert_not_called()
        self.assertEqual([j["state"] for j in farm.entries()], ["failed", "queued"])

    def test_missing_archive_never_relaunches(self):
        job = self.enqueue()

        def disconnect(work, *_):
            (work / "submitted").touch()
            raise ConnectionError("disconnected")

        self.send.side_effect = disconnect
        farm.drain()
        self.assertFalse((farm.FARM / "paused").exists())
        self.assertEqual(farm.entries()[0]["state"], "retrieving")
        self.ls.return_value = "results.part"
        farm.drain()
        self.fetch.assert_not_called()
        self.ls.return_value = job["id"] + "/results.zip\n"
        farm.drain()
        self.fetch.assert_called_once()
        self.send.assert_called_once()
        self.assertEqual(farm.entries()[0]["state"], "done")

    def test_power_loss_after_download(self):
        job = self.enqueue()
        path = Path(job["work"])
        (path / "submitted").touch()
        (path / "results.zip").touch()
        farm.record(job, "sending")
        farm.drain()
        self.finish.assert_called_once()
        self.online.assert_not_called()
        self.send.assert_not_called()

    def test_input_drift_prevents_upload(self):
        job = self.enqueue()
        self.src.write_bytes(b"changed")
        farm.drain()
        self.send.assert_not_called()
        self.assertEqual(farm.entries()[0]["state"], "failed")
        self.assertEqual(farm.entries()[0]["id"], job["id"])

    def test_expired_work_held(self):
        job = self.enqueue()
        job["created"] -= farm.MAX_WAIT + 1
        farm.record(job, "queued")
        farm.drain()
        self.send.assert_not_called()
        self.assertEqual(farm.entries()[0]["state"], "held")

    def test_no_automatic_warm_overflow(self):
        self.online.return_value = False
        for level in ("fair", "serious", "critical", "unknown"):
            self.thermal.return_value = level
            with self.assertRaisesRegex(SystemExit, "thermal"), routing.review_slot("auto", [self.view]):
                self.fail("automatic Metal job started while warm")
        self.thermal.return_value = "fair"
        with routing.review_slot("mac") as (host, _, _):
            self.assertEqual(host, "mac")
        for level in ("serious", "critical", "unknown"):
            with patch.object(thermal, "thermal_state", return_value=level), self.assertRaises(SystemExit):
                thermal.guard_local()

    def test_metal_copies_verified_outputs_across_worktrees(self):
        from src.refinement import run

        self.mock(run, "primary_checkout", return_value=self.root)
        self.mock(run, "render_stamp", return_value={"scene": self.sha, "backend": "METAL"})
        self.mock(thermal, "guard_local")
        first, second = self.root / "first", self.root / "second"
        for folder in (first, second):
            (folder / "before").mkdir(parents=True)

        def render(scene, phase, work, *args):
            for name in ["cycles-cameras.json", "cycles-profile.txt", "cycles-A.png"]:
                (work / "before" / name).write_bytes(b"rendered")

        renderer = self.mock(run, "run_blender", side_effect=render)
        for folder, count in [(first, 0), (second, 1)]:
            self.assertEqual(
                run.render_pair_side(folder, "before", self.src, self.batch["recipe"], None), count
            )
        renderer.assert_called_once()
        (first / "before/cycles-A.png").write_bytes(b"changed")
        self.assertEqual((second / "before/cycles-A.png").read_bytes(), b"rendered")
        next((farm.FARM / "metal").glob("*/cycles-A.png")).write_bytes(b"corrupt")
        self.assertEqual(run.render_pair_side(first, "before", self.src, self.batch["recipe"], None), 0)
        self.assertEqual(renderer.call_count, 2)

    def test_dashboard_is_local_and_escaped(self):
        from src.refinement import dashboard

        job = self.enqueue()
        job["title"] = "<img src=x>"
        with patch.object(dashboard, "thermal_state", return_value="fair"):
            dashboard.render(self.root, farm.FARM, [job])
        html = (farm.FARM / "index.html").read_text()
        self.assertIn("&lt;img src=x&gt;", html)
        self.assertIn("Queued", html)
        self.assertNotIn("http://", html)


class FrameCacheTests(unittest.TestCase):
    def test_key_matches_across_sessions_only_for_equivalent_settings(self):
        spec = {"scripts": {"renderer": "a"}, "lake_mode": "clear", "id": "job1"}
        batch = {"digest": "d", "cameras": {"A": [1]}, "recipe": {"samples": 12}}
        report = dict(backend="OPTIX", device="RTX", version="5.3.1", build="a")
        expected = frame_cache.key(spec, batch, report)
        self.assertEqual(expected, frame_cache.key(dict(spec, id="job2"), batch, report))
        for subject, field in (
            (spec, "lake_mode"),
            (spec, "scripts"),
            (batch, "digest"),
            (batch, "recipe"),
            (batch, "cameras"),
            (report, "build"),
            (report, "backend"),
        ):
            with patch.dict(subject, {field: "changed"}):
                self.assertNotEqual(expected, frame_cache.key(spec, batch, report))

    def test_corruption_rejected_before_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            name = "cycles-A.png"
            index = root / "frame-cache/test.json"
            origin = "job-" + "a" * 32
            job = root / origin
            job.mkdir()
            (job / name).write_bytes(b"original")
            report = dict(
                job=origin, batches={"before": dict(cache_key="test", projection_bound_px_at_1m={})}
            )
            frame_cache.publish(index, origin, "before", job, [name], {})
            for data in (b"changed", b"original"):
                with zipfile.ZipFile(job / "results.zip", "w") as archive:
                    archive.writestr("report.json", json.dumps(report))
                    archive.writestr("before/" + name, data)
                hit = frame_cache.restore(index, root / "dest", [name])
                self.assertEqual(bool(hit), data == b"original")
                self.assertEqual((root / "dest").exists(), bool(hit))
