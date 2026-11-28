"""Battery sysfs parsing against a fake tree."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from deshell.panel.modules.battery import read_battery


def _write(path: Path, value) -> None:
    path.write_text(str(value), encoding="utf-8")


class BatteryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.bat = self.root / "BAT0"
        self.bat.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_reads_capacity_and_status(self) -> None:
        _write(self.bat / "capacity", 73)
        _write(self.bat / "status", "Discharging")
        state = read_battery(self.root)
        self.assertIsNotNone(state)
        self.assertEqual(state.capacity, 73)
        self.assertEqual(state.status, "Discharging")

    def test_energy_time_remaining(self) -> None:
        _write(self.bat / "capacity", 50)
        _write(self.bat / "status", "Discharging")
        _write(self.bat / "energy_now", 50_000_000)
        _write(self.bat / "power_now", 10_000_000)
        state = read_battery(self.root)
        self.assertEqual(state.seconds_left, 5 * 3600)

    def test_charge_time_remaining(self) -> None:
        _write(self.bat / "capacity", 50)
        _write(self.bat / "status", "Discharging")
        _write(self.bat / "charge_now", 2_000_000)
        _write(self.bat / "current_now", 1_000_000)
        state = read_battery(self.root)
        self.assertEqual(state.seconds_left, 2 * 3600)

    def test_charging_reports_no_remaining_time(self) -> None:
        _write(self.bat / "capacity", 40)
        _write(self.bat / "status", "Charging")
        _write(self.bat / "energy_now", 10_000_000)
        _write(self.bat / "power_now", 10_000_000)
        state = read_battery(self.root)
        self.assertIsNone(state.seconds_left)

    def test_present_zero_is_skipped(self) -> None:
        _write(self.bat / "present", 0)
        _write(self.bat / "capacity", 90)
        _write(self.bat / "status", "Full")
        self.assertIsNone(read_battery(self.root))

    def test_capacity_is_clamped(self) -> None:
        _write(self.bat / "capacity", 150)
        _write(self.bat / "status", "Full")
        self.assertEqual(read_battery(self.root).capacity, 100)

    def test_missing_directory(self) -> None:
        self.assertIsNone(read_battery(self.root / "nope"))

    def test_no_battery_entries(self) -> None:
        self.assertIsNone(read_battery(self.root))

    def test_invalid_first_battery_falls_through(self) -> None:
        _write(self.bat / "capacity", "garbage")
        second = self.root / "BAT1"
        second.mkdir()
        _write(second / "capacity", 66)
        _write(second / "status", "Full")
        self.assertEqual(read_battery(self.root).capacity, 66)


if __name__ == "__main__":
    unittest.main()
