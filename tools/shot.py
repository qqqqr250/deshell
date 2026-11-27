#!/usr/bin/env python3
"""Save a PNG of the whole root window.

    DISPLAY=:1 tools/shot.py /tmp/deshell.png
"""

from __future__ import annotations

import sys

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else "shot.png"
    Gtk.init(None)
    root = Gdk.get_default_root_window()
    if root is None:
        print("shot: no display", file=sys.stderr)
        return 1
    width, height = root.get_width(), root.get_height()
    pixbuf = Gdk.pixbuf_get_from_window(root, 0, 0, width, height)
    if pixbuf is None:
        print("shot: could not grab root window", file=sys.stderr)
        return 1
    pixbuf.savev(out, "png", [], [])
    print(f"shot: {out} {width}x{height}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
