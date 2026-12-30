"""Network mode detection and launcher ordering."""

from __future__ import annotations

import unittest

from deshell import netmode


ROUTE_WITH_DEFAULT = """\
Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT
eth0\t00000000\t0100000A\t0003\t0\t0\t0\t00000000\t0\t0\t0
"""

ROUTE_WITHOUT_DEFAULT = """\
Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT
eth0\t0000000A\t00000000\t0001\t0\t0\t0\t00FFFFFF\t0\t0\t0
"""

WIRELESS = """\
Inter-| sta-|   Quality        |   Discarded packets               | Missed | WE
 face | tus | link level noise |  nwid  crypt   frag  retry   misc | beacon | 22
wlan0: 0000   {quality}.  -30.  -256        0      0      0      0      0        0
"""


class NetModeTests(unittest.TestCase):
    def test_parse_default_routes(self) -> None:
        self.assertEqual(netmode.parse_default_routes(ROUTE_WITH_DEFAULT), ["eth0"])
        self.assertEqual(netmode.parse_default_routes(ROUTE_WITHOUT_DEFAULT), [])

    def test_parse_wireless_quality(self) -> None:
        quality = netmode.parse_wireless_quality(WIRELESS.format(quality=62))
        self.assertEqual(quality, {"wlan0": 62.0})

    def test_modes(self) -> None:
        wifi_route = ROUTE_WITH_DEFAULT.replace("eth0", "wlan0")
        online = netmode.mode_from_text(
            wifi_route, WIRELESS.format(quality=62)
        )
        weak = netmode.mode_from_text(wifi_route, WIRELESS.format(quality=20))
        # A wired default route stays online even with a weak wifi card.
        wired = netmode.mode_from_text(
            ROUTE_WITH_DEFAULT, WIRELESS.format(quality=20)
        )
        offline = netmode.mode_from_text(ROUTE_WITHOUT_DEFAULT, "")
        self.assertEqual(online, netmode.MODE_ONLINE)
        self.assertEqual(weak, netmode.MODE_WEAK)
        self.assertEqual(wired, netmode.MODE_ONLINE)
        self.assertEqual(offline, netmode.MODE_OFFLINE)
        self.assertEqual(netmode.mode_label(offline), "OFFLINE")
        self.assertEqual(netmode.mode_label(weak), "WEAK")
        self.assertEqual(netmode.mode_label(online), "ONLINE")
        self.assertIn("Offline", netmode.mode_hint(offline))
        self.assertEqual(netmode.mode_hint(online), "")

    def test_arrange(self) -> None:
        metas = [
            netmode.EntryMeta("a.desktop", "Alpha"),
            netmode.EntryMeta("b.desktop", "Browser", online=True),
            netmode.EntryMeta("c.desktop", "Links", priority=True),
        ]
        visible, hidden = netmode.arrange(metas, netmode.MODE_OFFLINE)
        self.assertEqual(visible, ["c.desktop", "a.desktop"])
        self.assertEqual(hidden, ["b.desktop"])

        visible, hidden = netmode.arrange(metas, netmode.MODE_WEAK)
        self.assertEqual(visible, ["c.desktop", "a.desktop", "b.desktop"])
        self.assertEqual(hidden, [])

        visible, hidden = netmode.arrange(metas, netmode.MODE_ONLINE)
        self.assertEqual(visible, ["a.desktop", "b.desktop", "c.desktop"])
        self.assertEqual(hidden, [])

    def test_entry_flags(self) -> None:
        self.assertEqual(netmode.exec_basename("/usr/bin/firefox %u"), "firefox")
        self.assertEqual(netmode.exec_basename(""), "")
        self.assertEqual(
            netmode.entry_flags("firefox.desktop", [], ""), (True, False)
        )
        self.assertEqual(
            netmode.entry_flags("links2.desktop", [], ""), (False, True)
        )
        self.assertEqual(
            netmode.entry_flags("x.desktop", ["Network"], ""), (True, False)
        )
        self.assertEqual(
            netmode.entry_flags("y.desktop", ["Utility"], ""), (False, False)
        )
        self.assertEqual(
            netmode.entry_flags("z.desktop", [], "w3m"), (False, True)
        )

    def test_parse_nmcli_devices(self) -> None:
        text = "\n".join(
            [
                "wlan0:wifi:connected:My\\:Net",
                "eth0:ethernet:disconnected:",
                "p2p-dev-wlan0:wifi-p2p:disconnected:",
                "lo:loopback:connected (externally):lo",
            ]
        )
        devices = netmode.parse_nmcli_devices(text)
        self.assertEqual(len(devices), 4)
        self.assertEqual(devices[0]["connection"], "My:Net")
        self.assertEqual(devices[1]["state"], "disconnected")

    def test_summarize_devices(self) -> None:
        wifi = {
            "device": "wlan0",
            "type": "wifi",
            "state": "connected",
            "connection": "Home",
        }
        eth = {
            "device": "eth0",
            "type": "ethernet",
            "state": "connected",
            "connection": "Wired connection 1",
        }
        self.assertEqual(
            netmode.summarize_devices([wifi, eth]),
            ("wifi", "Home", "wlan0: Home"),
        )
        self.assertEqual(
            netmode.summarize_devices([eth]),
            ("wired", "Wired", "eth0: Wired connection 1"),
        )
        self.assertEqual(netmode.summarize_devices([])[0], "offline")
        disconnected = dict(wifi, state="disconnected")
        self.assertEqual(
            netmode.summarize_devices([disconnected])[0], "offline"
        )

    def test_indicator_text(self) -> None:
        self.assertEqual(netmode.indicator_text("Home"), "Home")
        long_name = netmode.indicator_text("A very long network name")
        self.assertLessEqual(len(long_name), 14)
        self.assertTrue(long_name.endswith("…"))



if __name__ == "__main__":
    unittest.main()
