"""freedesktop.org trash helper."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from deshell import trash


class TrashTests(unittest.TestCase):
    def test_trash_path_moves_file_and_writes_info(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("XDG_DATA_HOME")
            os.environ["XDG_DATA_HOME"] = str(Path(tmp) / "data")
            try:
                source = Path(tmp) / "hello.txt"
                source.write_text("hi", encoding="utf-8")
                self.assertTrue(trash.trash_path(source))
                self.assertFalse(source.exists())

                tdir = Path(tmp) / "data" / "Trash"
                self.assertEqual(
                    (tdir / "files" / "hello.txt").read_text(encoding="utf-8"), "hi"
                )
                info = (tdir / "info" / "hello.txt.trashinfo").read_text(
                    encoding="utf-8"
                )
                self.assertTrue(info.startswith("[Trash Info]"))
                self.assertIn("Path=", info)
                self.assertIn("DeletionDate=", info)

                # A second file with the same name gets a unique name.
                again = Path(tmp) / "hello.txt"
                again.write_text("second", encoding="utf-8")
                self.assertTrue(trash.trash_path(again))
                self.assertTrue((tdir / "files" / "hello.2.txt").exists())
                self.assertTrue((tdir / "info" / "hello.2.txt.trashinfo").exists())
            finally:
                if old is None:
                    os.environ.pop("XDG_DATA_HOME", None)
                else:
                    os.environ["XDG_DATA_HOME"] = old

    def test_missing_source_returns_false(self) -> None:
        self.assertFalse(trash.trash_path("/no/such/file-xyz"))


if __name__ == "__main__":
    unittest.main()
