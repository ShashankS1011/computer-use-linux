#!/usr/bin/env python3
"""Offline unit tests for capture cursor hide lock, atomic save_path, JPEG/max_bytes, and monitor-gap warnings."""
from __future__ import annotations

import os
import socket
import stat
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core"))

from computer_use_linux import agent_cursor as ac, portal_input as pi
from computer_use_linux.desktop import ComputerUseLinux
from computer_use_linux.models import Screenshot


class _FakeCursor:
    name = "fake"

    def __init__(self):
        self.visible = True
        self.calls: list[str] = []

    def move_to(self, x, y, duration=None):
        pass

    def set_visible(self, v: bool):
        self.visible = v
        self.calls.append("SHOW" if v else "HIDE")

    def pump(self):
        pass

    def close(self):
        pass


class TestScreenshotAndCursorHide(unittest.TestCase):
    def test_capture_lock_hides_and_restores_live_cursor(self):
        with tempfile.TemporaryDirectory() as tmp:
            sock = os.path.join(tmp, "computer-use-linux-cursor-1000-2.sock")
            cur = _FakeCursor()
            ready = threading.Event()
            with mock.patch.object(ac, "sock_path", return_value=sock), \
                 mock.patch.object(ac, "use_tcp", return_value=False):
                th = threading.Thread(target=ac.serve, args=(cur,), kwargs={"ready": ready}, daemon=True)
                th.start()
                self.assertTrue(ready.wait(timeout=3))
                try:
                    with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": tmp}):
                        with ac.capture_lock():
                            self.assertFalse(cur.visible)
                        self.assertTrue(cur.visible)
                        self.assertEqual(cur.calls, ["HIDE", "SHOW"])

                        # If already hidden, CAPTURE_HIDE replies HIDDEN and does not re-show on exit
                        ac.send("HIDE")
                        cur.calls.clear()
                        with ac.capture_lock():
                            self.assertFalse(cur.visible)
                        self.assertFalse(cur.visible)
                        self.assertEqual(cur.calls, [])
                finally:
                    ac.send("QUIT")
                    th.join(timeout=2)

    def test_save_path_validation_jpeg_and_max_bytes(self):
        cul = ComputerUseLinux.__new__(ComputerUseLinux)

        class _FakeDesktop:
            name = "fake"

            def windows(self):
                return []

            def screens(self):
                return []

            def screenshot_image(self, crop=None):
                # Noisy image so max_bytes resizing is meaningfully exercised
                img = Image.new("RGBA", (640, 480))
                px = img.load()
                for y in range(480):
                    for x in range(640):
                        px[x, y] = ((x * 7) % 256, (y * 11) % 256, ((x ^ y) * 3) % 256, 255)
                return img, (0, 0), 1.0

        cul.desktop = _FakeDesktop()
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": tmp}):
                # Validation errors happen before capturing
                with self.assertRaises(ValueError):
                    cul.screenshot(save_path="relative.png")
                with self.assertRaises(ValueError):
                    cul.screenshot(save_path=os.path.join(tmp, "missing", "out.png"))
                with self.assertRaises(ValueError):
                    cul.screenshot(save_path=os.path.join(tmp, "out.jpg"), fmt="png")
                existing = os.path.join(tmp, "exists.png")
                Path(existing).write_bytes(b"123")
                with self.assertRaises(FileExistsError):
                    cul.screenshot(save_path=existing)

                target_jpg = os.path.join(tmp, "snap.jpg")
                shot = cul.screenshot(save_path=target_jpg, fmt="jpeg", quality=85, max_bytes=12000)
                self.assertEqual(shot.path, target_jpg)
                self.assertLessEqual(os.path.getsize(target_jpg), 12000)
                self.assertEqual(stat.S_IMODE(os.stat(target_jpg).st_mode), 0o600)
                with Image.open(target_jpg) as im:
                    self.assertEqual(im.format, "JPEG")

    def test_monitor_gap_and_offscreen_warning(self):
        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        cul.screens = lambda: [
            {"name": "HDMI-A-3", "x": 0, "y": 0, "w": 1080, "h": 1920},
            {"name": "DP-3", "x": 1080, "y": 0, "w": 1920, "h": 1080},
        ]
        self.assertIsNone(cul.check_point(500, 1500))
        self.assertIsNone(cul.check_point(1500, 500))
        gap_msg = cul.check_point(1500, 1500)
        self.assertIsNotNone(gap_msg)
        self.assertIn("dead zone", gap_msg)
        out_msg = cul.check_point(-10, 10)
        self.assertIsNotNone(out_msg)
        self.assertIn("outside all monitors", out_msg)

    def test_clipboard_newer_owner_is_not_clobbered(self):
        restored: list[bytes] = []
        cleared: list[int] = []
        # Pretend user copied "user-new" while we were pasting "€"
        seq = iter([b"old-text", b"user-new"])
        with mock.patch.object(pi, "call", lambda _ln: ""), \
             mock.patch.object(pi, "_clipboard_get", lambda: next(seq)), \
             mock.patch.object(pi, "_clipboard_snapshot", return_value=[("text/plain;charset=utf-8", b"old-text")]), \
             mock.patch.object(pi, "_clipboard_set", lambda data: restored.append(data) or True), \
             mock.patch.object(pi, "_clipboard_restore", lambda snap: restored.append(snap[0][1]) or True), \
             mock.patch.object(pi, "_clipboard_clear", lambda: cleared.append(1)), \
             mock.patch.object(pi.time, "sleep", lambda _s: None):
            pi.type_text("€")
        self.assertEqual(restored, [b"\xe2\x82\xac"])
        self.assertEqual(cleared, [])

    def test_screen_point_validates_bounds_and_finite_coords(self):
        from computer_use_linux.models import OutOfShotBounds
        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        shot = Screenshot(path="/tmp/shot.png", width=800, height=600, scale=2.0, origin=(100, 50))
        cul.last_screenshot = lambda: shot

        # Valid boundary and interior coordinates (v0.9.0 clamps exact far edge inside half-open rect)
        self.assertEqual(cul.screen_point(0, 0, from_shot=True), (100, 50))
        self.assertEqual(cul.screen_point(800, 600, from_shot=True), (499, 349))

        # Out-of-bounds coordinates rejected with coded OutOfShotBounds
        for ox, oy in ((-1, 10), (10, -0.5), (801, 100), (100, 601)):
            with self.assertRaises(OutOfShotBounds):
                cul.screen_point(ox, oy, from_shot=True)

        # Non-finite coordinates rejected for both from_shot=True and from_shot=False
        for nx, ny in ((float("nan"), 10), (10, float("inf")), (float("-inf"), 10)):
            with self.assertRaises(ValueError):
                cul.screen_point(nx, ny, from_shot=True)
            with self.assertRaises(ValueError):
                cul.screen_point(nx, ny, from_shot=False)

        # Synthetic 0x0 screenshot is rejected when strict_bounds=True (v0.9.0 fail-closed)
        zero_shot = Screenshot(path="/tmp/zero.png", width=0, height=0, scale=2.0, origin=(10, 20))
        cul.last_screenshot = lambda: zero_shot
        with self.assertRaises(OutOfShotBounds):
            cul.screen_point(100, 50, from_shot=True)

        # Invalid scale still raises ValueError via Screenshot.to_screen()
        bad_scale_shot = Screenshot(path="/tmp/bad.png", width=800, height=600, scale=0.0)
        cul.last_screenshot = lambda: bad_scale_shot
        with self.assertRaises(ValueError):
            cul.screen_point(100, 50, from_shot=True)

    def test_screenshot_overlays_modify_pixels_but_preserve_clean_frame_hash(self):
        from computer_use_linux.models import Element, Role, Window
        from computer_use_linux.snapshot import Snapshot, WindowIdentity

        cul = ComputerUseLinux.__new__(ComputerUseLinux)

        class _FakeDesktop:
            name = "fake"

            def windows(self):
                return []

            def screens(self):
                return [{"name": "DP-1", "x": 0, "y": 0, "w": 320, "h": 200}]

            def screenshot_image(self, crop=None):
                img = Image.new("RGB", (320, 200), (240, 240, 240))
                return img, (0.0, 0.0), 1.0

        cul.desktop = _FakeDesktop()
        btn = Element(ref="ext:1", role=Role.BUTTON, name="OK", actions=["click"], bounds=(40, 50, 80, 32))
        root = Element(ref="ext:0", role=Role.FRAME, name="Win", children=[btn])
        fake_snap = Snapshot(
            sid="s12345",
            window=WindowIdentity(ref="ext:0", title="Win"),
            entries={"e1": {"backend_ref": "ext:1", "role": "button", "name": "OK", "bounds": [40, 50, 80, 32]}},
            root=root,
            refs={"ext:1": "@s12345:e1"},
        )
        cul.snapshot = lambda window_ref=None, root=None: (fake_snap, None)
        cul._screen_bounds = lambda ref: ((40, 50, 80, 32), True)

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": tmp}):
                p_none = os.path.join(tmp, "none.png")
                p_som = os.path.join(tmp, "som.png")
                p_grid = os.path.join(tmp, "grid.png")

                s_none = cul.screenshot(path=p_none, overlay="none")
                s_som = cul.screenshot(path=p_som, overlay="som")
                s_grid = cul.screenshot(path=p_grid, overlay="grid")

                self.assertTrue(s_none.frame_hash)
                self.assertEqual(s_none.frame_hash, s_som.frame_hash)
                self.assertEqual(s_none.frame_hash, s_grid.frame_hash)
                self.assertEqual(s_som.overlay_mode, "som")
                self.assertIn("1", s_som.overlay_map)
                self.assertEqual(s_som.overlay_map["1"]["ref"], "@s12345:e1")
                self.assertEqual(s_grid.overlay_mode, "grid")
                self.assertTrue(s_none.shot_id.startswith("sh_"))
                self.assertNotEqual(s_none.shot_id, s_som.shot_id)

                with Image.open(p_none) as im_none, Image.open(p_som) as im_som, Image.open(p_grid) as im_grid:
                    self.assertNotEqual(im_none.convert("RGB").tobytes(), im_som.convert("RGB").tobytes())
                    self.assertNotEqual(im_none.convert("RGB").tobytes(), im_grid.convert("RGB").tobytes())

                with self.assertRaises(ValueError):
                    cul.screenshot(path=os.path.join(tmp, "bad.png"), overlay="bogus")

    def test_som_overlay_map_rescales_when_max_bytes_shrinks_image(self):
        from computer_use_linux.models import Element, Role
        from computer_use_linux.snapshot import Snapshot, WindowIdentity

        cul = ComputerUseLinux.__new__(ComputerUseLinux)

        class _NoisyDesktop:
            name = "fake"

            def windows(self):
                return []

            def screens(self):
                return [{"name": "DP-1", "x": 0, "y": 0, "w": 640, "h": 480}]

            def screenshot_image(self, crop=None):
                img = Image.new("RGB", (640, 480))
                px = img.load()
                for y in range(480):
                    for x in range(640):
                        px[x, y] = ((x * 7) % 256, (y * 11) % 256, ((x ^ y) * 3) % 256)
                return img, (0.0, 0.0), 1.0

        cul.desktop = _NoisyDesktop()
        btn = Element(ref="ext:1", role=Role.BUTTON, name="OK", actions=["click"], bounds=(200, 100, 100, 50))
        root = Element(ref="ext:0", role=Role.FRAME, name="Win", children=[btn])
        fake_snap = Snapshot(
            sid="s99999",
            window=WindowIdentity(ref="ext:0", title="Win"),
            entries={"e1": {"backend_ref": "ext:1", "role": "button", "name": "OK", "bounds": [200, 100, 100, 50]}},
            root=root,
            refs={"ext:1": "@s99999:e1"},
        )
        cul.snapshot = lambda window_ref=None, root=None: (fake_snap, None)
        cul._screen_bounds = lambda ref: ((200, 100, 100, 50), True)

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": tmp}):
                shot = cul.screenshot(
                    path=os.path.join(tmp, "som_small.jpg"),
                    fmt="jpeg", quality=85, max_bytes=12000, overlay="som",
                )
        self.assertLess(shot.width, 640)
        entry = shot.overlay_map["1"]
        expected_cx = 250.0 * (shot.width / 640.0)
        expected_cy = 125.0 * (shot.height / 480.0)
        self.assertLessEqual(abs(entry["center_shot"][0] - expected_cx), 1.0)
        self.assertLessEqual(abs(entry["center_shot"][1] - expected_cy), 1.0)
        self.assertLess(entry["bounds_shot"][0], 200)


if __name__ == "__main__":
    unittest.main()
