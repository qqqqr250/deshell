# Changelog

All notable changes to deshell are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

## [0.2.2] - 2026-12-31

### Added

- **Network indicator** (panel module `net`): shows the active Wi-Fi SSID,
  `Wired`, or `OFFLINE`. Clicking opens a popup with the NetworkManager device
  summary and buttons for Network settings (`moth-settings wifi` when
  installed) and the `nmtui` text interface. When `nmcli` is unavailable the
  indicator falls back to the kernel routing table (`netmode.detect_mode`).
- `netmode.py` now parses `nmcli -t device status` (backslash-escaped terse
  fields), summarises connected Wi-Fi/wired/other devices and shortens long
  SSIDs for the panel.
- `modules_version = 5` panel config: older configs gain `net` once after
  `system`; the new default right side is `volume`, `memory`, `dim`, `system`,
  `net`, `battery`, `tray`, `notify`, `clock`, `power`.

## [0.2.1] - 2026-12-29

Brings back the remaining reusable modules from the MOTH OS build, made to
degrade gracefully when MOTH's control tools are not installed.

### Added

- **Memory indicator** (`meminfo.py`, panel module `memory`): used RAM and
  zram compression ratio, amber below 20% / red below 10% available memory,
  popup with breakdown, top processes and a **Free Page Cache** button. The
  button uses `pkexec mothctl mem drop` when `mothctl` is installed and falls
  back to `pkexec sh -c 'sync; echo 3 > /proc/sys/vm/drop_caches'` otherwise.
- **Dim / Low-Power mode** (`lowpower.py`, panel module `dim`,
  `deshell --dim on|off|toggle|status`): darker panel, muted indicators and
  slower polling of the memory indicator; the flag file
  (`~/.config/moth/dim`, `MOTH_DIM_FILE`) is shared with `mothctl dim`.
- **Launcher command palette** (`commands.py`, `>` prefix): `>dim`, `>lock`,
  `>dnd`, `>ram`, `>shot [region]` work out of the box; `>wifi`, `>ssh`,
  `>status`, `>firewall`, `>persist`, `>cocoon`, `>lamp` and `>presets`
  appear only when `mothctl` / `moth-settings` are installed.
- **Network-aware launcher ordering** (`netmode.py`): offline mode hides
  online-only entries and promotes local tools (Links2, w3m); weak wifi
  moves online entries to the end; the launcher shows an ONLINE / WEAK /
  OFFLINE badge.
- **Settings integration**: `moth-settings` is preferred when present and
  gets the desktop menu's *Change Wallpaper…* / *Display Settings…* page
  shortcuts; other desktops fall back to the first settings application on
  PATH.
- `modules_version = 4` panel config: older configs gain `memory`, `dim`,
  `system` and `notify` once; new `[panel] right` default is `volume`,
  `memory`, `dim`, `system`, `battery`, `tray`, `notify`, `clock`, `power`.

## [0.2.0] - 2026-12-29

deshell is now a desktop environment on top of the window manager: lock
screen, desktop icons, notification centre, window tiling, screenshots,
clipboard history and session services.

### Added

- **Lock screen**: fullscreen PAM lock on every monitor (`--lock`,
  `Super+L`, power menu, `org.freedesktop.ScreenSaver`, logind `Lock` and
  suspend), idle locking with `[lock] idle_minutes`, DPMS blanking with
  `[power] dpms_minutes`, notification suppression while locked and idle
  lock inhibitors that are released when their client disconnects.
- **Desktop**: Home, Trash and `~/Desktop` icons with a file monitor, icon
  actions (Open, Open With, Rename, Move to Trash, Properties, New Folder)
  and a right-click desktop menu; freedesktop.org trash helper.
- **Notification centre and Do Not Disturb**: history of notifications with
  click-to-invoke actions, Clear, and a DND flag (`deshell --dnd`, panel bell
  with count and `DND` pill); toasts are silenced under DND while entries
  stay in the centre.
- **Window management**: `Super+Left/Right` tiling, `Super+Up` maximize or
  restore, `Super+Down` minimize, `Super+Shift+Left/Right` move a window to
  the previous/next desktop and follow it, `Super+W` workspace overview.
- **Screenshots**: full screen (`Print`), region selection (`Shift+Print`) and
  delayed capture (`Ctrl+Print`, `[screenshot] delay_seconds`), saved to
  `~/Pictures` and copied to the clipboard, with an OSD confirmation;
  `deshell --screenshot [--region] [--delay N]`.
- **Clipboard history**: text clipboard entries tracked while the session
  runs, picker on `Super+V`.
- **System monitor module**: panel indicator for CPU usage and temperature
  with a popup showing load average, network rates and uptime.
- **Session**: XDG autostart (`[session] autostart`, delay and
  `OnlyShowIn`/`NotShowIn`/`TryExec` handling), XSETTINGS manager publishing
  the GTK theme (dark variant), icon theme and font to every GTK app,
  multi-hotkey manager with configurable `[hotkeys]` (launcher, lock,
  terminal, files, show desktop, overview, clipboard, screenshots, tiling,
  workspace moves, volume and brightness keys), volume/brightness OSD and
  "show desktop".
- **Launcher**: recently used applications first, category chips, and a
  right-click menu on each tile (Launch, Hide from Launcher).
- `modules_version = 2` panel config: existing configs gain the `system` and
  `notify` modules once; new sections `[lock]`, `[hotkeys]`, `[session]`,
  `[power]`, `[screenshot]` and the `[desktop]` icon options.

### Changed

- The panel default right-hand side is now `volume`, `system`, `battery`,
  `tray`, `notify`, `clock`, `power`.
- `--version` reports 0.2.0.

## [0.1.1] - 2026-11-30

### Added

- One-command, user-level installer: `install.sh` checks the runtime
  dependencies and installs the package to `~/.local/share/deshell`, the
  `deshell` command to `~/.local/bin` and a menu entry.
- `--autostart` adds a login entry; `--uninstall` removes the installed files
  but keeps the configuration.
- Piped installs (`curl ... | bash`) download the source tarball, and
  `DESHELL_REF` pins a tag or branch.
- Screenshots, installation and autostart documentation in the README.

## [0.1.0] - 2026-11-30

First release: a working GTK3 shell for X11.

### Added

- Dock panel with EWMH struts, TOML configuration and pluggable modules.
- Workspace pills and a libwnck taskbar.
- Searchable application launcher with `Super+Space` and ranked results.
- Wallpaper/desktop layer using an image or a generated gradient.
- Volume and battery indicators with popup controls.
- Power menu through logind, refused inside the test sandbox.
- `org.freedesktop.Notifications` daemon with toast windows, actions, urgency
  and markup.
- XEmbed system tray with one `Gtk.Socket` per icon.
- Single-instance lock, signal handling and a display-free test suite.

[0.2.1]: https://github.com/qqqqr250/deshell/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/qqqqr250/deshell/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/qqqqr250/deshell/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/qqqqr250/deshell/releases/tag/v0.1.0
