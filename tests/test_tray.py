import unittest

from deshell.tray import SYSTEM_TRAY_REQUEST_DOCK, selection_name


class SelectionNameTest(unittest.TestCase):
    def test_screen_suffix(self):
        self.assertEqual(selection_name(0), "_NET_SYSTEM_TRAY_S0")
        self.assertEqual(selection_name(2), "_NET_SYSTEM_TRAY_S2")


class OpcodeTest(unittest.TestCase):
    def test_request_dock_is_zero(self):
        # Fixed by the system tray specification.
        self.assertEqual(SYSTEM_TRAY_REQUEST_DOCK, 0)


if __name__ == "__main__":
    unittest.main()
