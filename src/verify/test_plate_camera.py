"""Regression against the meadow stations and a Blender projection of the garden."""

import unittest

import numpy as np

from src.verify.plate_camera import PlateCamera, inspection_views


class ProjectionTests(unittest.TestCase):
    def test_inspection_frames(self):
        # From Blender's reopened cameras. These check projection, not image fit.
        shaft = (40.93, 35.6, 148.1)
        checks = {
            "night-towers-wide": (shaft, (1115.072, 361.356)),
            "ivy-turret": ((65, 16, 132.29), (383.454, 30.009)),
            "night-towers-close": (shaft, (1149.102, 334.617)),
            "lake-autumn": (shaft, (707.500, 317.050)),
            "towers-low-angle": ((-21.83, 160.65, 130.55), (1353.141, 210.834)),
            "ivy-turret-close": ((19.183012, 123.665657, 92.895905), (1543.460, 477.859)),
        }
        views = inspection_views()
        self.assertEqual(set(checks), set(views))
        self.assertEqual(len({v["id"] for v in views.values()}), len(views))
        for stem, (xyz, pixel) in checks.items():
            with self.subTest(stem=stem):
                cam = PlateCamera(stem)
                np.testing.assert_allclose(cam.project(xyz), pixel, atol=0.01)
                np.testing.assert_allclose(cam.intersect(pixel, "y", xyz[1]), xyz, atol=0.001)

    def test_off_axis_inspection_frame(self):
        camera = PlateCamera("ivy-turret-close")
        self.assertEqual(tuple(camera.size), (2556, 1160))
        axis = camera.origin + camera.axes[2] * 100
        np.testing.assert_allclose(camera.project(axis), [1300.16853247, 545.44687046])
        for pixel in ([0, 0], [2556, 1160], [575, 627]):
            p = camera.origin + 45 * camera.ray(pixel)
            np.testing.assert_allclose(camera.project(p), pixel, atol=1e-8)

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
