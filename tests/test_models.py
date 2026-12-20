#!/usr/bin/env python3
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "core"))
from computer_use_linux.models import (
    Action,
    Capability,
    CommandResult,
    CoordinateError,
    Element,
    OutOfShotBounds,
    PointOutOfBounds,
    Role,
    Screenshot,
    StaleShot,
    Window,
    layout_fingerprint,
)


class TestModels(unittest.TestCase):
    def test_element_wrapper_and_render(self):
        child = Element(ref="@s1:e2", role=Role.BUTTON, name="Save", actions=["click"], focused=True)
        wrap = Element(ref="@s1:e1", role=Role.PANEL, actions=["click"], children=[child])
        root = Element(ref="@s1:e0", role=Role.WINDOW, name="App", children=[wrap])
        self.assertTrue(wrap.is_wrapper())
        rendered = root.render()
        self.assertIn("[window] App", rendered)
        self.assertIn("[button] Save", rendered)
        self.assertIn("ref=@s1:e2", rendered)
        d = child.to_dict()
        self.assertEqual(d["role"], "button")
        self.assertTrue(d["focused"])

    def test_window_screenshot_and_command_result(self):
        w = Window(ref="win:{1}", title="Term", app="konsole", pid=42)
        self.assertEqual(w.to_dict(), {"ref": "win:{1}", "title": "Term", "app": "konsole", "pid": 42})
        s = Screenshot(path="/tmp/x.png", width=200, height=100, scale=2.0, origin=(100, 50))
        self.assertEqual(s.to_screen(100, 50), (150, 75))
        self.assertEqual(s.to_screen_float(100, 50), (150.0, 75.0))
        self.assertEqual(s.to_image(150.0, 75.0), (100.0, 50.0))
        self.assertEqual(s.eff_scale_x, 2.0)
        self.assertEqual(s.eff_scale_y, 2.0)
        self.assertIsNone(s.scale_x)
        self.assertIsNone(s.scale_y)
        self.assertEqual(s.shot_id, "")
        self.assertEqual(s.layout_hash, "")
        self.assertEqual(s.screen_rects, [])
        self.assertEqual(s.target_window, "")
        self.assertEqual(s.frame_seq, 0)
        self.assertEqual(s.frame_hash, "")
        self.assertEqual(s.overlay_mode, "none")
        self.assertEqual(s.overlay_map, {})
        # pozisyonel geriye uyumluluk
        sp = Screenshot("/tmp/p.png", 640, 480, ":0", 1.0, "pipewire", 1.5, (10.0, 20.0), "DP-1")
        self.assertEqual(sp.screen, "DP-1")
        self.assertEqual(sp.eff_scale_x, 1.5)
        self.assertEqual(sp.to_dict()["overlay_mode"], "none")
        cr = CommandResult(output="ok", exit_code=0, session="cul_1")
        self.assertEqual(cr.to_dict()["session"], "cul_1")
        self.assertEqual(Action.CLICK.value, "click")
        self.assertTrue(Capability(name="x11", available=True).available)

    def test_screenshot_to_screen_rejects_invalid_scale_and_nonfinite_coords(self):
        for bad_scale in (0, 0.0, -1.5, float("nan"), float("inf"), float("-inf"), False, True):
            s = Screenshot(path="/tmp/x.png", width=200, height=100, scale=bad_scale)
            with self.assertRaises(ValueError):
                s.to_screen(10, 20)

        valid = Screenshot(path="/tmp/x.png", width=200, height=100, scale=1.0)
        for bx, by in ((float("nan"), 10), (10, float("inf")), (float("-inf"), 0)):
            with self.assertRaises(ValueError):
                valid.to_screen(bx, by)

    def test_coordinate_errors_and_fingerprint(self):
        for cls, code in (
            (CoordinateError, "COORDINATE_ERROR"),
            (StaleShot, "STALE_SHOT"),
            (OutOfShotBounds, "OUT_OF_SHOT_BOUNDS"),
            (PointOutOfBounds, "OUT_OF_BOUNDS"),
        ):
            err = cls("boom", x=1, y=2)
            self.assertIsInstance(err, RuntimeError)
            self.assertIsInstance(err, CoordinateError)
            self.assertEqual(err.code, code)
            self.assertEqual(err.details, {"x": 1, "y": 2})
            self.assertEqual(err.to_dict(), {"code": code, "message": "boom", "x": 1, "y": 2})
        self.assertEqual(layout_fingerprint([]), "")
        self.assertEqual(len(layout_fingerprint([{"name": "DP-1", "x": 0, "y": 0, "w": 1920, "h": 1080}])), 12)


if __name__ == "__main__":
    unittest.main()
