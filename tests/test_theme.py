"""Colour parsing and generated CSS."""

from __future__ import annotations

import unittest

from deshell.config import ThemeConfig
from deshell.theme import _rgba, build_css, parse_colour


class ThemeTests(unittest.TestCase):
    def test_parse_six_digit_hex(self) -> None:
        self.assertEqual(parse_colour("#7aa2f7"), (122, 162, 247))

    def test_parse_three_digit_hex(self) -> None:
        self.assertEqual(parse_colour("#fff"), (255, 255, 255))

    def test_parse_invalid_falls_back(self) -> None:
        self.assertEqual(parse_colour("not-a-colour"), (122, 162, 247))
        self.assertEqual(parse_colour("", (1, 2, 3)), (1, 2, 3))

    def test_rgba_string(self) -> None:
        self.assertEqual(_rgba("#7aa2f7", 0.2), "rgba(122, 162, 247, 0.2)")

    def test_css_contains_theme_values(self) -> None:
        css = build_css(ThemeConfig(accent="#ff8800", font_size="12pt"))
        self.assertIn("#ff8800", css)
        self.assertIn("12pt", css)
        self.assertIn(".ws-pill.active", css)
        self.assertIn("rgba(255, 136, 0, 0.2)", css)


if __name__ == "__main__":
    unittest.main()
