"""pactl output parsing and volume icon selection."""

from __future__ import annotations

import unittest

from deshell.panel.modules.volume import icon_name, parse_mute, parse_volume

SAMPLE = (
    "Volume: front-left: 58982 /  90% / -2.75 dB,   "
    "front-right: 58982 /  90% / -2.75 dB\n"
    "        balance 0.00\n"
)


class VolumeParsingTests(unittest.TestCase):
    def test_parse_volume(self) -> None:
        self.assertEqual(parse_volume(SAMPLE), 90)

    def test_parse_volume_single_digit(self) -> None:
        self.assertEqual(parse_volume("Volume: mono: 6554 / 10% / -60.00 dB"), 10)

    def test_parse_volume_garbage(self) -> None:
        self.assertIsNone(parse_volume("no volume here"))

    def test_parse_mute(self) -> None:
        self.assertFalse(parse_mute("Mute: no"))
        self.assertTrue(parse_mute("Mute: yes"))
        self.assertIsNone(parse_mute("Mute: maybe"))

    def test_icon_levels(self) -> None:
        self.assertEqual(icon_name(0, False), "audio-volume-muted-symbolic")
        self.assertEqual(icon_name(90, True), "audio-volume-muted-symbolic")
        self.assertEqual(icon_name(10, False), "audio-volume-low-symbolic")
        self.assertEqual(icon_name(50, False), "audio-volume-medium-symbolic")
        self.assertEqual(icon_name(90, False), "audio-volume-high-symbolic")


if __name__ == "__main__":
    unittest.main()
