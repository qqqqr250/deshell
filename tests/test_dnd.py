"""Do Not Disturb flag file."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from deshell import dnd


class DndTests(unittest.TestCase):
    def test_missing_file_means_off(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["DESHELL_DND_FILE"] = str(Path(tmp) / "dnd")
            try:
                self.assertFalse(dnd.is_dnd())
                self.assertTrue(dnd.toggle_dnd())
                self.assertTrue(dnd.is_dnd())
                self.assertFalse(dnd.set_dnd(False))
                self.assertFalse(dnd.is_dnd())
            finally:
                os.environ.pop("DESHELL_DND_FILE", None)

    def test_parse_flag_values(self) -> None:
        for value in ("on", "ON", "1", "true", "yes", " on "):
            self.assertTrue(dnd.parse_flag(value), value)
        for value in ("off", "0", "false", "", "no"):
            self.assertFalse(dnd.parse_flag(value), value)


if __name__ == "__main__":
    unittest.main()
