#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ $(id -u) == 0 && $# -le 1 ]] || { echo 'Usage: sudo bash runtime/install-profile.sh [topicbrief-private.json]'; exit 1; }
if [[ -e /opt/topicbrief || -e /etc/topicbrief.env || -e /var/lib/topicbrief || -e /etc/systemd/system/topicbrief-review.service ]]; then
  echo 'An installation or its state already exists. Use a fresh Ubuntu host for this installer.'
  exit 1
fi
root=$(cd "$(dirname "$0")" && pwd)
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
if [[ $# == 1 ]]; then
  python3 "$root/prepare_profile.py" "$1" "$temp"
else
  python3 "$root/setup-profile.py" "$temp"
fi
if [[ -e "$temp/notebook.enabled" ]]; then
  bash "$root/deploy/notebooklm/install.sh"
  chmod 755 /opt/topicbrief /opt/topicbrief/src
else
  apt-get update
  apt-get install -y python3-venv
  getent group topicbrief-bridge >/dev/null || groupadd --system topicbrief-bridge
  id topicbrief >/dev/null 2>&1 || useradd --system --user-group --home-dir /var/lib/topicbrief --shell /usr/sbin/nologin topicbrief
  install -d -m 755 /opt/topicbrief /opt/topicbrief/src
  install -m 644 "$root"/src/{news.py,topicbrief_review.py} /opt/topicbrief/src/
  (umask 022; python3 -m venv /opt/topicbrief/.venv
  /opt/topicbrief/.venv/bin/pip install 'requests>=2.32,<3')
  install -d -o topicbrief -g topicbrief -m 700 /var/lib/topicbrief
  install -d -m 755 /var/lib/topicbrief-bridge
  install -d -o topicbrief -g topicbrief-bridge -m 2750 /var/lib/topicbrief-bridge/{in,out}
  install -m 644 "$root/deploy/notebooklm/topicbrief-review.service" /etc/systemd/system/
fi
install -o topicbrief -g topicbrief -m 600 "$temp/config.json" /var/lib/topicbrief/config.json
install -o topicbrief -g topicbrief -m 600 "$temp/sources.json" /var/lib/topicbrief/sources.json
install -m 600 "$temp/topicbrief.env" /etc/topicbrief.env
systemctl daemon-reload
systemctl enable --now topicbrief-review.service
if [[ -e "$temp/notebook.enabled" ]]; then
  systemctl enable --now topicbrief-browser.service
  echo 'NotebookLM is installed. Run sudo /opt/topicbrief/login.sh through the SSH/VNC tunnel.'
fi
systemctl is-active topicbrief-review.service
