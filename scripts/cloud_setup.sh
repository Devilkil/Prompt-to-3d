#!/usr/bin/env bash
# Prompt-to-3D: one-time setup on a fresh Ubuntu GPU server.
#
#   curl -fsSLO https://raw.githubusercontent.com/Devilkil/Prompt-to-3d/main/scripts/cloud_setup.sh
#   bash cloud_setup.sh
#
# Installs the backend and Hunyuan3D-2.1 (shape generation). Model weights,
# about 15 GB, download from Hugging Face on the first generation.
# Afterwards, edit PT3-backend/.env and run: bash scripts/deploy.sh
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/Devilkil/Prompt-to-3d.git}"
WORKSPACE="${WORKSPACE:-/workspace/Prompt-to-3d}"
HUNYUAN_DIR="${HUNYUAN_DIR:-/workspace/Hunyuan3D-2.1}"
PYTHON="${PYTHON:-python3}"
TORCH_INDEX="${TORCH_INDEX:-https://download.pytorch.org/whl/cu124}"

if command -v "$PYTHON" >/dev/null && ! "$PYTHON" -c 'import sys; sys.exit(not (3, 10) <= sys.version_info[:2] <= (3, 11))'; then
    echo "Hunyuan3D-2.1 needs Python 3.10 or 3.11, but $PYTHON is $("$PYTHON" --version)." >&2
    echo "Install one of them and run: PYTHON=python3.10 bash cloud_setup.sh" >&2
    exit 1
fi

echo "[1/6] Installing system packages"
apt-get update -q
apt-get install -y -q git python3-pip python3-venv \
    libgl1 libglib2.0-0 libgomp1 curl build-essential

echo "[2/6] Getting the project"
if [ -d "$WORKSPACE/.git" ]; then
    git -C "$WORKSPACE" pull --ff-only origin main
else
    git clone "$REPO_URL" "$WORKSPACE"
fi

echo "[3/6] Getting Hunyuan3D-2.1"
if [ ! -d "$HUNYUAN_DIR/.git" ]; then
    git clone --depth 1 https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1.git "$HUNYUAN_DIR"
fi

echo "[4/6] Creating the Python environment"
cd "$WORKSPACE/PT3-backend"
"$PYTHON" -m venv venv
venv/bin/python -m pip install --quiet --upgrade pip wheel setuptools

echo "[5/6] Installing PyTorch and dependencies (this takes a while)"
# The versions Hunyuan3D-2.1 documents as tested. Override TORCH_INDEX for another CUDA version.
venv/bin/pip install --quiet torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1 --index-url "$TORCH_INDEX"
# One command, so pip finds versions that suit the backend, SDXL and Hunyuan3D together.
venv/bin/pip install --quiet \
    -r requirements.txt \
    -r pipeline/requirements.txt \
    -r "$HUNYUAN_DIR/requirements.txt"

echo "[6/6] Creating .env"
if [ ! -f .env ]; then
    cp .env.example .env
    cat >> .env <<EOF

# Added by scripts/cloud_setup.sh
HOST=0.0.0.0
PORT=8000
HUNYUAN_REPO_PATH=$HUNYUAN_DIR
EOF
    chmod 600 .env
fi

echo ""
echo "Setup complete. Next:"
echo "  1. Set ALLOWED_ORIGINS in $WORKSPACE/PT3-backend/.env to your frontend address"
echo "  2. Start the backend: bash $WORKSPACE/scripts/deploy.sh"
