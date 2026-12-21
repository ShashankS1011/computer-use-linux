"""Offline tests for the pure helpers in backends/uia.py.

These cover parse_ref, make_ref, and role_for only: no comtypes, no Windows,
no display. Run with: python tests/test_uia_logic.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "core"))

from computer_use_linux.backends.uia import make_ref, parse_ref, role_for  # noqa: E402
from computer_use_linux.models import Role  # noqa: E402


class ParseRefTests(unittest.TestCase):
    def test_prefixed_hex_ref(self):
        self.assertEqual(parse_ref("uia:0x1a2b"), (0x1A2B, None))

    def test_win_prefixed_ref(self):
        self.assertEqual(parse_ref("win:0x1a2b"), (0x1A2B, None))

    def test_bare_hex_ref(self):
        self.assertEqual(parse_ref("0x1a2b"), (0x1A2B, None))

    def test_decimal_hwnd(self):
        self.assertEqual(parse_ref("uia:6699"), (6699, None))
        self.assertEqual(parse_ref("6699"), (6699, None))

    def test_multi_segment_runtime_id(self):
        self.assertEqual(parse_ref("uia:0x1a2b:42.7.3"), (0x1A2B, (42, 7, 3)))

    def test_single_segment_runtime_id(self):
        self.assertEqual(parse_ref("uia:0x1a2b:42"), (0x1A2B, (42,)))

    def test_surrounding_whitespace_is_ignored(self):
        self.assertEqual(parse_ref("  uia:0x1a2b:42.7.3  "), (0x1A2B, (42, 7, 3)))
        self.assertEqual(parse_ref("\t0x1a2b\n"), (0x1A2B, None))

    def test_invalid_refs_raise_value_error(self):
        for ref in ("", "   ", "0", "uia:0", "uia:0x0", "-1", "uia:-1",
                    "uia:abc", "abc", "uia:", "uia:0x1a2b:42.x.3",
                    "uia:0x1a2b:42..3"):
            with self.subTest(ref=ref):
                with self.assertRaises(ValueError):
                    parse_ref(ref)


class MakeRefTests(unittest.TestCase):
    def test_without_runtime(self):
        self.assertEqual(make_ref(0x1A2B), "uia:0x1a2b")

    def test_with_runtime(self):
        self.assertEqual(make_ref(0x1A2B, (42, 7, 3)), "uia:0x1a2b:42.7.3")

    def test_empty_runtime_adds_no_suffix(self):
        self.assertEqual(make_ref(0x1A2B, ()), "uia:0x1a2b")

    def test_round_trip_with_parse_ref(self):
        for hwnd, runtime in ((0x1A2B, None), (0x1A2B, (42, 7, 3)), (1, (0,))):
            with self.subTest(hwnd=hwnd, runtime=runtime):
                self.assertEqual(parse_ref(make_ref(hwnd, runtime)), (hwnd, runtime))


class RoleForTests(unittest.TestCase):
    def test_known_control_types(self):
        cases = {
            50000: Role.BUTTON,
            50002: Role.CHECKBOX,
            50004: Role.ENTRY,
            50011: Role.MENU_ITEM,
        }
        for control_type, role in cases.items():
            with self.subTest(control_type=control_type):
                self.assertIs(role_for(control_type, 1), role)

    def test_window_at_root_is_frame(self):
        self.assertIs(role_for(50032, 0), Role.FRAME)

    def test_window_below_root_stays_window(self):
        self.assertIs(role_for(50032, 1), Role.WINDOW)
        self.assertIs(role_for(50032, 3), Role.WINDOW)

    def test_unknown_and_none_control_types(self):
        self.assertIs(role_for(99999, 1), Role.UNKNOWN)
        self.assertIs(role_for(None, 1), Role.UNKNOWN)
        self.assertIs(role_for(0, 0), Role.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
