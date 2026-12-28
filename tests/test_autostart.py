"""XDG autostart parsing, filtering and command expansion."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from deshell import autostart


class AutostartTests(unittest.TestCase):
    def _write(self, folder: Path, name: str, body: str) -> None:
        (folder / name).write_text(body, encoding="utf-8")

    def test_filters_and_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sysdir = Path(tmp) / "sys"
            userdir = Path(tmp) / "user"
            sysdir.mkdir()
            userdir.mkdir()
            self._write(
                sysdir,
                "app.desktop",
                "[Desktop Entry]\nType=Application\nName=App\nExec=foo %U --x\n",
            )
            self._write(
                sysdir,
                "hidden.desktop",
                "[Desktop Entry]\nType=Application\nName=H\nExec=h\nHidden=true\n",
            )
            self._write(
                sysdir,
                "xfce.desktop",
                "[Desktop Entry]\nType=Application\nName=X\nExec=x\nOnlyShowIn=XFCE;\n",
            )
            self._write(
                sysdir,
                "notin.desktop",
                "[Desktop Entry]\nType=Application\nName=N\nExec=n\nNotShowIn=deshell;\n",
            )
            self._write(
                sysdir,
                "missing.desktop",
                "[Desktop Entry]\nType=Application\nName=M\nExec=m\nTryExec=/no/such/binary\n",
            )
            self._write(
                sysdir,
                "delayed.desktop",
                "[Desktop Entry]\nType=Application\nName=D\nExec=d %i %c\nIcon=ic\n"
                "X-GNOME-Autostart-Delay=3\n",
            )
            self._write(
                sysdir,
                "over.desktop",
                "[Desktop Entry]\nType=Application\nName=Sys\nExec=sysapp\n",
            )
            self._write(
                userdir,
                "over.desktop",
                "[Desktop Entry]\nType=Application\nName=User\nExec=userapp\n",
            )
            entries = autostart.iter_entries(
                user_dir=userdir, system_dirs=[sysdir], skip=("ignored.desktop",)
            )
            self.assertEqual(sorted(e.name for e in entries), ["App", "D", "User"])
            delayed = next(e for e in entries if e.name == "D")
            self.assertEqual(delayed.delay, 3)
            override = next(e for e in entries if e.name == "User")
            self.assertEqual(override.exec_line, "userapp")

    def test_expand_exec_field_codes(self) -> None:
        self.assertEqual(
            autostart.expand_exec("d %i %c", name="D", icon="ic"),
            ["d", "--icon", "ic", "D"],
        )
        self.assertEqual(
            autostart.expand_exec("foo %U --x", name="App"), ["foo", "--x"]
        )
        self.assertEqual(
            autostart.expand_exec("env A=1 app %F"), ["env", "A=1", "app"]
        )

    def test_launch_entries_spawns_expanded_argv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sysdir = Path(tmp) / "sys"
            sysdir.mkdir()
            self._write(
                sysdir,
                "app.desktop",
                "[Desktop Entry]\nType=Application\nName=App\nExec=foo %U --x\n",
            )
            entries = autostart.iter_entries(
                user_dir=Path(tmp) / "user", system_dirs=[sysdir]
            )
            captured = []

            def fake_spawn(argv, **kwargs):
                captured.append((argv, kwargs))

            started = autostart.launch_entries(
                entries, env={"A": "1"}, spawn=fake_spawn
            )
            self.assertEqual(started, ["App"])
            self.assertEqual(captured[0][0], ["foo", "--x"])


if __name__ == "__main__":
    unittest.main()
