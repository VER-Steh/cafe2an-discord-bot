#!/bin/bash
set -euo pipefail

# Sesuaikan path ini dengan lokasi folder deploy di mini server.
cd /home/dki/hosting/bots/cafe2an-bot

/usr/bin/docker compose pull --quiet
/usr/bin/docker compose up -d --no-build --remove-orphans
/usr/bin/docker image prune -f > /dev/null
