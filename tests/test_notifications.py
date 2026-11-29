import unittest

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio

from deshell.notifications import (
    INTERFACE_XML,
    build_notification,
    parse_actions,
    resolve_timeout,
    urgency_from_hints,
)


class ParseActionsTest(unittest.TestCase):
    def test_pairs(self):
        self.assertEqual(
            parse_actions(["default", "Open", "reply", "Reply"]),
            [("default", "Open"), ("reply", "Reply")],
        )

    def test_empty_and_odd(self):
        self.assertEqual(parse_actions(None), [])
        self.assertEqual(parse_actions([]), [])
        # A trailing key without a label is dropped rather than crashing.
        self.assertEqual(parse_actions(["default"]), [])


class UrgencyTest(unittest.TestCase):
    def test_values_are_clamped(self):
        self.assertEqual(urgency_from_hints({"urgency": 0}), 0)
        self.assertEqual(urgency_from_hints({"urgency": 1}), 1)
        self.assertEqual(urgency_from_hints({"urgency": 2}), 2)
        self.assertEqual(urgency_from_hints({"urgency": 7}), 2)
        self.assertEqual(urgency_from_hints({"urgency": -3}), 0)

    def test_missing_or_broken(self):
        self.assertEqual(urgency_from_hints({}), 1)
        self.assertEqual(urgency_from_hints({"urgency": "high"}), 1)


class TimeoutTest(unittest.TestCase):
    def test_explicit(self):
        self.assertEqual(resolve_timeout(4500, 1, 6000), 4500)
        self.assertEqual(resolve_timeout(0, 1, 6000), 0)

    def test_server_default(self):
        self.assertEqual(resolve_timeout(-1, 1, 6000), 6000)
        self.assertEqual(resolve_timeout(-1, 0, 6000), 6000)

    def test_critical_never_expires(self):
        self.assertEqual(resolve_timeout(-1, 2, 6000), 0)


class BuildNotificationTest(unittest.TestCase):
    def test_fields_and_actions(self):
        notification = build_notification(
            7,
            "Thunar",
            "Thunar",
            "Copy finished",
            "3 files copied",
            ["default", "Open", "dismiss", "Dismiss"],
            {"urgency": 2, "desktop-entry": "thunar.desktop"},
            -1,
            5000,
        )
        self.assertEqual(notification.id, 7)
        self.assertEqual(notification.app_name, "Thunar")
        self.assertEqual(notification.urgency, 2)
        self.assertEqual(notification.timeout, 0)
        self.assertEqual(notification.default_action, "default")
        self.assertEqual(notification.buttons, [("dismiss", "Dismiss")])
        self.assertEqual(notification.desktop_entry, "thunar.desktop")

    def test_none_values(self):
        notification = build_notification(
            1, None, None, None, None, None, None, -1, 4000
        )
        self.assertEqual(notification.app_name, "")
        self.assertEqual(notification.body, "")
        self.assertEqual(notification.actions, [])
        self.assertEqual(notification.timeout, 4000)


class InterfaceTest(unittest.TestCase):
    def test_xml_exports_the_required_methods(self):
        node = Gio.DBusNodeInfo.new_for_xml(INTERFACE_XML)
        interface = node.lookup_interface("org.freedesktop.Notifications")
        self.assertIsNotNone(interface)
        methods = {method.name: method for method in interface.methods}
        self.assertEqual(
            set(methods),
            {"Notify", "CloseNotification", "GetCapabilities", "GetServerInformation"},
        )
        # 8 in-arguments plus the returned id.
        self.assertEqual(len(methods["Notify"].in_args), 8)
        self.assertEqual(methods["Notify"].out_args[0].signature, "u")
        signals = {signal.name for signal in interface.signals}
        self.assertEqual(signals, {"NotificationClosed", "ActionInvoked"})


if __name__ == "__main__":
    unittest.main()
