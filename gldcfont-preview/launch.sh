#!/usr/bin/env bash
# Init venv on first run, update deps on every run, then launch viewer.
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
    python3 -m venv .venv
fi

.venv/bin/pip install -q --upgrade -r requirements.txt
exec .venv/bin/python gldcfont_preview.py "$@"
