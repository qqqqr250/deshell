"""Config loading, merging and validation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from deshell.config import load_config


class ConfigTests(unittest.TestCase):
    def test_defaults_are_written_on_first_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            cfg = load_config(path)
            self.assertTrue(path.exists())
            self.assertEqual(cfg.panel.height, 34)
            self.assertEqual(cfg.panel.position, "top")
            self.assertEqual(cfg.panel.left, ["launcher", "workspaces"])
            self.assertEqual(cfg.panel.center, ["tasklist"])
            self.assertEqual(cfg.launcher.hotkey, "<Super>space")
            self.assertEqual(cfg.desktop.wallpaper, "")

    def test_partial_file_overrides_only_given_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text(
                '[panel]\nheight = 48\nposition = "bottom"\nleft = ["clock"]\n',
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(cfg.panel.height, 48)
            self.assertEqual(cfg.panel.position, "bottom")
            self.assertEqual(cfg.panel.left, ["clock"])
            # untouched sections keep their defaults
            self.assertEqual(cfg.panel.center, ["tasklist"])
            self.assertEqual(cfg.theme.accent, "#7aa2f7")

    def test_unknown_keys_are_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text(
                "[panel]\nheight = 40\nnot_a_key = 3\n[wat]\nx = 1\n",
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(cfg.panel.height, 40)

    def test_values_are_clamped_and_normalised(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text(
                '[panel]\nheight = 5\nposition = "left"\nmargin = -4\n',
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(cfg.panel.height, 24)
            self.assertEqual(cfg.panel.position, "top")
            self.assertEqual(cfg.panel.margin, 0)

    def test_malformed_toml_falls_back_to_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text("[panel\nheight =", encoding="utf-8")
            cfg = load_config(path)
            self.assertEqual(cfg.panel.height, 34)


if __name__ == "__main__":
    unittest.main()
