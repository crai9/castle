"""Synthetic failures for the structural guard. Requires no castle scene."""

import unittest

import numpy as np

from .guard import Surface


class GuardTests(unittest.TestCase):
    def test_gap_and_low_ceiling(self):
        floor = np.array([[[-2.0, -2.0, 0.0], [2.0, -2.0, 0.0], [0.0, 2.0, 0.0]]])
        station = np.array([[0.0, 0.0, 0.0]])
        self.assertEqual(Surface(floor).floor("walk", station, 0.01, 2.6), 1)
        for bad in (floor + [10.0, 0.0, 0.0], np.vstack((floor, floor + [0.0, 0.0, 2.4]))):
            with self.assertRaisesRegex(ValueError, "walk"):
                Surface(bad).floor("walk", station, 0.01, 2.6)

    def test_between_stations_and_outside_portal(self):
        line = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
        fin = Surface(np.array([[[0.5, 1.1, 1.0], [0.5, 1.3, 1.0], [0.5, 1.2, 2.0]]]))
        self.assertEqual(fin.sweep("portal", line, 0.78), 1)
        with self.assertRaisesRegex(ValueError, "body obstructed"):
            fin.sweep("body", line, 1.5)
