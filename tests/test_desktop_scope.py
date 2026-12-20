import contextlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core"))

from computer_use_linux.desktop import ComputerUseLinux, _save_shot_meta, _shot_file
from computer_use_linux.models import (
    OutOfShotBounds,
    PointOutOfBounds,
    Screenshot,
    StaleShot,
    Window,
    layout_fingerprint,
)


class TestDesktopScope(unittest.TestCase):
    def test_check_button_and_screen_point(self):
        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        for btn in ("left", "right", "middle"):
            cul._check_button(btn)
        with self.assertRaises(ValueError):
            cul._check_button("side")

        self.assertEqual(cul.screen_point(10.6, -2.4, from_shot=False), (11, -2))
        cul.last_screenshot = lambda: None
        with self.assertRaises(RuntimeError):
            cul.screen_point(10, 20, from_shot=True)

        shot = Screenshot(path="/tmp/x.png", width=200, height=100, scale=2.0, origin=(10, 20))
        cul.last_screenshot = lambda: shot
        self.assertEqual(cul.screen_point(100, 50, from_shot=True), (60, 45))

    def test_scope_memoizes_and_forgets(self):
        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        calls = 0

        def compute():
            nonlocal calls
            calls += 1
            return calls

        self.assertEqual(cul._m("k", compute), 1)
        self.assertEqual(cul._m("k", compute), 2)

        with cul._scope():
            self.assertEqual(cul._m("k", compute), 3)
            with cul._scope():
                self.assertEqual(cul._m("k", compute), 3)
            cul._forget()
            self.assertEqual(cul._m("k", compute), 4)
        self.assertIsNone(cul._memo)


    def test_drag_rejects_invalid_button(self):
        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        with self.assertRaises(ValueError):
            cul.drag(0, 0, 10, 10, button="side", steps=5)


    def test_move_from_shot_translates_and_errors_without_screenshot(self):
        import contextlib
        cul = ComputerUseLinux.__new__(ComputerUseLinux); moved = []
        class FakeDesktop:
            def move(self, x, y): moved.append((x, y))
        cul.desktop = FakeDesktop(); cul._lease = lambda: contextlib.nullcontext(); cul.last_screenshot = lambda: None
        with self.assertRaises(RuntimeError): cul.move(10.5, 20.5, from_shot=True)
        cul.last_screenshot = lambda: Screenshot(path="/tmp/x.png", width=200, height=100, scale=2.0, origin=(10, 20))
        self.assertTrue(cul.move(100.0, 50.0, from_shot=True)); self.assertEqual(moved[-1], (60, 45))
        self.assertTrue(cul.move(12.8, 34.2)); self.assertEqual(moved[-1], (13, 34))


    def test_move_enters_scope_and_forgets_memoized_state(self):
        import contextlib

        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        moved = []
        pumped = []

        class FakeDesktop:
            def move(self, x, y):
                moved.append((x, y))

        cul.desktop = FakeDesktop()
        cul._lease = lambda: contextlib.nullcontext()
        cul._pump = lambda: pumped.append(True)

        self.assertTrue(cul.move(10, 20))
        self.assertEqual(moved, [(10, 20)])
        self.assertEqual(len(pumped), 1)
        self.assertIsNone(cul._memo)

        calls = 0

        def compute():
            nonlocal calls
            calls += 1
            return calls

        with cul._scope():
            self.assertEqual(cul._m("k", compute), 1)
            self.assertEqual(cul._m("k", compute), 1)
            self.assertTrue(cul.move(30, 40))
            self.assertEqual(cul._m("k", compute), 2)
        self.assertIsNone(cul._memo)

    def test_shot_ring_buffer_eviction_and_no_fallback_to_latest(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": tmp}):
                for i in range(18):
                    _save_shot_meta(Screenshot(
                        path=f"/tmp/s{i}.png",
                        width=100,
                        height=100,
                        shot_id=f"sh_{i:02d}",
                        origin=(float(i), 0.0),
                    ))
                # Latest stays accessible
                latest = ComputerUseLinux.get_screenshot(None)
                self.assertIsNotNone(latest)
                self.assertEqual(latest.shot_id, "sh_17")
                self.assertEqual(ComputerUseLinux.last_screenshot().shot_id, "sh_17")

                # Entry 2 is still in the last-16 ring (sh_02..sh_17)
                s2 = ComputerUseLinux.get_screenshot("@sh_02")
                self.assertEqual(s2.shot_id, "sh_02")
                self.assertEqual(s2.origin, (2.0, 0.0))

                # Evicted entries raise StaleShot and never fall back to sh_17
                with self.assertRaises(StaleShot) as ctx:
                    ComputerUseLinux.get_screenshot("sh_00")
                self.assertEqual(ctx.exception.details.get("shot_id"), "sh_00")
                with self.assertRaises(StaleShot):
                    ComputerUseLinux.get_screenshot("sh_01")
                with self.assertRaises(StaleShot):
                    ComputerUseLinux.get_screenshot("@nonexistent")
                with self.assertRaises(StaleShot):
                    ComputerUseLinux.get_screenshot("@")

                # Legacy JSON with missing/unknown optional fields still loads
                Path(_shot_file("json")).write_text(json.dumps({
                    "path": "/tmp/legacy.png",
                    "width": 50,
                    "height": 40,
                    "origin": [5, 6],
                    "future_field": "ignored",
                }))
                # Ring still takes priority when shot_id is None
                self.assertEqual(ComputerUseLinux.last_screenshot().shot_id, "sh_17")

    def test_layout_change_raises_stale_shot(self):
        scr_a = [{"name": "DP-1", "x": 0, "y": 0, "w": 1920, "h": 1080}]
        scr_b = [{"name": "DP-1", "x": 0, "y": 0, "w": 2560, "h": 1440}]
        shot = Screenshot(
            path="/tmp/x.png",
            width=1920,
            height=1080,
            shot_id="sh_lay",
            layout_hash=layout_fingerprint(scr_a),
        )
        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        cul.get_screenshot = lambda sid=None: shot
        cul.screens = lambda: scr_b
        with self.assertRaises(StaleShot) as ctx:
            cul.screen_point(100, 100, from_shot=True, shot_id="sh_lay")
        self.assertEqual(ctx.exception.details.get("shot_id"), "sh_lay")

    def test_dead_zone_refusal_and_force_boundaries(self):
        screens = [
            {"name": "HDMI-A-3", "x": 0, "y": 0, "w": 1080, "h": 1920},
            {"name": "DP-3", "x": 1080, "y": 0, "w": 1920, "h": 1080},
        ]
        clicks = []
        moves = []

        class FakeDesktop:
            def click_and_return(self, x, y, button, count, back):
                clicks.append((x, y, button, count))

            def move(self, x, y):
                moves.append((x, y))

            def scroll(self, dy, dx):
                pass

            def button(self, btn, down):
                pass

            def pointer_pos(self):
                return None

        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        cul.desktop = FakeDesktop()
        cul.screens = lambda: screens
        cul._lease = lambda: contextlib.nullcontext()
        cul._agent_cursor = lambda x, y: None

        # Dead zone (1500, 1500) refused without force=True
        with self.assertRaises(PointOutOfBounds):
            cul.click_at(1500, 1500, show_cursor=False)
        self.assertEqual(clicks, [])

        # force=True bypasses PointOutOfBounds
        self.assertTrue(cul.click_at(1500, 1500, show_cursor=False, force=True))
        self.assertEqual(clicks[-1], (1500.0, 1500.0, "left", 1))

        # force=True does NOT bypass StaleShot or OutOfShotBounds
        shot = Screenshot(
            path="/tmp/s.png",
            width=100,
            height=100,
            shot_id="sh_ok",
            layout_hash=layout_fingerprint(screens),
        )
        cul.get_screenshot = lambda sid=None: (_ for _ in ()).throw(StaleShot("stale", shot_id="sh_bad"))
        with self.assertRaises(StaleShot):
            cul.click_at(10, 10, shot_id="sh_bad", force=True, show_cursor=False)

        cul.get_screenshot = lambda sid=None: shot
        with self.assertRaises(OutOfShotBounds):
            cul.click_at(150, 10, shot_id="sh_ok", force=True, show_cursor=False)

        # scroll & drag resolve from_shot + shot_id and refuse dead zone unless force=True
        shot_scaled = Screenshot(
            path="/tmp/sc.png",
            width=200,
            height=200,
            scale=2.0,
            origin=(100.0, 50.0),
            shot_id="sh_sc",
            layout_hash=layout_fingerprint(screens),
        )
        cul.get_screenshot = lambda sid=None: shot_scaled
        self.assertTrue(cul.scroll(3, at=(100, 100), shot_id="sh_sc"))
        self.assertEqual(moves[-1], (150, 100))

        self.assertTrue(cul.drag(20, 20, 100, 80, steps=1, shot_id="sh_sc"))
        self.assertEqual(moves[-2], (110, 60))
        self.assertEqual(moves[-1], (150.0, 90.0))

        with self.assertRaises(PointOutOfBounds):
            cul.scroll(1, at=(1500, 1500))
        with self.assertRaises(PointOutOfBounds):
            cul.drag(100, 100, 1500, 1500, steps=1)

        # Float boundary coordinates from shot stay on HDMI-A-2 (1079.6 != 1080 dead zone)
        omer_screens = [
            {"name": "HDMI-A-2", "x": 0, "y": 0, "w": 1080, "h": 1920},
            {"name": "DP-4", "x": 1080, "y": 336, "w": 1920, "h": 1080},
        ]
        cul.screens = lambda: omer_screens
        edge_shot = Screenshot(
            path="/tmp/edge.png", width=1080, height=1920,
            scale=1.0, origin=(0.0, 0.0), shot_id="sh_edge",
            layout_hash=layout_fingerprint(omer_screens),
        )
        cul.get_screenshot = lambda sid=None: edge_shot
        moves.clear()
        self.assertTrue(cul.move(1079.6, 100.0, from_shot=True, shot_id="sh_edge"))
        self.assertEqual(moves[-1], (1079.6, 100.0))
        moves.clear()
        self.assertTrue(cul.scroll(2, at=(1079.6, 100.0), from_shot=True, shot_id="sh_edge"))
        self.assertEqual(moves[-1], (1079.6, 100.0))
        moves.clear()
        self.assertTrue(cul.drag(1079.6, 100.0, 1079.6, 200.0, steps=1, from_shot=True, shot_id="sh_edge"))
        self.assertEqual(moves[0], (1079.6, 100.0))
        self.assertEqual(moves[-1], (1079.6, 200.0))

    def test_after_verdicts_and_pump_inside_nested_scope(self):
        img_a = Image.new("RGB", (128, 72), (10, 10, 10))
        img_b = Image.new("RGB", (128, 72), (240, 240, 240))
        pumped = []

        class _Desk:
            def __init__(self, img, seq=1, changed=False):
                self._img = img
                self._seq = seq
                self._changed = changed

            def windows(self):
                return []

            def screenshot_image_ex(self, crop=None, after_seq=0, wait_ms=0):
                return {"img": self._img, "origin": (0.0, 0.0), "scale": 1.0,
                        "seq": self._seq, "changed": self._changed}

        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        cul._backends = {}
        cul._pump = lambda: pumped.append(True)

        # confirmed via visual diff + _pump() fires even inside nested _scope()
        cul.desktop = _Desk(img_b, seq=2, changed=True)
        with cul._scope():
            pumped.clear()
            out = cul.after(settle=0.0, before_img=img_a, before_seq=1)
        self.assertEqual(len(pumped), 1)
        self.assertIn("[verdict: confirmed]", out)
        self.assertEqual(cul.last_after_info["verdict"], "confirmed")
        self.assertTrue(cul.last_after_info["visual_diff"]["changed"])

        # suspected_noop when fresh frame arrived with no change
        cul.desktop = _Desk(img_a, seq=2, changed=True)
        out_noop = cul.after(settle=0.0, before_img=img_a, before_seq=1)
        self.assertIn("[verdict: suspected_noop]", out_noop)
        self.assertEqual(cul.last_after_info["verdict"], "suspected_noop")

        # unverifiable when no fresh frame and short settle
        cul.desktop = _Desk(img_a, seq=1, changed=False)
        out_unv = cul.after(settle=0.0, before_img=img_a, before_seq=1)
        self.assertIn("[verdict: unverifiable]", out_unv)
        self.assertEqual(cul.last_after_info["verdict"], "unverifiable")

        # confirmed via window change even without visual diff
        w1 = Window(ref="win:1", title="A", focused=True)
        w2 = Window(ref="win:2", title="B", focused=True)
        cul.desktop = _Desk(img_a, seq=1, changed=False)
        cul.windows = lambda: [w2]
        out_win = cul.after(before_windows=[w1], settle=0.0, visual=False)
        self.assertIn("[verdict: confirmed]", out_win)
        self.assertEqual(cul.last_after_info["verdict"], "confirmed")

        # Fallback to plain screenshot_image (verified_ex=False) emits unverifiable even with settle >= 0.25
        class _FallbackDesk:
            def windows(self):
                return []

            def screenshot_image(self, crop=None):
                return img_a, (0.0, 0.0), 1.0

        cul.desktop = _FallbackDesk()
        out_fb = cul.after(settle=0.3, before_img=img_a, before_seq=1)
        self.assertIn("[verdict: unverifiable]", out_fb)
        self.assertEqual(cul.last_after_info["verdict"], "unverifiable")


if __name__ == "__main__":
    unittest.main()
