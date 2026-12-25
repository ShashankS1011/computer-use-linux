"""Offline tests for the pure pixel helpers in wincursor.py.

No WinDLL is loaded and no window is created: cursor objects are built
without __init__ and given small fakes where a call is recorded.
Run with: python tests/test_wincursor_helpers.py
"""
import ctypes
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "core"))

from computer_use_linux import wincursor  # noqa: E402


def make_cursor(**attrs):
    cur = object.__new__(wincursor.WinAgentCursor)
    for key, value in attrs.items():
        setattr(cur, key, value)
    return cur


class PremultiplyTests(unittest.TestCase):
    def test_opaque_pixel_is_unchanged(self):
        self.assertEqual(wincursor._premultiply(bytes([10, 20, 30, 255])),
                         bytes([10, 20, 30, 255]))

    def test_transparent_pixel_becomes_zero(self):
        self.assertEqual(wincursor._premultiply(bytes([255, 128, 1, 0])),
                         b"\x00\x00\x00\x00")

    def test_channels_scale_by_alpha(self):
        self.assertEqual(wincursor._premultiply(bytes([200, 100, 50, 128])),
                         bytes([100, 50, 25, 128]))

    def test_every_pixel_is_scaled(self):
        frame = bytes([200, 100, 50, 128, 10, 20, 30, 255])
        self.assertEqual(wincursor._premultiply(frame),
                         bytes([100, 50, 25, 128, 10, 20, 30, 255]))

    def test_empty_frame_stays_empty(self):
        self.assertEqual(wincursor._premultiply(b""), b"")


class PaintedRectTests(unittest.TestCase):
    def test_rect_records_painted_span(self):
        cur = make_cursor(_painted=[])
        cur._rect((1, 2, 3), 4, 5, 6, 7)
        self.assertEqual(cur._painted, [((1, 2, 3), 4, 5, 6, 7)])

    def test_rect_ignores_empty_spans(self):
        cur = make_cursor(_painted=[])
        cur._rect((1, 2, 3), 4, 5, 0, 7)
        cur._rect((1, 2, 3), 4, 5, 6, 0)
        cur._rect((1, 2, 3), 4, 5, -1, 7)
        self.assertEqual(cur._painted, [])

    def test_clear_empties_painted_spans(self):
        cur = make_cursor(_painted=[((1, 2, 3), 4, 5, 6, 7)])
        cur._clear()
        self.assertEqual(cur._painted, [])


class ComposeWithHotTests(unittest.TestCase):
    def custom_hot(self):
        return 1 if wincursor.HOT != 1 else 2

    def test_default_hot_premultiplies_composed_frame(self):
        cur = make_cursor(hot=wincursor.HOT, box=2)
        img = SimpleNamespace()
        frame = bytes([200, 100, 50, 128, 10, 20, 30, 255])
        with mock.patch.object(wincursor, "compose_frame", return_value=frame) as compose:
            self.assertEqual(cur._compose_with_hot(img),
                             bytes([100, 50, 25, 128, 10, 20, 30, 255]))
        compose.assert_called_once_with(img, 2)

    def test_pixels_land_at_hot_offset_and_are_premultiplied(self):
        hot = self.custom_hot()
        cur = make_cursor(hot=hot, box=4)
        img = SimpleNamespace(w=2, h=1, hot_x=0, hot_y=0,
                              argb=bytes([200, 100, 50, 128, 10, 20, 30, 255]))
        frame = cur._compose_with_hot(img)
        self.assertEqual(len(frame), 4 * 4 * 4)
        start = (hot * 4 + hot) * 4
        self.assertEqual(frame[start:start + 4], bytes([100, 50, 25, 128]))
        self.assertEqual(frame[start + 4:start + 8], bytes([10, 20, 30, 255]))

    def test_pixels_outside_box_are_clipped(self):
        hot = self.custom_hot()
        cur = make_cursor(hot=hot, box=2)
        img = SimpleNamespace(w=3, h=1, hot_x=2, hot_y=hot,
                              argb=bytes([1, 2, 3, 255, 4, 5, 6, 255, 7, 8, 9, 255]))
        frame = cur._compose_with_hot(img)
        self.assertEqual(len(frame), 2 * 2 * 4)
        self.assertEqual(frame[0:4], bytes([4, 5, 6, 255]))
        self.assertEqual(frame[4:8], bytes([7, 8, 9, 255]))


class BlendTests(unittest.TestCase):
    def test_blend_builds_layered_window_arguments(self):
        calls = []
        user32 = SimpleNamespace(
            UpdateLayeredWindow=lambda *args: calls.append(args))
        cur = make_cursor(user32=user32, hwnd=11, screen_dc=22, mem_dc=33, box=4)
        cur._blend(100, 200)
        self.assertEqual(len(calls), 1)
        args = calls[0]
        self.assertEqual(args[0], 11)
        self.assertEqual(args[1], 22)
        dst = args[2].contents
        self.assertEqual((dst.x, dst.y), (100, 200))
        size = args[3].contents
        self.assertEqual((size.cx, size.cy), (4, 4))
        self.assertEqual(args[4], 33)
        src = args[5].contents
        self.assertEqual((src.x, src.y), (0, 0))
        self.assertEqual(args[6], 0)
        blend = args[7].contents
        self.assertEqual((blend.BlendOp, blend.BlendFlags,
                          blend.SourceConstantAlpha, blend.AlphaFormat),
                         (0, 0, 255, 1))
        self.assertEqual(args[8], wincursor.ULW_ALPHA)


class StructureTests(unittest.TestCase):
    def test_point_and_size_fields(self):
        point = wincursor.POINT(3, -4)
        self.assertEqual((point.x, point.y), (3, -4))
        size = wincursor.SIZE(5, 6)
        self.assertEqual((size.cx, size.cy), (5, 6))

    def test_blend_function_is_four_bytes(self):
        blend = wincursor.BLENDFUNCTION(0, 0, 255, 1)
        self.assertEqual(ctypes.sizeof(blend), 4)
        self.assertEqual(blend.SourceConstantAlpha, 255)


class AvailableTests(unittest.TestCase):
    def test_not_available_off_windows(self):
        with mock.patch.object(wincursor.sys, "platform", "linux"):
            ok, why = wincursor.available()
        self.assertFalse(ok)
        self.assertIn("linux", why)

    def test_available_when_user32_loads(self):
        with mock.patch.object(wincursor.sys, "platform", "win32"), \
                mock.patch.object(wincursor.ctypes, "WinDLL",
                                  lambda name: SimpleNamespace(), create=True):
            self.assertEqual(wincursor.available(), (True, ""))

    def test_reason_returned_when_user32_fails(self):
        def broken(name):
            raise OSError("no user32")

        with mock.patch.object(wincursor.sys, "platform", "win32"), \
                mock.patch.object(wincursor.ctypes, "WinDLL", broken, create=True):
            self.assertEqual(wincursor.available(), (False, "no user32"))


class MainTests(unittest.TestCase):
    def test_main_serves_a_windows_cursor(self):
        with mock.patch.object(wincursor, "WinAgentCursor") as cursor_cls, \
                mock.patch.object(wincursor, "serve") as serve:
            self.assertEqual(wincursor.main([]), 0)
        cursor_cls.assert_called_once_with()
        serve.assert_called_once_with(cursor_cls.return_value)


if __name__ == "__main__":
    unittest.main(verbosity=2)
