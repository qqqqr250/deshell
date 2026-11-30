# deshell

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/qqqqr250/deshell)](https://github.com/qqqqr250/deshell/releases/latest)

A small desktop shell for X11, written in Python 3 + GTK3. It provides the
pieces a desktop environment needs on top of an existing window manager:

- a dock panel that reserves screen space (EWMH struts)
- workspace switcher and taskbar backed by libwnck
- a searchable application launcher with a global hotkey
- a wallpaper/desktop layer
- volume and battery indicators with popup controls
- a power menu that goes through logind
- a notification daemon with toast windows
- an XEmbed system tray
- single-instance protection and clean shutdown

It is designed to run **inside a nested Xephyr server** while it is being
developed, so the real session is never touched.

## Status

| Milestone | Scope | State |
|---|---|---|
| M0 | Skeleton, nested harness, dock panel + struts | done |
| M1 | Workspace pills, taskbar, config, theme | done |
| M2 | Launcher, ranking search, `Super+Space` grab | done |
| M3 | Wallpaper layer, single instance, signals, tests | done |
| M4 | Battery, volume, power menu | done |
| M5 | Notification daemon | done |
| M6 | XEmbed system tray | done |

## Screenshots

![Panel, taskbar, tray icons and a window](docs/screenshots/desktop.png)

![Launcher with a ranked search](docs/screenshots/launcher.png)

![Volume popup](docs/screenshots/volume.png) ![Power menu](docs/screenshots/power.png)

![Notification toasts](docs/screenshots/notifications.png)

## Requirements

Runtime (all present on a standard Linux Mint / Xfce install):

- Python 3.11+ (for `tomllib`)
- PyGObject with GTK 3, Gdk 3, GdkX11, Pango, Gio
- libwnck 3 introspection (`Wnck`)

Development only:

- `Xephyr` for the nested test server
- a window manager inside the nested server (the harness uses `xfwm4`)

No pip packages, no `-dev` headers and no `sudo` are needed.

## Download

The shell is published as tagged GitHub releases:

- [Latest release](https://github.com/qqqqr250/deshell/releases/latest)
- [Source tarball for 0.1.1](https://github.com/qqqqr250/deshell/archive/refs/tags/v0.1.1.tar.gz)
- [All tags](https://github.com/qqqqr250/deshell/tags)
- Clone: `git clone https://github.com/qqqqr250/deshell.git`

The installer below fetches the latest source for you; the tarball is only
needed if you prefer a manual checkout.

## Installation

One command, no clone, no sudo, no pip:

```sh
curl -fsSL https://raw.githubusercontent.com/qqqqr250/deshell/v0.1.1/install.sh | bash
```

The script checks the dependencies and installs everything into your home
directory:

- package: `~/.local/share/deshell`
- command: `~/.local/bin/deshell`
- menu entry: `~/.local/share/applications/deshell.desktop`

```sh
INSTALL=https://raw.githubusercontent.com/qqqqr250/deshell/v0.1.1/install.sh
curl -fsSL "$INSTALL" | bash -s -- --autostart   # also start at login
curl -fsSL "$INSTALL" | bash -s -- --uninstall   # remove (config is kept)
```

From a checkout, `./install.sh` does the same without downloading. Set
`DESHELL_REF` to install a tag or branch instead of `main`:

```sh
curl -fsSL "$INSTALL" | DESHELL_REF=v0.1.1 bash
```

Start it with `deshell` when `~/.local/bin` is on `PATH`, or with the full
path. Re-run the installer after updates. Stop `xfce4-panel` first: two
panels both reserve struts and end up stacked. The notification daemon and
the tray manager step aside if xfce4-notifyd or another tray is already
running.

## Running

```sh
./run-nested.sh            # 1366x768 nested server on :1
DESHELL_SCREEN=1280x800 ./run-nested.sh
```

Inside the nested server the script starts a private D-Bus session, `xfwm4`
with compositing, then the shell. Power actions are refused while
`DESHELL_SANDBOX=1` is set (the harness sets it), so a test can never suspend
or power off the real machine. Screenshots of the nested display:

```sh
DISPLAY=:1 tools/shot.py /tmp/deshell.png
```

Drive the UI without a mouse:

```sh
DISPLAY=:1 tools/xsend.py key super+space
DISPLAY=:1 tools/xsend.py type "thun"
DISPLAY=:1 tools/xsend.py key Return
DISPLAY=:1 tools/xsend.py click 23 17
```

## Configuration

`~/.config/deshell/config.toml` is written with defaults on first run.

```toml
[panel]
position = "top"        # or "bottom"
height = 34
margin = 0              # outer gap, 0 = edge to edge
left = ["launcher", "workspaces"]
center = ["tasklist"]
right = ["volume", "battery", "tray", "clock", "power"]

[theme]
accent = "#7aa2f7"
background = "rgba(18, 18, 20, 0.86)"
foreground = "#d8dae0"
muted = "#8b8f9a"
border = "rgba(255, 255, 255, 0.06)"
font_family = "Sans"
font_size = "10.5pt"

[launcher]
hotkey = "<Super>space"
width = 720
height = 520

[desktop]
wallpaper = ""          # empty = generated gradient
top_color = "#232a3a"
bottom_color = "#0f1218"

[notifications]
enabled = true
timeout = 6000          # ms used when a client asks for the server default
max_visible = 3
```

Panel modules are pluggable: add a class to `deshell/panel/modules/` and
register it in `BUILTIN`. Unknown module names are skipped with a warning.
Available modules: `launcher`, `workspaces`, `tasklist`, `clock`, `volume`,
`battery`, `tray`, `power`.

Volume uses `pactl` against the running PulseAudio/PipeWire server and updates
live when the sink changes. Battery reads `/sys/class/power_supply` and hides
itself on machines without a battery. The power menu calls logind over D-Bus
(`Suspend`, `Reboot`, `PowerOff`, `Lock`), and falls back to the session
manager for log out.

The shell also implements `org.freedesktop.Notifications`. Toasts appear in
the bottom-right corner, stack up to `max_visible`, support actions, urgency
and markup, and pause their timeout while hovered. Send one from the nested
session with:

```sh
DBUS_SESSION_BUS_ADDRESS=$(tr '\0' '\n' < /proc/$(pgrep -f '[p]ython3 -m deshell')/environ \
  | sed -n 's/^DBUS_SESSION_BUS_ADDRESS=//p') notify-send "Title" "Body"
```

The `tray` module implements the XEmbed system tray protocol, so nm-applet,
blueman and other classic tray clients dock into the panel. Test it without
installing anything:

```sh
DISPLAY=:1 tools/tray_client.py 30
```

## Tests

```sh
python3 -m unittest discover -s tests -t .
```

The tests cover config merging/validation, colour parsing and CSS generation,
accelerator parsing, launcher match ranking, battery sysfs parsing, volume
formatting, logind argument handling, notification parsing/timeouts and tray
selection naming. They need no display.

## Layout

```
install.sh            user-level installer (no sudo, no pip)
CHANGELOG.md          release notes
.github/              issue and pull request templates
deshell/
├── __main__.py        entry point
├── app.py             wiring: display, theme, surfaces, lifecycle
├── config.py          defaults, TOML merge, validation
├── theme.py           CSS generation, colour helpers
├── x11.py             ctypes Xlib: struts and atoms
├── hotkeys.py         XGrabKey on a private connection + GLib bridge
├── launcher.py        app grid, ranking search, launching
├── desktop.py         wallpaper / gradient surface
├── logind.py          power actions over D-Bus, sandbox guard
├── notifications.py   org.freedesktop.Notifications service
├── notification_ui.py toast windows and stacking
├── tray.py            XEmbed tray selection manager
├── session.py         single-instance lock, signal handling
└── panel/
    ├── panel.py       dock window, layout, strut application
    ├── popup.py       popup surface below the panel
    └── modules/       clock, workspaces, tasklist, launcher, volume,
                       battery, tray, power
tools/
├── shot.py            root-window screenshot
├── tray_client.py     Gtk.StatusIcon tray client for testing
└── xsend.py           XTest input synthesis for tests
docs/screenshots/      README images
```

## Notes

- **X11 only.** Struts, `GdkX11` window control and global hotkeys are X11
  concepts. GTK4 dropped the needed APIs, which is why this uses GTK3.
- **Transparency** needs a compositor. `xfwm4 --compositor=on` provides one in
  the nested harness; background blur would need `picom`, which is not a
  dependency.
- **Global hotkey conflicts** are detected with a temporary Xlib error handler.
  If another client already owns `Super+Space`, the shell logs a warning and
  the panel button still opens the launcher.
- **Panel popups** are override-redirect `POPUP` windows, not `Gtk.Popover`.
  GTK3 renders popovers as children of their toplevel, so inside a 34px panel
  they would be clipped to the bar. The popup grabs the seat with
  `owner_events=True`: clicks on its own controls reach them, and clicks
  anywhere else dismiss it.
- **Notifications** are owned with `DO_NOT_QUEUE`, so an already running
  daemon (xfce4-notifyd, dunst) keeps the name and the shell only logs that it
  stepped aside. Toast windows never take focus, so typing continues in the
  active application.
- **The tray** owns `_NET_SYSTEM_TRAY_S<n>` on a private Xlib connection that
  a thread polls for dock requests, because PyGObject does not expose
  `gdk_window_add_filter`. The manager advertises the panel's visual via
  `_NET_SYSTEM_TRAY_VISUAL`; without it clients realise on the system visual,
  fail to match the RGBA socket and re-realise forever. If another tray
  manager already owns the selection, the module stays hidden.

## Changelog

Release notes live in [CHANGELOG.md](CHANGELOG.md) and each GitHub release
links the matching section.

## Reporting bugs

Use the [issue tracker](https://github.com/qqqqr250/deshell/issues). The bug
template asks for the version, environment and `deshell --debug` output.
Pull requests are welcome; run the test suite first.

## License

MIT — see [LICENSE](LICENSE).
