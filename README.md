# deshell

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/qqqqr250/deshell)](https://github.com/qqqqr250/deshell/releases/latest)

deshell is a small **desktop environment for X11**. It provides the panel,
application launcher, desktop icons and desktop menu, lock screen,
notifications and notification centre, system controls, system monitor, a
system tray, global hotkeys, OSD, screenshots, window tiling, workspace
overview, clipboard history, XDG autostart and an XSETTINGS manager on top of
an existing window manager.

It is **not** a window manager. It runs next to Xfwm4, Mutter, i3, Openbox or
another WM and only needs an X11 session.

![deshell panel, taskbar and tray](docs/screenshots/desktop.png)

## Features

| | |
|---|---|
| **Panel** | Top or bottom bar with workspaces, a taskbar, a clock and modules (volume, memory, dim, system monitor, network, battery, tray, notification bell, clock, power) |
| **Launcher** | Opens on `Super+Space` with ranked search, recently used apps, category chips, a `>` command palette, a per-tile menu (Launch / Hide from Launcher) and network-aware ordering (offline hides online-only apps) |
| **Dim mode** | Low-glare panel palette and slower background polling: `dim` pill on the panel, `deshell --dim`, `>dim` |
| **Memory** | RAM and zram compression indicator with pressure colours, top memory processes and a Free Page Cache button |
| **Desktop** | Wallpaper or generated gradient, Home, Trash and `~/Desktop` icons, right-click desktop menu, Open With, Rename, Move to Trash, Properties |
| **Windows** | Tiling (`Super+Left/Right/Up/Down`), move a window between desktops (`Super+Shift+Left/Right`), workspace overview (`Super+W`) |
| **Lock screen** | Fullscreen PAM lock on every monitor; idle lock, lock on suspend, `ScreenSaver` D-Bus service, notification suppression while locked |
| **Notifications** | `org.freedesktop.Notifications` daemon with toasts, actions, markup and urgency; history centre with Do Not Disturb (bell on the panel) |
| **System controls** | Volume and brightness keys with an OSD, power menu through logind, DPMS blanking after idle |
| **System monitor** | Panel CPU and temperature indicator with a popup showing load, temperature, network rates and uptime |
| **Tools** | Screenshots (full, region selection, delayed) copied to the clipboard, clipboard history (`Super+V`) |
| **Session** | XDG autostart, XSETTINGS theme for GTK apps, global hotkeys, single-instance lock |
| **Tray** | XEmbed, works with nm-applet and blueman |

Python 3 + GTK3, configured with one TOML file.

## Install

No sudo and no pip:

```sh
curl -fsSL https://raw.githubusercontent.com/qqqqr250/deshell/v0.2.1/install.sh | bash
deshell
```

Stop `xfce4-panel` first if it is running. If `deshell` is not found, run
`~/.local/bin/deshell` or add `~/.local/bin` to `PATH`.

<details>
<summary>Autostart, uninstall, other branches</summary>

```sh
INSTALL=https://raw.githubusercontent.com/qqqqr250/deshell/v0.2.1/install.sh

# start at login
curl -fsSL "$INSTALL" | bash -s -- --autostart

# remove (config is kept)
curl -fsSL "$INSTALL" | bash -s -- --uninstall

# install another tag or branch
curl -fsSL "$INSTALL" | DESHELL_REF=main bash
```

From a checkout, `./install.sh` does the same without downloading.

</details>

## Requirements

An **X11** session (Wayland is not supported) and:

- Python 3.11+
- GTK 3 with PyGObject (`python3-gi`, `gir1.2-gtk-3.0`) and Cairo
  (`python3-cairo`, `python3-gi-cairo`)
- libwnck 3 (`gir1.2-wnck-3.0`)

Optional, for the features that use them (missing tools are skipped):

- libpam (`libpam0g`) for the lock screen password check
- libXss (`libxss1`) for idle locking and DPMS blanking
- `xterm`, `pcmanfm` for the terminal and files actions
- `pactl` (pulseaudio-utils / pipewire-pulse) and `xrandr` for the volume and
  brightness keys
- a settings application (`moth-settings`, `gnome-control-center`,
  `systemsettings`, `xfce4-settings-manager`, `cinnamon-settings`, ...) for
  the Settings entry; `moth-settings` additionally gets the wallpaper and
  display shortcuts on the desktop menu
- `mothctl` / `moth-settings` (MOTH OS control tools) enable the extra
  command-palette entries (`>wifi`, `>ssh`, `>status`, `>firewall`, `>cocoon`,
  `>lamp`, `>presets`, ...) and the mothctl page-cache drop; without them
  those commands are simply hidden

The installer checks the core runtime and names the packages to install if
missing.

## Command line

```sh
deshell                      # start the desktop
deshell --lock               # lock the running session
deshell --dnd on|off|toggle|status
deshell --dim on|off|toggle|status
deshell --screenshot [--region] [--delay SECONDS]
```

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
| `[panel]` | Position, height, margin and which modules go left/center/right (`volume`, `memory`, `dim`, `system`, `net`, `battery`, `tray`, `notify`, `clock`, `power`, ...) |
| `[theme]` | Accent colour, background, text colours, font, and the GTK theme / dark preference / icon theme / font published through XSETTINGS |
| `[launcher]` | Global hotkey and window size |
| `[desktop]` | Wallpaper image or gradient colours; icons, icon size, Home and Trash toggles |
| `[lock]` | Lock screen on/off, idle minutes (0 disables), clock |
| `[hotkeys]` | Global shortcuts: lock, terminal, files, show desktop, overview, clipboard, screenshots (full/region/delayed), tiling, workspace moves, volume and brightness keys (empty string disables) |
| `[session]` | `autostart` to launch XDG autostart applications |
| `[power]` | `dpms_minutes`: turn the display off after idle (0 disables) |
| `[screenshot]` | Delay for the delayed screenshot hotkey, clipboard copy |
| `[notifications]` | Timeout, maximum visible toasts and history size |

## License

MIT — see [LICENSE](LICENSE).
