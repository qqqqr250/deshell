# Changelog

All notable changes to deshell are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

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

[0.1.1]: https://github.com/qqqqr250/deshell/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/qqqqr250/deshell/releases/tag/v0.1.0
