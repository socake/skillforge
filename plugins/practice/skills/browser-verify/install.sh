#!/bin/sh
set -eu
cd "$(dirname "$0")"
venv=${BV_VENV:-"$HOME/.local/share/browser-verify/venv"}
umask 077
python3 -m venv "$venv"
"$venv/bin/python" -m pip install --upgrade -r assets/requirements.txt
if [ "${BV_ENGINE:-local}" != cdp ]; then
  "$venv/bin/python" -m playwright install chromium --only-shell
fi
./bv doctor
