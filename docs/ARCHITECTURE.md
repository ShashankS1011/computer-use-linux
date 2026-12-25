# Architecture

Computer Use Linux has one core with thin adapters around it. Every adapter calls the
`ComputerUseLinux` facade in `core/computer_use_linux/desktop.py`; none of them talks to the
operating system directly.

```mermaid
flowchart TD
    CLI["adapters/cli"] --> F
    MCP["adapters/mcp"] --> F
    HTTP["adapters/http"] --> F
    LOOP["adapters/cli/agent_loop.py"] -->|runs commands| CLI
    F["desktop.py: ComputerUseLinux"]
    F --> S["snapshot.py: refs and re-identification"]
    F --> O["overlay.py: som, grid, visual diff"]
    F --> L["lease.py: one writer for real input"]
    F --> P["platforms/: windows, input, screenshots, terminals"]
    F --> B["backends/: accessibility tree, own terminal sessions"]
    P --> T["terminals.py: terminals already open"]
    P --> PI["portal_input.py, kwin.py, input.py"]
```

## Layers

### Facade: `core/computer_use_linux/desktop.py`

`ComputerUseLinux` combines one `Desktop` (from `platforms/`) with the available `Backend` objects
(from `backends/`). It adds what is common to every system: resolving refs, translating screenshot
pixels to screen coordinates, `wait`, `after`, and caching reads within one action.
Backends load on first use, and one that fails to load does not stop the others.

### Platforms: `core/computer_use_linux/platforms/`

`base.py` defines the `Desktop` contract: windows, mouse, keyboard, screenshots and terminals.
`detect()` in `__init__.py` picks the implementation.

| Module | Role |
|---|---|
| `core/computer_use_linux/platforms/linux.py` | Linux; picks the most direct channel for the session |
| `core/computer_use_linux/platforms/x11.py` | X11 through python-xlib (EWMH, XTEST) |
| `core/computer_use_linux/platforms/wlroots.py` | Sway, i3, Hyprland, niri and labwc |
| `core/computer_use_linux/platforms/gnome_ext.py` | GNOME Shell extension over D-Bus |
| `core/computer_use_linux/platforms/windows.py` | Win32 through ctypes; `_wincon.py` reads consoles |
| `core/computer_use_linux/platforms/macos.py` | Quartz and Accessibility through ctypes |

### Backends: `core/computer_use_linux/backends/`

These implement the `Backend` interface from `core/computer_use_linux/base.py`.

| Module | Role |
|---|---|
| `core/computer_use_linux/backends/gui.py` | AT-SPI tree on Linux |
| `core/computer_use_linux/backends/uia.py` | UI Automation tree on Windows |
| `core/computer_use_linux/backends/ax.py` | Accessibility tree on macOS |
| `core/computer_use_linux/backends/tui.py` | Terminal sessions created by Computer Use Linux (tmux or PTY) |

`backends/tui.py` manages sessions the agent created. `terminals.py` reaches terminals the user
already had open.

### Shared core modules

| Module | Role |
|---|---|
| `core/computer_use_linux/models.py` | Data types shared by all layers, and coordinate errors |
| `core/computer_use_linux/snapshot.py` | `@snapshot:eN` refs, strict re-identification, cached tree search |
| `core/computer_use_linux/overlay.py` | Set-of-Mark and grid overlays, visual diff |
| `core/computer_use_linux/lease.py` | Machine-wide lease so agents do not interleave input |
| `core/computer_use_linux/agent.py` | Agent identity (`--agent`, `CUL_AGENT`) |
| `core/computer_use_linux/portal_input.py` | Wayland RemoteDesktop/ScreenCast daemon |
| `core/computer_use_linux/kwin.py` | KDE window management through KWin scripts |
| `core/computer_use_linux/input.py` | Fallback to `wtype`, `ydotool`, `dotool` or `xdotool` |
| `core/computer_use_linux/background_input.py` | Routes `delivery="background"` to `virtual_pen.py`, `devtools.py`, `hyprland_bg.py` or AT-SPI |
| `core/computer_use_linux/terminals.py` | Konsole, tmux, kitty, wezterm and GNU screen |
| `core/computer_use_linux/launch.py` | Starts apps with accessibility enabled |
| `core/computer_use_linux/agent_cursor.py` | Visible agent cursor; drawn by `xcursor.py`, `wincursor.py` or `maccursor.py` |

### Adapters: `adapters/`

| Module | Role |
|---|---|
| `adapters/cli/computer_use_linux_cli.py` | `computer-use-linux` / `cul`, with an optional background service |
| `adapters/cli/agent_loop.py` | Text protocol for models without tool calling |
| `adapters/mcp/server.py` | MCP server over stdio |
| `adapters/http/server.py` | HTTP server, standard library only |
| `adapters/skill/computer-use-linux.md` | Instructions for agents that use the CLI |

## Example: `cul click @s7k2m:e4`

1. The CLI parses the command and calls the facade.
2. `snapshot.py` finds the element again by identity in the live tree. If it cannot prove a match, it raises `STALE_REF` or `AMBIGUOUS_TARGET` and nothing is pressed.
3. The GUI backend runs the element's accessible action, so the user's mouse does not move.

A coordinate click (`cul click X Y`) skips the tree. The facade checks the point, takes the input
lease, and the `Desktop` sends a real mouse event.

## Headless tests

Tests under `tests/` are plain scripts. CI runs them with `DISPLAY`, `WAYLAND_DISPLAY` and
`DBUS_SESSION_BUS_ADDRESS` unset, so they need no desktop. They replace a layer at its boundary:

| Technique | Example |
|---|---|
| Fake `Backend` and desktop objects behind the real facade | `tests/test_snapshot.py` |
| A facade made with `ComputerUseLinux.__new__`, with only the needed attributes set | `tests/test_desktop_scope.py` |
| Fake `swaymsg` / `hyprctl` programs that print sample IPC JSON | `tests/test_wlroots_fake.py` |
| System libraries replaced with `unittest.mock` | `tests/test_macos_logic.py` |
| A fake frame grabber behind the portal protocol | `tests/test_frame.py` |
| Adapter helpers tested with fake window objects | `tests/test_mcp_server.py` |

Tests that inject real input run only in isolated sandboxes, started by `tests/run_all.sh`.

## Where to put a change

- Support for a compositor or OS feature: `platforms/`.
- Reading or pressing elements: `backends/`.
- Behavior every system should share: `desktop.py`, or a shared core module.
- Arguments, tool schemas and protocol details: `adapters/`.

Keep imports in `core/computer_use_linux/__init__.py` lazy, so helper processes such as the
cursor daemon start without loading the whole core.
