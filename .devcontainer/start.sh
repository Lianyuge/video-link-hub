#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
ready() { curl -fsS --max-time 2 http://127.0.0.1:8765/health 2>/dev/null | grep -q video-link-hub; }
if ready; then echo "Already running on 8765"; exit 0; fi
if [ ! -x .venv/bin/python ]; then python -m venv .venv; fi
.venv/bin/python -c 'import yt_dlp, requests' 2>/dev/null || .venv/bin/python -m pip install "yt-dlp[default]" requests
setsid -f .venv/bin/python -u app.py </dev/null >/tmp/video-link-hub.log 2>&1
for i in {1..20}; do
  if ready; then echo "Ready on port 8765"; exit 0; fi
  sleep 1
done
cat /tmp/video-link-hub.log
exit 1
