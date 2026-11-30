#!/usr/bin/env bash
# Install deshell for the current user: no sudo, no pip.
#
#   ./install.sh              install into ~/.local
#   ./install.sh --autostart  also start deshell at login
#   ./install.sh --uninstall  remove installed files (config is kept)
#
# Everything goes under XDG_DATA_HOME (~/.local/share), ~/.local/bin and
# XDG_CONFIG_HOME (~/.config). Nothing outside the user's home is touched.
set -euo pipefail

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
BIN_DIR="$HOME/.local/bin"
LIB_DIR="$DATA_HOME/deshell"
APP_DIR="$DATA_HOME/applications"
AUTOSTART_DIR="$CONFIG_HOME/autostart"

AUTOSTART=false
UNINSTALL=false

usage() {
    cat <<'EOF'
Usage: ./install.sh [--autostart | --uninstall]

  (no option)   install the deshell package and its menu entry
  --autostart   also add an autostart entry for the next login
  --uninstall   remove the package, the command and both entries
                (~/.config/deshell/config.toml is kept)
  -h, --help    show this message
EOF
}

for arg in "$@"; do
    case "$arg" in
        --autostart) AUTOSTART=true ;;
        --uninstall) UNINSTALL=true ;;
        -h|--help) usage; exit 0 ;;
        *)
            echo "deshell: unknown option: $arg" >&2
            usage >&2
            exit 2
            ;;
    esac
done

ROOT="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/deshell/__init__.py")"

check_python() {
    if ! command -v python3 >/dev/null 2>&1; then
        echo "deshell: python3 is required but was not found on PATH" >&2
        exit 1
    fi
    if ! python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)'; then
        echo "deshell: Python 3.11 or newer is required (found $(python3 -V 2>&1))" >&2
        exit 1
    fi
    if ! python3 - <<'PY'
import sys
try:
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_version("GdkX11", "3.0")
    gi.require_version("Pango", "1.0")
    gi.require_version("Wnck", "3.0")
    from gi.repository import Gdk, GdkX11, Gio, GLib, Gtk, Pango, Wnck  # noqa: F401
except Exception as exc:
    print(exc, file=sys.stderr)
    raise SystemExit(1)
PY
    then
        cat >&2 <<'EOF'
deshell: the GTK3 / PyGObject runtime is incomplete.
Install it with your package manager:
  Debian/Ubuntu/Mint: sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-wnck-3.0
  Fedora:             sudo dnf install python3-gobject gtk3 libwnck3
  Arch:               sudo pacman -S python-gobject gtk3 libwnck3
EOF
        exit 1
    fi
}

desktop_entry() {
    cat <<EOF
[Desktop Entry]
Type=Application
Name=deshell
GenericName=Desktop Shell
Comment=GTK3 desktop shell for X11
Exec="$BIN_DIR/deshell"
Icon=applications-system
Terminal=false
Categories=System;
Keywords=panel;shell;desktop;tray;
EOF
}

uninstall() {
    rm -rf "$LIB_DIR"
    rm -f "$BIN_DIR/deshell" "$APP_DIR/deshell.desktop" \
        "$AUTOSTART_DIR/deshell.desktop"
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
    fi
    echo "deshell $VERSION removed."
    echo "Your config was kept in $CONFIG_HOME/deshell/config.toml"
}

install() {
    check_python

    mkdir -p "$LIB_DIR" "$BIN_DIR" "$APP_DIR"
    rm -rf "$LIB_DIR/deshell"
    cp -R "$ROOT/deshell" "$LIB_DIR/deshell"
    find "$LIB_DIR/deshell" -type d -name __pycache__ -prune -exec rm -rf {} +
    find "$LIB_DIR/deshell" -type f -name '*.pyc' -delete

    cat >"$BIN_DIR/deshell" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="$LIB_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m deshell "\$@"
EOF
    chmod +x "$BIN_DIR/deshell"

    desktop_entry >"$APP_DIR/deshell.desktop"

    if "$AUTOSTART"; then
        mkdir -p "$AUTOSTART_DIR"
        {
            desktop_entry
            echo "X-GNOME-Autostart-enabled=true"
        } >"$AUTOSTART_DIR/deshell.desktop"
    fi

    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
    fi

    echo "deshell $VERSION installed."
    echo "  command:  $BIN_DIR/deshell"
    echo "  package:  $LIB_DIR/deshell"
    echo "  menu:     $APP_DIR/deshell.desktop"
    if "$AUTOSTART"; then
        echo "  autostart: $AUTOSTART_DIR/deshell.desktop"
        echo
        echo "Stop xfce4-panel (or remove it from autostart): two panels both"
        echo "reserve struts and would be stacked at the top of the screen."
    else
        echo "  autostart: disabled (rerun with --autostart to enable)"
    fi

    case ":$PATH:" in
        *":$BIN_DIR:"*) echo; echo "Run it with: deshell" ;;
        *)
            echo
            echo "Add $BIN_DIR to PATH, or run:"
            echo "  $BIN_DIR/deshell"
            ;;
    esac
}

if "$UNINSTALL"; then
    uninstall
else
    install
fi
