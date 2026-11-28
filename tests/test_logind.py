"""Sandbox guard: power actions must never run from the test server."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from deshell.logind import PowerManager, sandboxed


class SandboxTests(unittest.TestCase):
    def test_env_flag_detected(self) -> None:
        with patch.dict(os.environ, {"DESHELL_SANDBOX": "1"}):
            self.assertTrue(sandboxed())
            self.assertTrue(PowerManager().sandbox)

    def test_default_is_not_sandboxed(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(sandboxed())
            self.assertFalse(PowerManager().sandbox)

    def test_actions_are_refused_in_sandbox(self) -> None:
        manager = PowerManager(sandbox=True)
        self.assertFalse(manager.suspend())
        self.assertFalse(manager.reboot())
        self.assertFalse(manager.power_off())
        self.assertFalse(manager.lock())


if __name__ == "__main__":
    unittest.main()
