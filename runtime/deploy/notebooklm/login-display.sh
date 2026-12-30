#!/bin/bash
set -Eeuo pipefail
: "${DISPLAY:?Missing virtual display}"
xhost +SI:localuser:topicbrief-browser >/dev/null
openbox >/dev/null 2>&1 &
wm=$!
x11vnc -display "$DISPLAY" -localhost -rfbport 5905 -rfbauth /run/topicbrief-vnc.pass -forever -shared -noxdamage >/dev/null 2>&1 &
vnc=$!
cleanup() { kill "$vnc" "$wm" 2>/dev/null || true; }
trap cleanup EXIT
chrome=$(/opt/topicbrief/.venv/bin/python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()')
runtime=$(mktemp -d /run/topicbrief-runtime.XXXXXX)
chown topicbrief-browser:topicbrief-browser "$runtime"
chmod 700 "$runtime"
trap 'cleanup; rmdir "$runtime" 2>/dev/null || true' EXIT
echo 'Connect through SSH to VNC 127.0.0.1:5905. Close Chromium after signing in.'
runuser -u topicbrief-browser -- env -i PATH=/usr/bin:/bin HOME=/var/lib/topicbrief-browser DISPLAY="$DISPLAY" XAUTHORITY=/dev/null XDG_RUNTIME_DIR="$runtime" "$chrome" --user-data-dir=/var/lib/topicbrief-browser/profile --no-first-run --no-default-browser-check --no-sandbox https://notebook.google.com/
