#!/usr/bin/env python3
"""Minimal XEmbed tray client for testing the panel's tray.

    DISPLAY=:1 tools/tray_client.py [seconds]

``Gtk.StatusIcon`` implements the system tray protocol (dock request,
XEMBED messages), so it exercises the manager exactly like nm-applet would.
Exits after the given number of seconds, or runs until killed.
"""

from __future__ import annotations

import sys

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk


def main() -> int:
    icon = Gtk.StatusIcon()
    icon.set_from_icon_name("applications-internet")
    icon.set_tooltip_text("deshell tray test")
    icon.connect("activate", lambda *_: print("activate", flush=True))
    icon.connect("popup-menu", lambda *_: print("popup-menu", flush=True))
    icon.set_visible(True)
    if len(sys.argv) > 1:
        GLib.timeout_add(int(float(sys.argv[1]) * 1000), Gtk.main_quit)
    Gtk.main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
