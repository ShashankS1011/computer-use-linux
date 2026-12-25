"""Offline tests for the pure helpers in backends/ax.py.

These cover parse_ref, make_ref, role_for, node_name, node_value and
node_actions only: no AXUIElement calls, no macOS and no display.
Run with: python tests/test_ax_logic.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "core"))

from computer_use_linux.backends.ax import (  # noqa: E402
    make_ref, node_actions, node_name, node_value, parse_ref, role_for)
from computer_use_linux.models import Role  # noqa: E402


class ParseRefTests(unittest.TestCase):
    def test_application_ref(self):
        self.assertEqual(parse_ref("ax:123"), (123, None, ()))

    def test_window_id_ref_with_path(self):
        self.assertEqual(parse_ref("ax:123:w4521.0.3.1"), (123, "w4521", (0, 3, 1)))

    def test_window_index_ref_with_path(self):
        self.assertEqual(parse_ref("ax:123:2.1"), (123, "2", (1,)))

    def test_surrounding_whitespace_is_ignored(self):
        self.assertEqual(parse_ref("  ax:123:w7.0\n"), (123, "w7", (0,)))

    def test_invalid_refs_raise_value_error(self):
        for ref in ("", "ax:", "ax:0", "ax:-1", "ax:12:w0", "ax:12:x1",
                    "ax:12:w12.", "ax:12.1", "ax:12:w12.1x", "uia:12"):
            with self.subTest(ref=ref):
                with self.assertRaises(ValueError):
                    parse_ref(ref)


class MakeRefTests(unittest.TestCase):
    def test_application_ref(self):
        self.assertEqual(make_ref(123), "ax:123")

    def test_window_and_path_ref(self):
        self.assertEqual(make_ref(123, "w4521", (0, 3)), "ax:123:w4521.0.3")
        self.assertEqual(make_ref(123, "2"), "ax:123:2")

    def test_path_without_window_raises(self):
        with self.assertRaises(ValueError):
            make_ref(123, None, (0,))

    def test_round_trip_with_parse_ref(self):
        for pid, win, path in ((123, None, ()), (123, "w4521", (0, 3, 1)),
                               (9, "0", ()), (9, "1", (2,))):
            with self.subTest(pid=pid, win=win, path=path):
                self.assertEqual(parse_ref(make_ref(pid, win, path)), (pid, win, path))


class RoleForTests(unittest.TestCase):
    def test_known_roles(self):
        self.assertIs(role_for("AXButton"), Role.BUTTON)
        self.assertIs(role_for("AXTextField"), Role.ENTRY)
        self.assertIs(role_for("AXStaticText"), Role.TEXT)
        self.assertIs(role_for("AXApplication"), Role.FRAME)

    def test_subrole_refines_role(self):
        self.assertIs(role_for("AXButton", "AXSwitch"), Role.CHECKBOX)
        self.assertIs(role_for("AXTextField", "AXSearchField"), Role.ENTRY)
        self.assertIs(role_for("AXRow", "AXOutlineRow"), Role.TREE_ITEM)
        self.assertIs(role_for("AXGroup", "AXTabButton"), Role.TAB)

    def test_root_window_is_frame(self):
        self.assertIs(role_for("AXWindow", depth=0), Role.FRAME)
        self.assertIs(role_for("AXWindow", depth=1), Role.WINDOW)
        self.assertIs(role_for("AXWindow", "AXFloatingWindow", depth=2), Role.WINDOW)

    def test_unknown_and_missing_roles(self):
        self.assertIs(role_for("AXSomethingNew"), Role.UNKNOWN)
        self.assertIs(role_for(None), Role.UNKNOWN)
        self.assertIs(role_for(None, "AXNope"), Role.UNKNOWN)


class NodeNameTests(unittest.TestCase):
    def test_title_wins_and_is_stripped(self):
        vals = {"AXTitle": "  Save  ", "AXDescription": "Save file"}
        self.assertEqual(node_name(vals), "Save")

    def test_description_is_next(self):
        vals = {"AXTitle": "  ", "AXDescription": " Save file "}
        self.assertEqual(node_name(vals), "Save file")

    def test_static_text_value_becomes_name(self):
        vals = {"AXRole": "AXStaticText", "AXValue": " Ready "}
        self.assertEqual(node_name(vals), "Ready")
        vals = {"AXRole": "AXHeading", "AXValue": "Settings"}
        self.assertEqual(node_name(vals), "Settings")

    def test_text_field_value_is_not_a_name(self):
        vals = {"AXRole": "AXTextField", "AXValue": "typed",
                "AXPlaceholderValue": " Search "}
        self.assertEqual(node_name(vals), "Search")

    def test_missing_or_non_string_values(self):
        self.assertEqual(node_name({}), "")
        self.assertEqual(node_name({"AXTitle": 3, "AXPlaceholderValue": None}), "")


class NodeValueTests(unittest.TestCase):
    def test_static_text_value_is_shown_as_name_only(self):
        self.assertEqual(node_value({"AXRole": "AXStaticText", "AXValue": "Ready"}), "")
        self.assertEqual(node_value({"AXRole": "AXHeading", "AXValue": "Settings"}), "")

    def test_scalars_are_stringified(self):
        self.assertEqual(node_value({"AXValue": "typed"}), "typed")
        self.assertEqual(node_value({"AXValue": 3}), "3")
        self.assertEqual(node_value({"AXValue": 3.5}), "3.5")

    def test_booleans_and_whole_floats(self):
        self.assertEqual(node_value({"AXValue": True}), "1")
        self.assertEqual(node_value({"AXValue": False}), "0")
        self.assertEqual(node_value({"AXValue": 3.0}), "3")

    def test_missing_and_container_values_are_empty(self):
        for value in (None, (1, 2), [1], {"a": 1}):
            with self.subTest(value=value):
                self.assertEqual(node_value({"AXValue": value}), "")
        self.assertEqual(node_value({}), "")

    def test_long_values_are_truncated(self):
        self.assertEqual(node_value({"AXValue": "x" * 250}), "x" * 200)


class NodeActionsTests(unittest.TestCase):
    def test_pressable_button_can_click_and_focus(self):
        acts = node_actions("AXButton", ["AXPress"], False, Role.BUTTON, True)
        self.assertEqual(acts, ["click", "focus"])

    def test_pressable_checkbox_and_radio_also_toggle(self):
        for role in (Role.CHECKBOX, Role.RADIO):
            with self.subTest(role=role):
                acts = node_actions("AXCheckBox", ["AXPress"], False, role, True)
                self.assertEqual(acts, ["click", "toggle", "focus"])

    def test_disabled_control_cannot_focus(self):
        acts = node_actions("AXButton", ["AXPress"], False, Role.BUTTON, False)
        self.assertEqual(acts, ["click"])

    def test_show_menu_expands_only_menu_controls(self):
        acts = node_actions("AXPopUpButton", ["AXShowMenu"], False, Role.COMBOBOX, True)
        self.assertEqual(acts, ["expand", "focus"])
        acts = node_actions("AXButton", ["AXShowMenu"], False, Role.BUTTON, False)
        self.assertEqual(acts, [])

    def test_settable_value_adds_set_text(self):
        acts = node_actions("AXTextField", [], True, Role.ENTRY, True)
        self.assertEqual(acts, ["set_text", "focus"])

    def test_pick_selects_list_and_tree_items_only(self):
        acts = node_actions("AXRow", ["AXPick"], False, Role.LIST_ITEM, True)
        self.assertEqual(acts, ["select", "focus"])
        acts = node_actions("AXButton", ["AXPick"], False, Role.BUTTON, False)
        self.assertEqual(acts, [])

    def test_inert_node_has_no_actions(self):
        self.assertEqual(node_actions("AXGroup", [], False, Role.PANEL, True), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
