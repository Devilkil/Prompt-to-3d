# GPU server runbook

How to rebuild the backend quickly when a rented GPU server has been deleted. It was written for CheapCUDA and works on similar Ubuntu servers with root access.

It assumes that accounts and jobs are in Postgres and that files are in Cloudflare R2, as described in [Keep your data](deployment.md#keep-your-data). Data that was only on the old server is gone.

Replace the values in angle brackets with your own.

## 1. Restore the backend

```bash
ssh root@<GPU_IP> -p <SSH_PORT>

curl -fsSLO https://raw.githubusercontent.com/Devilkil/Prompt-to-3d/main/scripts/cheapcuda_bootstrap.sh
PORT=<HTTP_PORT> FRONTEND_ORIGIN=https://<your-frontend> bash cheapcuda_bootstrap.sh
```

The script installs the backend in `/root/Prompt-to-3d` and runs it as the `prompt-to-3d-backend` service, which restarts by itself. It does not install PyTorch or the models, so login and history work at this point but generation does not.

> **Warning:** the script updates an existing checkout to match GitHub and discards local changes. If `/tmp/prompt-to-3d-backend-upload.tar.gz` exists, it replaces the whole folder, including `.env`, with that archive.

## 2. Add your secrets

Edit `/root/Prompt-to-3d/PT3-backend/.env`:

```ini
DATABASE_URL=<POSTGRES_URL>
R2_ACCOUNT_ID=<ACCOUNT_ID>
R2_ACCESS_KEY_ID=<KEY_ID>
R2_SECRET_ACCESS_KEY=<SECRET>
R2_BUCKET_NAME=<BUCKET>
```

```bash
supervisorctl restart prompt-to-3d-backend
curl http://127.0.0.1:<HTTP_PORT>/health
```

## 3. Install the models

```bash
git clone --depth 1 https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1.git /root/Hunyuan3D-2.1

cd /root/Prompt-to-3d/PT3-backend
venv/bin/pip install torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cu124
venv/bin/pip install -r requirements.txt -r pipeline/requirements.txt -r /root/Hunyuan3D-2.1/requirements.txt
```

This needs Python 3.10 or 3.11. The `.env` file expects the weights in `/root/models`. Either copy them there, or let the backend download them by using the default names:

```ini
SDXL_MODEL_PATH=stabilityai/stable-diffusion-xl-base-1.0
HUNYUAN_MODEL_PATH=tencent/Hunyuan3D-2.1
```

Restart the service, then generate one model with the `fast` preset as a test.

## 4. Reconnect the web interface

A new server has a new address. Update `VITE_API_URL`, or the `/api` rule in `PT3-frontend/vercel.json`, as described in [Web interface on Vercel](deployment.md#web-interface-on-vercel). Then deploy the interface and check it:

```bash
curl https://<your-frontend>/api/health
```

The answer should be JSON with `"status":"ok"`.

## When the server is running but the backend is not

```bash
supervisorctl status prompt-to-3d-backend
tail -80 /var/log/prompt-to-3d-backend.err.log
supervisorctl restart prompt-to-3d-backend
```
