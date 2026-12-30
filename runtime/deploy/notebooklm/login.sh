#!/bin/bash
set -Eeuo pipefail
[[ $(id -u) == 0 ]] || { echo 'Run as root'; exit 1; }
exec 9>/run/lock/topicbrief-login.lock
flock -n 9 || { echo 'NotebookLM login already running'; exit 1; }
echo 'Set a temporary VNC password (maximum 8 characters).'
x11vnc -storepasswd /run/topicbrief-vnc.pass
chmod 600 /run/topicbrief-vnc.pass
systemctl stop topicbrief-browser
cleanup() {
  rm -f -- /run/topicbrief-vnc.pass
  systemctl start topicbrief-browser
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
export PLAYWRIGHT_BROWSERS_PATH=/opt/topicbrief/browsers
xvfb-run -a -s '-screen 0 1280x900x24 -nolisten tcp' /opt/topicbrief/login-display.sh
read -r -p 'Signed in to the dedicated NotebookLM account? Type yes to enable worker: ' answer
if [[ $answer == yes ]]; then
  runuser -u topicbrief-browser -- touch /var/lib/topicbrief-browser/login-ready
fi
