"""System monitor probes: /proc and /sys parsing and formatting."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from deshell import systemmon


class SystemMonTests(unittest.TestCase):
    def test_cpu_times_and_percent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            (proc / "stat").write_text(
                "cpu  100 0 100 800 0 0 0 0 0 0\ncpu0 1 2 3 4\n", encoding="utf-8"
            )
            busy, total = systemmon.read_cpu_times(proc)
            self.assertEqual((busy, total), (200, 1000))
            self.assertEqual(systemmon.cpu_percent((0, 0), (200, 1000)), 20)
            self.assertEqual(systemmon.cpu_percent((100, 1000), (100, 1000)), 0)
            self.assertIsNone(systemmon.cpu_percent(None, (1, 2)))

    def test_loadavg_and_uptime(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            (proc / "loadavg").write_text("0.50 0.25 0.10 1/100 1234\n", encoding="utf-8")
            self.assertEqual(systemmon.read_loadavg(proc), (0.5, 0.25, 0.1))
            (proc / "uptime").write_text("90061.5 1000\n", encoding="utf-8")
            self.assertEqual(systemmon.read_uptime(proc), 90061)
            self.assertEqual(systemmon.format_uptime(90061), "1d 1h 1m")

    def test_network_counters_and_rates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            (proc / "net").mkdir()
            (proc / "net" / "dev").write_text(
                "Inter-|   Receive\n face |bytes packets\n"
                "  lo: 1000 1 0 0 0 0 0 0 1000 1 0 0 0 0 0 0\n"
                " eth0: 2000 2 0 0 0 0 0 0 3000 3 0 0 0 0 0 0\n",
                encoding="utf-8",
            )
            self.assertEqual(systemmon.read_net_bytes(proc), (2000, 3000))
            self.assertEqual(
                systemmon.net_rate((1000, 1000), (2000, 3000), 2.0),
                (500.0, 1000.0),
            )
            self.assertEqual(systemmon.human_rate(2048), "2.0 KiB/s")

    def test_temperature_prefers_hwmon(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sys_root = Path(tmp)
            zone = sys_root / "class" / "thermal" / "thermal_zone0"
            zone.mkdir(parents=True)
            (zone / "temp").write_text("45500\n", encoding="utf-8")
            hwmon = sys_root / "class" / "hwmon" / "hwmon0"
            hwmon.mkdir(parents=True)
            (hwmon / "temp1_input").write_text("52000\n", encoding="utf-8")
            self.assertEqual(systemmon.read_temperature(sys_root), 52.0)
            self.assertEqual(systemmon.format_temp(None), "--")
            self.assertEqual(systemmon.format_temp(45.0), "45°C")


if __name__ == "__main__":
    unittest.main()
