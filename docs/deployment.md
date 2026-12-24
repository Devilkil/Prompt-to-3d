# Deployment guide

The backend runs on a machine with an NVIDIA GPU. The web interface is a static site that can be hosted anywhere, for example on Vercel.

- [GPU server: setup script](#gpu-server-setup-script)
- [GPU server: manual installation](#gpu-server-manual-installation)
- [Docker](#docker)
- [Web interface on Vercel](#web-interface-on-vercel)
- [Keep your data](#keep-your-data)
- [Before you open it to other people](#before-you-open-it-to-other-people)
- [Troubleshooting](#troubleshooting)

## Requirements

| | |
| --- | --- |
| GPU | NVIDIA. 10 GB of memory for Hunyuan3D-2.1 shape generation, according to its authors. SDXL moves parts of itself to normal memory below 12 GB |
| Disk | About 15 GB for model weights, plus the Python packages |
| Python | 3.10 or 3.11. Hunyuan3D-2.1 pins NumPy 1.24.4, which has no build for 3.12 |

The two models run one after the other, so peak memory is that of the larger one, not the sum.

## GPU server: setup script

For a fresh Ubuntu server, as root:

```bash
curl -fsSLO https://raw.githubusercontent.com/Devilkil/Prompt-to-3d/main/scripts/cloud_setup.sh
bash cloud_setup.sh
```

It installs the backend, PyTorch and Hunyuan3D-2.1 under `/workspace`, and creates a `.env` file. If the server's Python is newer than 3.11, install 3.10 or 3.11 and run `PYTHON=python3.10 bash cloud_setup.sh`.

Then set `ALLOWED_ORIGINS` in `/workspace/Prompt-to-3d/PT3-backend/.env` and start the backend inside `tmux`, so it survives when you disconnect:

```bash
tmux new -s prompt-to-3d
bash /workspace/Prompt-to-3d/scripts/deploy.sh
```

Run `deploy.sh` again to update: it pulls the latest code and restarts the backend. The first generation takes longer, because it downloads the model weights.

## GPU server: manual installation

```bash
git clone https://github.com/Devilkil/Prompt-to-3d.git
git clone --depth 1 https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1.git

cd Prompt-to-3d/PT3-backend
python3.10 -m venv venv
source venv/bin/activate
pip install torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt -r pipeline/requirements.txt -r ../../Hunyuan3D-2.1/requirements.txt

cp .env.example .env
```

Set the path to the second clone in `.env`, then start the backend:

```ini
HUNYUAN_REPO_PATH=/absolute/path/to/Hunyuan3D-2.1
```

```bash
python run.py
```

The PyTorch version is the one the Hunyuan3D-2.1 authors test with. The parts of their guide about texture generation are not needed, because this app only uses shape generation.

To download the weights in advance, use the commands at the top of `PT3-backend/.env.cloud.example`.

## Docker

The image contains the backend with **Hunyuan3D-2.0**, which installs as a normal Python package. For 2.1, use the setup script.

```bash
docker build -t prompt-to-3d .
docker run --gpus all -p 8000:8000 \
  -v /your/volume:/workspace \
  -e DATABASE_PATH=/workspace/data/app.db \
  -e IMAGES_DIR=/workspace/output/images \
  -e MODELS_DIR=/workspace/output/models \
  -e ALLOWED_ORIGINS='["https://your-frontend.example.com"]' \
  prompt-to-3d
```

The volume keeps the model weights, database and results when the container is replaced.

## Web interface on Vercel

1. Import the repository and set the root directory to `PT3-frontend`. The build settings are in `vercel.json`.
2. Tell the interface where the backend is, in one of two ways.

**The backend has an HTTPS address (recommended).** Set `VITE_API_URL` to it in the Vercel project settings, and add your Vercel address to `ALLOWED_ORIGINS` on the backend.

**The backend only has a plain HTTP address.** Browsers block HTTP calls from an HTTPS page, so let Vercel forward them. Add this rule in `PT3-frontend/vercel.json`, **before** the existing catch-all rule:

```json
"rewrites": [
  { "source": "/api/(.*)", "destination": "http://<server-address>:<port>/$1" },
  { "source": "/(.*)", "destination": "/index.html" }
]
```

Leave `VITE_API_URL` unset, because a production build uses `/api` by default. Traffic between Vercel and your server is not encrypted this way, and that includes passwords and tokens. Use it for testing only.

## Keep your data

By default, accounts and results live on the GPU server's disk. On a rented server that can disappear, store them elsewhere:

- **Accounts and jobs:** set `DATABASE_URL` to a Postgres database, such as Supabase. To copy an existing SQLite database, run `python scripts/migrate_sqlite_to_postgres.py` in `PT3-backend`.
- **Images and models:** set the four `R2_` values for a private Cloudflare R2 bucket. To upload existing files, run `python scripts/backfill_r2_objects.py --dry-run` first, then again without `--dry-run`.

See [Configuration](configuration.md) for each value.

## Before you open it to other people

- [ ] The backend is reached over HTTPS
- [ ] `ALLOWED_ORIGINS` lists only your own web address
- [ ] Registration is limited by your own access control if the server is public, because anyone who can reach it can sign up and use the GPU
- [ ] `ADMIN_USER_IDS` lists only accounts that are already registered
- [ ] The R2 bucket is private
- [ ] You have read the licences of [Hunyuan3D-2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/LICENSE) and [SDXL](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/blob/main/LICENSE.md), including where they apply

## Troubleshooting

| Problem | What to check |
| --- | --- |
| A job fails with `No module named 'torch'` | The model packages are not installed in the environment that runs the backend |
| A job fails with `No module named 'hy3dgen'` | `HUNYUAN_REPO_PATH` is missing or wrong, so neither Hunyuan3D package was found |
| `CUDA out of memory` | Use the `fast` preset, and close other programs that use the GPU |
| The interface cannot reach the backend | Open `/health` on the backend address, then check `ALLOWED_ORIGINS` and `VITE_API_URL` |
| On Vercel, `/api/health` returns a web page | The `/api` rule is missing, or it comes after the catch-all rule |
| `409` when you generate | Another job is running. `/health` shows `"busy": true` |
| SDXL times out on the first run | The weights are still downloading. Download them in advance, or raise `SDXL_TIMEOUT_SECONDS` |
