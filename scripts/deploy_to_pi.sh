#!/bin/bash
# push repo pi/ folder to the Pi. repo is the source of truth.
set -e
HOST=${1:-dhruv@thirdeye.local}
rsync -av --delete \
  --exclude '__pycache__' --exclude '*.pyc' \
  "$(dirname "$0")/../pi/" "$HOST:~/thirdeye/"
echo "deployed to $HOST"
