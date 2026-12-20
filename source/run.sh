#!/bin/sh
cd "$(dirname "$0")" || exit 1
if [ -x .venv-ww312/bin/python ] && [ -f ww-mac.sh ]; then
    exec /bin/sh ww-mac.sh
fi
if [ ! -x .venv/bin/python ]; then
    echo "Follow the setup steps in README.md first." >&2
    exit 1
fi
exec .venv/bin/python game/main.py
