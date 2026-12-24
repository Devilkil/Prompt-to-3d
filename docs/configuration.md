# Configuration

## Backend

The backend reads environment variables and `PT3-backend/.env`. Every setting is optional. Copy an example to start:

- `PT3-backend/.env.example` for your own computer
- `PT3-backend/.env.cloud.example` for a GPU server

Never commit a `.env` file.

### Server

| Variable | Default | Purpose |
| --- | --- | --- |
| `HOST` | `127.0.0.1` | Address to listen on. Use `0.0.0.0` to accept connections from other machines |
| `PORT` | `8000` | Port |
| `RELOAD` | `false` | Restart when code changes, for development |
| `ALLOWED_ORIGINS` | `["http://localhost:5173","http://127.0.0.1:5173"]` | Web addresses allowed to call the API, as a JSON list |

### Models

| Variable | Default | Purpose |
| --- | --- | --- |
| `HUNYUAN_MODEL_PATH` | `tencent/Hunyuan3D-2.1` | Hugging Face name or local folder |
| `HUNYUAN_SUBFOLDER` | `hunyuan3d-dit-v2-1` | Model folder inside it. Change it together with the path |
| `HUNYUAN_REPO_PATH` | not set | Your clone of the Hunyuan3D-2.1 repository. Needed for 2.1 |
| `HUNYUAN_FINETUNED_MODEL_PATH` | not set | Your own checkpoint, used instead of the path above |
| `SDXL_MODEL_PATH` | `stabilityai/stable-diffusion-xl-base-1.0` | Hugging Face name or local folder |
| `SDXL_LORA_PATH` | not set | Optional SDXL LoRA |
| `SDXL_LORA_SCALE` | `1.0` | Strength of the LoRA |
| `SDXL_PYTHON` | the backend's Python | A different Python interpreter for SDXL |
| `SDXL_TIMEOUT_SECONDS` | `900` | Time limit for the concept image |
| `SDXL_REFINER_PATH` | not set | Optional SDXL refiner, for GPUs with 16 GB or more. Must be a real environment variable, not a line in `.env` |
| `ZERO123_GPU` | `0` | Only for the experimental multi-view module |

To use **Hunyuan3D-2.0**, install its `hy3dgen` package and set `HUNYUAN_MODEL_PATH=tencent/Hunyuan3D-2` and `HUNYUAN_SUBFOLDER=hunyuan3d-dit-v2-0`.

### Accounts

| Variable | Default | Purpose |
| --- | --- | --- |
| `ADMIN_USER_IDS` | `[]` | Accounts with admin access, as a JSON list |
| `SESSION_TTL_HOURS` | `72` | How long a login lasts |
| `MIN_PASSWORD_CHARS` | `12` | Minimum password length |
| `AUTH_RATE_LIMIT_ATTEMPTS` | `5` | Attempts allowed in each window |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | `900` | Length of the window |

**Making an admin:** register the account first, then add its user ID to `ADMIN_USER_IDS` and restart the backend. Registration is open, so a listed name that nobody has registered yet could be taken by a stranger.

**Behind a proxy:** the rate limit uses the address of the connection. To use the visitor's address instead, set `FORWARDED_ALLOW_IPS` to the address of your own proxy. The web server reads it directly, so it must be a real environment variable, not a line in `.env`.

### Storage

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | not set | Postgres address. Replaces SQLite when set |
| `DATABASE_PATH` | `PT3-backend/data/app.db` | SQLite file |
| `IMAGES_DIR` | `PT3-backend/output/images` | Concept and uploaded images |
| `MODELS_DIR` | `PT3-backend/output/models` | GLB files |
| `R2_ACCOUNT_ID` | not set | Cloudflare R2 account |
| `R2_ACCESS_KEY_ID` | not set | R2 key |
| `R2_SECRET_ACCESS_KEY` | not set | R2 secret |
| `R2_BUCKET_NAME` | not set | R2 bucket. Keep it private |

R2 is used only when all four `R2_` values are set.

## Web interface

Set these in `PT3-frontend/.env.local`, or in your hosting provider's settings. They are built into the page, so rebuild after a change and never put a secret in them.

| Variable | Default | Purpose |
| --- | --- | --- |
| `VITE_API_URL` | `http://127.0.0.1:8000` in development, `/api` in a production build | Backend address |
| `VITE_AUTH_DISABLED` | `false` | `true` skips the login page, for working on the design only. The backend still requires a login |
