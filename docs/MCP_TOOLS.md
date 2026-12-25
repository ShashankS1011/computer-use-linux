# MCP Tools Reference

Tools and resources exposed by [`adapters/mcp/server.py`](../adapters/mcp/server.py)
(`computer-use-linux-mcp`, stdio transport). For client setup, see [HARNESSES.md](HARNESSES.md).

- Parameters written as `name=value` are optional and show their default.
- Dict and list results are sent as compact JSON text.
- **R** marks tools annotated read-only, **I** the non-destructive cursor indicator, and **M** tools that can change state.
- Refs (`win:{...}`, `@snapshot:eN`, `konsole:...`) are opaque: pass them back unchanged.

## Observation

| Tool | | Parameters | Returns |
|---|---|---|---|
| `cul_capabilities` | R | none | dict: available backends and missing dependencies |
| `cul_observe` | R | `window_ref=""` | dict: `capabilities`, `windows`, `terminals`, plus `tree` when `window_ref` is set |
| `cul_wait` | R | exactly one of `element`, `window_title`, `gone`; `window_ref=""`, `timeout=10.0` | dict describing the match; fails with `TIMEOUT` |
| `cul_after` | R | `window_ref=""` | text: what changed since the last snapshot |

## Windows and apps

| Tool | | Parameters | Returns |
|---|---|---|---|
| `cul_windows` | R | none | list of windows |
| `cul_window_action` | M | `ref`, `action` (`activate`, `minimize`, `close`) | bool |
| `cul_window_move` | M | `ref`, `x`, `y` | bool |
| `cul_window_resize` | M | `ref`, `width`, `height` | bool |
| `cul_launch` | M | `argv` (list), `wait=15.0` | dict: `window`, `electron`, `note` |

## Accessibility tree

| Tool | | Parameters | Returns |
|---|---|---|---|
| `cul_tree` | R | `window_ref=""`, `interactive=False`, `root=""`, `max_bytes=32000`, `detail="compact"` (`minimal`, `compact`, `full`) | indented text with element refs |
| `cul_tree_page` | R | `snapshot_id`, `query=""`, `role=""`, `within=""`, `offset=0`, `limit=80`, `interactive_only=False` | dict: `snapshot`, `total`, `offset`, `limit`, `has_more`, `nodes` |
| `cul_find` | R | `query`, `window_ref=""` | list of elements |
| `cul_click` | M | `ref` | bool |
| `cul_click_text` | M | `text`, `window_ref=""`, `role=""`, `exact=False` | dict with the pressed element |
| `cul_set_text` | M | `ref`, `text` | bool |
| `cul_fill` | M | `ref`, `text`, `enter=False` | bool |

## Pointer and keyboard

| Tool | | Parameters | Returns |
|---|---|---|---|
| `cul_click_at` | M | `x`, `y`, `button="left"`, `double=False`, `from_screenshot=True`, `delivery="focus"`, `shot_id=""`, `force=False`, `capture_after=False` | dict; with `capture_after=True`, also a new screenshot when available |
| `cul_move` | M | `x`, `y`, `from_screenshot=True`, `shot_id=""`, `force=False` | bool |
| `cul_scroll` | M | `steps`, `x=None`, `y=None`, `from_screenshot=True`, `horizontal=0`, `delivery="focus"`, `shot_id=""`, `force=False` | bool |
| `cul_drag` | M | `x1`, `y1`, `x2`, `y2`, `from_screenshot=True`, `button="left"`, `steps=12`, `delivery="focus"`, `shot_id=""`, `force=False` | bool |
| `cul_key` | M | `combo`, `window_ref=""`, `delivery="focus"`, `browser_tab=""`, `ref=""` | bool |
| `cul_type` | M | `text`, `window_ref=""`, `delivery="focus"`, `browser_tab=""`, `ref=""` | bool |
| `cul_cursor` | I | `x=None`, `y=None`, `hide=False`, `from_screenshot=True`, `shot_id=""` | dict; moves only the agent's own visible pointer |

Coordinates are pixels of the last screenshot by default, or of the one named by `shot_id`.
Pass `from_screenshot=False` for absolute screen pixels. `delivery="background"` acts without
taking focus or moving the user's pointer, where the platform supports it. `force=True`
only bypasses the dead-zone / off-screen check (`OUT_OF_BOUNDS`).

## Screenshots

| Tool | | Parameters | Returns |
|---|---|---|---|
| `cul_screenshot` | R | `window_ref=""`, `max_width=1568`, `screen="active"`, `region=None` (`[x, y, w, h]`), `fmt="png"` (or `jpeg`), `quality=85`, `max_bytes=2097152`, `save_path=""`, `overlay="none"` (`none`, `som`, `grid`), `force_full=False` | image plus a text note |

- With `save_path`, returns a dict with `file_path` and metadata instead of an image.
- If the frame has not changed, may return a dict with `unchanged: true` instead of an image. Use `force_full=True` to always get the image.

## Terminals

Terminals already open on the desktop:

| Tool | | Parameters | Returns |
|---|---|---|---|
| `cul_terminals` | R | none | list of terminals |
| `cul_terminal_read` | R | `ref`, `history=0` | text |
| `cul_terminal_send` | M | `ref`, `text=""`, `enter=False`, `keys=None` | bool |

Sessions owned by Computer Use Linux:

| Tool | | Parameters | Returns |
|---|---|---|---|
| `cul_run` | M | `command`, `session="default"`, `timeout=30.0` | dict: `output`, `exit_code`, `session`, `timed_out` |
| `cul_read_screen` | R | `session="default"` | text |
| `cul_send_keys` | M | `keys`, `session="default"` | bool |
| `cul_sessions` | R | none | list of session names |
| `cul_cleanup` | M | none | list of closed session names |

## Batching

| Tool | | Parameters | Returns |
|---|---|---|---|
| `cul_batch` | M | `steps`, `after=True`, `target_window=""` | dict: `ok`, `steps`, `skipped`, plus `after` when enabled |

Steps run in order and stop at the first failure. Tool names work with or without the `cul_` prefix:

```json
{
  "steps": [
    {"tool": "click_text", "args": {"text": "New"}},
    {"tool": "type", "args": {"text": "hello"}},
    {"tool": "key", "args": {"combo": "Return"}}
  ],
  "after": true
}
```

Batchable tools: `click`, `click_text`, `click_at`, `move`, `set_text`, `fill`, `key`, `type`,
`scroll`, `drag`, `window_action`, `window_move`, `window_resize`, `wait`, `tree`, `tree_page`,
`find`, `terminal_send`, `terminal_read`, `run`, `send_keys`, `read_screen`.

When `target_window` is set, focus is checked before each `click`, `click_text`, `click_at`,
`move`, `set_text`, `fill`, `key`, `type`, `scroll` and `drag` step. The batch stops with
`FOCUS_DRIFT` if another window has focus.

## Compatibility aliases

`computer_use_linux_click`, `computer_use_linux_click_at` and `computer_use_linux_click_text`
are kept for older clients. Prefer the `cul_*` names.

## Resources

Each read queries the live desktop.

| URI | Type | Content |
|---|---|---|
| `cul://windows` | `application/json` | every window on screen |
| `cul://terminals` | `application/json` | terminals open on the desktop |
| `cul://tree/{ref}` | `text/plain` | accessibility tree of one window |

In `cul://tree/{ref}`, `ref` is a percent-encoded window ref (`win:{id}` becomes `win%3A%7Bid%7D`),
or `focused` for the active window.
