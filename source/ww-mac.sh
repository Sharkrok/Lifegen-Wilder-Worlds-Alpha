#!/bin/sh
set -eu
case "$0" in */*) cd "${0%/*}" ;; esac
fail() {
    printf '%s\n' "$1" >&2
    exit 1
}
main=main.py
if [ -f game/main.py ]; then
    main=game/main.py
fi
[ -f "$main" ] && [ -f requirements.txt ] || fail "Move ww-mac.sh into the folder with requirements.txt and the game folder, then try again."
envdir=.venv-ww312
if [ "${1:-}" = setup ]; then
    command -v python3.12 >/dev/null || fail "Install Python 3.12 from python.org, reopen Terminal and try again."
    python3.12 -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))' || fail "Please install Python 3.12 and reopen Terminal."
    if [ ! -x "$envdir/bin/python" ]; then
        python3.12 -m venv "$envdir"
    fi
elif [ ! -x "$envdir/bin/python" ]; then
    envdir=.venv
fi
python="$envdir/bin/python"
retry="Run sh ${0##*/} setup in your source folder."
[ -x "$python" ] || fail "$retry"
"$python" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))' || fail "This folder is using a different version of Python. You need Python 3.12. $retry"
if [ "${1:-}" = setup ]; then
    "$python" -m pip install --upgrade pip
    "$python" -m pip install --only-binary=pygame-ce -r requirements.txt
    "$python" -m pip check
fi
PYGAME_HIDE_SUPPORT_PROMPT=1 "$python" -c 'import platformdirs, pygame, pygame_gui' || fail "Setup stopped before the game was ready. $retry"
if [ "${1:-}" = setup ]; then
    printf 'Setup finished. Run sh %s to play.\n' "${0##*/}"
    exit 0
fi
exec "$python" "$main"
