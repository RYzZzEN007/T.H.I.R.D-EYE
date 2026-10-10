#!/bin/bash
# pull Pi changes back into the repo, for when you edited over SSH
set -e
HOST=${1:-dhruv@thirdeye.local}
rsync -av \
  --exclude '__pycache__' --exclude '*.pyc' \
  "$HOST:~/thirdeye/" "$(dirname "$0")/../pi/"
echo "pulled from $HOST, now run git diff"
