"""Memory indicator parsing, pressure levels and formatting."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from deshell import meminfo


MEMINFO = """\
MemTotal:        2048000 kB
MemFree:          200000 kB
MemAvailable:     300000 kB
Buffers:           50000 kB
Cached:           500000 kB
SwapTotal:       1024000 kB
SwapFree:         800000 kB
"""


class MeminfoTests(unittest.TestCase):
    def test_parse_meminfo(self) -> None:
        state = meminfo.parse_meminfo(MEMINFO)
        self.assertIsNotNone(state)
        self.assertEqual(state.total_kb, 2048000)
        self.assertEqual(state.available_kb, 300000)
        self.assertEqual(state.used_kb, 1748000)
        self.assertEqual(state.available_percent, 14)
        self.assertEqual(state.used_percent, 85)
        self.assertEqual(state.swap_used_kb, 224000)
        self.assertIsNone(state.zram_ratio)

    def test_missing_total_returns_none(self) -> None:
        self.assertIsNone(meminfo.parse_meminfo("MemFree: 10 kB\n"))

    def test_pressure_thresholds(self) -> None:
        def state(available_kb: int) -> meminfo.MemoryState:
            return meminfo.MemoryState(
                total_kb=1000, available_kb=available_kb, free_kb=available_kb
            )

        self.assertEqual(meminfo.pressure(state(500)), meminfo.PRESSURE_OK)
        self.assertEqual(meminfo.pressure(state(150)), meminfo.PRESSURE_WARN)
        self.assertEqual(meminfo.pressure(state(50)), meminfo.PRESSURE_HOT)

    def test_indicator_text_with_and_without_zram(self) -> None:
        plain = meminfo.MemoryState(total_kb=1000, available_kb=250, free_kb=250)
        self.assertEqual(meminfo.indicator_text(plain), "mem 75% z-")
        zram = meminfo.MemoryState(
            total_kb=1000,
            available_kb=250,
            free_kb=250,
            zram_name="zram0",
            zram_orig_bytes=4_000_000,
            zram_compr_bytes=1_000_000,
            zram_mem_bytes=1_100_000,
        )
        self.assertEqual(zram.zram_ratio, 4.0)
        self.assertEqual(meminfo.indicator_text(zram), "mem 75% z4.0x")

    def test_read_memory_with_fake_zram(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "meminfo").write_text(MEMINFO, encoding="utf-8")
            sys_block = root / "block"
            zram = sys_block / "zram0"
            zram.mkdir(parents=True)
            (zram / "mm_stat").write_text(
                "1000000 250000 300000 0 0 0 0 0 0\n", encoding="utf-8"
            )
            state = meminfo.read_memory(root / "meminfo", sys_block)
            self.assertEqual(state.zram_name, "zram0")
            self.assertEqual(state.zram_orig_bytes, 1000000)
            self.assertEqual(state.zram_compr_bytes, 250000)
            self.assertEqual(state.zram_mem_bytes, 300000)

    def test_earlyoom_args_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "earlyoom"
            path.write_text(
                '# comment\nEARLYOOM_ARGS="-m 5 -s 5 -r 60"\n', encoding="utf-8"
            )
            self.assertEqual(meminfo.read_earlyoom_args(path), "-m 5 -s 5 -r 60")
            self.assertEqual(meminfo.read_earlyoom_args(Path(tmp) / "missing"), "")

    def test_top_processes_and_formatting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            for pid, name, rss in ((10, "big-app", 500), (11, "small", 50)):
                d = proc / str(pid)
                d.mkdir()
                (d / "cmdline").write_bytes(name.encode() + b"\0--flag\0")
                (d / "status").write_text(
                    f"Name:\t{name}\nVmRSS:\t{rss * 1024} kB\n", encoding="utf-8"
                )
            procs = meminfo.top_processes(proc, limit=5)
            self.assertEqual([p.pid for p in procs], [10, 11])
            self.assertEqual(procs[0].rss_kb, 500 * 1024)
            text = meminfo.format_processes(procs)
            self.assertIn("big-app --flag", text)
            self.assertIn("500", text)


if __name__ == "__main__":
    unittest.main()
