"""Launcher command palette: availability, ranking and argv building."""

from __future__ import annotations

import sys
import unittest
from unittest.mock import patch

from deshell import commands

NO_TOOLS: dict[str, str] = {}
MOTH_TOOLS = {
    "mothctl": "/usr/bin/mothctl",
    "moth-settings": "/usr/bin/moth-settings",
    "deshell": "/usr/bin/deshell",
}


def fake_which(tools: dict[str, str]):
    def which(program: str):
        return tools.get(program)

    return which


class CommandsTests(unittest.TestCase):
    def test_builtin_commands_are_always_available(self) -> None:
        with patch.object(commands.shutil, "which", fake_which(NO_TOOLS)):
            names = [cmd.name for cmd in commands.match("")]
            self.assertEqual(names, ["ram", "dim", "lock", "dnd", "shot"])
            self.assertEqual(commands.hint(), ">ram  >dim  >lock  >dnd  >shot")
            self.assertFalse(commands.has_mothctl())
            self.assertFalse(commands.has_moth_settings())

    def test_moth_commands_need_their_tools(self) -> None:
        with patch.object(commands.shutil, "which", fake_which(MOTH_TOOLS)):
            names = [cmd.name for cmd in commands.match("")]
            for expected in ("wifi", "ssh", "status", "firewall", "cocoon", "dim"):
                self.assertIn(expected, names)
            self.assertTrue(commands.has_mothctl())
            self.assertTrue(commands.has_moth_settings())
            self.assertEqual(commands.match("dim")[0].name, "dim")
            self.assertEqual(commands.match("ss")[0].name, "ssh")
            self.assertEqual(commands.match("nothing-matches"), [])

    def test_builtin_argv(self) -> None:
        with patch.object(commands.shutil, "which", fake_which(NO_TOOLS)):
            base = [sys.executable, "-m", "deshell"]
            self.assertEqual(commands.argv_for("lock"), base + ["--lock"])
            self.assertEqual(commands.argv_for("dnd"), base + ["--dnd", "toggle"])
            self.assertEqual(
                commands.argv_for("dnd", ["on"]), base + ["--dnd", "on"]
            )
            self.assertIsNone(commands.argv_for("dnd", ["bogus"]))
            self.assertEqual(
                commands.argv_for("shot"), base + ["--screenshot"]
            )
            self.assertEqual(
                commands.argv_for("shot", ["region"]),
                base + ["--screenshot", "--region"],
            )
            self.assertIsNone(commands.argv_for("shot", ["window"]))
            self.assertEqual(
                commands.argv_for("dim"), base + ["--dim", "toggle"]
            )
            self.assertEqual(
                commands.argv_for("dim", ["on"]), base + ["--dim", "on"]
            )
            self.assertIsNone(commands.argv_for("dim", ["bright"]))
            self.assertIsNone(commands.argv_for("lock", ["now"]))

    def test_installed_deshell_is_preferred(self) -> None:
        with patch.object(commands.shutil, "which", fake_which(MOTH_TOOLS)):
            self.assertEqual(
                commands.argv_for("lock"), ["/usr/bin/deshell", "--lock"]
            )

    def test_mothctl_actions(self) -> None:
        with patch.object(commands.shutil, "which", fake_which(MOTH_TOOLS)):
            self.assertEqual(
                commands.argv_for("ssh", ["30m"]),
                ["pkexec", "/usr/bin/mothctl", "ssh", "on", "--temp", "30m"],
            )
            self.assertEqual(
                commands.argv_for("ssh", ["off"]),
                ["pkexec", "/usr/bin/mothctl", "ssh", "off"],
            )
            self.assertIsNone(commands.argv_for("ssh", ["soon"]))
            self.assertEqual(
                commands.argv_for("wifi"), ["/usr/bin/moth-settings", "wifi"]
            )
            ram = commands.argv_for("ram")
            self.assertIn("/usr/bin/mothctl", ram)
            self.assertIn("mem", ram)
            self.assertIsNone(commands.argv_for("ram", ["show"]))
            lamp = commands.argv_for("lamp", ["--dry-run"])
            self.assertIn("--dry-run", lamp)
            self.assertIsNone(commands.argv_for("lamp", ["now"]))

    def test_mothctl_actions_are_none_without_tools(self) -> None:
        with patch.object(commands.shutil, "which", fake_which(NO_TOOLS)):
            for action in ("wifi", "ssh", "ram", "status", "firewall", "persist",
                           "cocoon", "lamp", "presets"):
                self.assertIsNone(commands.argv_for(action), action)

    def test_valid_duration(self) -> None:
        for value in ("30", "30s", "30m", "2h", "1h30m"):
            self.assertTrue(commands._valid_duration(value), value)
        for value in ("", "0", "soon", "m30", "1x"):
            self.assertFalse(commands._valid_duration(value), value)


if __name__ == "__main__":
    unittest.main()
