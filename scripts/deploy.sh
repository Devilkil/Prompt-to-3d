#!/usr/bin/env bash
# Prompt-to-3D: update to the latest code and restart the backend on a GPU server.
#
#   bash scripts/deploy.sh
#
# Runs in the foreground. Start it inside tmux to keep it alive after you disconnect.
set -euo pipefail

WORKSPACE="${WORKSPACE:-/workspace/Prompt-to-3d}"

echo "[deploy] Pulling the latest code"
git -C "$WORKSPACE" pull --ff-only origin main

echo "[deploy] Stopping the running backend, if any"
# The backend is started as "python run.py", so that is the name to look for.
pkill -f "[p]ython run\.py" && sleep 2 || echo "[deploy] Nothing was running"

echo "[deploy] Starting the backend"
cd "$WORKSPACE/PT3-backend"
exec venv/bin/python run.py
