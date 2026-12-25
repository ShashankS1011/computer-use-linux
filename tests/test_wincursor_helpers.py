"""Offline tests for the pure pixel helpers in wincursor.py.

These cover _bmi, premultiply and mask_to_bgra only: no WinDLL is
loaded, no window is created and no Wine is needed.
Run with: python tests/test_wincursor_helpers.py
"""
import ctypes
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "core"))

from computer_use_linux import wincursor  # noqa: E402


class BmiTests(unittest.TestCase):
    def test_header_fields(self):
        bi = wincursor._bmi(32, 48)
        header = bi.bmiHeader
        self.assertEqual(header.biSize, ctypes.sizeof(wincursor.BITMAPINFOHEADER))
        self.assertEqual(header.biWidth, 32)
        self.assertEqual(header.biHeight, -48)
        self.assertEqual(header.biPlanes, 1)
        self.assertEqual(header.biBitCount, 32)
        self.assertEqual(header.biCompression, wincursor.BI_RGB)

    def test_negative_height_means_top_down_rows(self):
        self.assertLess(wincursor._bmi(1, 1).bmiHeader.biHeight, 0)
        self.assertEqual(wincursor._bmi(7, 3).bmiHeader.biWidth, 7)


class PremultiplyTests(unittest.TestCase):
    def test_opaque_pixel_is_unchanged(self):
        self.assertEqual(wincursor.premultiply(bytes([10, 20, 30, 255])),
                         bytes([10, 20, 30, 255]))

    def test_transparent_pixel_becomes_zero(self):
        self.assertEqual(wincursor.premultiply(bytes([255, 128, 1, 0])),
                         b"\x00\x00\x00\x00")

    def test_channels_scale_by_alpha(self):
        self.assertEqual(wincursor.premultiply(bytes([200, 100, 50, 128])),
                         bytes([100, 50, 25, 128]))

    def test_every_pixel_is_scaled(self):
        frame = bytes([200, 100, 50, 128, 10, 20, 30, 255])
        self.assertEqual(wincursor.premultiply(frame),
                         bytes([100, 50, 25, 128, 10, 20, 30, 255]))

    def test_empty_frame_stays_empty(self):
        self.assertEqual(wincursor.premultiply(b""), b"")


def pixels(*first_bytes):
    return b"".join(bytes([value, 0, 0, 0]) for value in first_bytes)


class MaskToBgraTests(unittest.TestCase):
    def test_monochrome_mask_without_color(self):
        and_bits = pixels(0, 0, 1, 1)
        xor_bits = pixels(0, 1, 0, 1)
        self.assertEqual(
            wincursor.mask_to_bgra(and_bits, xor_bits, None),
            bytes([0, 0, 0, 255,
                   255, 255, 255, 255,
                   0, 0, 0, 0,
                   0, 0, 0, 255]))

    def test_color_mask_uses_color_channels(self):
        and_bits = pixels(0, 0, 1, 1)
        xor_bits = pixels(0, 1, 0, 1)
        color = bytes([10, 20, 30, 0] * 4)
        self.assertEqual(
            wincursor.mask_to_bgra(and_bits, xor_bits, color),
            bytes([10, 20, 30, 255,
                   10, 20, 30, 255,
                   0, 0, 0, 0,
                   10, 20, 30, 255]))

    def test_empty_mask_stays_empty(self):
        self.assertEqual(wincursor.mask_to_bgra(b"", b"", None), b"")
        self.assertEqual(wincursor.mask_to_bgra(b"", b"", b""), b"")


class StructureTests(unittest.TestCase):
    def test_blend_function_is_four_bytes(self):
        blend = wincursor.BLENDFUNCTION(0, 0, 255, 1)
        self.assertEqual(ctypes.sizeof(blend), 4)
        self.assertEqual((blend.BlendOp, blend.BlendFlags,
                          blend.SourceConstantAlpha & 0xFF, blend.AlphaFormat),
                         (0, 0, 255, 1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
