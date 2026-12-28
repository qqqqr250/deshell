"""Launcher: a searchable application grid, shown as a centred card.

Recently used applications are shown first while the search box is empty, the
category chips narrow the grid down to one application category, and each tile
has a right-click menu to launch it or hide it from the launcher.
"""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Gio", "2.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

from .config import CONFIG_HOME, LauncherConfig  # noqa: E402

log = logging.getLogger(__name__)

ICON_PIXELS = 48
COLUMNS = 6
CARD_TOP = 72
SEARCH_HINT = "Search applications…"

USAGE_PATH = CONFIG_HOME / "deshell" / "usage.json"
HIDDEN_PATH = CONFIG_HOME / "deshell" / "hidden_apps.json"

CATEGORY_ORDER = (
    "Network",
    "Office",
    "Graphics",
    "AudioVideo",
    "Game",
    "Development",
    "System",
    "Utility",
    "Settings",
    "Education",
    "Science",
)
CATEGORY_LABELS = {
    "Network": "Internet",
    "AudioVideo": "Sound & Video",
    "Game": "Games",
    "Utility": "Utilities",
}


@dataclass
class AppEntry:
    info: Gio.AppInfo
    key: str
    name: str
    haystack: str
    categories: tuple[str, ...] = ()


def _load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write_json(path, data) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        log.warning("could not write %s: %s", path, exc)


def load_usage() -> dict[str, dict]:
    data = _load_json(USAGE_PATH, {})
    usage: dict[str, dict] = {}
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, dict):
                try:
                    usage[str(key)] = {
                        "count": int(value.get("count", 0)),
                        "last": float(value.get("last", 0.0)),
                    }
                except (TypeError, ValueError):
                    continue
    return usage


def save_usage(usage: dict[str, dict]) -> None:
    _write_json(USAGE_PATH, usage)


def load_hidden() -> set[str]:
    data = _load_json(HIDDEN_PATH, [])
    if isinstance(data, list):
        return {str(item) for item in data}
    return set()


def save_hidden(keys: set[str]) -> None:
    _write_json(HIDDEN_PATH, sorted(keys))


def _categories(info: Gio.AppInfo) -> list[str]:
    try:
        raw = info.get_categories() or []
    except Exception:
        return []
    if isinstance(raw, str):
        return [part for part in raw.replace(";", " ").split() if part]
    return [str(part) for part in raw if part]


def load_apps(hidden: set[str] | None = None) -> list[AppEntry]:
    entries: list[AppEntry] = []
    seen: set[str] = set()
    hidden = hidden or set()
    for info in Gio.AppInfo.get_all():
        try:
            if not info.should_show():
                continue
            name = info.get_display_name() or info.get_name()
        except Exception:
            continue
        if not name:
            continue
        key = info.get_id() or name
        if key in seen or key in hidden:
            continue
        seen.add(key)
        keywords = " ".join(info.get_keywords() or [])
        haystack = " ".join(
            part for part in (name, info.get_generic_name() or "", keywords) if part
        ).casefold()
        entries.append(
            AppEntry(
                info=info,
                key=key,
                name=name,
                haystack=haystack,
                categories=tuple(_categories(info)),
            )
        )
    entries.sort(key=lambda entry: entry.name.casefold())
    return entries


