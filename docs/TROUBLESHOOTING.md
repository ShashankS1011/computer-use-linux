# Troubleshooting

Linux setup problems, as symptom, cause and fix. Start with `computer-use-linux caps`: it shows
which channel is used for windows, input, screenshots and terminals, and what is missing.
Package names are for Debian/Ubuntu; see [DEPENDENCIES.md](DEPENDENCIES.md) for others.

## Mouse and keyboard (Wayland portal)

### `click X Y`, `key` or `type` fails, or nothing happens

- **Cause:** the RemoteDesktop portal has not been approved, or its packages are missing.
- **Fix:** install the desktop's portal backend (`xdg-desktop-portal-kde` or `xdg-desktop-portal-gnome`), `pipewire`, `python3-dbus` and `python3-gi`. Then run `computer-use-linux setup` and press **Share** in the dialog.

### The permission dialog comes back every session

- **Cause:** no restore token was saved, because "Allow restoring on future sessions" was not checked, or the saved token is no longer accepted.
- **Fix:** delete `~/.config/computer-use-linux/portal.json` (under `$XDG_CONFIG_HOME` if set), log out and back in, run `computer-use-linux setup`, and check that box before pressing **Share**. Deleting the file also revokes the saved permission.

### No one can approve the dialog (headless or remote GNOME)

- **Cause:** the portal always asks on first use.
- **Fix:** set `CUL_INPUT_BACKEND=mutter` to use Mutter's RemoteDesktop interface directly. This skips user confirmation, so use it only on machines you manage.

### Non-ASCII text is missing or wrong

- **Cause:** those characters are pasted through the clipboard, which needs `wl-copy`.
- **Fix:** `sudo apt install wl-clipboard`.

## Accessibility tree

### `tree` is empty for Discord, VS Code, Slack or Chrome

- **Cause:** Electron/Chromium apps publish a tree only when started with `--force-renderer-accessibility`. It cannot be turned on while they run.
- **Fix:** close the app completely, then start it with `computer-use-linux launch <program>`, which adds the flag. A single-instance app that is still running ignores it.

### `tree` is empty for Qt or GTK apps

- **Cause:** the accessibility bus is disabled (the KDE default), or the AT-SPI bindings are missing.
- **Fix:** `sudo apt install python3-gi gir1.2-atspi-2.0`, run `computer-use-linux setup`, then restart the app. Only apps started afterwards publish a tree.

### The app never publishes a tree (games, canvas)

- **Fix:** use `computer-use-linux screenshot`, then `computer-use-linux click X Y --from-shot`.

## Screenshots

### Screenshots take 0.5 to 1.5 seconds

- **Cause:** GStreamer's PipeWire plugin is missing, so the fast screen stream cannot be used.
- **Fix:** `sudo apt install gstreamer1.0-pipewire`, and approve the portal as above.

### `screenshot` fails

- **Cause:** no screenshot tool for this desktop.
- **Fix:** install `spectacle` (KDE), `grim` (wlroots compositors), `gnome-screenshot` (GNOME) or `scrot` (X11).

## Terminals

`computer-use-linux terms` lists the terminals that can be reached.

### A tmux pane is not listed

- **Cause:** `tmux` is not in `PATH`, or the session runs under another user or tmux socket.
- **Fix:** check that `tmux list-panes -a` shows the pane in the same environment.

### A kitty window is not listed

- **Cause:** kitty's remote control is off, or it has no listening socket.
- **Fix:** add this to `kitty.conf` and restart kitty:

  ```conf
  allow_remote_control socket-only
  listen_on unix:/tmp/kitty
  ```

  Sockets are found through `KITTY_LISTEN_ON`, or as `kitty*` sockets you own in `$XDG_RUNTIME_DIR` and `/tmp`. The one-off equivalent is `kitty -o allow_remote_control=socket-only --listen-on unix:/tmp/kitty`.

### A Konsole tab is not listed, or its scrollback is missing

- **Cause:** Konsole is reached over the session D-Bus, which needs `python3-dbus` and `DBUS_SESSION_BUS_ADDRESS`. That interface exposes only the visible screen.
- **Fix:** install `python3-dbus` and run from inside the desktop session. Use `tmux` when you need scrollback.

## Virtual pen (`--delivery background`)

### `/dev/uinput` is not writable

- **Cause:** background clicks on KDE and GNOME Wayland use a virtual tablet pen, which needs write access to `/dev/uinput`. The usual default is `root:root 0600`.
- **Fix:** give the `input` group access, add yourself to it, then log out and back in:

  ```bash
  echo 'KERNEL=="uinput", GROUP="input", MODE="0660"' | sudo tee /etc/udev/rules.d/60-uinput.rules
  sudo udevadm control --reload-rules && sudo udevadm trigger --name-match=uinput
  sudo usermod -aG input "$USER"
  ```

  Members of `input` can also read every keyboard and mouse on the machine, so do this only on a machine you trust. Normal clicks do not need it.

### The pen is still unavailable on KDE

- **Cause:** a KDE setting ties the pen to the mouse, or the KDE 6 config tools are missing.
- **Fix:** unset `KWIN_WAYLAND_EMULATE_TABLET`, turn off `SyncWithMouse` under `[Tablet]` in `kcminputrc`, and check that `kreadconfig6` and `kwriteconfig6` are installed.

## X11

### Input or the visible agent cursor does not work

- **Cause:** X11 input and the cursor window both use python-xlib.
- **Fix:** `sudo apt install python3-xlib`. On Wayland the cursor window also needs XWayland; clicks still work without it.
