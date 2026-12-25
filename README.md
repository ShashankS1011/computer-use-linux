<!-- mcp-name: io.github.omerdeb/computer-use-linux -->
<div align="center">
  <a href="https://computeruselinux.vercel.app">
    <img src="./site/assets/logo.png" alt="Computer Use Linux" width="124">
  </a>

  <p align="center"><strong>Your agents, on your real desktop.</strong><br>Give AI agents access to native windows, accessibility trees, open terminals, and parallel cursors. Built on Linux first (KDE, GNOME, Wayland, X11); the same commands run on Windows and macOS.</p>

  <p align="center"><strong><a href="#install">Install</a></strong> · <strong><a href="#how-it-compares">Comparison</a></strong> · <strong><a href="docs/HARNESSES.md">Harness Matrix</a></strong> · <strong><a href="SECURITY.md">Security</a></strong> · <strong><a href="https://github.com/omerdeb/computer-use-linux/releases/latest">Releases</a></strong> · <strong><a href="https://computeruselinux.vercel.app">Website</a></strong> · <a href="./README.tr.md">Türkçe</a></p>

  <p align="center">
    <a href="https://github.com/omerdeb/computer-use-linux/stargazers"><img src="https://img.shields.io/github/stars/omerdeb/computer-use-linux?style=flat-square&color=f2922b" alt="GitHub stars"></a>
    <a href="https://github.com/omerdeb/computer-use-linux/releases/latest"><img src="https://img.shields.io/github/v/release/omerdeb/computer-use-linux?style=flat-square&color=38bdf8" alt="GitHub release"></a>
    <a href="https://github.com/omerdeb/computer-use-linux/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/omerdeb/computer-use-linux/ci.yml?branch=master&style=flat-square&label=tests" alt="Tests"></a>
    <a href="#platform-support"><img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-0c0f14?style=flat-square" alt="Platform: Linux | Windows | macOS"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-8f8a7f?style=flat-square" alt="License: MIT"></a>
  </p>
</div>

## Choose your path

<div align="center">
  <table width="100%">
    <tr>
      <td colspan="3" align="center" valign="top">
        <a href="#desktop-control">
          <img src="./docs/assets/card-desktop-wide.webp" alt="Desktop Control: AT-SPI, UIA, and AX trees first with 3 ms identity-proof refs and 0.1 s PipeWire frames" width="100%">
        </a>
      </td>
    </tr>
    <tr>
      <td align="center" valign="top" width="33.33%">
        <a href="#open-terminals">
          <img src="./docs/assets/card-terminals.webp" alt="Open Terminals: read and drive Konsole, tmux, kitty, wezterm, iTerm2, and Windows consoles" width="100%">
        </a>
      </td>
      <td align="center" valign="top" width="33.33%">
        <a href="#parallel-agents">
          <img src="./docs/assets/card-parallel.webp" alt="Parallel Agents: isolated daemons, colored click-through cursors, and serialized input lease" width="100%">
        </a>
      </td>
      <td align="center" valign="top" width="33.33%">
        <a href="#connect-your-agent">
          <img src="./docs/assets/card-interfaces.webp" alt="CLI, MCP, HTTP, and Python interfaces for any coding agent or local model" width="100%">
        </a>
      </td>
    </tr>
  </table>
</div>

