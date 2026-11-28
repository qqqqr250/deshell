#!/usr/bin/env bash
# Run deshell inside a nested Xephyr server so the real session stays untouched.
#
#   ./run-nested.sh              # 1366x768 on :1
#   DESHELL_SCREEN=1280x800 ./run-nested.sh
#
# Inside the nested server we start a private D-Bus session, then xfwm4
# (window manager + compositor), then the shell itself.
set -euo pipefail

cd "$(dirname "$(readlink -f "$0")")"

DISP="${DESHELL_DISPLAY:-:1}"
SCREEN="${DESHELL_SCREEN:-1366x768}"
NUM="${DISP#:}"
SOCKET="/tmp/.X11-unix/X${NUM}"

if [ -e "$SOCKET" ]; then
    echo "deshell: display ${DISP} is already in use" >&2
    exit 1
fi

echo "deshell: starting Xephyr on ${DISP} (${SCREEN})"
Xephyr "$DISP" -screen "$SCREEN" -ac -noreset -title "deshell nested ${DISP}" &
XEPHYR=$!

cleanup() {
    kill "$XEPHYR" 2>/dev/null || true
    wait "$XEPHYR" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

for _ in $(seq 1 100); do
    [ -e "$SOCKET" ] && break
    sleep 0.05
done
if [ ! -e "$SOCKET" ]; then
    echo "deshell: Xephyr failed to start" >&2
    exit 1
fi

export DISPLAY="$DISP"
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
# Power actions must never reach the real logind/session from the sandbox.
export DESHELL_SANDBOX=1

# A fresh session bus keeps xfconf/xfwm4 from reading or writing the real
# desktop's settings while we experiment.
dbus-run-session -- bash -c '
    set -e
    xfwm4 --compositor=on --replace >/tmp/deshell-xfwm4.log 2>&1 &
    WM=$!
    trap "kill $WM 2>/dev/null || true" EXIT
    sleep 0.4
    python3 -m deshell "$@"
' -- "$@"
