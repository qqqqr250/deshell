"""Launcher command palette (``>dim``, ``>lock``, ``>dnd``, ``>shot`` ...).

Pure data and helpers; the launcher turns each Command into a row and the
shell executes the action. Keeping the table here makes the palette testable
and easy to extend. Some actions take arguments after the command word, e.g.
``>dim on|off|toggle``, ``>ssh 30m`` or ``>shot region``.

Actions that drive ``mothctl`` / ``moth-settings`` (MOTH OS control tools)
are only offered when those programs are installed, so the palette stays
useful on any other desktop with the built-in commands.
"""

from __future__ import annotations

import shutil
import sys
from dataclasses import dataclass

MOTHCTL = "mothctl"
MOTH_SETTINGS = "moth-settings"
XTERM = "xterm"
XTERM_FONT = ("-fa", "Monospace", "-fs", "11")

DURATION_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
DIM_ACTIONS = ("on", "off", "toggle", "status")

# Commands that deshell handles itself and that work on any desktop.
BUILTIN_ACTIONS = frozenset({"lock", "dnd", "shot", "dim"})


@dataclass(frozen=True)
class Command:
    name: str
    title: str
    detail: str
    action: str
    keywords: str = ""


COMMANDS: tuple[Command, ...] = (
    Command(
        "wifi",
        "Wi-Fi networks",
        "Scan and connect to a wireless network (opens Settings - Network)",
        "wifi",
        "network wireless internet wlan",
    ),
    Command(
        "ssh",
        "Allow SSH",
        "Open port 22 and start sshd; add a duration (30m) or 'off' to close",
        "ssh",
        "sshd remote login shell server temporary timer",
    ),
    Command(
        "ram",
        "Memory pressure",
        "Top memory processes and free page cache",
        "ram",
        "memory zram free cache oom processes",
    ),
    Command(
        "status",
        "Control center",
        "Full-screen dashboard: CPU architecture, zram, firewall, persistence",
        "status",
        "mothctl dashboard tui monitor firewall persist",
    ),
    Command(
        "firewall",
        "Firewall rules",
        "Show the default-deny firewall state, persistent and temporary rules",
        "firewall",
        "fw ports nftables allowed temporary",
    ),
    Command(
        "persist",
        "Live persistence",
        "Format a USB stick or spare partition to keep changes across reboots",
        "persist",
        "persistence usb save live storage",
    ),
    Command(
        "cocoon",
        "Grow live persistence",
        "Wrap a USB stick or partition as the persistence medium (cocoon init)",
        "cocoon",
        "persistence persist cocoon usb save live storage grow init",
    ),
    Command(
        "lamp",
        "Home LAN node",
        "Apply the 'lan' preset: SSH, Samba sharing, CUPS printing, mDNS, rsync",
        "lamp",
        "lan preset home network samba cups printer mdns rsync",
    ),
    Command(
        "dim",
        "Dim / Low-Power mode",
        "Low-glare palette and slower background updates (dim on|off|toggle)",
        "dim",
        "low power low-power battery night brightness glare dark toggle screen",
    ),
    Command(
        "presets",
        "Hardware revival presets",
        "List package sets for rescue, writing/retro-dev and home LAN work",
        "presets",
        "preset rescue writer lan packages install",
    ),
    Command(
        "lock",
        "Lock screen",
        "Lock the session now (PAM password to unlock)",
        "lock",
        "lock screen session away",
    ),
    Command(
        "dnd",
        "Do Not Disturb",
        "Silence notification toasts; notifications still go to the centre (dnd on|off|toggle)",
        "dnd",
        "notifications silence mute focus dnd",
    ),
    Command(
        "shot",
        "Screenshot",
        "Save a screenshot to Pictures; add 'region' to select an area (shot [region])",
        "shot",
        "screenshot capture screen grab print region",
    ),
)


def _find(program: str) -> str | None:
    return shutil.which(program)


def has_mothctl() -> bool:
    return _find(MOTHCTL) is not None


def has_moth_settings() -> bool:
    return _find(MOTH_SETTINGS) is not None


def available(cmd: Command) -> bool:
    """True when the program behind ``cmd`` is installed (built-ins always)."""
    if cmd.action in BUILTIN_ACTIONS or cmd.action == "ram":
        return True
    if cmd.action == "wifi":
        return has_moth_settings()
    return has_mothctl()


def hint() -> str:
    """Short list of the commands that are currently available."""
    return "  ".join(f">{cmd.name}" for cmd in COMMANDS if available(cmd))


def _deshell_argv(*args: str) -> list[str]:
    """Run deshell again: the installed command if there is one, else -m."""
    executable = _find("deshell")
    if executable:
        return [executable, *args]
    return [sys.executable, "-m", "deshell", *args]


def split_query(query: str) -> tuple[str, tuple[str, ...]]:
    """Split a palette query into its command word and trailing arguments."""
    parts = query.strip().split()
    if not parts:
        return "", ()
    return parts[0], tuple(parts[1:])


def _score(cmd: Command, needle: str) -> int | None:
    name = cmd.name.casefold()
    if name == needle:
        return 0
    if name.startswith(needle):
        return 1
    if needle in name:
        return 2
    if needle in cmd.title.casefold():
        return 3
    haystack = f"{cmd.detail} {cmd.keywords}".casefold()
    if needle in haystack:
        return 4
    return None


