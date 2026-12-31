"""Offline regression checks using only temporary files and local queue fixtures."""

from pathlib import Path
import json
import plistlib
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from src import receipts
from src.refinement import dashboard
from . import activity, boards, library, records, service


class Workspace(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.work = self.root / "build/lake-reviews/job-members"
        self.work.mkdir(parents=True)
        self.views = [
            dict(name=name, samples=12, size=[237, 109], crop=[0, 0, 237, 109])
            for name in ("lake26", "higher30")
        ]
        self.row = dict(
            id="job-members",
            work=str(self.work),
            created=1,
            updated=2,
            frames=6,
            title="Lake test",
            state="sending",
            labels={"before": "J", "after": "Q", "after_2": "Z2"},
        )
        self.log = self.work / "worker.log"

    def put(self, name, body=""):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
        return p

    def remote(self, state="sending"):
        records.write(
            self.work / "bundle/job.json",
            {
                "batches": {
                    name: dict(recipe=dict(views=self.views))
                    for name in self.row["labels"]
                }
            },
        )
        records.write(
            self.root / "build/render-farm/jobs/job-members.json",
            dict(self.row, state=state),
        )

    def test_worker_reuses_the_after_folder_for_a_third_candidate(self):
        self.remote()
        self.put("reference/lake-higher.png")
        self.log.write_text(
            "Starting before (cache)\nCompleted before\nStarting after (render)\nCompleted after\n"
            "Starting after_2 (render)\n00:38.1 render | Saved: 'C:\\worker\\pair\\after\\cycles-lake26.png'\n"
        )
        data = activity.details(self.root, self.row)
        self.assertEqual(data["completed"], 5)
        self.assertEqual(data["current"]["side"], "Z2")
        self.assertEqual(data["current"]["name"], "higher30")
        self.assertEqual(data["preview"], "reference/lake-higher.png")
        self.assertNotIn("worker", data["log"][-1])
        self.assertFalse(data["current"]["cache"])
        self.assertEqual(data["views"][0]["images"], [])

    def test_cache_marks_completed_and_ignores_uncollected_files(self):
        self.remote()
        self.log.write_text(
            "Starting before (cache)\nCompleted before\nStarting after (cache)\n"
        )
        self.put(self.work / "review/before/cycles-lake26.png")
        self.put(self.work / "review/cycles.html")
        active = activity.details(self.root, self.row)
        self.assertEqual(active["completed"], 2)
        self.assertTrue(active["current"]["cache"])
        self.assertFalse(active["board"])
        self.assertFalse(active["views"][0]["images"])
        done = activity.details(self.root, dict(self.row, state="done"))
        self.assertEqual(done["completed"], 6)
        self.assertIsNone(done["current"])
        self.assertTrue(done["board"].endswith("cycles.html"))
        self.assertEqual(done["views"][0]["images"][0]["label"], "J")

    def test_cached_metal_baseline_and_log_without_worker(self):
        records.write(self.work / "recipe.json", dict(views=self.views))
        self.put(self.work / "before/cycles-lake26.png")
        self.put(
            self.work / "cycles-after.log", "Saved: '/tmp/after/cycles-lake26.png'\n"
        )
        job = dict(
            self.row,
            host="Metal",
            state="local",
            frames=4,
            cached=2,
            finished_sides=["before"],
        )
        data = activity.describe(self.root, job, inspect=True)
        self.assertEqual((data["completed"], data["cached"]), (3, 2))
        self.assertEqual(data["current"]["name"], "higher30")
        self.assertEqual(data["views"][0]["images"][0]["label"], "J")
        self.assertEqual(data["gpu"], "mac")

    def test_metal_board_is_next_to_recipe_or_in_review(self):
        j = dict(self.row, host="Metal", state="done")
        for name in ("review/cycles.review.json", "cycles.review.json"):
            path = self.put(self.work / name, "{}")
            self.assertIn("#renders?job=job-members", dashboard.row(j))
            path.unlink()
        self.put(self.work / "cycles.html")
        self.assertIn("Open board", dashboard.row(j))

    def test_stale_pid_does_not_claim_a_running_gpu(self):
        self.row.update(pid=999999)
        self.remote()
        with patch.object(activity, "alive", return_value=False):
            state = activity.state(self.root)
        self.assertTrue(state["jobs"][0]["stale"])
        self.assertFalse(any(x["active"] for x in state["devices"]))

    def test_streams_keep_claims_and_investigations_separate(self):
        records.write(
            self.root / "build/sessions/entry.json",
            dict(status="active", module="src/a.py"),
        )
        records.write(self.root / "build/sessions/old.json", dict(status="released"))
        self.put("build/investigations/door/HANDOFF.md", "# Arch study\n")
        records.report(
            self.root, "work", "geometry", owner="Architect", title="Door surround"
        )
        records.report(self.root, "work", "geometry", state="done", note="Checked")
        streams, papers = activity.streams(self.root)
        self.assertEqual({x["id"] for x in streams}, {"session-entry", "geometry"})
        self.assertEqual(
            next(x["owner"] for x in streams if x["id"] == "geometry"), "Architect"
        )
        self.assertEqual([x["title"] for x in papers], ["Arch study"])
        self.assertEqual(records.requests(self.root), [])

    def test_only_explicit_requests_can_be_acknowledged(self):
        page = self.put("build/check.html", "unchanged")
        args = dict(title="North court", target="build/check.html")
        with patch.object(records.time, "time", return_value=10):
            records.report(self.root, "requests", "north", **args)
        with patch.object(records.time, "time", return_value=11):
            records.feedback(self.root, dict(action="seen", id="north", seen=True))
        self.assertTrue(records.requests(self.root)[0]["seen"])
        with patch.object(records.time, "time", return_value=12):
            records.report(self.root, "requests", "north", note="Revised")
        self.assertFalse(records.requests(self.root)[0]["seen"])
        self.assertEqual(page.read_text(), "unchanged")
        records.report(self.root, "requests", "north", state="done")
        self.assertEqual(records.requests(self.root), [])

    def test_reject_unusable_or_linked_evidence(self):
        self.put("build/render-farm/jobs/job-data.json")
        self.put("build/public.html")
        (self.root / "build/linked.html").symlink_to(self.root / "build/public.html")
        for name in (
            "build/render-farm/jobs/job-data.json",
            "/etc/hosts",
            "build/.private/a.png",
            "build/../build/public.html",
            "build/linked.html",
            "build/no.png",
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                records.report(
                    self.root, "work", "item", title="Local evidence", target=name
                )
        self.assertEqual(
            [r["path"] for r in library.library(self.root)], ["build/public.html"]
        )

    def test_compose_is_a_tiny_immutable_manifest_and_indexes_dependencies(self):
        pairs = [("Reference", "reference/a.png"), ("Study", "build/b.png")]
        for _, name in pairs:
            p = self.put(name)
            Image.new("RGB", (24, 12)).save(p)
        made = boards.compose(self.root, "court", "Court review", "Frame A", pairs)
        manifest = boards.board(self.root, made)
        self.assertEqual(manifest["views"][0]["size"], [24, 12])
        self.assertEqual(len(library.library(self.root)), 1)
        self.assertLess(made.stat().st_size, 1024)
        index = receipts.Index(self.root).scan()
        for _, name in pairs:
            self.assertEqual(
                list(index.consumers(self.root / name)),
                [(name, "viewer", "build/comparisons/court.review.json")],
            )
        with self.assertRaises(FileExistsError):
            boards.compose(self.root, "court", "Other", "Frame B", pairs)
        Image.new("RGB", (12, 12)).save(self.root / pairs[0][1])
        with self.assertRaisesRegex(ValueError, "dimensions"):
            boards.compose(self.root, "different", "Other", "Frame B", pairs)

    def test_manifest_paths_cannot_escape_the_project(self):
        path = self.work / "cycles.review.json"
        for bad in (
            "../../../../outside.png",
            "/tmp/else.png",
            "../archive.txt",
            "/private/work.png",
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                boards.file_from(self.root, path, bad)

    def test_search_picks_an_existing_model_for_crops_and_unpaired_controls(self):
        deck = {
            "frames": {
                "gallery": dict(
                    title="Upper gallery",
                    type="Crop",
                    ref=["photo.png"],
                    models={"O": {"cycles": ["old.png"]}},
                ),
                "reverse": dict(
                    title="Rear",
                    type="Control",
                    ref=None,
                    models={"J": {"solid": ["j.png"]}, "Z": {"solid": ["z.png"]}},
                ),
            }
        }
        self.put(
            records.R4 + "compare.html",
            "<script>const DB=" + json.dumps(deck) + ";</script>",
        )
        crop, control = library.cameras(self.root)
        self.assertEqual(
            (crop["model"], crop["style"], crop["paired"]), ("O", "cycles", True)
        )
        self.assertEqual(
            (control["model"], control["style"], control["paired"]),
            ("Z", "solid", False),
        )

    def test_search_prefers_z2_when_both_lanterns_are_available(self):
        models = {k: {"solid": ["view.png"]} for k in ("Z", "Z2")}
        deck = {"frames": {"winter": dict(title="Winter", type="Fit", ref=None, models=models)}}
        self.put(records.R4 + "compare.html", "<script>const DB=" + json.dumps(deck) + ";</script>")
        self.assertEqual(library.cameras(self.root)[0]["model"], "Z2")

    def test_atlas_selects_a_view_with_the_requested_building(self):
        def frame(area):
            return {"anchors": {"WT": [0, 0, area]}}

        data = {
            "models": {
                "Z": {"solid": {"frames": {"wide": {}}}},
                "Q": {"solid": {"frames": {"court": frame(35), "spire": frame(200)}}},
            },
            "index": {"WT": {"group": "Towers", "title": "Watch Tower"}},
        }
        self.put(
            records.R4 + "registry.js", "window.Landmarks=" + json.dumps(data) + ";"
        )
        entry = library.buildings(self.root)[0]
        self.assertEqual((entry["model"], entry["view"]), ("Q", "spire"))

    def test_launch_definition_is_per_checkout_and_does_not_start_rendering(self):
        opts = plistlib.loads(service.plist(self.root))
        self.assertEqual(opts["WorkingDirectory"], str(self.root))
        self.assertEqual(opts["ProgramArguments"][-2:], ["src.studio", "serve"])
        self.assertTrue(opts["KeepAlive"] and opts["RunAtLoad"])
        self.assertNotEqual(opts["Label"], service.label_for(self.work))
        self.assertEqual(opts["Umask"], 0o077)
        self.assertNotIn("render-farm", str(opts))


if __name__ == "__main__":
    unittest.main()
