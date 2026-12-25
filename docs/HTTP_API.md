# HTTP API Reference

Endpoints of the HTTP adapter, [`adapters/http/server.py`](../adapters/http/server.py)
(`computer-use-linux-http`). It uses only the Python standard library and listens on
`127.0.0.1:8788` by default.

```bash
export CUL_TOKEN="$(computer-use-linux-http --gen-token)"
computer-use-linux-http --port 8788
```

```bash
curl -s http://127.0.0.1:8788/health
curl -s -X POST http://127.0.0.1:8788/click_text \
  -H "Authorization: Bearer $CUL_TOKEN" \
  -d '{"text": "Save", "after": true}'
```

`POST` bodies are JSON objects of at most 4 MB; an empty body counts as `{}`.
Requests are processed one at a time.

## Authentication

- Set the token with `CUL_TOKEN`, `--token-file FILE` (first line; also `CUL_TOKEN_FILE`) or `--token`. Prefer the first two: `--token` is visible in the process list.
- When a token is set, every endpoint except `GET /health` requires `Authorization: Bearer <token>`.
- Binding to a non-loopback host is refused without a token of at least 24 characters.
- Use `--tls-cert` and `--tls-key` together for HTTPS, or an SSH tunnel. Over plain HTTP the token can be read on the network.

## Browser protection

These requests get `403` (`GET /health` is exempt):

- An `Origin` header that was not allowed with `--allow-origin URL` (repeatable).
- `Sec-Fetch-Site: cross-site` or `same-site`, unless at least one `--allow-origin` is configured.
- Without a token, a `Host` that is not `127.0.0.1`, `localhost` or `::1` (DNS rebinding guard).

## GET endpoints

| Endpoint | Response |
|---|---|
| `/health` | `{"ok": true, "version": "..."}` |
| `/caps` | available capabilities |
| `/screenshot.png` | PNG of the last `POST /screenshot`; `404` if there is none |

## POST endpoints

Fields in **bold** are required.

### Observation and windows

| Endpoint | Body | Response |
|---|---|---|
| `/caps` | none | same as `GET /caps` |
| `/observe` | `window_ref` | `capabilities`, `windows`, `terminals`, plus `tree` when `window_ref` is set |
| `/windows` | none | list of windows |
| `/window_action` | **`ref`**, **`action`** (`activate`, `close`, `minimize`) | `{"ok": bool}` |
| `/launch` | **`argv`** (list of strings), `wait` (15) | launched window info |
| `/screenshot` | `path`, `window_ref`, `max_width` (1568, or `CUL_SHOT_MAX_WIDTH`), `screen`, `region` (`[x, y, w, h]`) | screenshot metadata |

`screen` defaults to `active` when neither `window_ref` nor `region` is given.

### Elements

| Endpoint | Body | Response |
|---|---|---|
| `/tree` | `window_ref`, `interactive`, `root` | `{"tree": "..."}` |
| `/find` | `query`, `window_ref` | list of `ref`, `role`, `name`, `value`, `actions` |
| `/click` | **`ref`** | `{"ok": bool}` |
| `/click_text` | **`text`**, `window_ref`, `role`, `exact` | pressed element |
| `/set_text` | **`ref`**, `text` | `{"ok": bool}` |
| `/fill` | **`ref`**, `text`, `enter` | `{"ok": bool}` |
| `/wait` | exactly one of `element`, `window_title`, `gone`; `window_ref`, `timeout` (10) | the match |

### Mouse and keyboard

| Endpoint | Body | Response |
|---|---|---|
| `/click_at` | **`x`**, **`y`**, `button` (`left`), `double`, `from_screenshot` | `{"ok": true, "clicked": [x, y]}` |
| `/move` | **`x`**, **`y`**, `from_screenshot` | `{"ok": bool, "at": [x, y]}` |
| `/scroll` | `steps` (1), `horizontal` (0), `x`, `y`, `from_screenshot` | `{"ok": bool}` |
| `/drag` | **`x1`**, **`y1`**, **`x2`**, **`y2`**, `button` (`left`), `steps` (12), `from_screenshot` | `{"ok": bool}` |
| `/key` | `combo`, `window_ref` | `{"ok": bool}` |
| `/type` | `text`, `window_ref` | `{"ok": bool}` |
| `/cursor` | **`x`**, **`y`**, `from_screenshot` | `{"ok": bool, "at": [x, y]}`; moves only the agent's visible pointer |
| `/cursor_hide` | none | `{"ok": bool}` |

Coordinates are screen pixels by default. Send `"from_screenshot": true` to use pixels of the
last screenshot, or change the default with `--from-shot-default` or `CUL_HTTP_FROM_SHOT=1`.

### Terminals

| Endpoint | Body | Response |
|---|---|---|
| `/terminals` | none | list of terminals open on the desktop |
| `/terminal_read` | **`ref`**, `history` (0) | `{"screen": "..."}` |
| `/terminal_send` | **`ref`**, `text`, `enter`, `keys` (list) | `{"ok": bool}` |
| `/run` | `command`, `session` (`default`), `timeout` (30) | `output`, `exit_code`, `session`, `timed_out` |
| `/screen` | `session` (`default`) | `{"screen": "..."}` |
| `/send_keys` | `keys`, `session` (`default`) | `{"ok": bool}` |
| `/sessions` | none | list of session names |
| `/cleanup` | none | `{"closed": [...]}`; only sessions created by Computer Use Linux |

### Batch

`POST /batch` takes **`steps`**, a non-empty list. Each step names its endpoint in `method`, with
that endpoint's fields beside it. Steps run in order and stop at the first failure.
`batch` and `launch` cannot be used as steps.

```bash
curl -s -X POST http://127.0.0.1:8788/batch \
  -H "Authorization: Bearer $CUL_TOKEN" \
  -d '{"steps": [{"method": "click_text", "text": "New"}, {"method": "type", "text": "hello"}], "after": true}'
```

The response has `ok`, `steps` and `skipped`. A failed step is reported there with HTTP `200`, so
check `ok`.

### Seeing what changed

Add `"after": true` to `click`, `click_at`, `click_text`, `fill`, `set_text`, `key`, `type`,
`window_action`, `move`, `scroll`, `drag` or `batch` to get an `after` field describing what changed.

## Errors

Errors are returned as `{"error": "..."}`.

| Status | Meaning |
|---|---|
| `400` | invalid JSON, body over 4 MB, missing field or invalid value |
| `401` | missing or wrong bearer token |
| `403` | blocked by browser protection |
| `404` | unknown endpoint, or no screenshot yet |
| `409` | the action failed with a machine-readable `code`, such as `STALE_REF`, `AMBIGUOUS_TARGET`, `NOT_FOUND`, `OUT_OF_BOUNDS`, `TIMEOUT` or `LEASE_TIMEOUT`; may include extra details |
| `500` | any other failure, including actions this desktop does not support |
| `501` | operation not implemented on this platform |
