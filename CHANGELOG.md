# Changelog

All notable changes to **Computer Use Linux** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.9.1] - Unreleased

### Added
- Official MCP Registry metadata (`server.json` for `io.github.omerdeb/computer-use-linux`) and README registry anchor.
- Automated version-sync unit test (`tests/test_version_sync.py`, `#95`) checking `pyproject.toml`, `core/computer_use_linux/__init__.py`, and `server.json`.
- GitHub Actions PR automation (`pr-bot.yml`, `stale.yml`), weekly `dependabot.yml` updates, and `.coderabbit.yaml` review instructions.
- `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `ROADMAP.md`, and a README comparison table against Anthropic Computer Use (Docker), PyAutoGUI/`xdotool`, and Playwright MCP.
- GitHub Release asset publishing (`dist/*.whl`, `dist/*.tar.gz`, `SHA256SUMS.txt`) with SLSA Build Provenance attestations (`actions/attest-build-provenance@v2`).

### Changed
- Migrated repository owner from `https://github.com/m3lonxd/computer-use-linux` to `https://github.com/omerdeb/computer-use-linux` (Official MCP Registry: `io.github.omerdeb/computer-use-linux`).
- Bumped package version from `0.9.0` to `0.9.1` across `pyproject.toml`, `core/computer_use_linux/__init__.py`, and `server.json` for PyPI and MCP Registry release.
- Shortened `server.json` `description` to comply with the Official MCP Registry 100-character limit.
- Added `workflow_run` fallback to `star-check.yml` and made starring optional (non-blocking) for external PRs.

### Fixed
- Mocked `gi` / `gi.repository` (`Gst.FlowReturn`, `Gst.MessageType`) in `tests/test_frame.py` so headless CI passes on Python 3.11–3.13 without PyGObject.

## [0.9.0] - 2026-12-20

### Added
- Bound screenshots with `shot_id`, float `origin`, `scale_x`/`scale_y`, `layout_hash`, `screen_rects`, `frame_seq`, and `frame_hash` using a `flock`-locked ring buffer and TOCTOU layout verification.
- PipeWire `FRAME_AFTER` sequence barrier, Set-of-Marks (`som`) and grid overlays, and `visual_diff` action verdicts.

## [0.8.0] - 2026-12-02

### Added
- Background input channels (`delivery="background"`): KDE/GNOME virtual tablet pen & touchscreen (`virtual_pen`), CDP DevTools browser targeting, and Hyprland `send_key_state`.
- Bundled GNOME Shell extension (`computer-use-linux@omerdeb`), additional compositor drivers (`niri`, `labwc`, `i3`), extra terminal backends, and Claude plugin metadata.

## [0.7.0] - 2026-11-28

### Added
- Cross-platform desktop observation and control for AI agents across Linux (KDE KWin, GNOME, X11, Sway, Hyprland), Windows, and macOS via CLI (`computer-use-linux` / `cul`), MCP `stdio`, and zero-dependency HTTP adapters.
