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

    def test_desktop_environment_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(Path(tmp) / "config.toml")
            self.assertEqual(cfg.panel.modules_version, 5)
            self.assertEqual(
                cfg.panel.right,
                [
                    "volume",
                    "memory",
                    "dim",
                    "system",
                    "net",
                    "battery",
                    "tray",
                    "notify",
                    "clock",
                    "power",
                ],
            )
            self.assertTrue(cfg.lock.enabled)
            self.assertEqual(cfg.lock.idle_minutes, 10)
            self.assertEqual(cfg.power.dpms_minutes, 5)
            self.assertEqual(cfg.screenshot.delay_seconds, 3)
            self.assertEqual(cfg.notifications.history, 50)
            self.assertTrue(cfg.desktop.icons)
            self.assertTrue(cfg.session.autostart)
            self.assertEqual(cfg.theme.gtk_theme, "Adwaita")
            self.assertTrue(cfg.theme.prefer_dark)
            # Media keys are bare keysym names, not <...> accelerators.
            self.assertEqual(cfg.hotkeys.volume_up, "XF86AudioRaiseVolume")
            self.assertEqual(cfg.hotkeys.lock, "<Super>l")
            self.assertEqual(cfg.hotkeys.tile_left, "<Super>Left")

    def test_new_sections_are_merged_and_clamped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text(
                "[panel]\nmodules_version = 4\n"
                "[lock]\nidle_minutes = -5\n"
                "[power]\ndpms_minutes = -1\n"
                "[desktop]\nicon_size = 999\nicons = false\n"
                "[screenshot]\ndelay_seconds = 600\n"
                "[notifications]\nhistory = 9999\n"
                "[hotkeys]\nlock = \"\"\n",
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(cfg.lock.idle_minutes, 0)
            self.assertEqual(cfg.power.dpms_minutes, 0)
            self.assertEqual(cfg.desktop.icon_size, 128)
            self.assertFalse(cfg.desktop.icons)
            self.assertEqual(cfg.screenshot.delay_seconds, 60)
            self.assertEqual(cfg.notifications.history, 500)
            self.assertEqual(cfg.hotkeys.lock, "")

    def test_old_config_gains_new_modules_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            # A 0.1.x config: no modules_version and the old right-hand side.
            path.write_text(
                '[panel]\nright = ["volume", "battery", "tray", "clock", "power"]\n',
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(
                cfg.panel.right,
                [
                    "volume",
                    "memory",
                    "dim",
                    "system",
                    "net",
                    "battery",
                    "tray",
                    "notify",
                    "clock",
                    "power",
                ],
            )
            self.assertEqual(cfg.panel.modules_version, 5)
            # A config written by 0.2.0 (modules_version = 2) only gains the
            # modules introduced since then (dim, and system/notify if absent).
            path.write_text(
                '[panel]\nmodules_version = 2\n'
                'right = ["volume", "system", "battery", "tray", "notify", "clock", "power"]\n',
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(
                cfg.panel.right,
                [
                    "volume",
                    "dim",
                    "system",
                    "net",
                    "battery",
                    "tray",
                    "notify",
                    "clock",
                    "power",
                ],
            )
            # A config written before 0.2.2 gains the network indicator once,
            # right after the system monitor.
            path.write_text(
                '[panel]\nmodules_version = 4\n'
                'right = ["volume", "system", "battery", "tray", "notify", "clock", "power"]\n',
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(
                cfg.panel.right,
                [
                    "volume",
                    "system",
                    "net",
                    "battery",
                    "tray",
                    "notify",
                    "clock",
                    "power",
                ],
            )
            self.assertEqual(cfg.panel.modules_version, 5)
            # Once migrated, a user who removes a module keeps it removed.
            path.write_text(
                '[panel]\nmodules_version = 5\nright = ["clock"]\n',
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(cfg.panel.right, ["clock"])


if __name__ == "__main__":
    unittest.main()
