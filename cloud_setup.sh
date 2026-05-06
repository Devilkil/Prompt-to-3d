#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# Prompt-to-3D  —  One-shot cloud pod setup
#
# Usage (run once on a fresh pod):
#   bash cloud_setup.sh
#
# Then configure .env:
#   cp PT3-backend/.env.example PT3-backend/.env
#   nano PT3-backend/.env          # set HOST, PORT, ALLOWED_ORIGINS
#
# Then start:
#   bash deploy.sh
# ─────────────────────────────────────────────────────────────────────────────
set -e

REPO="https://github.com/nikkvijay/Prompt-to-3d.git"
WORKSPACE="/workspace/Prompt-to-3d"

echo ""
echo "╔══════════════════════════════════════╗"
echo "║   Prompt-to-3D  Cloud Setup          ║"
echo "╚══════════════════════════════════════╝"
echo ""

# ── 1. System packages ────────────────────────────────────────────────────────
echo "[1/7] Installing system packages …"
apt-get update -q
apt-get install -y -q git python3-pip python3-venv \
    libgl1 libglib2.0-0 libgomp1 \
    curl wget build-essential

# ── 2. Clone / update repo ────────────────────────────────────────────────────
echo "[2/7] Setting up project repo …"
if [ -d "$WORKSPACE/.git" ]; then
    echo "  repo exists — pulling latest …"
    cd "$WORKSPACE" && git pull origin main
else
    echo "  cloning from GitHub …"
    git clone "$REPO" "$WORKSPACE"
    cd "$WORKSPACE"
fi

cd "$WORKSPACE/PT3-backend"

# ── 3. Python venv ────────────────────────────────────────────────────────────
echo "[3/7] Creating Python venv …"
python3 -m venv venv
source venv/bin/activate

# ── 4. PyTorch with CUDA ──────────────────────────────────────────────────────
echo "[4/7] Installing PyTorch (CUDA 12.1) …"
# Use cu121 for RTX 3090 / A100 / H100 compatibility
pip install --quiet torch==2.5.1 torchvision \
    --index-url https://download.pytorch.org/whl/cu121

# ── 5. Backend + pipeline dependencies ───────────────────────────────────────
echo "[5/7] Installing backend dependencies …"
pip install --quiet -r requirements.txt
pip install --quiet -r pipeline/requirements.txt
pip install --quiet pymeshlab rembg[gpu] xformers

# ── 6. Hunyuan3D-2 (hy3dgen) ─────────────────────────────────────────────────
echo "[6/7] Installing Hunyuan3D-2 (hy3dgen) …"
if [ ! -d "/tmp/Hunyuan3D-2" ]; then
    git clone --depth 1 https://github.com/Tencent/Hunyuan3D-2.git /tmp/Hunyuan3D-2
fi
cd /tmp/Hunyuan3D-2
pip install --quiet -e .
# Build custom CUDA rasterizer
if [ -d "hy3dgen/texgen/custom_rasterizer" ]; then
    cd hy3dgen/texgen/custom_rasterizer
    python setup.py build_ext --inplace 2>&1 | tail -5 || echo "  rasterizer build failed — texture may fall back to CPU"
    cd /tmp/Hunyuan3D-2
fi
cd "$WORKSPACE/PT3-backend"

# ── 7. Environment config ─────────────────────────────────────────────────────
echo "[7/7] Setting up .env …"
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ""
    echo "  ⚠  Created .env from template."
    echo "     Edit it now to set your pod IP and ports:"
    echo "       nano $WORKSPACE/PT3-backend/.env"
    echo ""
fi

source venv/bin/activate

echo ""
echo "╔══════════════════════════════════════╗"
echo "║   Setup complete!                    ║"
echo "╚══════════════════════════════════════╝"
echo ""
echo "Next steps:"
echo "  1. Edit .env:  nano PT3-backend/.env"
echo "  2. Start:      bash deploy.sh"
echo ""