- **Install:** [Set up `computer-use-linux` on Linux, Windows, or macOS](#install).
- **Desktop control:** [Inspect accessibility trees, batch UI steps, and grab 0.1 s frames](#desktop-control).
- **Open terminals:** [Read and send input to live Konsole, tmux, kitty, or SSH sessions](#open-terminals).
- **Parallel agents & connectors:** [Run concurrent agents with `--agent`](#parallel-agents) or [connect via CLI, MCP, or HTTP](#connect-your-agent).

Keep using your shell for everything a shell can do. Use `cul` where a shell stops: signed-in browsers, visual checks on apps you are building, GUI apps without APIs, and live terminal sessions already open on your desktop.

---

## Install

**Linux**

```bash
git clone https://github.com/omerdeb/computer-use-linux
cd computer-use-linux
./install.sh                    # installs wrappers under ~/bin (plus cul alias) and checks packages
computer-use-linux setup        # enables accessibility; check "Allow restoring…" → Share in the Wayland prompt
computer-use-linux caps         # verifies active backends and permissions
```

If you install with `pipx`, keep system packages visible so `python3-dbus` and `python3-gi` stay accessible: `pipx install --system-site-packages .`

**Windows (PowerShell, Python 3.9+)**

```powershell
git clone https://github.com/omerdeb/computer-use-linux
cd computer-use-linux
py -m pip install .[all]        # installs comtypes (UI Automation), pillow, and mcp
computer-use-linux caps
```

**macOS (Python 3.9+)**

```bash
git clone https://github.com/omerdeb/computer-use-linux
cd computer-use-linux
python3 -m pip install '.[all]'
computer-use-linux setup        # triggers Accessibility and Screen Recording prompts once
computer-use-linux caps
```

**Your first result:** run `cul observe` to list open windows, read an interactive UI tree with `cul tree --window win:{…} -i`, and press a button by snapshot ref (`cul click @s…:eN`) without moving your physical mouse. For Tab completion, see [shell completions](docs/SHELL_COMPLETIONS.md).

**[System dependencies](docs/DEPENDENCIES.md)** | **[Harness matrix](docs/HARNESSES.md)** | **[MCP tools](docs/MCP_TOOLS.md)** | **[Agent skill](adapters/skill/computer-use-linux.md)**

---

## Desktop control

Structure comes first (AT-SPI on Linux, UI Automation on Windows, AX on macOS), and pixels step in when an app exposes no tree (games, custom canvases). Screenshots pull frames from a continuous PipeWire stream in ~0.1 s, defaulting to the active window's monitor (`--window win:{…}`, `--region X Y W H`, or `--screen DP-4 | all`), and `cul click X Y --from-shot` maps image coordinates directly back to the screen.

```console
$ cul tree --window win:{…} -i
# snapshot @s7k2m9qx — Calculator
[frame] Calculator
  [button] 7  <click>  ref=@s7k2m9qx:e4
  [button] Clear  <click>  ref=@s7k2m9qx:e11

$ cul do 'click-text "New"' 'fill @s…:e9 "report.txt" --enter' 'wait --element Saved' --after
[1] ✓ click-text "New"
[2] ✓ fill @s…:e9 "report.txt" --enter
[3] ✓ wait --element Saved
# after @s7q… — Document
+ [button] Close  ref=@s7q…:e4
```

Every `tree` read writes a snapshot where each actionable element gets an identity-proof ref (`@sid:eN`) backed by window process, title, role, stable name, and named ancestors rather than coordinates. Before clicking, `cul` verifies that proof against the live tree — returning `STALE_REF`, `AMBIGUOUS_TARGET`, or `TIMEOUT` (`CUL_WAIT`, 5 s default) instead of pressing the wrong control. Dense apps can be scoped to a subtree with `tree --root @s…:e3 -i`, and Electron/Chromium apps get `--force-renderer-accessibility` automatically via `cul launch <program>`.

To cut round trips, `do` chains actions in one call and `--after` prints only what changed (`+`/`-`/`~`), exposed in MCP as `cul_batch` and in HTTP as `POST /batch`. On Linux, a warm background service auto-reloads on code changes and exits after 10 min idle (`cul service status|stop`, `CUL_SERVICE=0` to disable), while the ref fast path checks only the target node and its ancestors (~3 ms vs 18 ms full walk; `CUL_STRICT=1` forces full checks). Profile per-step timings with `CUL_TRACE=1` and `cul bench`.

### See it in action

`cul` drives KCalc by element name while three concurrent agents (`a1`, `a2`, `a3`) click buttons simultaneously with distinct colored cursors — leaving your own mouse untouched.

![Real KDE Plasma screenshot showing terminal commands and three parallel agent cursors clicking buttons on KCalc](./docs/assets/demo-real.webp)

---

## Open terminals

Alongside GUI windows, `cul` reads live terminal screens and sends keystrokes into sessions already running on your desktop — another CLI agent, an `ssh` host, or a running build — or manages its own persistent `tmux`/PTY scratch sessions.

```console
$ cul observe                                   # lists windows (win:{…}) and open terminals
$ cul terms                                     # konsole:7891:1  claude | konsole:29769:1  ssh
$ cul term-read konsole:29769:1                 # read the visible screen without switching focus
$ cul term-send konsole:7891:1 "pytest" --enter # send text or keys (C-c, Up, Tab)
$ cul run "pytest -q" --session build           # isolated scratch session (screen, keys, cleanup)
```

Supported live terminals include Konsole (D-Bus), `tmux`, `kitty`, `wezterm`, `screen`, `Terminal.app`, `iTerm2`, and Windows consoles (`AttachConsole`).

---

## Parallel agents

```console
$ cul --agent research screenshot
$ cul --agent writer type "Hello world — ğüşıöç" --window win:{a41f…}
```

Passing `--agent NAME` (or `CUL_AGENT=NAME`) gives each worker its own background service, its own `--from-shot` state, and its own visible click-through cursor — so one agent blocking in `wait` or `do` does not stall another (4.75 s shared vs 0.2 s isolated). Mouse and keyboard dispatch serializes through a machine-wide input lease held only during event delivery; `type` and `key --window` raise the window and send input inside a single lease so another agent cannot steal focus mid-sequence.

By default, the visible cursor glides to targets in ~300 ms before clicking (`CUL_CURSOR_MS`, e.g. `60` for fast mode) as a glowing rounded dart that banks into curves and emits a non-blocking arrival click orb (`CUL_CURSOR_ORB=0` to disable); switch styles anytime with `CUL_CURSOR_THEME=dart|bibata|arrow|tint|1` (supporting [Material Bibata](https://github.com/SakibShahariar/material-bibata-cursor) color themes per `--agent`).

---

## Connect your agent

| Agent / Harness | Connection |
|---|---|
| Any shell-capable agent (Claude Code, Codex, Aider, opencode) | Add `computer-use-linux skill` output to your system instructions |
| MCP client (Claude Code, Claude Desktop, Cursor) | `claude mcp add computer-use-linux -- ~/bin/computer-use-linux-mcp` — 36 tools with `ToolAnnotations` (`cul_batch`, `cul_move`, `cul_tree_page`, `cul_window_move`, `cul_window_resize`; legacy `computer_use_linux_click*` aliases) + live resources (`cul://windows`, `cul://terminals`, `cul://tree/{ref}`); screenshots return as images |
| Claude Code plugin | Register [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) to bundle the skill and MCP server together |
| Remote agent over HTTP / HTTPS | `CUL_TOKEN=… computer-use-linux-http --port 8788`, or install as a user service via `deploy/install-service.sh` |
| Local model without tool calling | `computer-use-linux-agent --model-cmd "ollama run qwen2.5" --goal "…"` |

<details>
<summary>Remote access over SSH tunnel or HTTPS</summary>

`deploy/install-service.sh` installs the zero-dependency HTTP adapter as a systemd user service tied to your graphical session, storing a `0600` token in `~/.config/computer-use-linux/http.token` so it never appears on the command line. It binds to `127.0.0.1` by default; connect remotely over an SSH tunnel or enable TLS:

```bash
deploy/install-service.sh                         # 127.0.0.1:8788 on this machine
ssh -N -L 8788:127.0.0.1:8788 user@desktop        # on the remote machine
deploy/install-service.sh --host 0.0.0.0 --tls-cert cert.pem --tls-key key.pem   # direct HTTPS
deploy/install-service.sh --uninstall
```

Non-loopback bindings require a token of at least 24 characters (compared in constant time), payloads above 4 MB return `400`, browser `Origin`/cross-site requests are rejected, and tokenless local mode enforces a local `Host` header against DNS rebinding. See the [HTTP API reference](docs/HTTP_API.md) for all endpoints.

</details>

---

## How it compares

| Capability | **Computer Use Linux** | Anthropic Computer Use (Docker) | PyAutoGUI / `xdotool` | Playwright MCP |
| :--- | :---: | :---: | :---: | :---: |
| Real local desktop (vs isolated container) | ✅ Native | ❌ Container only | ✅ Native | ❌ Browser only |
| Accessibility tree refs (`@sid:eN`, 3 ms) | ✅ AT-SPI / UIA / AX | ❌ Pixels only | ❌ Pixels / coords only | ⚠️ DOM only |
| Screenshot speed | ✅ ~0.1 s (PipeWire stream) | ⚠️ ~1–2 s | ⚠️ Tool-dependent | ⚠️ Page capture |
| Live open terminal control (`tmux`, Konsole, kitty) | ✅ Built-in | ❌ Separate shell | ❌ Manual typing | ❌ None |
| Parallel agents + isolated cursors / input lease | ✅ Built-in (`--agent`) | ❌ Single session | ❌ Collides on mouse | ⚠️ Separate tabs |
| Wayland support (KDE, GNOME, Sway, Hyprland, niri) | ✅ Portal / ext / IPC | ❌ X11 (`Xvfb`) only | ⚠️ X11-focused | N/A |
| Interfaces | MCP · CLI · HTTP · Python | Reference API loop | Python / CLI | MCP |

---

## Platform support

| Capability | Linux | Windows | macOS |
|---|---|---|---|
| **Windows** (list, focus, minimize, close) | KWin · GNOME ext · hyprctl · swaymsg · i3 · niri · labwc · EWMH | `EnumWindows` | `CGWindowList` + AX |
| **Mouse** (click, right/double, scroll, drag) | XTEST · `RemoteDesktop` portal · `/dev/uinput` pen · Sway IPC | `SendInput` | `CGEvent` |
| **Keyboard** (shortcuts, Unicode text) | XTEST · portal + clipboard · `wtype` | `SendInput` (Unicode) | `CGEvent` (Unicode) |
| **UI tree** (click/read without moving mouse) | AT-SPI | UI Automation | Accessibility (AX) |
| **Electron / Chromium accessibility** | `cul launch` (`--force-renderer-accessibility`) | flag | flag |
| **Open terminals** | Konsole D-Bus, `tmux`, `kitty`, `wezterm`, `screen` | `AttachConsole` | `Terminal.app`, `iTerm2`, `tmux` |
| **Scratch terminal** | `tmux` / PTY | `cmd.exe` | `tmux` / PTY |
| **Visible agent cursor** | X11/XWayland overlay · glowing dart, Bibata, or arrow | Layered `WS_EX_TRANSPARENT` | `NSWindow` |
| **Screenshots** | PipeWire stream (~0.1 s) · `spectacle` · `grim` · Xlib | GDI | `screencapture` |

<details>
<summary>Known boundaries and test coverage</summary>

- **Linux:** Verified on real KDE Plasma 6 Wayland, X11 (`Xvfb`), real headless Sway 1.10, real headless GNOME Shell 48, and mock IPC for Hyprland, `i3`, `niri`, and `labwc`. On GNOME, `computer-use-linux setup-gnome` installs the bundled Shell extension for native window control and virtual-pen background input (falls back to AT-SPI when absent).
- **Windows:** Verified under Wine 10 (Notepad and `cmd.exe`), not yet tested on physical Windows 10/11 hardware; Wine's UIA does not walk control trees, so name-based clicking was not exercised there. Elevated windows require an elevated Computer Use Linux process (UIPI).
- **macOS:** Implemented and logic-tested against mock Quartz (`tests/test_macos_logic.py`), not yet verified on physical macOS hardware (preview release).
- **Electron & terminals:** Electron/Chromium apps must be started with `cul launch <program>` (a running single-instance app ignores the flag until restarted). Firefox-based browsers publish their tree by default. Konsole D-Bus exposes only the visible screen; use `tmux` for scrollback.
- **v0.7 paths & cursor:** Persistent KWin watcher, single-command portal click + restore, and daemon-side frame cropping were tested with a fake daemon (`CUL_KWIN_WATCH=0` disables the watcher; background service defaults to off on Windows/macOS unless `CUL_SERVICE=1`). On Linux, the visible cursor window requires X11/XWayland (clicking still works on pure Wayland without XWayland).

</details>

---

## Architecture & tests

| Path | Role |
|---|---|
| [`core/computer_use_linux/desktop.py`](core/computer_use_linux/desktop.py) | Single facade entry point (`ComputerUseLinux`): scoping, `--after`, `wait`, `click_text` |
| [`core/computer_use_linux/snapshot.py`](core/computer_use_linux/snapshot.py) | Identity-proof `@sid:eN` snapshot refs, fast path + strict re-verification, UI diffs |
| [`core/computer_use_linux/lease.py`](core/computer_use_linux/lease.py) | Machine-wide single-writer mouse/keyboard input lease |
| [`core/computer_use_linux/platforms/`](core/computer_use_linux/platforms) | OS contract (`base.py`): Linux (KWin, GNOME ext, wlroots, X11), Windows, macOS |
| [`core/computer_use_linux/backends/`](core/computer_use_linux/backends) | UI tree & terminal drivers: AT-SPI (`gui.py`), UIA (`uia.py`), AX (`ax.py`), `tmux`/PTY (`tui.py`) |
| [`core/computer_use_linux/portal_input.py`](core/computer_use_linux/portal_input.py) | Rootless Wayland `RemoteDesktop` + `ScreenCast` / PipeWire daemon |
| [`core/computer_use_linux/kwin.py`](core/computer_use_linux/kwin.py) | KWin window scripting, cursor queries, and persistent watcher |
| [`core/computer_use_linux/terminals.py`](core/computer_use_linux/terminals.py) | Live desktop terminal drivers (Konsole, `tmux`, `kitty`, `wezterm`, `screen`) |
| [`core/computer_use_linux/agent_cursor.py`](core/computer_use_linux/agent_cursor.py) | Cross-OS click-through cursor daemon + `xcursor.py`, `wincursor.py`, `maccursor.py` |
| [`adapters/`](adapters) | CLI (+ warm daemon), MCP (`stdio`), zero-dependency HTTP server, agent loop, skill |
| [`gnome-shell-extension/`](gnome-shell-extension) | Bundled GNOME Shell extension (`computer-use-linux@omerdeb`) |
| [`tests/`](tests) | Isolated desktop sandboxes, unit tests, and latency benchmarks |

```bash
tests/run_all.sh
```

Input-injection suites run inside isolated sandboxes (`tests/sandbox.sh` with separate D-Bus, virtual KWin, portal, and PipeWire; `Xvfb`; headless Sway; headless GNOME; and Wine 10 with real Windows Python) so your real desktop and mouse stay untouched. Additional suites cover snapshot drift and concurrency (`tests/test_snapshot.py`), real GTK AT-SPI fast paths (`tests/test_atspi_fast.py`), real Electron (`CUL_ELECTRON=/path/to/electron`), fake Quartz (`tests/test_macos_logic.py`), and latency budgets (`tests/test_speed.py`).

---

## Resources & contributing

- **Docs:** [Website](https://computeruselinux.vercel.app/) · [System dependencies](docs/DEPENDENCIES.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Harness matrix](docs/HARNESSES.md) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Türkçe README](README.tr.md)
- **Contributing:** Read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), visit the [Start Contributing discussion](https://github.com/omerdeb/computer-use-linux/discussions/93), or browse [`good first issue`](https://github.com/omerdeb/computer-use-linux/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) and [`help wanted`](https://github.com/omerdeb/computer-use-linux/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22). Contributions are welcome — no star is required to open an issue or PR (starring is always appreciated!).
- **Security:** Report vulnerabilities privately per [SECURITY.md](SECURITY.md).
- **Third-party notices:** See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — input lease and snapshot ref ideas were adapted from [`vercel-labs/agent-desktop`](https://github.com/vercel-labs/agent-desktop) (Apache-2.0), and additional compositor, terminal, AT-SPI hardening, and background-input drivers were adapted from [`agent-sh/computer-use-linux`](https://github.com/agent-sh/computer-use-linux) (MIT).
- **More by omerdeb:** [Zen Browser Lite](https://github.com/omerdeb/zen-browser-lite) ([site](https://zenbrowserlite.vercel.app)) · [NexGuard](https://github.com/omerdeb/nexguard) ([site](https://nexguard.duckdns.org)) · [MAD68 HE Studio](https://github.com/omerdeb/mad68-linux) · [Colab LLM Launcher](https://github.com/omerdeb/colab-llm-launcher) · [YouTube](https://www.youtube.com/@omerdeb)
- **License:** [MIT](LICENSE) · Maintained by [omerdeb](https://github.com/omerdeb)

### Contributors

Most `good first issue`s run 100% headless (no desktop session needed) and take under 5 minutes — [start here](https://github.com/omerdeb/computer-use-linux/discussions/93).

<a href="https://github.com/omerdeb/computer-use-linux/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=omerdeb/computer-use-linux" alt="Contributors to computer-use-linux" />
</a>
