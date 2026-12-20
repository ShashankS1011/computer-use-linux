#!/usr/bin/env python3
"""Offline unit tests for the MCP adapter (adapters/mcp/server.py)."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core"))

_SPEC = importlib.util.spec_from_file_location("cul_mcp_server", ROOT / "adapters" / "mcp" / "server.py")
assert _SPEC is not None and _SPEC.loader is not None
mcp_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(mcp_server)


class _DummyImage:
    def to_image_content(self):
        return {"type": "image"}


class _CodedError(RuntimeError):
    code = "STALE_REF"


class _FakeWindow:
    def __init__(self, ref: str, focused: bool = False):
        self.ref = ref
        self.focused = focused

    def to_dict(self) -> dict:
        return {"ref": self.ref, "focused": self.focused}


class TestMcpServer(unittest.TestCase):
    def test_compact_formats_dicts_and_lists_and_preserves_media_and_primitives(self):
        self.assertEqual(mcp_server._compact({"a": 1, "b": [2, 3]}), '{"a":1,"b":[2,3]}')
        self.assertEqual(mcp_server._compact([1, "x"]), '[1,"x"]')
        self.assertEqual(mcp_server._compact("plain"), "plain")
        self.assertEqual(mcp_server._compact(b"raw"), b"raw")
        self.assertIsNone(mcp_server._compact(None))
        media = ["caption", _DummyImage()]
        self.assertIs(mcp_server._compact(media), media)

    def test_strip_titles_and_slim_schemas_preserve_title_property(self):
        schema = {
            "title": "Args",
            "type": "object",
            "properties": {
                "title": {"title": "Title", "type": "string"},
                "count": {"title": "Count", "type": "integer"},
            },
        }
        slim = mcp_server._strip_titles({k: v for k, v in schema.items() if k != "properties"})
        slim["properties"] = {name: mcp_server._strip_titles(spec) for name, spec in schema["properties"].items()}
        self.assertNotIn("title", slim)
        self.assertIn("title", slim["properties"])
        self.assertEqual(slim["properties"]["title"], {"type": "string"})
        self.assertEqual(slim["properties"]["count"], {"type": "integer"})

    def test_tool_errors_wraps_coded_exception_and_nested_depth_returns_raw(self):
        @mcp_server._tool_errors
        def inner():
            return {"raw": True}

        @mcp_server._tool_errors
        def outer():
            got = inner()
            self.assertIsInstance(got, dict)
            return {"nested": got}

        self.assertEqual(json.loads(outer()), {"nested": {"raw": True}})

        @mcp_server._tool_errors
        def boom():
            raise _CodedError("element disappeared")

        with self.assertRaises(mcp_server.ToolError) as cm:
            boom()
        self.assertEqual(getattr(cm.exception, "code", None), "STALE_REF")
        self.assertIn("STALE_REF", str(cm.exception))

    def test_cul_observe_partial_failure_resilience(self):
        fake_nr = mock.Mock()
        fake_nr.capabilities.return_value = {"gui": True}
        fake_nr.windows.side_effect = RuntimeError("kwin offline")
        fake_nr.terminals.return_value = [{"ref": "t:1"}]

        with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
            out = json.loads(mcp_server.cul_observe())
        self.assertEqual(out["capabilities"], {"gui": True})
        self.assertEqual(out["windows"], [])
        self.assertIn("kwin offline", out["windows_error"])
        self.assertEqual(out["terminals"], [{"ref": "t:1"}])

        fake_nr2 = mock.Mock()
        fake_nr2.capabilities.return_value = {"gui": True}
        fake_nr2.windows.return_value = [_FakeWindow("win:1", focused=True)]
        fake_nr2.terminals.side_effect = RuntimeError("no tmux")
        with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr2):
            out2 = json.loads(mcp_server.cul_observe())
        self.assertEqual(out2["windows"], [{"ref": "win:1", "focused": True}])
        self.assertIn("no tmux", out2["terminals_error"])

    def test_cul_cursor_validation_and_hide(self):
        fake_nr = mock.Mock()
        fake_nr.cursor_hide.return_value = True
        fake_nr.screen_point.return_value = (120, 240)
        fake_nr.cursor.return_value = True

        with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
            self.assertEqual(json.loads(mcp_server.cul_cursor(hide=True)), {"hidden": True})
            self.assertEqual(
                json.loads(mcp_server.cul_cursor(x=60, y=120, from_screenshot=True)),
                {"ok": True, "at": [120, 240]},
            )
            with self.assertRaises(mcp_server.ToolError):
                mcp_server.cul_cursor(x=None, y=10, hide=False)

    def test_cul_batch_prefix_stripping_unknown_error_and_after(self):
        fake_nr = mock.Mock()
        fake_nr.windows.return_value = [_FakeWindow("win:1", focused=True)]
        fake_nr.type_text.return_value = True
        fake_nr.key.side_effect = _CodedError("key failed")
        fake_nr.after.return_value = "changed"

        with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
            ok_res = json.loads(
                mcp_server.cul_batch(
                    steps=[{"tool": "cul_type", "args": {"text": "hi"}}],
                    after=True,
                )
            )
            self.assertTrue(ok_res["ok"])
            self.assertEqual(ok_res["skipped"], 0)
            self.assertEqual(ok_res["after"], "changed")

            err_res = json.loads(
                mcp_server.cul_batch(
                    steps=[
                        {"tool": "type", "args": {"text": "a"}},
                        {"tool": "key", "args": {"combo": "Return"}},
                        {"tool": "type", "args": {"text": "never"}},
                    ],
                    after=False,
                )
            )
            self.assertFalse(err_res["ok"])
            self.assertEqual(err_res["skipped"], 1)
            self.assertEqual(err_res["steps"][1]["code"], "STALE_REF")

            unk_res = json.loads(
                mcp_server.cul_batch(
                    steps=[{"tool": "cul_not_real", "args": {}}],
                    after=False,
                )
            )
            self.assertFalse(unk_res["ok"])
            self.assertIn("unknown", unk_res["steps"][0]["error"])

    def test_resource_tree_focused_and_empty_windows(self):
        fake_nr = mock.Mock()
        fake_nr.windows.return_value = [_FakeWindow("win:1", False), _FakeWindow("win:2", True)]
        fake_nr.tree.return_value = "TREE:win:2"
        with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
            self.assertEqual(mcp_server._resource_tree("focused"), "TREE:win:2")

        fake_nr.windows.return_value = []
        with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
            with self.assertRaises(ValueError):
                mcp_server._resource_tree("focused")

    def test_recover_session_env_fills_missing_without_overwriting(self):
        fake_env = {"DISPLAY": ":99"}
        completed = mock.Mock(stdout="WAYLAND_DISPLAY=wayland-1\nDISPLAY=:0\nXDG_SESSION_TYPE=wayland\n")
        with mock.patch.object(sys, "platform", "linux"), \
             mock.patch.dict(os.environ, fake_env, clear=True), \
             mock.patch("os.getuid", return_value=1000, create=True), \
             mock.patch("os.path.isdir", side_effect=lambda p: p == "/run/user/1000"), \
             mock.patch("os.path.exists", side_effect=lambda p: p == "/run/user/1000/bus"), \
             mock.patch("subprocess.run", return_value=completed):
            mcp_server._recover_session_env()
            self.assertEqual(os.environ["DISPLAY"], ":99")
            self.assertEqual(os.environ["XDG_RUNTIME_DIR"], "/run/user/1000")
            self.assertEqual(os.environ["DBUS_SESSION_BUS_ADDRESS"], "unix:path=/run/user/1000/bus")
            self.assertEqual(os.environ["WAYLAND_DISPLAY"], "wayland-1")

    def test_expected_tools_and_resources_registered(self):
        tools = set(mcp_server.mcp._tool_manager._tools.keys())
        for expected in ("cul_observe", "cul_windows", "cul_window_move", "cul_window_resize",
                         "cul_tree_page", "cul_click", "cul_move", "cul_cursor", "cul_batch", "cul_drag"):
            self.assertIn(expected, tools)

        res_uris = {str(u) for u in mcp_server.mcp._resource_manager._resources.keys()}
        tpl_uris = {str(u) for u in mcp_server.mcp._resource_manager._templates.keys()}
        self.assertIn("cul://windows", res_uris)
        self.assertIn("cul://terminals", res_uris)
        self.assertIn("cul://tree/{ref}", tpl_uris)

    def test_cul_move_and_batch_move_forward_translated_coordinates(self):
        fake_nr = mock.Mock()
        fake_nr.screen_point.side_effect = lambda x, y, fs: (int(x * 2), int(y * 2)) if fs else (int(x), int(y))
        fake_nr.move.return_value = True
        fake_nr.windows.return_value = []
        with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
            self.assertEqual(json.loads(mcp_server.cul_move(10.5, 20.0, from_screenshot=True)), True)
            fake_nr.screen_point.assert_called_with(10.5, 20.0, True)
            fake_nr.move.assert_called_with(21, 40)
            self.assertIn("move", mcp_server._BATCH_TOOLS)
            batch_res = json.loads(
                mcp_server.cul_batch([{"tool": "move", "args": {"x": 15, "y": 25, "from_screenshot": False}}], after=False)
            )
            self.assertTrue(batch_res["ok"])
            self.assertEqual(batch_res["steps"][0]["result"], True)
            fake_nr.move.assert_called_with(15, 25)

    def test_every_tool_has_valid_annotations(self):
        read_only = {
            "cul_capabilities", "cul_observe", "cul_windows", "cul_tree", "cul_tree_page",
            "cul_find", "cul_screenshot", "cul_terminals", "cul_terminal_read",
            "cul_read_screen", "cul_sessions", "cul_after", "cul_wait",
        }
        for name, tool in mcp_server.mcp._tool_manager._tools.items():
            self.assertIsNotNone(tool.annotations, f"{name} missing ToolAnnotations")
            if name in read_only:
                self.assertTrue(tool.annotations.read_only_hint, f"{name} should be read_only_hint=True")
                self.assertFalse(tool.annotations.destructive_hint, f"{name} should not be destructive")
            elif name == "cul_cursor":
                self.assertFalse(tool.annotations.destructive_hint)
            else:
                self.assertTrue(tool.annotations.destructive_hint, f"{name} should be destructive_hint=True")

    def test_new_mcp_tools_and_screenshot_save_path(self):
        import tempfile
        fake_nr = mock.Mock()
        fake_nr.tree_page.return_value = {"snapshot": "s1", "total": 1, "offset": 0, "limit": 80,
                                          "has_more": False, "nodes": [{"role": "button", "name": "OK"}]}
        fake_nr.window_move.return_value = True
        fake_nr.window_resize.return_value = True
        with tempfile.NamedTemporaryFile(suffix=".jpg") as tf:
            p = tf.name
        Path(p).write_bytes(b"jpegdata")
        try:
            fake_nr.screenshot.return_value = mock.Mock(
                path=p, width=800, height=600, scale=1.0, origin=(0, 0), screen="DP-3"
            )
            with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
                tp = json.loads(mcp_server.cul_tree_page("s1", query="OK"))
                self.assertEqual(tp["total"], 1)
                self.assertTrue(json.loads(mcp_server.cul_window_move("win:1", 10, 20)))
                self.assertTrue(json.loads(mcp_server.cul_window_resize("win:1", 640, 480)))
                sc = json.loads(mcp_server.cul_screenshot(fmt="jpeg", save_path=p))
                self.assertEqual(sc["file_path"], p)
                self.assertEqual(sc["format"], "jpeg")
                self.assertEqual(sc["bytes"], 8)
        finally:
            try:
                os.unlink(p)
            except OSError:
                pass

    def test_version_flag_exits_zero_without_starting_server(self):
        import contextlib, io
        from computer_use_linux import __version__
        for flag in ("-V", "--version"):
            buf = io.StringIO()
            with mock.patch.object(mcp_server, "_recover_session_env") as rec, \
                 mock.patch.object(mcp_server.mcp, "run") as run_mock, \
                 contextlib.redirect_stdout(buf):
                with self.assertRaises(SystemExit) as cm:
                    mcp_server.main([flag])
            self.assertEqual(cm.exception.code, 0)
            self.assertEqual(buf.getvalue().strip(), f"computer-use-linux-mcp {__version__}")
            rec.assert_not_called()
            run_mock.assert_not_called()

    def test_cul_screenshot_som_overlay_legend_and_validation(self):
        import tempfile
        mcp_server._last_shot_dedup.update({"key": None, "streak": 0})
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            p = tf.name
        Path(p).write_bytes(b"pngbytes")
        try:
            omap = {
                "1": {"ref": "@s1:e1", "role": "button", "name": "Save"},
                "2": {"ref": "@s1:e2", "role": "entry", "name": "Search"},
            }
            fake_nr = mock.Mock()
            fake_nr.screenshot.return_value = mock.Mock(
                path=p, width=1000, height=600, scale=0.8, scale_x=0.8, scale_y=0.75,
                origin=(100.5, 0.0), screen="DP-2", shot_id="sh_abc12345",
                frame_hash="hash_som_1", overlay_mode="som", overlay_map=omap,
            )
            with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
                with self.assertRaises(mcp_server.ToolError):
                    mcp_server.cul_screenshot(overlay="invalid")

                res = mcp_server.cul_screenshot(overlay="som")
                self.assertIsInstance(res, list)
                self.assertEqual(len(res), 2)
                self.assertEqual(type(res[0]).__name__, "Image")
                note = res[1]
                self.assertIn("sh_abc12345", note)
                self.assertIn("1:[button] Save; 2:[entry] Search", note)
                self.assertIn("scale_x=0.8000, scale_y=0.7500", note)
                self.assertIn("DP-2", note)
                self.assertEqual(fake_nr.screenshot.call_args.kwargs.get("overlay"), "som")

                mcp_server.cul_screenshot(overlay="none", force_full=True)
                self.assertNotIn("overlay", fake_nr.screenshot.call_args.kwargs)
        finally:
            mcp_server._last_shot_dedup.update({"key": None, "streak": 0})
            if os.path.exists(p):
                os.unlink(p)

    def test_cul_screenshot_dedup_streak_force_full_and_overlay_change(self):
        import tempfile
        mcp_server._last_shot_dedup.update({"key": None, "streak": 0})
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            p = tf.name
        Path(p).write_bytes(b"pngbytes")
        try:
            counter = {"n": 0}

            def make_shot(_path, **kw):
                counter["n"] += 1
                ov = kw.get("overlay", "none")
                omap = ({"1": {"ref": "@s1:e1", "role": "button", "name": "OK"}}
                        if ov == "som" else {})
                return mock.Mock(
                    path=p, width=800, height=600, scale=1.0, scale_x=1.0, scale_y=1.0,
                    origin=(0.0, 0.0), screen="DP-1", shot_id=f"sh_{counter['n']}",
                    frame_hash="same_sha256", overlay_mode=ov, overlay_map=omap,
                )

            fake_nr = mock.Mock()
            fake_nr.screenshot.side_effect = make_shot
            with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
                r0 = mcp_server.cul_screenshot()
                self.assertIsInstance(r0, list)
                self.assertEqual(type(r0[0]).__name__, "Image")

                r1 = json.loads(mcp_server.cul_screenshot())
                self.assertTrue(r1["unchanged"])
                self.assertEqual(r1["streak"], 1)
                self.assertEqual(r1["shot_id"], "sh_2")

                r2 = json.loads(mcp_server.cul_screenshot())
                self.assertTrue(r2["unchanged"])
                self.assertEqual(r2["streak"], 2)
                self.assertEqual(r2["shot_id"], "sh_3")

                r3 = mcp_server.cul_screenshot()
                self.assertIsInstance(r3, list)
                self.assertEqual(type(r3[0]).__name__, "Image")
                self.assertIn("sh_4", r3[1])

                r4 = json.loads(mcp_server.cul_screenshot())
                self.assertTrue(r4["unchanged"])
                self.assertEqual(r4["streak"], 1)

                r5 = mcp_server.cul_screenshot(force_full=True)
                self.assertIsInstance(r5, list)
                self.assertEqual(type(r5[0]).__name__, "Image")

                r6 = mcp_server.cul_screenshot(overlay="som")
                self.assertIsInstance(r6, list)
                self.assertEqual(type(r6[0]).__name__, "Image")
                self.assertIn("1:[button] OK", r6[1])

                # Changing overlay_map under same overlay_mode and frame_hash bypasses dedup
                def make_changed_map(_path, **kw):
                    return mock.Mock(
                        path=p, width=800, height=600, scale=1.0, scale_x=1.0, scale_y=1.0,
                        origin=(0.0, 0.0), screen="DP-1", shot_id="sh_map2",
                        frame_hash="same_sha256", overlay_mode="som",
                        overlay_map={"1": {"ref": "@s1:e9", "role": "button", "name": "Cancel"}},
                    )

                fake_nr.screenshot.side_effect = make_changed_map
                r7 = mcp_server.cul_screenshot(overlay="som")
                self.assertIsInstance(r7, list)
                self.assertEqual(type(r7[0]).__name__, "Image")
                self.assertIn("Cancel", r7[1])
        finally:
            mcp_server._last_shot_dedup.update({"key": None, "streak": 0})
            if os.path.exists(p):
                os.unlink(p)

    def test_cul_click_at_shot_id_force_and_capture_after(self):
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            p = tf.name
        Path(p).write_bytes(b"afterpng")
        try:
            fake_nr = mock.Mock()
            fake_nr.screen_point.return_value = (210, 320)
            fake_nr.windows.return_value = [_FakeWindow("win:1", focused=True)]
            fake_nr._last_clean_shot = ("sh_pre", object(), object())
            fake_nr.after.return_value = "+ [button] Done\n[verdict: confirmed]"
            fake_nr.last_after_info = {"verdict": "confirmed"}
            fake_nr.last_point_warning = None
            fake_nr.screenshot.return_value = mock.Mock(path=p, shot_id="sh_post")

            with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
                res = mcp_server.cul_click_at(
                    105.0, 160.0, from_screenshot=False,
                    shot_id="sh_pre", force=True, capture_after=True,
                )
            fake_nr.screen_point.assert_called_with(105.0, 160.0, True, shot_id="sh_pre")
            fake_nr.click_at.assert_called_with(210, 320, button="left", count=1, force=True)
            fake_nr.after.assert_called_with(
                before_windows=fake_nr.windows.return_value,
                before_img=fake_nr._last_clean_shot[1],
            )
            self.assertIsInstance(res, list)
            self.assertEqual(type(res[0]).__name__, "Image")
            payload = json.loads(res[1])
            self.assertEqual(payload["verdict"], "confirmed")
            self.assertEqual(payload["after_shot_id"], "sh_post")
            self.assertIn("Done", payload["after"])

            # Fallback when after() rejects before_img and when after_shot fails
            fake_nr2 = mock.Mock()
            fake_nr2.screen_point.return_value = (10, 20)
            fake_nr2.windows.return_value = []
            fake_nr2._last_clean_shot = ("sh_pre", object(), object())
            fake_nr2.last_point_warning = None
            fake_nr2.last_after_info = {"verdict": "suspected_noop"}

            def legacy_after(before_windows=None):
                return "no change"

            fake_nr2.after.side_effect = legacy_after
            fake_nr2.screenshot.side_effect = RuntimeError("portal down")
            with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr2):
                out2 = json.loads(mcp_server.cul_click_at(10, 20, capture_after=True))
            fake_nr2.screen_point.assert_called_with(10, 20, True)
            fake_nr2.click_at.assert_called_with(10, 20, button="left", count=1)
            self.assertEqual(out2["after"], "no change")
            self.assertEqual(out2["verdict"], "suspected_noop")
            self.assertNotIn("after_shot_id", out2)
        finally:
            if os.path.exists(p):
                os.unlink(p)

    def test_pointer_tools_forward_shot_id_and_force_only_when_set(self):
        fake_nr = mock.Mock()
        fake_nr.screen_point.side_effect = lambda x, y, fs, **kw: (int(x), int(y))
        fake_nr.cursor.return_value = True
        fake_nr.move.return_value = True
        fake_nr.scroll.return_value = True
        fake_nr.drag.return_value = True

        with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
            mcp_server.cul_cursor(x=1, y=2, shot_id="sh_c")
            fake_nr.screen_point.assert_called_with(1, 2, True, shot_id="sh_c")

            mcp_server.cul_move(3, 4, shot_id="sh_m", force=True)
            fake_nr.screen_point.assert_called_with(3, 4, True, shot_id="sh_m")
            fake_nr.move.assert_called_with(3, 4, force=True)

            mcp_server.cul_scroll(5, x=6, y=7, from_screenshot=False, shot_id="sh_s", force=True)
            fake_nr.screen_point.assert_called_with(6, 7, True, shot_id="sh_s")
            fake_nr.scroll.assert_called_with(5, 0, at=(6, 7), force=True)

            mcp_server.cul_scroll(2, x=8, y=9)
            fake_nr.screen_point.assert_called_with(8, 9, True)
            fake_nr.scroll.assert_called_with(2, 0, at=(8, 9))

            mcp_server.cul_drag(1, 2, 3, 4, shot_id="sh_d", force=True)
            fake_nr.drag.assert_called_with(1, 2, 3, 4, button="left", steps=12, force=True)

            mcp_server.cul_drag(1, 2, 3, 4)
            fake_nr.drag.assert_called_with(1, 2, 3, 4, button="left", steps=12)

    def test_cul_batch_target_window_aborts_on_focus_drift(self):
        fake_nr = mock.Mock()
        fake_nr.type_text.return_value = True
        fake_nr.windows.side_effect = [
            [_FakeWindow("win:1", focused=True)],
            [_FakeWindow("win:2", focused=True)],
        ]
        with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
            res = json.loads(
                mcp_server.cul_batch(
                    steps=[
                        {"tool": "type", "args": {"text": "first"}},
                        {"tool": "key", "args": {"combo": "Return"}},
                        {"tool": "type", "args": {"text": "never1"}},
                        {"tool": "click_at", "args": {"x": 10, "y": 10}},
                    ],
                    after=False,
                    target_window="win:1",
                )
            )
        self.assertFalse(res["ok"])
        self.assertEqual(res["skipped"], 2)
        self.assertEqual(len(res["steps"]), 2)
        self.assertTrue(res["steps"][0]["ok"])
        self.assertEqual(res["steps"][1]["code"], "FOCUS_DRIFT")
        self.assertIn("win:1", res["steps"][1]["error"])
        self.assertIn("win:2", res["steps"][1]["error"])
        fake_nr.key.assert_not_called()

    def test_real_desktop_single_resolution_preserves_float_and_action_point(self):
        import contextlib
        from computer_use_linux.desktop import ComputerUseLinux
        from computer_use_linux.models import Screenshot, layout_fingerprint

        screens = [
            {"name": "HDMI-A-2", "x": 0, "y": 0, "w": 1080, "h": 1920},
            {"name": "DP-4", "x": 1080, "y": 336, "w": 1920, "h": 1080},
        ]
        clicks = []

        class _FakeDesk:
            def click_and_return(self, x, y, btn, count, back):
                clicks.append((x, y, btn, count))

            def pointer_pos(self):
                return None

        cul = ComputerUseLinux.__new__(ComputerUseLinux)
        cul.desktop = _FakeDesk()
        cul.screens = lambda: screens
        cul._lease = lambda: contextlib.nullcontext()
        cul._agent_cursor = lambda x, y: None
        shot = Screenshot(
            path="/tmp/e.png", width=1080, height=1920,
            scale=1.0, origin=(0.0, 0.0), shot_id="sh_real",
            layout_hash=layout_fingerprint(screens),
        )
        cul.get_screenshot = lambda sid=None: shot

        with mock.patch.object(mcp_server, "_get_desktop", return_value=cul):
            res = json.loads(mcp_server.cul_click_at(1079.6, 100.0, shot_id="sh_real"))
        self.assertTrue(res["ok"])
        self.assertEqual(clicks, [(1079.6, 100.0, "left", 1)])
        self.assertEqual(res["clicked"], [1079.6, 100])
        self.assertEqual(cul._last_action_point_shot, (1079.6, 100.0))
        self.assertEqual(cul._last_action_shot_id, "sh_real")

    def test_cul_screenshot_fmt_quality_bypass_dedup_and_save_path_resets(self):
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            p = tf.name
        Path(p).write_bytes(b"pngbytes")
        try:
            def make_shot(_path, fmt="png", quality=85, save_path=None, **kw):
                return mock.Mock(
                    path=save_path or p, width=800, height=600, scale=1.0,
                    scale_x=1.0, scale_y=1.0, origin=(0.0, 0.0), screen="DP-1",
                    shot_id=f"sh_{fmt}_{quality}", frame_hash="same_hash",
                    overlay_mode="none", overlay_map={},
                )

            fake_nr = mock.Mock()
            fake_nr.screenshot.side_effect = make_shot
            mcp_server._last_shot_dedup.update({"key": None, "streak": 0})
            with mock.patch.object(mcp_server, "_get_desktop", return_value=fake_nr):
                r1 = mcp_server.cul_screenshot(fmt="png")
                self.assertIsInstance(r1, list)
                r2 = mcp_server.cul_screenshot(fmt="jpeg", quality=85)
                self.assertIsInstance(r2, list)
                r3 = mcp_server.cul_screenshot(fmt="jpeg", quality=70)
                self.assertIsInstance(r3, list)
                r4 = json.loads(mcp_server.cul_screenshot(fmt="jpeg", quality=70))
                self.assertTrue(r4["unchanged"])
                # save_path must reset dedup state
                _ = json.loads(mcp_server.cul_screenshot(fmt="jpeg", quality=70, save_path=p))
                r5 = mcp_server.cul_screenshot(fmt="jpeg", quality=70)
                self.assertIsInstance(r5, list)
        finally:
            mcp_server._last_shot_dedup.update({"key": None, "streak": 0})
            if os.path.exists(p):
                os.unlink(p)


if __name__ == "__main__":
    unittest.main()
