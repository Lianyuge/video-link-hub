#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then python -m venv .venv; fi
.venv/bin/python -m pip install -q "yt-dlp[default]" requests
nohup .venv/bin/python -u app.py </dev/null >/tmp/video-link-hub.log 2>&1 &
