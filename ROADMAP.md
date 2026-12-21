# Roadmap

This roadmap tracks upcoming milestones based on open issues and planned ecosystem releases.

## Short Term (`v0.9.x` — Distribution & Parity)
- Publish `computer-use-linux` `v0.9.1` to **PyPI** (Trusted Publishing) with signed **SLSA Build Provenance** and `SHA256SUMS.txt` release assets.
- Publish `io.github.m3lonxd/computer-use-linux` to the **Official MCP Registry**, then onboard to the **GitHub MCP Registry**, **Glama.ai**, and **awesome-mcp-servers**.
- Add `dotool` input backend support in `key()`, `move_mouse()`, and `click_at()` ([#75](https://github.com/m3lonxd/computer-use-linux/issues/75)).
- Expose v0.9 screenshot and tree features in the HTTP adapter: `POST /tree_page` / `detail` ([#76](https://github.com/m3lonxd/computer-use-linux/issues/76)), `fmt`/`quality`/`max_bytes`/`save_path` ([#77](https://github.com/m3lonxd/computer-use-linux/issues/77)), `shot_id`/`force`/overlays ([#81](https://github.com/m3lonxd/computer-use-linux/issues/81)), and per-step `target_window` + `visual_diff` verdicts ([#82](https://github.com/m3lonxd/computer-use-linux/issues/82)).

## Quality & Contributor Experience
- Register remaining v0.9 headless test suites in `.github/workflows/ci.yml` ([#85](https://github.com/m3lonxd/computer-use-linux/issues/85)).
- Expand offline unit tests for `wl_vpointer.py` ([#86](https://github.com/m3lonxd/computer-use-linux/issues/86)), `_wincon.py` ([#87](https://github.com/m3lonxd/computer-use-linux/issues/87)), and `uia.py` pure helpers ([#88](https://github.com/m3lonxd/computer-use-linux/issues/88)).
- Standardize remaining Turkish CLI/runtime error strings to English ([#89](https://github.com/m3lonxd/computer-use-linux/issues/89), [#90](https://github.com/m3lonxd/computer-use-linux/issues/90), [#91](https://github.com/m3lonxd/computer-use-linux/issues/91)).

## Medium Term (`v1.0.0` — Cross-Platform Verification)
- Physical Windows 10/11 hardware verification for UI Automation tree walking and layered cursor overlay.
- Physical macOS hardware verification for Quartz/AX accessibility and screen capture backends.
- Complete harness matrix configs for Codex, Claude Code, Cursor, and local MCP clients.