def match(query: str) -> list[Command]:
    """Rank available commands by the first word of ``query``."""
    head, _args = split_query(query)
    needle = head.casefold()
    candidates = [cmd for cmd in COMMANDS if available(cmd)]
    if not needle:
        return candidates
    scored: list[tuple[int, str, Command]] = []
    for cmd in candidates:
        score = _score(cmd, needle)
        if score is not None:
            scored.append((score, cmd.name, cmd))
    scored.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in scored]


def _valid_duration(text: str) -> bool:
    """Mirror mothctl's duration parser: 30m, 2h, 1h30m, 90s or bare seconds."""
    if not text:
        return False
    if text.isdigit():
        return int(text) > 0
    total = 0
    digits = ""
    for ch in text:
        if ch.isdigit():
            digits += ch
        elif ch.lower() in DURATION_UNITS:
            if not digits:
                return False
            total += int(digits) * DURATION_UNITS[ch.lower()]
            digits = ""
        else:
            return False
    if digits:
        total += int(digits)
    return total > 0


def _xterm(title: str, *argv: str, hold: bool = False) -> list[str]:
    cmd = [XTERM]
    if hold:
        cmd.append("-hold")
    cmd.extend([*XTERM_FONT, "-T", title, "-e", *argv])
    return cmd


def _ssh_argv(mothctl: str, args: tuple[str, ...]) -> list[str] | None:
    if not args or args == ("on",):
        return ["pkexec", mothctl, "ssh", "on"]
    if args == ("off",):
        return ["pkexec", mothctl, "ssh", "off"]
    if args == ("status",):
        return _xterm("SSH", mothctl, "ssh", "status", hold=True)
    duration: str | None = None
    if len(args) == 1:
        duration = args[0]
    elif len(args) == 2 and args[0] == "on":
        duration = args[1]
    elif len(args) == 2 and args[0] in ("--temp", "-t"):
        duration = args[1]
    if duration is not None and _valid_duration(duration):
        return ["pkexec", mothctl, "ssh", "on", "--temp", duration]
    return None


def _cocoon_argv(mothctl: str, args: tuple[str, ...]) -> list[str] | None:
    if args == ():
        tail: list[str] = []
    elif args[0] == "init":
        tail = ["init", *args[1:]]
    elif all(a.startswith("-") for a in args):
        tail = list(args)
    else:
        return None
    if any(not a.startswith("-") and a != "init" for a in tail):
        return None
    return _xterm("cocoon", "pkexec", mothctl, "cocoon", *tail)


def _lamp_argv(mothctl: str, args: tuple[str, ...]) -> list[str] | None:
    dry = bool(args) and all(a in ("--dry-run", "-n") for a in args)
    if args and not dry:
        return None
    if dry:
        return _xterm("LAN preset", mothctl, "lamp", "--dry-run", hold=True)
    return _xterm("LAN preset", "pkexec", mothctl, "lamp", hold=True)


def argv_for(action: str, args: tuple[str, ...] | list[str] = ()) -> list[str] | None:
    """Command line for a palette action plus its arguments, or None when the
    arguments are not valid for that action or the needed program is missing."""
    argv = tuple(str(a) for a in args)

    if action == "lock":
        if argv:
            return None
        return _deshell_argv("--lock")
    if action == "dnd":
        if not argv:
            return _deshell_argv("--dnd", "toggle")
        if len(argv) == 1 and argv[0] in ("on", "off", "toggle", "status"):
            return _deshell_argv("--dnd", argv[0])
        return None
    if action == "shot":
        if not argv:
            return _deshell_argv("--screenshot")
        if argv == ("region",):
            return _deshell_argv("--screenshot", "--region")
        return None
    if action == "dim":
        if not argv:
            return _deshell_argv("--dim", "toggle")
        if len(argv) == 1 and argv[0] in DIM_ACTIONS:
            return _deshell_argv("--dim", argv[0])
        return None
    if action == "wifi":
        tool = _find(MOTH_SETTINGS)
        if tool is None or argv:
            return None
        return [tool, "wifi"]

    # Everything below drives mothctl.
    mothctl = _find(MOTHCTL)
    if mothctl is None:
        return None
    if action == "ssh":
        return _ssh_argv(mothctl, argv)
    if action == "ram":
        if argv:
            return None
        return _xterm("Memory", mothctl, "mem", "show", hold=True)
    if action == "status":
        if argv:
            return None
        return _xterm("Control center", mothctl)
    if action == "firewall":
        if argv and argv[0] not in ("list", "status", "show"):
            return None
        return _xterm("Firewall", mothctl, "firewall", "list", hold=True)
    if action == "persist":
        if argv:
            return None
        return _xterm("Persistence", "pkexec", mothctl, "persist-setup")
    if action == "cocoon":
        return _cocoon_argv(mothctl, argv)
    if action == "lamp":
        return _lamp_argv(mothctl, argv)
    if action == "presets":
        if argv and argv[0] not in ("list", "ls"):
            return None
        return _xterm("Presets", mothctl, "preset", "list", hold=True)
    return None