class Launcher(Gtk.Window):
    def __init__(self, cfg: LauncherConfig) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.cfg = cfg
        self._usage = load_usage()
        self._hidden = load_hidden()
        self._apps = load_apps(self._hidden)
        self._ordered: list[AppEntry] = list(self._apps)
        self._child_by_key: dict[str, Gtk.FlowBoxChild] = {}
        self._category = "All"
        self._cat_buttons: dict[str, Gtk.ToggleButton] = {}
        self._menu: Gtk.Menu | None = None

        self.set_name("launcher")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_modal(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)

        self._build_ui()
        self._place()

        self.connect("key-press-event", self._on_key_press)
        self.connect("focus-out-event", self._on_focus_out)
        self.connect("delete-event", self._on_delete)

    # -- construction --------------------------------------------------

    def _build_ui(self) -> None:
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        outer.set_margin_top(16)
        outer.set_margin_bottom(16)
        outer.set_margin_start(16)
        outer.set_margin_end(16)
        self.add(outer)

        self._search = Gtk.SearchEntry()
        self._search.set_placeholder_text(SEARCH_HINT)
        self._search.get_style_context().add_class("launcher-entry")
        self._search.connect("search-changed", self._on_search_changed)
        self._search.connect("activate", self._on_search_activate)
        self._search.connect("key-press-event", self._on_entry_key)
        outer.pack_start(self._search, False, False, 0)

        self._cat_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self._cat_bar.get_style_context().add_class("launcher-cats")
        self._build_category_buttons()
        outer.pack_start(self._cat_bar, False, False, 0)

        self._empty = Gtk.Label(label="No applications found")
        self._empty.get_style_context().add_class("launcher-empty")
        self._empty.set_no_show_all(True)
        outer.pack_start(self._empty, False, False, 0)

        self.flow = Gtk.FlowBox()
        self.flow.set_valign(Gtk.Align.START)
        self.flow.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.flow.set_homogeneous(True)
        self.flow.set_max_children_per_line(COLUMNS)
        self.flow.set_min_children_per_line(COLUMNS)
        self.flow.set_row_spacing(4)
        self.flow.set_column_spacing(4)
        self.flow.connect("child-activated", self._on_child_activated)
        self.flow.connect("key-press-event", self._on_flow_key)
        self.flow.connect("button-press-event", self._on_flow_button)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_overlay_scrolling(True)
        scroller.add(self.flow)
        outer.pack_start(scroller, True, True, 0)

        self._rebuild_children()

    def _rebuild_children(self) -> None:
        for child in self.flow.get_children():
            self.flow.remove(child)
        self._child_by_key = {}
        for entry in self._apps:
            child = self._make_child(entry)
            self._child_by_key[entry.key] = child
            self.flow.add(child)
        self.flow.show_all()

    # -- categories and usage ------------------------------------------

    def _build_category_buttons(self) -> None:
        for child in self._cat_bar.get_children():
            self._cat_bar.remove(child)
            child.destroy()
        self._cat_buttons = {}
        present: set[str] = set()
        for entry in self._apps:
            present.update(entry.categories)
        if self._category != "All" and self._category not in present:
            self._category = "All"
        names = ["All"]
        names.extend(name for name in CATEGORY_ORDER if name in present)
        names.extend(sorted(present - set(CATEGORY_ORDER)))
        for name in names:
            button = Gtk.ToggleButton(label=CATEGORY_LABELS.get(name, name))
            button.set_relief(Gtk.ReliefStyle.NONE)
            button.set_can_focus(False)
            button.get_style_context().add_class("launcher-cat")
            button.set_active(name == self._category)
            button.connect("toggled", self._on_category_toggled, name)
            self._cat_bar.pack_start(button, False, False, 0)
            self._cat_buttons[name] = button
        self._cat_bar.show_all()

    def _on_category_toggled(self, button: Gtk.ToggleButton, name: str) -> None:
        if not button.get_active():
            return
        self._category = name
        for other_name, other in self._cat_buttons.items():
            if other_name != name and other.get_active():
                other.set_active(False)
        self._apply_filter(self._search.get_text())

    def _matches_category(self, entry: AppEntry) -> bool:
        return self._category == "All" or self._category in entry.categories

    def _usage_count(self, key: str) -> int:
        return int(self._usage.get(key, {}).get("count", 0))

    def _record_usage(self, key: str) -> None:
        item = self._usage.setdefault(key, {"count": 0, "last": 0.0})
        item["count"] = int(item.get("count", 0)) + 1
        item["last"] = time.time()
        if len(self._usage) > 200:
            oldest = sorted(
                self._usage, key=lambda k: self._usage[k].get("last", 0.0)
            )
            for old_key in oldest[: len(self._usage) - 200]:
                self._usage.pop(old_key, None)
        save_usage(self._usage)

    def _hide_app(self, key: str) -> None:
        self._hidden.add(key)
        save_hidden(self._hidden)
        self._apps = load_apps(self._hidden)
        self._rebuild_children()
        self._build_category_buttons()
        self._apply_filter(self._search.get_text())

    def _on_flow_button(self, _flow, event) -> bool:
        if event.button != 3:
            return False
        try:
            child = self.flow.get_child_at_pos(int(event.x), int(event.y))
        except Exception:
            child = None
        key = getattr(child, "app_key", None) if child is not None else None
        if not key:
            return False
        entry = next((item for item in self._apps if item.key == key), None)
        if entry is None:
            return False
        menu = Gtk.Menu()
        menu.get_style_context().add_class("desktop-menu")
        launch_item = Gtk.MenuItem(label=f"Launch {entry.name}")
        launch_item.connect("activate", lambda *_a: self._launch(key))
        hide_item = Gtk.MenuItem(label="Hide from Launcher")
        hide_item.connect("activate", lambda *_a: self._hide_app(key))
        menu.append(launch_item)
        menu.append(hide_item)
        menu.show_all()
        self._menu = menu
        menu.popup_at_pointer(event)
        return True

    def _make_child(self, entry: AppEntry) -> Gtk.FlowBoxChild:
        child = Gtk.FlowBoxChild()
        child.app_key = entry.key  # type: ignore[attr-defined]
        child.get_style_context().add_class("launcher-item")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_size_request(96, 96)

        icon = None
        try:
            icon = entry.info.get_icon()
        except Exception:
            icon = None
        if icon is not None:
            image = Gtk.Image.new_from_gicon(icon, Gtk.IconSize.DIALOG)
        else:
            image = Gtk.Image.new_from_icon_name(
                "application-x-executable", Gtk.IconSize.DIALOG
            )
        image.set_pixel_size(ICON_PIXELS)
        box.pack_start(image, False, False, 0)

        label = Gtk.Label(label=entry.name)
        label.get_style_context().add_class("launcher-label")
        label.set_ellipsize(Pango.EllipsizeMode.END)
        label.set_justify(Gtk.Justification.CENTER)
        label.set_max_width_chars(16)
        label.set_lines(2)
        box.pack_start(label, False, False, 0)

        child.add(box)
        return child

    def _place(self) -> None:
        geo = self.get_screen().get_monitor_geometry(0)
        width = min(int(self.cfg.width), max(360, geo.width - 80))
        height = min(int(self.cfg.height), max(240, geo.height - 160))
        self.set_default_size(width, height)
        self.move(geo.x + (geo.width - width) // 2, geo.y + CARD_TOP)

    # -- visibility ----------------------------------------------------

    def toggle(self) -> None:
        if self.get_visible():
            self.hide()
        else:
            self.open()

    def open(self) -> None:
        self._search.set_text("")
        self._apply_filter("")
        self.show_all()
        self.present()
        self._search.grab_focus()
        # present() may not have made the window active yet; retry once the
        # main loop has processed the map/focus round trip.
        GLib.idle_add(self._focus_search)

    def _focus_search(self) -> bool:
        if self.get_visible():
            self._search.grab_focus()
        return False

    def _on_delete(self, *_args) -> bool:
        self.hide()
        return True

    def _on_focus_out(self, *_args) -> bool:
        GLib.timeout_add(120, self._hide_if_inactive)
        return False

    def _hide_if_inactive(self) -> bool:
        if self.get_visible() and not self.is_active():
            self.hide()
        return False

    # -- filtering -----------------------------------------------------

    def _apply_filter(self, query: str) -> None:
        needle = query.strip().casefold()
        base = [entry for entry in self._apps if self._matches_category(entry)]

        if needle:
            ordered = [entry for entry in base if needle in entry.haystack]
            # Prefix matches on the visible name beat substring matches, which
            # beat matches that only hit keywords or the generic name; the
            # most frequently used applications win remaining ties.
            ordered.sort(
                key=lambda entry: (
                    self._score(entry.name, needle),
                    -self._usage_count(entry.key),
                    entry.name.casefold(),
                )
            )
        else:
            # Recently used applications first, then alphabetical order.
            used = [
                entry
                for entry in base
                if entry.key in self._usage and self._usage[entry.key]["last"] > 0
            ]
            used.sort(
                key=lambda entry: (
                    -self._usage[entry.key]["last"],
                    -self._usage[entry.key]["count"],
                    entry.name.casefold(),
                )
            )
            used_keys = {entry.key for entry in used}
            ordered = used + [entry for entry in base if entry.key not in used_keys]
        self._ordered = ordered

        # FlowBox does not support reordering or reliable post-filter
        # selection, so the grid is rebuilt in ranked order. Widgets are
        # cached, so this is a reparent rather than a reconstruct.
        for child in self.flow.get_children():
            self.flow.remove(child)
        for entry in ordered:
            self.flow.add(self._child_by_key[entry.key])
        self.flow.show_all()

        self._empty.set_visible(not ordered)
        if ordered:
            GLib.idle_add(self._select, self._child_by_key[ordered[0].key])
        else:
            self.flow.unselect_all()

    def _select(self, child: Gtk.FlowBoxChild) -> bool:
        self.flow.select_child(child)
        return False

    @staticmethod
    def _score(name: str, needle: str) -> int:
        folded = name.casefold()
        if folded.startswith(needle):
            return 0
        if needle in folded:
            return 1
        return 2

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self._apply_filter(entry.get_text())

    # -- keyboard ------------------------------------------------------

    def _on_key_press(self, _window, event) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        return False

    def _on_entry_key(self, _entry, event) -> bool:
        if event.keyval in (Gdk.KEY_Down, Gdk.KEY_Tab):
            self.flow.grab_focus()
            return True
        return False

    def _on_flow_key(self, _flow, event) -> bool:
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self._activate_selected()
            return True
        if event.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        return False

    def _on_search_activate(self, _entry) -> None:
        self._activate_selected()

    def _on_child_activated(self, _flow, child) -> None:
        self._launch(child.app_key)  # type: ignore[attr-defined]

    def _activate_selected(self) -> None:
        selected = self.flow.get_selected_children()
        if selected:
            key = selected[0].app_key  # type: ignore[attr-defined]
            if any(entry.key == key for entry in self._ordered):
                self._launch(key)
                return
        if self._ordered:
            self._launch(self._ordered[0].key)

    # -- launching -----------------------------------------------------

    def _launch(self, key: str) -> None:
        entry = next((e for e in self._apps if e.key == key), None)
        if entry is None:
            return
        self._record_usage(key)
        try:
            context = Gdk.AppLaunchContext()
            context.set_timestamp(Gtk.get_current_event_time())
            entry.info.launch([], context)
        except Exception:
            log.exception("could not launch %s", entry.name)
        self.hide()
