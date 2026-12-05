#!/usr/bin/env bash
# T.H.I.R.D. Eye - start the detector and dashboard with the lock wired in.
#
#   ./run.sh                 finds the door unit automatically
#   ./run.sh 192.168.1.57    uses that IP directly
set -u
cd "$(dirname "$0")"

if [ $# -ge 1 ]; then
  IP="$1"
else
  echo "looking for the door unit..."
  IP=$(python3 find_lock.py 2>/dev/null | grep -o 'http://[0-9.]*' | head -1 | sed 's|http://||')
fi

if [ -z "${IP:-}" ]; then
  echo "Door unit not found. Starting WITHOUT the lock so the detector still runs."
  echo "The dashboard will say 'not configured', which will be accurate."
  exec python3 app.py
fi

echo "door unit at http://$IP"
export LOCK_URL="http://$IP"
export LOCK_TOKEN="thirdeye"
exec python3 app.py
