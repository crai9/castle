"""Small fixtures exercise failure paths without scenes, a worker or Blender."""

import hashlib
import json
from unittest import TestCase
from unittest.mock import patch

from src.verify import health
from src.verify import walk_evidence as recorded


class Environment(TestCase):
    def test_package_drift(self):
        with patch.object(health.metadata, "version", return_value="0"):
            with self.assertRaisesRegex(ValueError, "numpy"):
                health.packages(health.ROOT, False)

    def test_receipt_binding(self):
        batch = {"digest": "a" * 64, "recipe": {"views": [{}]}}
        job = {"id": "sample", "backend": "OPTIX", "batches": {"before": batch}}
        request = json.dumps(job).encode()
        report = dict(job="sample", request_sha256=hashlib.sha256(request).hexdigest(),
                      backend="OPTIX", device="NVIDIA GeForce RTX 4080",
                      version="5.3.1", build=health.BUILD,
                      batches={"before": {"scene": batch["digest"], "render_s": [1.]}})
        health.worker(report, request, "5.3.1")
        for key, value in (("backend", "CPU"), ("device", "other"), ("version", "0"),
                           ("build", "wrong"), ("job", "other"), ("batches", {}),
                           ("request_sha256", "other")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                health.worker({**report, key: value}, request, "5.3.1")
        report["batches"]["before"]["render_s"] = []
        with self.assertRaisesRegex(ValueError, "timings"):
            health.worker(report, request, "5.3.1")


def fixture():
    points = [{"label": str(n), "xyz": [min(n * 16, 412), 0, 0]} for n in range(27)]
    plan = dict(playable_walkthrough_path=points,
                playable_metrics_ue=dict(min_stair_tread_m=.30, max_stair_riser_m=.19),
                interior_sockets=[dict(id=k) for k in range(9)])
    steps = {k: dict(passed=True, total_rise_ok=True, riser_ok=True, tread_ok=True, min_tread_m=.30, max_riser_m=.19)
             for k in recorded.STAIRS}
    route = dict(passed=True, samples_checked=825, waypoints_checked=27, step_spacing_m=.5,
                 waypoint_ground_alignment=[dict(waypoint=p["label"], expected_z=0, actual_z=0) for p in points],
                 waypoint_z_warnings=[], stairs=dict(passed=True, details=steps))
    for k in ("cliff_jumps", "ground_gaps", "headroom_violations", "slope_violations", "lateral_violations"):
        route[k], route[k + "_count"] = [], 0
    sockets = dict(passed=True, sockets_passed=9, sockets_checked=9, interior_volumes_count=7,
                   interior_volumes_collection_present=True, sockets=[dict(id=k, passed=True) for k in range(9)])
    return plan, dict(route=route, sockets=sockets)


class Walk(TestCase):
    def test_missing_checks_and_stale_totals(self):
        plan, gates = fixture()
        recorded.walk(plan, gates)
        for key, value in (("samples_checked", 824), ("headroom_violations", ["hit"]),
                           ("ground_gaps_count", 1), ("waypoint_ground_alignment", [])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                recorded.walk(plan, {**gates, "route": {**gates["route"], key: value}})
        gates["sockets"]["sockets"][0]["passed"] = False
        with self.assertRaisesRegex(ValueError, "socket"):
            recorded.walk(plan, gates)

    def test_failed_tread_despite_pass_flag(self):
        plan, gates = fixture()
        gates["route"]["stairs"]["details"]["STR_GrandStaircase"]["min_tread_m"] = .29
        with self.assertRaisesRegex(ValueError, "GrandStaircase"):
            recorded.walk(plan, gates)

    def test_frozen_source_mismatch(self):
        files = [{}, {"q": {"copy": "Q/candidate.blend", "sha": "corrected"}}, {"sha256": "old", "edits": []}]
        with patch.object(recorded, "read", side_effect=files), self.assertRaisesRegex(ValueError, "Wrong Q"):
            recorded.reconstruction(health.ROOT, health.ROOT)

    def test_q_tread_centres_and_landing(self):
        signature = {"R3_EastGable_Stooping": "corrected"}
        raw, edits = {"signature": signature}, {"unchanged": signature}
        points = [[0, y] for y in (151.235, 151.501, 151.767, 152.033, 152.299,
                                    152.565, 152.831, 153.097, 153.302)]
        recorded.court_steps(raw, edits, points)
        for index, value in ((0, 153.23 - 7.5 * .321), (8, 153.363)):
            old = points[index][1]
            points[index][1] = value
            with self.assertRaisesRegex(ValueError, "Court stair"):
                recorded.court_steps(raw, edits, points)
            points[index][1] = old

    def test_clearance_failures(self):
        flights = {k: dict(samples=n, min_head=2.70, vertical_error=0., crossing_tests=(n - 5) * 6,
                           bearing={"floor": n}, issues=[], blocked=[]) for k, n in recorded.FLIGHTS.items()}
        passages = {k: dict(samples=364 if k else 400, misses=[], headroom=[], centre_obstacles=[],
                            max_abs_dz=0.) for k in range(33)}
        gates = dict(stair_volume=dict(triangles=0, hits=[]), stair_flights=flights, passages=passages)
        portal = dict(full_width_m=1.56, clearance_m=2.60, swept_prisms=2819, blocked={})
        body = dict(full_width_m=3., clearance_m=2.60, swept_prisms=2160, blocked={})
        survey = dict(path=dict(samples=14100, max_step_m=.002, headroom_m=2.70, portal=portal, body=body))
        recorded.circulation(gates, survey)
        for item, key, value in ((portal, "blocked", {"wall": 1}), (body, "clearance_m", 2.59),
                                 (passages[1], "headroom", [1]), (flights["low"], "bearing", {}),
                                 (flights["stairs"], "crossing_tests", 0), (flights["stairs"], "min_head", 1.9)):
            with self.subTest(key=key), patch.dict(item, {key: value}), self.assertRaises(ValueError):
                recorded.circulation(gates, survey)
