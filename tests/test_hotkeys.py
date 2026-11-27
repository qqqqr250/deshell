"""Accelerator parsing and launcher match ranking (no display needed)."""

from __future__ import annotations

import unittest

from deshell.hotkeys import MOD1_MASK, MOD4_MASK, SHIFT_MASK, parse_accelerator
from deshell.launcher import Launcher


class HotkeyTests(unittest.TestCase):
    def test_super_space(self) -> None:
        self.assertEqual(parse_accelerator("<Super>space"), (MOD4_MASK, "space"))

    def test_multiple_modifiers(self) -> None:
        mods, key = parse_accelerator("<Ctrl><Alt>t")
        self.assertEqual(key, "t")
        self.assertEqual(mods, (1 << 2) | MOD1_MASK)

    def test_named_key_case_is_preserved(self) -> None:
        self.assertEqual(parse_accelerator("<Super>Return"), (MOD4_MASK, "Return"))

    def test_shift(self) -> None:
        mods, key = parse_accelerator("<Shift><Super>space")
        self.assertEqual(key, "space")
        self.assertEqual(mods, SHIFT_MASK | MOD4_MASK)

    def test_invalid_modifier(self) -> None:
        with self.assertRaises(ValueError):
            parse_accelerator("<Hyper>space")

    def test_missing_key(self) -> None:
        with self.assertRaises(ValueError):
            parse_accelerator("<Super>")


class RankingTests(unittest.TestCase):
    def test_prefix_beats_substring_beats_keyword(self) -> None:
        self.assertEqual(Launcher._score("Thunar File Manager", "thun"), 0)
        self.assertEqual(Launcher._score("My Thunar Helper", "thun"), 1)
        self.assertEqual(Launcher._score("Bulk Rename", "thun"), 2)

    def test_case_insensitive(self) -> None:
        self.assertEqual(Launcher._score("THUNAR", "thun"), 0)


if __name__ == "__main__":
    unittest.main()
