"""Application wiring: display, theme, X11 connection, surfaces."""

from __future__ import annotations

import logging

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

from . import __version__, theme  # noqa: E402
from .config import ShellConfig  # noqa: E402
from .hotkeys import Hotkey  # noqa: E402
from .launcher import Launcher  # noqa: E402
from .panel.panel import Panel  # noqa: E402
from .x11 import X11  # noqa: E402

log = logging.getLogger(__name__)


class Shell:
    def __init__(self, cfg: ShellConfig) -> None:
        self.cfg = cfg
        Gtk.init(None)

        self.screen = Gdk.Screen.get_default()
        if self.screen is None:
            raise RuntimeError("cannot open display")

        theme.install(self.screen, cfg.theme)
        self.x11 = X11()
        self.panel = Panel(cfg.panel, self.x11)
        self.launcher = Launcher(cfg.launcher)
        self.panel.on_launcher = self.launcher.toggle
        self.hotkey = Hotkey(cfg.launcher.hotkey, self.launcher.toggle)
        self.hotkey.start()

        display = Gdk.Display.get_default()
        name = display.get_name() if display is not None else "?"
        log.info("deshell %s on display %s", __version__, name)

    def run(self) -> None:
        self.panel.show_all()
        try:
            Gtk.main()
        finally:
            self.x11.close()
