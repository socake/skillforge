#!/bin/sh
set -eu
cd "$(dirname "$0")/assets"
case "${1:-status}" in
  start|upgrade)
    umask 077
    mkdir -p .secrets
    if [ ! -s .secrets/vnc_password ]; then
      python3 -c 'import secrets; print(secrets.token_urlsafe(6))' > .secrets/vnc_password
    fi
    docker compose up --build -d --wait --wait-timeout 90 ;;
  stop) docker compose stop ;;
  status) docker compose ps ;;
  *) echo "usage: ./desktop.sh start|upgrade|stop|status" >&2; exit 2 ;;
esac
