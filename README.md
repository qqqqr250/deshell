# deshell

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/qqqqr250/deshell)](https://github.com/qqqqr250/deshell/releases/latest)

deshell is a small **desktop shell for X11**. It draws the desktop layer and
adds the pieces a desktop needs on top of an existing window manager: a panel,
an application launcher, notifications, system controls and a system tray.

It is **not** a window manager. It works next to Xfwm4, Mutter, i3, Openbox or
any other window manager and only needs an X11 session.

![deshell panel, taskbar and tray](docs/screenshots/desktop.png)

## What you get

| Feature | What it does |
|---|---|
| **Panel** | Top or bottom bar with workspaces, a taskbar, a clock and configurable modules. |
| **Launcher** | Opens on `Super+Space`; search ranks name matches before keywords. |
| **System controls** | Volume and battery indicators, plus a power menu through logind. |
| **Notifications** | Implements `org.freedesktop.Notifications`; toasts stack, support actions, markup and urgency. |
| **Tray** | XEmbed tray, so nm-applet, blueman and other classic applets dock into the panel. |
| **Wallpaper** | An image or a generated gradient, kept behind normal windows. |

Everything is Python 3 + GTK3, and the settings live in one TOML file.

## Install

No sudo and no pip. Paste this into a terminal:

```sh
curl -fsSL https://raw.githubusercontent.com/qqqqr250/deshell/v0.1.1/install.sh | bash
```

The script checks the dependencies and installs into `~/.local`:

- package: `~/.local/share/deshell`
- command: `~/.local/bin/deshell`
- menu entry: `~/.local/share/applications/deshell.desktop`

Start it:

```sh
deshell
```

If the command is not found, run `~/.local/bin/deshell` or add `~/.local/bin`
to your `PATH`. Stop `xfce4-panel` first if it is running; otherwise the two
panels will be stacked at the top of the screen.

**Start at login**

```sh
INSTALL=https://raw.githubusercontent.com/qqqqr250/deshell/v0.1.1/install.sh
curl -fsSL "$INSTALL" | bash -s -- --autostart
```

**Uninstall** (your config is kept)

```sh
curl -fsSL "$INSTALL" | bash -s -- --uninstall
```

**From source** — `./install.sh` in a checkout does the same without
downloading. To install a different tag or branch, set `DESHELL_REF`:

```sh
curl -fsSL "$INSTALL" | DESHELL_REF=main bash
```

Manual copies work too: [download the 0.1.1 tarball](https://github.com/qqqqr250/deshell/archive/refs/tags/v0.1.1.tar.gz)
or `git clone https://github.com/qqqqr250/deshell.git`.

## Requirements

deshell needs an **X11** session; Wayland is not supported. The rest is
already present on a normal Xfce / Linux Mint install:

- Python **3.11+**
- GTK 3 with PyGObject (`python3-gi`, `gir1.2-gtk-3.0`)
- libwnck 3 (`gir1.2-wnck-3.0`)

The installer checks these and prints the package names for Debian/Ubuntu,
Fedora and Arch if something is missing.

## Screenshots

| Desktop | Launcher |
|---|---|
| <img src="docs/screenshots/desktop.png" width="480" alt="Panel, taskbar and tray"> | <img src="docs/screenshots/launcher.png" width="480" alt="Launcher"> |
| Panel, taskbar, tray icons and a normal window | `Super+Space` launcher with ranked results |

| Volume | Power menu | Notifications |
|---|---|---|
| <img src="docs/screenshots/volume.png" width="320" alt="Volume popup"> | <img src="docs/screenshots/power.png" width="220" alt="Power menu"> | <img src="docs/screenshots/notifications.png" width="320" alt="Notification toasts"> |
| Slider and mute | Suspend, restart, shut down | Actions, markup, three at a time |

## Configuration

Settings live in `~/.config/deshell/config.toml`, created on first run.

| Section | Controls |
|---|---|
| `[panel]` | Position, height, margin and which modules go left/center/right |
| `[theme]` | Accent colour, background, text colours and font |
| `[launcher]` | Global hotkey and window size |
| `[desktop]` | Wallpaper image, or the gradient's top/bottom colours |
| `[notifications]` | Timeout and maximum number of visible toasts |

<details>
<summary>Show the full default config</summary>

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

</details>

Modules are pluggable: add a class under `deshell/panel/modules/` and register
it in `BUILTIN`. Unknown names are skipped with a warning. Available modules:
`launcher`, `workspaces`, `tasklist`, `clock`, `volume`, `battery`, `tray`,
`power`.

Volume uses `pactl` (PulseAudio/PipeWire) and follows sink changes. Battery
reads `/sys/class/power_supply` and hides itself when there is no battery.
The power menu calls logind over D-Bus and falls back to the session manager
for logging out. Toasts appear in the bottom-right corner, stack up to
`max_visible`, support actions, urgency and markup, and pause their timeout
while hovered. The tray speaks the XEmbed protocol.

## Development

### Try it without touching your session

Run the shell inside a throwaway Xephyr server:

```sh
./run-nested.sh            # 1366x768 nested server on :1
DESHELL_SCREEN=1280x800 ./run-nested.sh
```

The script starts Xephyr, a private D-Bus session, `xfwm4` with compositing
and then the shell. Power actions are refused inside (`DESHELL_SANDBOX=1`), so
a test can never suspend or power off the real machine.

Take a screenshot or drive the UI:

```sh
DISPLAY=:1 tools/shot.py /tmp/deshell.png

DISPLAY=:1 tools/xsend.py key super+space
DISPLAY=:1 tools/xsend.py type "thun"
DISPLAY=:1 tools/xsend.py key Return
DISPLAY=:1 tools/xsend.py click 23 17
```

To try the notification daemon, send a toast into the nested session:

```sh
BUS=$(tr '\0' '\n' < /proc/$(pgrep -f '[p]ython3 -m deshell')/environ \
  | sed -n 's/^DBUS_SESSION_BUS_ADDRESS=//p')
DBUS_SESSION_BUS_ADDRESS=$BUS notify-send "Title" "Body"
```

To try the tray without installing anything:

```sh
DISPLAY=:1 tools/tray_client.py 30
```

### Tests

```sh
python3 -m unittest discover -s tests -t .
```

The tests need no display and cover config merging/validation, colour parsing
and CSS generation, accelerator parsing, launcher match ranking, battery sysfs
parsing, volume formatting, logind argument handling, notification
parsing/timeouts and tray selection naming.

### Source layout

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

### Design notes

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

## Status

0.1.1 — feature-complete for the planned scope: panel, launcher, system
controls, notifications and tray. A custom window manager, Wayland support and
compositor blur are intentionally out of scope.

## Changelog

Release notes live in [CHANGELOG.md](CHANGELOG.md).

## Reporting bugs

Use the [issue tracker](https://github.com/qqqqr250/deshell/issues). The bug
template asks for the version, environment and `deshell --debug` output.
Pull requests are welcome; run the test suite first.

## License

MIT — see [LICENSE](LICENSE).
