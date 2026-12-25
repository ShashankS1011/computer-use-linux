"""Offline tests for the pure helpers in xcursor.py.

The X connection is never opened: cursor objects are built without
__init__ and given small fakes for the screen and colormap.
Run with: python tests/test_xcursor_helpers.py
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "core"))

from computer_use_linux import xcursor  # noqa: E402


def make_cursor(**attrs):
    cur = object.__new__(xcursor.XAgentCursor)
    for key, value in attrs.items():
        setattr(cur, key, value)
    return cur


class To16Tests(unittest.TestCase):
    def test_eight_bit_values_scale_to_sixteen_bit(self):
        self.assertEqual(xcursor._to16(0), 0)
        self.assertEqual(xcursor._to16(1), 257)
        self.assertEqual(xcursor._to16(128), 128 * 257)
        self.assertEqual(xcursor._to16(255), 65535)


class PaintedRectTests(unittest.TestCase):
    def test_rect_records_painted_span(self):
        cur = make_cursor(_painted=[])
        cur._rect(7, 1, 2, 3, 4)
        self.assertEqual(cur._painted, [(7, 1, 2, 3, 4)])

    def test_rect_ignores_empty_spans(self):
        cur = make_cursor(_painted=[])
        cur._rect(7, 1, 2, 0, 4)
        cur._rect(7, 1, 2, 3, 0)
        cur._rect(7, 1, 2, -1, 4)
        self.assertEqual(cur._painted, [])

    def test_clear_empties_painted_spans(self):
        cur = make_cursor(_painted=[(7, 1, 2, 3, 4)])
        cur._clear()
        self.assertEqual(cur._painted, [])


class AllocTests(unittest.TestCase):
    def test_alloc_scales_channels_and_returns_pixel(self):
        seen = []

        def alloc_color(r, g, b):
            seen.append((r, g, b))
            return SimpleNamespace(pixel=42)

        cur = make_cursor(colormap=SimpleNamespace(alloc_color=alloc_color),
                          scr=SimpleNamespace(white_pixel=9))
        self.assertEqual(cur._alloc((255, 128, 0)), 42)
        self.assertEqual(seen, [(65535, 128 * 257, 0)])

    def test_alloc_falls_back_to_white_on_error(self):
        def alloc_color(r, g, b):
            raise RuntimeError("no color")

        cur = make_cursor(colormap=SimpleNamespace(alloc_color=alloc_color),
                          scr=SimpleNamespace(white_pixel=9))
        self.assertEqual(cur._alloc((1, 2, 3)), 9)


class FindArgbVisualTests(unittest.TestCase):
    def cursor_with_depths(self, depths):
        return make_cursor(X=SimpleNamespace(TrueColor=4),
                           scr=SimpleNamespace(allowed_depths=depths))

    def test_picks_truecolor_visual_at_depth_32(self):
        depths = [
            SimpleNamespace(depth=24, visuals=[
                SimpleNamespace(visual_class=4, visual_id=11)]),
            SimpleNamespace(depth=32, visuals=[
                SimpleNamespace(visual_class=1, visual_id=22),
                SimpleNamespace(visual_class=4, visual_id=33)]),
        ]
        self.assertEqual(self.cursor_with_depths(depths)._find_argb_visual(), 33)

    def test_returns_none_without_depth_32_truecolor(self):
        depths = [SimpleNamespace(depth=32, visuals=[
            SimpleNamespace(visual_class=1, visual_id=22)])]
        self.assertIsNone(self.cursor_with_depths(depths)._find_argb_visual())
        self.assertIsNone(self.cursor_with_depths([])._find_argb_visual())


class ComposeWithHotTests(unittest.TestCase):
    def custom_hot(self):
        return 1 if xcursor.HOT != 1 else 2

    def test_default_hot_delegates_to_compose_frame(self):
        cur = make_cursor(hot=xcursor.HOT, box=8)
        img = SimpleNamespace()
        with mock.patch.object(xcursor, "compose_frame", return_value=b"frame") as compose:
            self.assertEqual(cur._compose_with_hot(img), b"frame")
        compose.assert_called_once_with(img, 8)

    def test_opaque_and_transparent_pixels_land_at_hot_offset(self):
        hot = self.custom_hot()
        cur = make_cursor(hot=hot, box=4)
        img = SimpleNamespace(w=2, h=1, hot_x=0, hot_y=0,
                              argb=bytes([10, 20, 30, 255, 40, 50, 60, 0]))
        frame = cur._compose_with_hot(img)
        self.assertEqual(len(frame), 4 * 4 * 4)
        start = (hot * 4 + hot) * 4
        self.assertEqual(frame[start:start + 4], bytes([10, 20, 30, 255]))
        self.assertEqual(frame[start + 4:start + 8], b"\x00\x00\x00\x00")

    def test_semitransparent_pixel_is_kept_over_empty_box(self):
        hot = self.custom_hot()
        cur = make_cursor(hot=hot, box=4)
        img = SimpleNamespace(w=1, h=1, hot_x=0, hot_y=0,
                              argb=bytes([100, 50, 25, 128]))
        frame = cur._compose_with_hot(img)
        start = (hot * 4 + hot) * 4
        self.assertEqual(frame[start:start + 4], bytes([100, 50, 25, 128]))

    def test_pixels_outside_box_are_clipped(self):
        hot = self.custom_hot()
        cur = make_cursor(hot=hot, box=2)
        img = SimpleNamespace(w=3, h=1, hot_x=2, hot_y=hot,
                              argb=bytes([1, 2, 3, 255, 4, 5, 6, 255, 7, 8, 9, 255]))
        frame = cur._compose_with_hot(img)
        self.assertEqual(len(frame), 2 * 2 * 4)
        self.assertEqual(frame[0:4], bytes([4, 5, 6, 255]))
        self.assertEqual(frame[4:8], bytes([7, 8, 9, 255]))


class MainDisplayTests(unittest.TestCase):
    def run_main(self, argv, env):
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(xcursor, "XAgentCursor") as cursor_cls, \
                mock.patch.object(xcursor, "serve") as serve:
            self.assertEqual(xcursor.main(argv), 0)
        serve.assert_called_once_with(cursor_cls.return_value)
        return cursor_cls.call_args

    def test_display_defaults_to_environment(self):
        call = self.run_main([], {"DISPLAY": ":9"})
        self.assertEqual(call, mock.call(display=":9"))

    def test_display_defaults_to_zero_without_environment(self):
        call = self.run_main([], {})
        self.assertEqual(call, mock.call(display=":0"))

    def test_display_flag_overrides_environment(self):
        call = self.run_main(["--display", ":3"], {"DISPLAY": ":9"})
        self.assertEqual(call, mock.call(display=":3"))

    def test_display_flag_without_value_keeps_environment(self):
        call = self.run_main(["--display"], {"DISPLAY": ":9"})
        self.assertEqual(call, mock.call(display=":9"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
