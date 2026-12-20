import sys
import contextlib
import io
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "adapters" / "cli"))

import computer_use_linux_cli as cli


class TestCliParser(unittest.TestCase):
    def test_build_parser_basic_commands(self):
        p = cli.build_parser()
        a1 = p.parse_args(["--json", "windows"])
        self.assertTrue(a1.json)
        self.assertEqual(a1.cmd, "windows")

        a2 = p.parse_args(["window", "win:abc", "activate"])
        self.assertEqual((a2.ref, a2.action), ("win:abc", "activate"))

        a3 = p.parse_args(["click", "10", "20", "--right", "--double"])
        self.assertTrue(a3.right and a3.double)
        self.assertEqual(a3.target, ["10", "20"])

    def test_norm_argv_and_protect_dash_text(self):
        self.assertEqual(cli._norm_argv(["windows", "--json"]), ["--json", "windows"])
        self.assertEqual(cli._norm_argv(["launch", "app", "--json"]), ["launch", "app", "--json"])

        p = cli.build_parser()
        protected = cli._protect_dash_text(p, ["term-send", "t:1", "-ls", "--key", "Enter"])
        self.assertEqual(protected, ["term-send", "--key", "Enter", "--", "t:1", "-ls"])

        plain = ["term-send", "t:1", "pwd"]
        self.assertEqual(cli._protect_dash_text(p, plain), plain)
        with_sep = ["type", "--", "-rf"]
        self.assertEqual(cli._protect_dash_text(p, with_sep), with_sep)


    def test_version_flag_outputs_package_version(self):
        from computer_use_linux import __version__
        p = cli.build_parser()
        for flag in ("-V", "--version"):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                with self.assertRaises(SystemExit) as cm:
                    p.parse_args([flag])
            self.assertEqual(cm.exception.code, 0)
            self.assertEqual(buf.getvalue().strip(), f"computer-use-linux {__version__}")
    def test_drag_button_and_steps_options(self):
        p = cli.build_parser()
        a_def = p.parse_args(["drag", "1", "2", "3", "4"])
        self.assertEqual((a_def.button, a_def.right, a_def.middle, a_def.steps), (None, False, False, 12))

        a_custom = p.parse_args(["drag", "1", "2", "3", "4", "--right", "--steps", "20"])
        self.assertTrue(a_custom.right)
        self.assertEqual(a_custom.steps, 20)

        a_btn = p.parse_args(["drag", "1", "2", "3", "4", "--button", "middle", "--steps", "5"])
        self.assertEqual((a_btn.button, a_btn.steps), ("middle", 5))


    def test_move_accepts_float_and_from_shot_and_outputs_resolved_coords(self):
        import contextlib, io, json
        p = getattr(cli, "build" + "_parser")()
        args = p.parse_args(["move", "12.5", "34.25", "--from-shot"])
        self.assertEqual((args.x, args.y, args.from_shot), (12.5, 34.25, True))
        self.assertFalse(p.parse_args(["move", "10", "20"]).from_shot)
        class FakeNr:
            def __init__(self): self.moved = None
            def screen_point(self, x, y, fs): return (int(x * 2), int(y * 2)) if fs else (int(x), int(y))
            def move(self, x, y): self.moved = (x, y); return True
        nr = FakeNr(); args.json = True; buf = io.StringIO()
        with contextlib.redirect_stdout(buf): cli.cmd_move(nr, args)
        self.assertEqual(nr.moved, (25, 68))
        self.assertEqual(json.loads(buf.getvalue()), {"ok": True, "x": 25, "y": 68})

    def test_screenshot_overlay_option_forwarding_and_text_legend(self):
        import json
        p = cli.build_parser()
        a_def = p.parse_args(["screenshot"])
        self.assertEqual(a_def.overlay, "none")
        a_som = p.parse_args(["screenshot", "--overlay", "som"])
        self.assertEqual(a_som.overlay, "som")
        a_grid = p.parse_args(["screenshot", "--overlay", "grid"])
        self.assertEqual(a_grid.overlay, "grid")

        class FakeShot:
            path = "/tmp/fake.png"
            width = 1000
            height = 600
            scale = 1.0
            origin = (0, 0)
            screen = ""
            shot_id = "sh_cli12345"
            overlay_map = {
                "1": {"ref": "@s1:e1", "role": "button", "name": "Save"},
                "2": {"ref": "@s1:e2", "role": "entry", "name": "Search"},
            }

            def to_dict(self):
                return {"path": self.path, "shot_id": self.shot_id, "overlay_map": self.overlay_map}

        class FakeNr:
            def __init__(self):
                self.kwargs = None

            def screenshot(self, path, **kw):
                self.kwargs = kw
                return FakeShot()

            def screens(self):
                return []

        nr = FakeNr()
        a_som.json = False
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cli.cmd_screenshot(nr, a_som)
        self.assertEqual(nr.kwargs.get("overlay"), "som")
        out = buf.getvalue()
        self.assertIn("shot_id: sh_cli12345", out)
        self.assertIn("1:[button] Save; 2:[entry] Search", out)

        nr2 = FakeNr()
        a_def.json = True
        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            cli.cmd_screenshot(nr2, a_def)
        self.assertNotIn("overlay", nr2.kwargs)
        self.assertEqual(json.loads(buf2.getvalue())["shot_id"], "sh_cli12345")

    def test_shot_id_and_force_flags_and_forwarding_guards(self):
        p = cli.build_parser()
        a_click = p.parse_args(["click", "10", "20", "--shot-id", "sh_1", "--force"])
        self.assertEqual((a_click.shot_id, a_click.force), ("sh_1", True))
        a_click_def = p.parse_args(["click", "10", "20"])
        self.assertEqual((a_click_def.shot_id, a_click_def.force), (None, False))

        a_move = p.parse_args(["move", "1", "2", "--shot-id", "sh_2", "--force"])
        self.assertEqual((a_move.shot_id, a_move.force), ("sh_2", True))
        a_scroll = p.parse_args(["scroll", "3", "--at", "4", "5", "--shot-id", "sh_3", "--force"])
        self.assertEqual((a_scroll.shot_id, a_scroll.force), ("sh_3", True))
        a_drag = p.parse_args(["drag", "1", "2", "3", "4", "--shot-id", "sh_4", "--force"])
        self.assertEqual((a_drag.shot_id, a_drag.force), ("sh_4", True))
        a_cur = p.parse_args(["cursor", "7", "8", "--shot-id", "sh_5"])
        self.assertEqual(a_cur.shot_id, "sh_5")

        class FakeNr:
            def __init__(self):
                self.calls = []

            def screen_point(self, x, y, fs, **kw):
                self.calls.append(("sp", x, y, fs, kw))
                return (round(x), round(y))

            def click_at(self, x, y, **kw):
                self.calls.append(("click_at", x, y, kw))

            def move(self, x, y, **kw):
                self.calls.append(("move", x, y, kw))

            def scroll(self, steps, horiz, **kw):
                self.calls.append(("scroll", steps, horiz, kw))

            def drag(self, x1, y1, x2, y2, **kw):
                self.calls.append(("drag", x1, y1, x2, y2, kw))

            def pointer_available(self):
                return (True, "ok")

            def cursor_move(self, x, y, **kw):
                self.calls.append(("cursor_move", x, y))

        nr = FakeNr()
        for a in (a_click, a_move, a_scroll, a_drag, a_cur):
            a.json = True
        with contextlib.redirect_stdout(io.StringIO()):
            cli.cmd_click(nr, a_click)
            cli.cmd_move(nr, a_move)
            cli.cmd_scroll(nr, a_scroll)
            cli.cmd_drag(nr, a_drag)
            cli.cmd_cursor(nr, a_cur)
        self.assertIn(("sp", 10.0, 20.0, True, {"shot_id": "sh_1"}), nr.calls)
        self.assertIn(("click_at", 10, 20, {"button": "left", "count": 1, "restore_pointer": True, "force": True}), nr.calls)
        self.assertIn(("move", 1, 2, {"force": True}), nr.calls)
        self.assertIn(("scroll", 3, 0, {"at": (4, 5), "force": True}), nr.calls)
        self.assertIn(("drag", 1, 2, 3, 4, {"button": "left", "steps": 12, "force": True}), nr.calls)
        self.assertIn(("sp", 7.0, 8.0, True, {"shot_id": "sh_5"}), nr.calls)

        nr_plain = FakeNr()
        a_click_def.json = True
        with contextlib.redirect_stdout(io.StringIO()):
            cli.cmd_click(nr_plain, a_click_def)
        self.assertIn(("sp", 10.0, 20.0, False, {}), nr_plain.calls)
        self.assertIn(("click_at", 10, 20, {"button": "left", "count": 1, "restore_pointer": True}), nr_plain.calls)

    def test_with_after_passes_before_img_and_outputs_verdict_json(self):
        import json
        sentinel_img = object()

        class FakeNr:
            _last_clean_shot = ("sh_1", sentinel_img, object())
            last_after_info = {"verdict": "confirmed"}

            def __init__(self):
                self.after_kw = None

            def windows(self):
                return ["w1"]

            def after(self, before_windows=None, before_img=None):
                self.after_kw = (before_windows, before_img)
                return "+ [button] OK"

        class Args:
            json = True

            @staticmethod
            def fn(_nr, _a):
                print('{"ok":true}')

        nr = FakeNr()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cli._with_after(nr, Args)
        self.assertEqual(nr.after_kw, (["w1"], sentinel_img))
        data = json.loads(buf.getvalue())
        self.assertEqual(data["after"], "+ [button] OK")
        self.assertEqual(data["verdict"], "confirmed")

        class LegacyNr:
            _last_clean_shot = ("sh_1", sentinel_img, object())
            last_after_info = {"verdict": "unverifiable"}

            def windows(self):
                return []

            def after(self, before_windows=None):
                return "legacy diff"

        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            cli._with_after(LegacyNr(), Args)
        data2 = json.loads(buf2.getvalue())
        self.assertEqual(data2["after"], "legacy diff")
        self.assertEqual(data2["verdict"], "unverifiable")

    def test_cli_real_desktop_single_resolution_preserves_float_and_focus_point(self):
        import contextlib, json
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
            scale=1.0, origin=(0.0, 0.0), shot_id="sh_cli_real",
            layout_hash=layout_fingerprint(screens),
        )
        cul.get_screenshot = lambda sid=None: shot

        args = cli.build_parser().parse_args(["--json", "click", "1079.6", "100.0", "--from-shot", "--shot-id", "sh_cli_real"])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cli.cmd_click(cul, args)
        out = json.loads(buf.getvalue())
        self.assertEqual(clicks, [(1079.6, 100.0, "left", 1)])
        self.assertEqual((out["x"], out["y"]), (1079.6, 100))
        self.assertEqual(cul._last_action_point_shot, (1079.6, 100.0))
        self.assertEqual(cul._last_action_shot_id, "sh_cli_real")


if __name__ == "__main__":
    unittest.main()
