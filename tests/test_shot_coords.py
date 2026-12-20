#!/usr/bin/env python3
"""Screenshot koordinat dönüşümü, sınır kontrolleri ve yerleşim parmak izi."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "core"))

from computer_use_linux.models import (
    OutOfShotBounds,
    Screenshot,
    layout_fingerprint,
)


class TestShotCoords(unittest.TestCase):
    def test_round_trip_fractional_hidpi_and_negative_origins(self):
        cases = [
            (1.25, 1.25, (-1920.4, -108.8), 1600, 900),
            (1.5, 1.5, (1080.33, 420.67), 1200, 800),
            (2.0, 2.0, (-3840.5, 0.25), 2560, 1440),
            (1.25, 1.5, (-500.5, -200.25), 1000, 750),
        ]
        for sx, sy, origin, w, h in cases:
            shot = Screenshot(
                path="/tmp/s.png",
                width=w,
                height=h,
                scale=sx,
                scale_x=sx,
                scale_y=sy,
                origin=origin,
            )
            for ix, iy in ((0.0, 0.0), (17.5, 29.25), (w / 2.0, h / 2.0), (w - 1.0, h - 1.0)):
                gx, gy = shot.to_screen_float(ix, iy, strict_bounds=True)
                rx, ry = shot.to_image(gx, gy)
                self.assertLessEqual(abs(rx - ix), 0.5, (sx, sy, origin, ix, rx))
                self.assertLessEqual(abs(ry - iy), 0.5, (sx, sy, origin, iy, ry))
                igx, igy = shot.to_screen(ix, iy, strict_bounds=True)
                self.assertEqual((igx, igy), (round(gx), round(gy)))

    def test_invalid_scales_and_coords_raise_value_error(self):
        bad_values = (0.0, -1.0, -0.01, math.nan, math.inf, -math.inf)
        for bad in bad_values:
            shot = Screenshot(path="/tmp/s.png", width=100, height=100, scale=bad)
            with self.assertRaises(ValueError):
                _ = shot.eff_scale_x
            with self.assertRaises(ValueError):
                _ = shot.eff_scale_y
            with self.assertRaises(ValueError):
                shot.to_screen_float(10, 10)
            with self.assertRaises(ValueError):
                shot.to_image(10, 10)
            shot_ax = Screenshot(path="/tmp/s.png", width=100, height=100, scale=1.0, scale_x=bad, scale_y=1.0)
            with self.assertRaises(ValueError):
                shot_ax.to_screen_float(10, 10)
            shot_ay = Screenshot(path="/tmp/s.png", width=100, height=100, scale=1.0, scale_x=1.0, scale_y=bad)
            with self.assertRaises(ValueError):
                shot_ay.to_screen_float(10, 10)

        good = Screenshot(path="/tmp/s.png", width=100, height=100, scale=1.0)
        for bad_c in (math.nan, math.inf, -math.inf):
            with self.assertRaises(ValueError):
                good.to_screen_float(bad_c, 5.0)
            with self.assertRaises(ValueError):
                good.to_screen_float(5.0, bad_c)
            with self.assertRaises(ValueError):
                good.to_image(bad_c, 5.0)

    def test_strict_bounds_half_open_and_edge_clamp(self):
        shot = Screenshot(path="/tmp/s.png", width=100, height=50, scale=1.0, origin=(10.0, 20.0))
        self.assertEqual(shot.to_screen_float(0.0, 0.0, strict_bounds=True), (10.0, 20.0))
        self.assertEqual(shot.to_screen_float(100.0, 50.0, strict_bounds=True), (109.0, 69.0))
        self.assertEqual(shot.to_screen(100.0, 50.0, strict_bounds=True), (109, 69))
        self.assertEqual(shot.to_screen_float(99.9, 49.9, strict_bounds=True), (109.9, 69.9))
        for bad_pt in ((-0.01, 0.0), (0.0, -1.0), (100.01, 10.0), (10.0, 50.5)):
            with self.assertRaises(OutOfShotBounds) as ctx:
                shot.to_screen_float(bad_pt[0], bad_pt[1], strict_bounds=True)
            self.assertEqual(ctx.exception.code, "OUT_OF_SHOT_BOUNDS")
            self.assertEqual(ctx.exception.to_dict()["width"], 100)
        # strict_bounds=False sınır dışını serbest bırakır
        self.assertEqual(shot.to_screen_float(-5.0, 60.0, strict_bounds=False), (5.0, 80.0))

    def test_layout_fingerprint_invariance_and_sensitivity(self):
        self.assertEqual(layout_fingerprint([]), "")
        a = {"name": "DP-1", "x": 1080, "y": 420, "w": 1920, "h": 1080}
        b = {"name": "HDMI-A-2", "x": 0, "y": 0, "w": 1080, "h": 1920}
        fp_ab = layout_fingerprint([a, b])
        fp_ba = layout_fingerprint([b, a])
        self.assertEqual(len(fp_ab), 12)
        self.assertEqual(fp_ab, fp_ba)
        self.assertNotEqual(fp_ab, layout_fingerprint([dict(a, x=1081), b]))
        self.assertNotEqual(fp_ab, layout_fingerprint([dict(a, w=2560), b]))
        self.assertNotEqual(fp_ab, layout_fingerprint([dict(a, name="DP-2"), b]))
        self.assertNotEqual(fp_ab, layout_fingerprint([dict(a, scale=1.5), b]))
        self.assertEqual(fp_ab, layout_fingerprint([dict(a, scale=1.0), dict(b, scale=1.0)]))
        self.assertNotEqual(fp_ab, layout_fingerprint([a]))

    def test_to_screen_clamps_rounded_boundary_and_rejects_empty_dims(self):
        # width=1920, scale=2, origin=(0,0), x=1919 -> round(959.5)=960 must clamp to 959
        hidpi = Screenshot(path="/tmp/h.png", width=1920, height=1080, scale=2.0, origin=(0.0, 0.0))
        self.assertEqual(hidpi.to_screen(1919, 1079, strict_bounds=True), (959, 539))
        self.assertEqual(hidpi.to_screen(1920, 1080, strict_bounds=True), (959, 539))
        # Non-positive dimensions with strict_bounds=True must raise OutOfShotBounds (not fail open)
        for bad_w, bad_h in ((0, 100), (100, 0), (-1, 50)):
            empty = Screenshot(path="/tmp/e.png", width=bad_w, height=bad_h, scale=1.0)
            with self.assertRaises(OutOfShotBounds):
                empty.to_screen_float(0.0, 0.0, strict_bounds=True)


if __name__ == "__main__":
    unittest.main()
