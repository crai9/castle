"""Regression against the meadow stations and a Blender projection of the garden."""

import unittest

import numpy as np

from src.verify.plate_camera import PlateCamera


class ProjectionTests(unittest.TestCase):
    def test_meadow_roots(self):
        cam = PlateCamera("below")
        for pixel, x, z in [((100, 678), -51.634, 5.892), ((195, 682), -44.901, 5.621)]:
            p = cam.intersect(pixel, "y", -112)
            np.testing.assert_allclose(p, [x, -112, z], atol=0.002)
            np.testing.assert_allclose(cam.project(p), pixel, atol=1e-8)

    def test_garden(self):
        cam = PlateCamera("above")
        # CAM_REF_ABOVE evaluated in Blender, native coordinates.
        pixel = (543.99762, 1320.28119)
        xyz = (-40.0, 65.0, 65.4)
        np.testing.assert_allclose(cam.project(xyz), pixel, atol=0.01)
        for axis, value in zip("xyz", xyz):
            np.testing.assert_allclose(cam.intersect(pixel, axis, value), xyz, atol=0.001)
        np.testing.assert_allclose(cam.height_at(pixel, xyz[:2]), (65.4, 0), atol=0.001)

    def test_behind_camera(self):
        cam = PlateCamera("above")
        with self.assertRaises(ValueError):
            cam.intersect(cam.centre, "z", cam.origin[2] + 1)
        with self.assertRaises(ValueError):
            cam.project(cam.origin)
