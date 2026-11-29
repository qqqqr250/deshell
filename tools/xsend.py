#!/usr/bin/env python3
"""Synthesise input on an X display through the XTest extension.

    DISPLAY=:1 tools/xsend.py key super+space
    DISPLAY=:1 tools/xsend.py type "thun"
    DISPLAY=:1 tools/xsend.py click 683 200
    DISPLAY=:1 tools/xsend.py move 683 200
    DISPLAY=:1 tools/xsend.py key Return

Only used for testing the shell in the nested server.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import sys
import time

Display = ctypes.c_void_p

_x11 = ctypes.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
_xtst = ctypes.CDLL(ctypes.util.find_library("Xtst") or "libXtst.so.6")

_x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
_x11.XOpenDisplay.restype = Display
_x11.XCloseDisplay.argtypes = [Display]
_x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
_x11.XStringToKeysym.restype = ctypes.c_ulong
_x11.XKeysymToKeycode.argtypes = [Display, ctypes.c_ulong]
_x11.XKeysymToKeycode.restype = ctypes.c_ubyte
_x11.XFlush.argtypes = [Display]
_x11.XSync.argtypes = [Display, ctypes.c_int]

_xtst.XTestFakeKeyEvent.argtypes = [Display, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
_xtst.XTestFakeButtonEvent.argtypes = [Display, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
_xtst.XTestFakeMotionEvent.argtypes = [
    Display,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_ulong,
]

MODIFIERS = {
    "super": "Super_L",
    "ctrl": "Control_L",
    "control": "Control_L",
    "alt": "Alt_L",
    "shift": "Shift_L",
}

NAMED = {
    "return": "Return",
    "enter": "Return",
    "esc": "Escape",
    "escape": "Escape",
    "tab": "Tab",
    "down": "Down",
    "up": "Up",
    "space": "space",
    "backspace": "BackSpace",
}


def keycode(display, name: str) -> int:
    keysym = _x11.XStringToKeysym(name.encode())
    if not keysym:
        raise SystemExit(f"xsend: unknown key {name!r}")
    code = _x11.XKeysymToKeycode(display, keysym)
    if not code:
        raise SystemExit(f"xsend: no keycode for {name!r}")
    return code


def send_combo(display, combo: str) -> None:
    parts = [p for p in combo.split("+") if p]
    mods = [MODIFIERS[p.lower()] for p in parts[:-1] if p.lower() in MODIFIERS]
    key = parts[-1]
    key = NAMED.get(key.lower(), key)
    codes = [keycode(display, m) for m in mods]
    codes.append(keycode(display, key))
    for code in codes:
        _xtst.XTestFakeKeyEvent(display, code, True, 0)
        time.sleep(0.02)
    for code in reversed(codes):
        _xtst.XTestFakeKeyEvent(display, code, False, 0)
        time.sleep(0.02)


def type_text(display, text: str) -> None:
    for char in text:
        if char == " ":
            name = "space"
        elif char.isupper():
            _xtst.XTestFakeKeyEvent(display, keycode(display, "Shift_L"), True, 0)
            name = char.lower()
        else:
            name = char
        code = keycode(display, name)
        _xtst.XTestFakeKeyEvent(display, code, True, 0)
        time.sleep(0.015)
        _xtst.XTestFakeKeyEvent(display, code, False, 0)
        if char.isupper():
            _xtst.XTestFakeKeyEvent(display, keycode(display, "Shift_L"), False, 0)
        time.sleep(0.015)


def click(display, x: int, y: int) -> None:
    _xtst.XTestFakeMotionEvent(display, -1, x, y, 0)
    time.sleep(0.05)
    _xtst.XTestFakeButtonEvent(display, 1, True, 0)
    time.sleep(0.05)
    _xtst.XTestFakeButtonEvent(display, 1, False, 0)


def move(display, x: int, y: int) -> None:
    _xtst.XTestFakeMotionEvent(display, -1, x, y, 0)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    mode = sys.argv[1]
    display = _x11.XOpenDisplay(None)
    if not display:
        print("xsend: cannot open display", file=sys.stderr)
        return 1
    try:
        if mode == "key":
            send_combo(display, sys.argv[2])
        elif mode == "type":
            type_text(display, sys.argv[2])
        elif mode == "click":
            click(display, int(sys.argv[2]), int(sys.argv[3]))
        elif mode == "move":
            move(display, int(sys.argv[2]), int(sys.argv[3]))
        else:
            print(f"xsend: unknown mode {mode!r}", file=sys.stderr)
            return 2
        _x11.XSync(display, False)
        _x11.XFlush(display)
    finally:
        _x11.XCloseDisplay(display)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
