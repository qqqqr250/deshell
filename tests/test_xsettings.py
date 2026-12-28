"""XSETTINGS wire format and the values published for a theme."""

from __future__ import annotations

import struct
import unittest

from deshell.config import ThemeConfig
from deshell.xsettings import build_settings, settings_for_theme


def parse_settings(data: bytes) -> dict[str, object]:
    """Parse the property the way GTK's xsettings-client.c does."""
    assert data[0] == 0  # LSBFirst
    serial, count = struct.unpack_from("<II", data, 4)
    pos = 12
    parsed: dict[str, object] = {}
    for _ in range(count):
        kind = data[pos]
        pos += 2
        (name_len,) = struct.unpack_from("<H", data, pos)
        pos += 2
        name = data[pos : pos + name_len - 1].decode()
        pos += (name_len + 3) // 4 * 4
        (last,) = struct.unpack_from("<I", data, pos)
        pos += 4
        assert last == serial
        if kind == 0:
            value, = struct.unpack_from("<I", data, pos)
            pos += 4
        elif kind == 1:
            (length,) = struct.unpack_from("<I", data, pos)
            pos += 4
            value = data[pos : pos + length - 1].decode()
            pos += (length + 3) // 4 * 4
        else:
            value = struct.unpack_from("<HHHH", data, pos)
            pos += 8
        parsed[name] = value
    assert pos == len(data), (pos, len(data))
    return parsed


class XSettingsTests(unittest.TestCase):
    def test_build_settings_layout(self) -> None:
        data = build_settings(
            [
                ("Net/ThemeName", "Adwaita"),
                ("Gtk/ApplicationPreferDarkTheme", 1),
                ("Gtk/Color", (1, 2, 3)),
            ],
            serial=7,
        )
        self.assertEqual(data[0], 0)
        self.assertEqual(
            parse_settings(data),
            {
                "Net/ThemeName": "Adwaita",
                "Gtk/ApplicationPreferDarkTheme": 1,
                "Gtk/Color": (1, 2, 3, 0xFFFF),
            },
        )

    def test_dark_variant_is_published(self) -> None:
        settings = dict(settings_for_theme(ThemeConfig()))
        self.assertEqual(settings["Net/ThemeName"], "Adwaita:dark")
        self.assertEqual(settings["Gtk/ApplicationPreferDarkTheme"], 1)

    def test_explicit_theme_name_and_light_preference(self) -> None:
        light = ThemeConfig(gtk_theme="HighContrast", prefer_dark=False)
        self.assertEqual(
            dict(settings_for_theme(light))["Net/ThemeName"], "HighContrast"
        )
        dark = ThemeConfig(gtk_theme="Adwaita:dark", prefer_dark=True)
        self.assertEqual(
            dict(settings_for_theme(dark))["Net/ThemeName"], "Adwaita:dark"
        )


if __name__ == "__main__":
    unittest.main()
