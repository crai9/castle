"""Opt-in loopback integration checks. Run python -B -m src.studio.check_http."""

from contextlib import closing
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

from . import boards, records, server


class StudioHTTP(unittest.TestCase):
    def setUp(self):
        workspace = self.enterContext(TemporaryDirectory())
        self.root = Path(workspace).resolve() / "study"
        self.root.mkdir()
        self.enterContext(patch.object(server, "thermal_state", return_value="nominal"))
        # Advance only the Studio snapshot clock, leaving actual HTTP timeouts alone.
        self.clock = self.enterContext(patch.object(server, "time", wraps=server.time)).monotonic
        self.clock.return_value = 100
        self.app, self.media = server.pair(self.root, 0)
        for httpd in (self.app, self.media):
            self.enterContext(httpd)
        for httpd in (self.app, self.media):
            self.assertEqual(httpd.server_address[0], "127.0.0.1")
            thread = Thread(target=httpd.serve_forever, args=(0.01,))
            thread.start()
            self.addCleanup(thread.join)
            self.addCleanup(httpd.shutdown)
        self.origin = "http://" + self.app.host
        self.evidence = "http://" + self.media.host
        self.post_headers = {
            "Content-Type": "application/json",
            "Origin": self.origin,
            "X-Castle-Studio": "1",
        }

    def fixture(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        return path

    def request(self, path, *, media=False, status=200, method="GET", headers=None, body=None):
        httpd = self.media if media else self.app
        with closing(HTTPConnection(*httpd.server_address, timeout=3)) as client:
            client.request(method, path, body, headers or {})
            with client.getresponse() as response:
                payload = response.read()
                self.assertEqual(response.status, status, (path, payload[:120]))
                self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))
                return response.headers, payload

    def api(self, endpoint):
        headers, data = self.request("/api/" + endpoint)
        self.assertEqual(headers.get_content_type(), "application/json")
        self.assertEqual(headers["Cache-Control"], "no-store")
        return json.loads(data)

    def feedback(self, **message):
        _, data = self.request(
            "/api/feedback", method="POST", headers=self.post_headers, body=json.dumps(message)
        )
        return json.loads(data)

    def test_two_origins(self):
        self.assertNotEqual(self.origin, self.evidence)
        ping = self.api("ping")
        self.assertEqual((ping["app"], ping["media"]), (self.origin, self.evidence))
        headers, page = self.request("/")
        self.assertIn(self.evidence.encode(), page)
        self.assertIn("frame-src " + self.evidence, headers["Content-Security-Policy"])
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.request("/api/state", media=True, status=404)
        self.request("/app.js", media=True, status=404)
        self.request("/bridge.js", status=404)
        self.request("/bridge.js", media=True)
        for media in (False, True):
            for headers in (
                {"Host": "unexpected.invalid"},
                {"Origin": "null"},
                {"Sec-Fetch-Site": "cross-site"},
            ):
                with self.subTest(media=media, headers=headers):
                    self.request("/bridge.js" if media else "/", media=media, headers=headers, status=403)

    def test_legacy_page_and_revalidated_image(self):
        original = f'<!doctype html><html><head><script>init()</script><img src="{self.root.as_uri()}/reference/a.png">'
        path = self.fixture("build/archive/old.html", original)
        self.fixture("reference/a.png", "frame")
        url = "/file/build/archive/old.html"
        self.request(url, status=404)
        headers, page = self.request(url, media=True, headers={"Sec-Fetch-Site": "same-site"})
        self.assertIn("frame-ancestors " + self.origin, headers["Content-Security-Policy"])
        self.assertLess(page.index(b"/bridge.js"), page.index(b"init()"))
        self.assertIn(self.origin.encode(), page)
        self.assertIn(b"/file/reference/a.png", page)
        self.assertEqual(path.read_text(), original)
        for media, url in ((False, "/image/reference/a.png"), (True, "/file/reference/a.png")):
            headers, frame = self.request(url, media=media)
            self.assertEqual(frame, b"frame")
            self.assertEqual(headers.get_content_type(), "image/png")
            validator = {"If-None-Match": headers["ETag"]}
            self.request(url, media=media, headers=validator, status=304)
            self.fixture("reference/a.png", "new frame")
            self.assertEqual(self.request(url, media=media, headers=validator)[1], b"new frame")
            self.fixture("reference/a.png", "frame")

    def test_private_files_and_mixed_case(self):
        for folder in ("StUdio", "RENDER-farm", "MaintenAnce", "Provenance", ".private"):
            name = f"build/{folder}/private.html"
            self.fixture(name, "private")
            self.request("/file/" + name, media=True, status=400)
            self.fixture(f"build/{folder}/private.png", "private")
            self.request(f"/image/build/{folder}/private.png", status=400)
        self.assertEqual(self.api("library"), [])
        for name in ("WoRker.JsOn", "Job.JSON", "ReCipe.json", "BunDLE/other.json", "StUdIo/log.txt"):
            self.fixture("build/" + name, "private")
            self.request("/api/document?file=build/" + name, status=400)
        self.fixture("build/checks.json", "{}")
        self.assertEqual(self.api("document?file=build/checks.json")["text"], "{}")
        self.request("/file/build/checks.json", media=True, status=400)
        outside = self.root.parent / "outside.png"
        outside.write_text("private")
        (self.root / "build/link.png").symlink_to(outside)
        self.request("/image/build/link.png", status=400)

    def test_feedback_write_boundary(self):
        message = dict(action="note", route="#atlas", title="Lantern", note="Check the skyline")
        valid = self.post_headers
        for media, headers in (
            (True, valid),
            (False, {**valid, "Origin": self.evidence}),
            (False, {**valid, "Content-Type": "text/plain"}),
            (False, {k: v for k, v in valid.items() if k != "Origin"}),
            (False, {k: v for k, v in valid.items() if k != "X-Castle-Studio"}),
        ):
            with self.subTest(media=media, headers=headers):
                self.request(
                    "/api/feedback",
                    method="POST",
                    media=media,
                    headers=headers,
                    body=json.dumps(message),
                    status=403,
                )
        for invalid in (
            {**message, "route": "https://example.invalid"},
            {**message, "note": " "},
            {"action": "seen", "id": "absent", "seen": True},
            {"action": "approve"},
        ):
            self.request("/api/feedback", method="POST", headers=valid, body=json.dumps(invalid), status=400)
        self.request("/api/feedback", method="POST", headers=valid, body=b"x" * 32769, status=413)
        self.assertFalse((self.root / "build/studio").exists())

    def test_notes_and_reviews_propagate_immediately(self):
        page = self.fixture("build/compare.html", "original")
        for key in ("one", "two"):
            records.report(self.root, "requests", key, title=key, target="build/compare.html#view=" + key)
        self.assertEqual(self.api("state")["notes"], [])
        note = self.feedback(action="note", route="#atlas?part=WT", title="Watch tower", note="Move west")
        self.assertEqual(self.api("state")["notes"], [note])
        for value in (True, False):
            self.feedback(action="resolve", id=note["id"], resolved=value)
            self.feedback(action="seen", id="two", seen=value)
            state = self.api("state")
            self.assertEqual(state["notes"][0]["resolved"], value)
            self.assertEqual({r["id"]: r["seen"] for r in state["requests"]}, {"one": False, "two": value})
            self.assertTrue(all(r["state"] == "ready" for r in state["requests"]))
        self.assertEqual(page.read_text(), "original")

    def test_replaced_comparison_changes_the_version_and_cards(self):
        self.fixture(records.R4 + "wide.png", "frame")
        frame = dict(
            type="Study", pose=[0] * 6 + [26], thumb="wide.png", ref=["wide.png", 100, 50], models={}
        )
        versions = []
        for timestamp, title in ((100, "Old study"), (104, "Revised study")):
            deck = json.dumps({"frames": {"wide": dict(frame, title=title)}})
            page = self.fixture(records.R4 + "compare.html", f"const DB={deck};\nconst $=null;")
            os.utime(page, (timestamp, timestamp))
            self.clock.return_value = timestamp
            versions.append(self.api("state")["version"])
            self.assertEqual(self.api("views")[0]["title"], title)
        self.assertNotEqual(*versions)

    def test_work_and_gpu_updates_reach_the_next_poll(self):
        self.assertEqual(self.api("state")["jobs"], [])
        records.report(self.root, "work", "west", title="West court", owner="Survey")
        for name, host, state in (("job-a", "Metal", "local"), ("job-b", "RTX", "sending")):
            work = self.root / "build" / name
            records.write(
                self.root / f"build/render-farm/jobs/{name}.json",
                dict(
                    id=name,
                    work=str(work),
                    title=name,
                    state=state,
                    created=10,
                    host=host,
                    frames=2,
                ),
            )
            recipe = dict(views=[dict(name="west", samples=12, size=[200, 100], crop=[0, 0, 200, 100])])
            if host == "Metal":
                records.write(work / "recipe.json", recipe)
            else:
                batches = {side: {"recipe": recipe} for side in ("before", "after")}
                records.write(work / "bundle/job.json", {"batches": batches})
            self.fixture(f"build/{name}/worker.log", "Starting before (render)\n")
        self.clock.return_value += 4
        state = self.api("state")
        self.assertEqual(state["work"][0]["title"], "West court")
        devices = {d["id"]: d["job"] for d in state["devices"] if d["active"]}
        self.assertEqual({k: j["id"] for k, j in devices.items()}, {"mac": "job-a", "rtx": "job-b"})
        self.assertEqual(devices["rtx"]["current"]["name"], "west")
        self.fixture("build/job-b/worker.log", "Completed before\nStarting after (render)\n")
        job = self.api("job?id=job-b")
        self.assertEqual(job["completed"], 1)
        self.assertEqual(job["current"]["side"], "After")
        self.assertNotIn(str(self.root), json.dumps(job))

    def test_native_comparison(self):
        for side in ("before", "after"):
            self.fixture(f"build/study/{side}/cycles-west.png", side)
        view = dict(name="west", samples=12, size=[200, 100], crop=[0, 0, 200, 100])
        path = boards.comparison(
            self.root / "build/study",
            "cycles",
            dict(feature="Study", views=[view]),
            {"before": "Baseline", "after": "Candidate"},
        )
        name = path.relative_to(self.root).as_posix()
        self.assertEqual(self.api("library")[0]["path"], name)
        shots = self.api("board?file=" + name)["views"][0]["images"]
        self.assertEqual([im["label"] for im in shots], ["Baseline", "Candidate"])
        self.assertEqual([self.request("/image/" + im["path"])[1] for im in shots], [b"before", b"after"])
        self.request("/file/" + name, media=True, status=400)


if __name__ == "__main__":
    unittest.main()
