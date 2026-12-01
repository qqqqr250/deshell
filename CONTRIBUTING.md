# Development

Notes for working on deshell. For installing and using it, see the
[README](README.md).

## Install from a checkout

```sh
./install.sh              # install into ~/.local
./install.sh --autostart  # also start at login
./install.sh --uninstall  # remove the installed files, keep the config
```

A piped install downloads the source tarball. `DESHELL_REF` selects a branch
or tag; the default is `main`:

```sh
curl -fsSL https://raw.githubusercontent.com/qqqqr250/deshell/v0.1.1/install.sh \
  | DESHELL_REF=main bash
```

Manual copies work too: download a
[tarball](https://github.com/qqqqr250/deshell/archive/refs/tags/v0.1.1.tar.gz)
or `git clone https://github.com/qqqqr250/deshell.git`.

## Try it without touching your session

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

Send a notification into the nested session:

```sh
BUS=$(tr '\0' '\n' < /proc/$(pgrep -f '[p]ython3 -m deshell')/environ \
  | sed -n 's/^DBUS_SESSION_BUS_ADDRESS=//p')
DBUS_SESSION_BUS_ADDRESS=$BUS notify-send "Title" "Body"
```

Try the tray without installing anything:

```sh
DISPLAY=:1 tools/tray_client.py 30
```

## Tests

```sh
python3 -m unittest discover -s tests -t .
```

The tests need no display and cover config merging/validation, colour parsing
and CSS generation, accelerator parsing, launcher match ranking, battery sysfs
parsing, volume formatting, logind argument handling, notification
parsing/timeouts and tray selection naming.

## Source layout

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

## Design notes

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

## Releasing

1. Bump `__version__` in `deshell/__init__.py` and add a `CHANGELOG.md` entry.
2. Run the tests.
3. Commit, tag (`vX.Y.Z`) and push the tag.
4. Create a GitHub release from the tag.
