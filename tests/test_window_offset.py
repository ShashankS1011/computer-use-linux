#!/usr/bin/env python3
"""Offline unit tests for Wayland/X11 _window_offset and _screen_bounds geometry."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core"))

from computer_use_linux.desktop import ComputerUseLinux
from computer_use_linux.models import Window


def _make_cul(gwin, wm_wins, screens=None, raw_bounds=None):
    cul = ComputerUseLinux.__new__(ComputerUseLinux)
    cul._gwin = lambda: gwin
    cul.windows = lambda: wm_wins
    cul.screens = lambda: (screens if screens is not None else [])
    cul._live = lambda ref, need_enabled=False: ref
    cul._raw_bounds = lambda ref: raw_bounds
    return cul


class TestWindowOffset(unittest.TestCase):
    def test_win_none_returns_proven_false(self):
        frame = Window(ref="atspi:0:1", title="App", pid=101, bounds=(0, 0, 800, 600))
        cul = _make_cul([frame], [], raw_bounds=(50, 60, 100, 40))
        dx, dy, scale_f, win = cul._window_offset("atspi:0:1/2/3")
        self.assertIsNone(win)
        self.assertEqual((dx, dy, scale_f), (0.0, 0.0, 1.0))

        rect, proven = cul._screen_bounds("atspi:0:1/2/3")
        self.assertEqual(rect, (50, 60, 100, 40))
        self.assertFalse(proven)

    def test_x11_global_match_returns_identity(self):
        frame = Window(ref="atspi:0:1", title="Editor", pid=202, bounds=(120, 80, 900, 600))
        wm = Window(ref="win:1", title="Editor", pid=202, bounds=(120, 80, 900, 600))
        cul = _make_cul([frame], [wm], raw_bounds=(200, 150, 120, 40))
        dx, dy, scale_f, win = cul._window_offset("atspi:0:1/0/1")
        self.assertEqual((dx, dy, scale_f), (0.0, 0.0, 1.0))
        self.assertEqual(win, (120.0, 80.0, 900.0, 600.0))

        rect, proven = cul._screen_bounds("atspi:0:1/0/1")
        self.assertEqual(rect, (200, 150, 120, 40))
        self.assertTrue(proven)

    def test_wayland_hidpi_1_5x_client_geometry_match(self):
        frame = Window(ref="atspi:0:2", title="Browser", pid=303, bounds=(0, 0, 1200, 900))
        wm = SimpleNamespace(
            ref="win:2",
            title="Browser",
            pid=303,
            bounds=(100, 100, 800, 630),
            client_bounds=(100, 130, 800, 600),
            dpr=1.5,
        )
        screens = [{"name": "DP-1", "x": 0, "y": 0, "w": 2560, "h": 1440, "scale": 1.5}]
        cul = _make_cul([frame], [wm], screens=screens, raw_bounds=(150, 75, 120, 45))
        dx, dy, scale_f, win = cul._window_offset("atspi:0:2/1/4")
        self.assertIsNotNone(win)
        self.assertAlmostEqual(dx, 100.0)
        self.assertAlmostEqual(dy, 130.0)
        self.assertAlmostEqual(scale_f, 1.5)

        rect, proven = cul._screen_bounds("atspi:0:2/1/4")
        self.assertEqual(rect, (200, 180, 80, 30))
        self.assertTrue(proven)

    def test_wayland_hidpi_2_0x_client_geometry_fallback_scale_discovery(self):
        frame = Window(ref="atspi:0:3", title="Terminal", pid=404, bounds=(0, 0, 1600, 1200))
        wm = SimpleNamespace(
            ref="win:3",
            title="Terminal",
            pid=404,
            bounds=(50, 40, 800, 640),
            client_bounds=(50, 80, 800, 600),
        )
        # No dpr reported anywhere -> searches [1.0, 1.25, 1.5, 1.75, 2.0]
        cul = _make_cul([frame], [wm], screens=[], raw_bounds=(200, 100, 160, 60))
        dx, dy, scale_f, win = cul._window_offset("atspi:0:3/1/2")
        self.assertIsNotNone(win)
        self.assertAlmostEqual(dx, 50.0)
        self.assertAlmostEqual(dy, 80.0)
        self.assertAlmostEqual(scale_f, 2.0)

        rect, proven = cul._screen_bounds("atspi:0:3/1/2")
        self.assertEqual(rect, (150, 130, 80, 30))
        self.assertTrue(proven)

    def test_asymmetric_csd_shadow_buffer_match_vs_unmatched(self):
        frame = Window(ref="atspi:0:4", title="Files", pid=505, bounds=(0, 0, 836, 652))
        wm_matched = SimpleNamespace(
            ref="win:4",
            title="Files",
            pid=505,
            bounds=(200, 150, 800, 600),
            client_bounds=(200, 150, 800, 600),
            buffer_bounds=(182, 134, 836, 652),
            dpr=1.0,
        )
        cul_ok = _make_cul([frame], [wm_matched], raw_bounds=(100, 100, 100, 40))
        dx, dy, scale_f, win = cul_ok._window_offset("atspi:0:4/2")
        self.assertIsNotNone(win)
        self.assertAlmostEqual(dx, 182.0)
        self.assertAlmostEqual(dy, 134.0)
        self.assertAlmostEqual(scale_f, 1.0)
        rect, proven = cul_ok._screen_bounds("atspi:0:4/2")
        self.assertEqual(rect, (282, 234, 100, 40))
        self.assertTrue(proven)

        wm_unmatched = SimpleNamespace(
            ref="win:4",
            title="Files",
            pid=505,
            bounds=(200, 150, 800, 600),
            client_bounds=(200, 150, 800, 600),
            dpr=1.0,
        )
        cul_bad = _make_cul([frame], [wm_unmatched], raw_bounds=(100, 100, 100, 40))
        dx, dy, scale_f, win = cul_bad._window_offset("atspi:0:4/2")
        self.assertIsNone(win)
        self.assertEqual((dx, dy, scale_f), (0.0, 0.0, 1.0))
        _rect, proven = cul_bad._screen_bounds("atspi:0:4/2")
        self.assertFalse(proven)


if __name__ == "__main__":
    unittest.main()
