# deshell

A small desktop shell for X11, written in Python 3 + GTK3. It provides the
pieces a desktop environment needs on top of an existing window manager:

- a dock panel that reserves screen space (EWMH struts)
- workspace switcher and taskbar backed by libwnck
- a searchable application launcher with a global hotkey
- a wallpaper/desktop layer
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
| M4 | Battery, volume, power menu | planned |
| M5 | Notification daemon | planned |
| M6 | XEmbed system tray | planned |

## Requirements

Runtime (all present on a standard Linux Mint / Xfce install):

- Python 3.11+ (for `tomllib`)
- PyGObject with GTK 3, Gdk 3, GdkX11, Pango, Gio
- libwnck 3 introspection (`Wnck`)

Development only:

- `Xephyr` for the nested test server
- a window manager inside the nested server (the harness uses `xfwm4`)

No pip packages, no `-dev` headers and no `sudo` are needed.

## Running

```sh
./run-nested.sh            # 1366x768 nested server on :1
DESHELL_SCREEN=1280x800 ./run-nested.sh
```

Inside the nested server the script starts a private D-Bus session, `xfwm4`
with compositing, then the shell. Screenshots of the nested display:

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
right = ["clock"]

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
```

Panel modules are pluggable: add a class to `deshell/panel/modules/` and
register it in `BUILTIN`. Unknown module names are skipped with a warning.

## Tests

```sh
python3 -m unittest discover -s tests -t .
```

The tests cover config merging/validation, colour parsing and CSS generation,
accelerator parsing and launcher match ranking. They need no display.

## Layout

```
deshell/
├── __main__.py        entry point
├── app.py             wiring: display, theme, surfaces, lifecycle
├── config.py          defaults, TOML merge, validation
├── theme.py           CSS generation, colour helpers
├── x11.py             ctypes Xlib: struts and atoms
├── hotkeys.py         XGrabKey on a private connection + GLib bridge
├── launcher.py        app grid, ranking search, launching
├── desktop.py         wallpaper / gradient surface
├── session.py         single-instance lock, signal handling
└── panel/
    ├── panel.py       dock window, layout, strut application
    └── modules/       clock, workspaces, tasklist, launcher button
tools/
├── shot.py            root-window screenshot
└── xsend.py           XTest input synthesis for tests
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

## License

MIT — see [LICENSE](LICENSE).
