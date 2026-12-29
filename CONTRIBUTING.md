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
curl -fsSL https://raw.githubusercontent.com/qqqqr250/deshell/v0.2.1/install.sh \
  | DESHELL_REF=main bash
```

Manual copies work too: download a
[tarball](https://github.com/qqqqr250/deshell/archive/refs/tags/v0.2.1.tar.gz)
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

The tests need no display and cover config merging/validation/migration,
colour parsing and CSS generation, accelerator parsing, launcher match
ranking, battery sysfs parsing, volume formatting, logind argument handling,
notification parsing/timeouts, tray selection naming, XDG autostart parsing
and field-code expansion, the freedesktop trash helper, the Do Not Disturb
and Dim flag files, `/proc` and `/sys` system monitor parsing, the XSETTINGS
wire format, memory/zram parsing and pressure levels, network mode detection
and launcher ordering, and the command palette's availability rules and
argument building.

## Source layout

```
install.sh            user-level installer (no sudo, no pip)
CHANGELOG.md          release notes
.github/              issue templates, pull request template, test workflow
deshell/
├── __main__.py        entry point and CLI (--lock, --dnd, --dim, --screenshot)
├── app.py             wiring: display, theme, surfaces, session services
├── config.py          defaults, TOML merge, validation, migration
├── theme.py           CSS generation, colour helpers
├── x11.py             ctypes Xlib: struts, atoms and EWMH client messages
├── hotkeys.py         XGrabKey on a private connection + GLib bridge
├── launcher.py        app grid, ranking search, recent apps, categories,
│                      `>` command palette, network-aware ordering
├── commands.py        command palette table and argument building
├── netmode.py         online / weak / offline detection and ordering
├── lowpower.py        Dim / Low-Power flag file
├── meminfo.py         /proc/meminfo, zram and per-process RSS readers
├── desktop.py         wallpaper / gradient surface
├── desktop_icons.py   desktop icons and the right-click desktop menu
├── trash.py           freedesktop.org trash helper
├── actions.py         terminal/files/settings, show desktop, volume,
│                      brightness, power confirmations
├── logind.py          power actions over D-Bus, sandbox guard
├── lock.py            fullscreen PAM lock screen
├── pam.py             libpam bindings (login service)
├── screensaver.py     org.freedesktop.ScreenSaver, idle monitor, logind
│                      watcher, DPMS manager
├── xsettings.py       XSETTINGS manager for GTK applications
├── autostart.py       XDG autostart entries
├── notifications.py   org.freedesktop.Notifications service
├── notification_ui.py toast windows and stacking
├── notify_center.py   notification history and Do Not Disturb
├── dnd.py             Do Not Disturb flag file
├── osd.py             volume / brightness on-screen display
├── screenshot.py      full, region and delayed screenshots
├── clipboard.py       clipboard history and picker
├── windowops.py       EWMH tiling, workspace moves, workspace overview
├── systemmon.py       /proc and /sys probes (CPU, load, net, temp, uptime)
├── tray.py            XEmbed tray selection manager
├── session.py         single-instance lock, signal handling
└── panel/
    ├── panel.py       dock window, layout, strut application
    ├── popup.py       popup surface below the panel
    └── modules/       clock, workspaces, tasklist, launcher, volume,
                       memory, dim, battery, tray, power, system, notify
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
- **Lock screen** is one fullscreen window per monitor that grabs the
  keyboard and pointer, so the window manager's shortcuts do not fire over
  it. Passwords are checked with libpam's `login` service on a worker thread
  (`pam.authenticate`), which keeps the GTK loop responsive; when libpam is
  missing the lock screen explains that instead of unlocking. The shell also
  owns `org.freedesktop.ScreenSaver` and listens for logind's `Lock` signal
  and `PrepareForSleep`, so `xdg-screensaver lock`, `loginctl lock-session`
  and suspend all lock the session.
- **XSETTINGS** is spoken directly (no xsettings-daemon): the shell owns
  `_XSETTINGS_S<screen>` and stores the serialised settings in
  `_XSETTINGS_SETTINGS`. GTK3 has no XSETTINGS name for
  `gtk-application-prefer-dark-theme`, so the dark variant is published as a
  `Name:variant` theme name (for example `Adwaita:dark`).
- **Screenshots** use `Gdk.pixbuf_get_from_window` on the root window; region
  selection is an override-redirect fullscreen window that follows a rubber
  band rectangle and closes on Escape. The delayed capture waits on a GLib
  timeout before grabbing the screen again.
- **Window tiling and workspace moves** send `_NET_MOVERESIZE_WINDOW` and
  `_NET_WM_DESKTOP` client messages to the root window (EWMH), so they work
  with any EWMH window manager instead of depending on a specific WM's
  shortcuts. The workspace overview uses libwnck to list windows per
  workspace and switch to the clicked one.
- **Clipboard history** polls the X11 clipboard owner and reads the text
  selection when it changes; it is text-only by design (no images), which
  keeps it dependency-free.
- **Do Not Disturb** is a flag file (`~/.config/deshell/dnd`, override with
  `DESHELL_DND_FILE`). With the flag on, notifications still go to the
  history centre but no toast windows appear; `deshell --dnd on|off|toggle`
  changes it from scripts and keybindings.
- **Autostart** follows the XDG Desktop Application Autostart spec: entries
  from `~/.config/autostart` and `/etc/xdg/autostart`, `Hidden`, `OnlyShowIn`
  / `NotShowIn` (for `XDG_CURRENT_DESKTOP=deshell`), `TryExec`, user overrides
  and `X-GNOME-Autostart-Delay`. `autostart = false` in `[session]` turns it
  off.
- **Dim / Low-Power mode** is a flag file (`~/.config/moth/dim`, override with
  `MOTH_DIM_FILE`). The panel pill, `deshell --dim`, `>dim` and MOTH OS's
  `mothctl dim` all read and write the same file. While it is on, the panel
  gets the `dim` style class and the memory indicator polls `/proc` only
  every 30 seconds instead of every 5.
- **Command palette** entries live in `commands.py`. Built-in actions
  (`lock`, `dnd`, `shot`, `dim`, `ram`) run deshell itself; the `mothctl` /
  `moth-settings` actions are filtered out by `commands.available()` when
  those programs are missing, so the palette stays meaningful on any desktop.
  `>ram` first opens the memory popup through `Launcher.on_ram` and only
  falls back to `mothctl mem show` when no memory module is on the panel.
- **Network mode** (`netmode.py`) reads `/proc/net/route` and
  `/proc/net/wireless`: no default route means `offline` (online-only apps
  hidden, local tools first), a weak wireless-only default route means
  `weak` (online apps moved to the end). If `/proc/net/route` cannot be read
  the launcher stays `online` so it never hides applications on non-Linux
  hosts or in tests.

## Releasing

1. Bump `__version__` in `deshell/__init__.py` and add a `CHANGELOG.md` entry.
2. Run the tests.
3. Commit, tag (`vX.Y.Z`) and push the tag.
4. Create a GitHub release from the tag.
