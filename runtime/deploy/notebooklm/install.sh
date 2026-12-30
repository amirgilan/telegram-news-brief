#!/usr/bin/env bash
set -euo pipefail
umask 022
[[ $(id -u) == 0 ]] || { echo "Run with sudo"; exit 1; }
root=$(cd "$(dirname "$0")/../.." && pwd)
apt-get update
apt-get install -y python3-venv ffmpeg curl poppler-utils xvfb xauth x11-xserver-utils x11vnc openbox
getent group topicbrief-bridge >/dev/null || groupadd --system topicbrief-bridge
id topicbrief >/dev/null 2>&1 || useradd --system --user-group --home-dir /var/lib/topicbrief --shell /usr/sbin/nologin topicbrief
id topicbrief-browser >/dev/null 2>&1 || useradd --system --user-group --home-dir /var/lib/topicbrief-browser --shell /usr/sbin/nologin topicbrief-browser
install -d -m 0755 /opt/topicbrief /opt/topicbrief/src
install -m 0644 "$root"/src/{news.py,nlm_worker.py,topicbrief_review.py} /opt/topicbrief/src/
install -m 0755 "$root"/deploy/notebooklm/{login.sh,login-display.sh} /opt/topicbrief/
install -d -o topicbrief -g topicbrief -m 0700 /var/lib/topicbrief
install -d -o topicbrief-browser -g topicbrief-browser -m 0700 /var/lib/topicbrief-browser
install -d -m 0755 /var/lib/topicbrief-bridge
install -d -o topicbrief -g topicbrief-bridge -m 2750 /var/lib/topicbrief-bridge/in
install -d -o topicbrief-browser -g topicbrief-bridge -m 2750 /var/lib/topicbrief-bridge/out
python3 -m venv /opt/topicbrief/.venv
/opt/topicbrief/.venv/bin/pip install 'playwright>=1.51,<2' 'requests>=2.32,<3'
PLAYWRIGHT_BROWSERS_PATH=/opt/topicbrief/browsers /opt/topicbrief/.venv/bin/playwright install --with-deps chromium
chmod -R a+rX /opt/topicbrief/browsers
install -m 0644 "$root"/deploy/notebooklm/*.service /etc/systemd/system/
systemctl daemon-reload
