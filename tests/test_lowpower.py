"""Dim / Low-Power mode flag file."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from deshell import lowpower


class LowPowerTests(unittest.TestCase):
    def test_missing_file_means_off(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["MOTH_DIM_FILE"] = str(Path(tmp) / "dim")
            try:
                self.assertFalse(lowpower.is_dim())
                self.assertTrue(lowpower.toggle_dim())
                self.assertTrue(lowpower.is_dim())
                self.assertEqual(
                    Path(os.environ["MOTH_DIM_FILE"]).read_text(encoding="utf-8"),
                    "on\n",
                )
                self.assertFalse(lowpower.set_dim(False))
                self.assertFalse(lowpower.is_dim())
            finally:
                os.environ.pop("MOTH_DIM_FILE", None)

    def test_parse_dim_flag_values(self) -> None:
        for value in ("on", "ON", "1", "true", "yes", " on "):
            self.assertTrue(lowpower.parse_dim_flag(value), value)
        for value in ("off", "0", "false", "", "no"):
            self.assertFalse(lowpower.parse_dim_flag(value), value)


if __name__ == "__main__":
    unittest.main()
