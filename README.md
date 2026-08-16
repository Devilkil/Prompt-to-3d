# Prompt-to-3D

Prompt-to-3D is a full-stack web app that turns a text prompt, or an uploaded reference image, into an interactive 3D model. The app is built around a two-stage AI pipeline:

1. Text prompt to SDXL image
2. SDXL/reference image to Hunyuan3D GLB model

The frontend runs as a Vite React app, the backend runs as a FastAPI service on a GPU server, user/job metadata is stored in SQLite or Supabase Postgres, and generated files can be stored locally or in Cloudflare R2.

## What The App Does

- Lets users sign up and log in with a user ID and password.
- Stores each user's generated jobs separately.
- Generates a clean SDXL concept image from a text prompt.
- Converts that concept image into a `.glb` 3D model with Hunyuan3D.
- Lets users upload their own image to skip SDXL and directly generate a 3D model.
- Shows generation progress in the UI.
- Shows the generated SDXL image preview.
- Loads the generated GLB inside an interactive Three.js viewer.
- Supports model download and image download.
- Shows a private "My Models" history page.
- Supports Cloudflare R2 for persistent image and GLB storage.
- Supports Supabase Postgres for persistent users, sessions, and job history.
- Supports SDXL LoRA loading during inference for improved product/prop images.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Three.js |
| Backend | FastAPI, Pydantic, Uvicorn |
| Auth | Bearer token sessions, PBKDF2 password hashing |
| Database | SQLite by default, Supabase Postgres when `DATABASE_URL` is set |
| Image Model | Stable Diffusion XL through Hugging Face Diffusers |
| 3D Model | Hunyuan3D-2.1 through local Python inference |
| Storage | Local disk by default, Cloudflare R2 when configured |
| Deployment | Vercel frontend, CheapCUDA or another GPU host for backend |

## High-Level Architecture

```mermaid
flowchart LR
  A["User in React UI"] --> B["FastAPI backend"]
  B --> C["Auth and job creation"]
  C --> D["Database: users, sessions, jobs"]
  C --> E["SDXL text-to-image"]
  E --> F["PNG concept image"]
  F --> G["Hunyuan3D image-to-3D"]
  G --> H["GLB model"]
  F --> I["Local disk or Cloudflare R2"]
  H --> I
  I --> J["Authenticated image/GLB routes"]
  J --> K["Three.js viewer and downloads"]
```

## End-To-End Generation Workflow

### Text Prompt To 3D

1. The user logs in.
2. The user enters a prompt such as `modern ceramic coffee mug`.
3. The frontend sends:

   ```http
   POST /generate
   Authorization: Bearer <token>
   ```

4. The backend creates a job row in the database.
5. The backend starts a background generation thread.
6. SDXL creates a clean product-style PNG image.
7. The PNG is saved locally and uploaded to R2 when R2 is configured.
8. Hunyuan3D receives the PNG and converts it to a GLB mesh.
9. The GLB is saved locally and uploaded to R2 when R2 is configured.
10. The job status becomes `done`.
11. The frontend loads the image preview and GLB viewer.

### Uploaded Image To 3D

1. The user uploads a PNG, JPG, JPEG, or WebP image.
2. The frontend sends:

   ```http
   POST /generate/image
   Authorization: Bearer <token>
   ```

3. The backend validates and normalizes the image.
4. SDXL is skipped.
5. Hunyuan3D converts the uploaded image into a GLB model.
6. The output is saved and shown in the same viewer/history flow.

## Job Status Flow

```text
queued -> sdxl_running -> converting -> done
                           |
                           -> failed
```

The frontend polls:

```http
GET /status/{job_id}
Authorization: Bearer <token>
```

The polling loop updates the progress UI, fetches the SDXL image during conversion, and loads the GLB after the job is complete.

## User And Data Ownership

Every generated job belongs to one authenticated user.

```text
users.user_id
  -> jobs.user_id
  -> images/{user_id}/{job_id}.png
  -> models/{user_id}/{job_id}.glb
```

The backend checks ownership before returning:

- job status
- job history
- SDXL images
- GLB files
- signed R2 GLB URLs

This prevents one user from loading or downloading another user's files.

## Project Structure

```text
Prompt-to-3d/
  PT3-frontend/
    src/
      App.tsx
      main.tsx
      constant/index.ts
      lib/api.ts
      types/index.ts
      components/Viewer/ThreeViewer.tsx
    public/
    package.json
    vercel.json

  PT3-backend/
    app/
      main.py
      config.py
      core/
        auth.py
        database.py
        job_registry.py
        quality.py
        rate_limit.py
      routes/
        auth.py
        generate.py
        status.py
        jobs.py
        images.py
        models.py
        admin.py
      services/
        auth_service.py
        job_store.py
        object_storage.py
        pipeline.py
        sdxl_runner.py
        hunyuan_client.py
        training_store.py
      schemas/
    pipeline/
      sdxl_generate.py
      requirements.txt
    scripts/
    tests/
    requirements.txt
    run.py
```

## Important Frontend Files

### `PT3-frontend/src/lib/api.ts`

Handles communication with the backend:

- register
- login
- logout
- get current user
- create generation job
- create image-to-3D job
- poll job status
- fetch SDXL image blobs
- fetch GLB files
- fetch signed R2 GLB URLs

### `PT3-frontend/src/App.tsx`

Contains the main app shell:

- login and signup screens
- create page
- prompt input
- image upload
- quality preset selector
- progress timeline
- image preview
- My Models gallery
- full model viewer page
- profile page
- logout flow

### `PT3-frontend/src/components/Viewer/ThreeViewer.tsx`

Creates the Three.js scene:

- WebGL renderer
- camera
- OrbitControls
- lights
- grid/floor
- GLTFLoader
- auto-rotation
- model load progress text
- model centering and framing

## Important Backend Files

### `PT3-backend/app/main.py`

Creates the FastAPI app, sets security headers, configures CORS, initializes the database, and registers all API routes.

### `PT3-backend/app/routes/generate.py`

Exposes:

- `POST /generate`
- `POST /generate/image`

These routes require login and start generation jobs.

### `PT3-backend/app/services/pipeline.py`

Coordinates the full generation process:

```text
create job
  -> run SDXL
  -> save/upload PNG
  -> run Hunyuan3D
  -> save/upload GLB
  -> mark job done
```

Only one job runs at a time because the GPU can safely handle one full SDXL/Hunyuan job at once.

### `PT3-backend/app/services/sdxl_runner.py`

Runs `pipeline/sdxl_generate.py` as a subprocess. This keeps SDXL isolated from the FastAPI process and makes errors easier to capture.

### `PT3-backend/pipeline/sdxl_generate.py`

Loads SDXL through Diffusers and generates one clean front three-quarter product image. The prompt is expanded into a more 3D-friendly prompt with:

- single object
- centered framing
- pure white background
- no clutter
- no strong shadows
- clear silhouette
- visible material detail

This improves the input image for Hunyuan3D.

### `PT3-backend/app/services/hunyuan_client.py`

Loads Hunyuan3D-2.1, removes image background, crops around the object, pads the object into a square canvas, and exports the generated mesh as GLB.

Quality presets control Hunyuan settings:

| Preset | Purpose |
| --- | --- |
| `fast` | Faster preview with lower steps/resolution |
| `balanced` | Default quality/speed tradeoff |
| `quality` | Higher steps/resolution when VRAM allows |

### `PT3-backend/app/services/object_storage.py`

Handles Cloudflare R2:

- upload image
- upload GLB
- stream private files
- create signed GLB URLs
- configure R2 CORS

## API Overview

### Public Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check backend status |
| `POST` | `/auth/register` | Create user |
| `POST` | `/auth/login` | Log in and receive bearer token |

### Protected Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/auth/me` | Current user |
| `POST` | `/auth/logout` | Revoke session |
| `POST` | `/auth/change-password` | Change password |
| `POST` | `/generate` | Text prompt to 3D job |
| `POST` | `/generate/image` | Uploaded image to 3D job |
| `GET` | `/jobs` | Current user's job history |
| `GET` | `/status/{job_id}` | Job progress |
| `GET` | `/image/{job_id}` | SDXL/reference image |
| `GET` | `/glb/{job_id}.glb` | GLB file through backend |
| `GET` | `/glb-url/{job_id}` | Signed direct R2 GLB URL |
| `GET` | `/latest.glb` | Latest completed GLB for current user |
| `GET` | `/latest-image` | Latest image for current user |

## Authentication

Passwords are not stored directly. The backend stores:

- random salt
- PBKDF2-SHA256 password hash
- hashed bearer session token
- session expiry
- revoked session state

The frontend stores the returned bearer token in browser storage and sends it with protected requests:

```http
Authorization: Bearer <token>
```

## Database

The app can run with SQLite or Supabase Postgres.

### SQLite

SQLite is used automatically when `DATABASE_URL` is not set.

```text
PT3-backend/data/app.db
```

### Supabase Postgres

Set `DATABASE_URL` to use Supabase:

```env
DATABASE_URL=postgresql://postgres.<project-ref>:<password>@<host>:6543/postgres
```

Supabase stores:

- users
- sessions
- jobs
- training examples

Generated image and GLB files should be stored in Cloudflare R2, not directly in Supabase.

## Cloudflare R2 Storage

R2 is used for generated files:

```text
images/{user_id}/{job_id}.png
models/{user_id}/{job_id}.glb
```

Required backend variables:

```env
R2_ACCOUNT_ID=
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET_NAME=
```

When R2 is configured:

- new PNG files upload to R2
- new GLB files upload to R2
- GLB viewer can use signed direct R2 URLs
- files survive GPU server deletion

## SDXL LoRA Support

The backend supports loading an SDXL LoRA during inference:

```env
SDXL_LORA_PATH=/path/to/lora
SDXL_LORA_SCALE=1.0
```

LoRA is applied inside the SDXL Diffusers pipeline before image generation. It improves the image stage, especially for product/prop style outputs.

Current LoRA strategy:

1. Collect good product/prop SDXL images.
2. Train an SDXL LoRA separately on the GPU machine.
3. Store LoRA weights separately from the base SDXL model.
4. Set `SDXL_LORA_PATH`.
5. Restart the backend.
6. Compare output quality against the base model.

Hunyuan3D fine-tuning is a later phase and should only be done after enough image/3D failure cases are collected.

## Environment Variables

### Backend `.env`

```env
HOST=0.0.0.0
PORT=8000
ALLOWED_ORIGINS=["http://localhost:5173","https://your-vercel-app.vercel.app"]

DATABASE_URL=

SDXL_PYTHON=
SDXL_MODEL_PATH=stabilityai/stable-diffusion-xl-base-1.0
SDXL_LORA_PATH=
SDXL_LORA_SCALE=1.0
SDXL_TIMEOUT_SECONDS=900

HUNYUAN_MODEL_PATH=tencent/Hunyuan3D-2.1
HUNYUAN_SUBFOLDER=hunyuan3d-dit-v2-1
HUNYUAN_FINETUNED_MODEL_PATH=
HUNYUAN_REPO_PATH=

SESSION_TTL_HOURS=72
MIN_PASSWORD_CHARS=12
AUTH_RATE_LIMIT_ATTEMPTS=5
AUTH_RATE_LIMIT_WINDOW_SECONDS=900
ADMIN_USER_IDS=["admin"]

R2_ACCOUNT_ID=
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET_NAME=
```

### Frontend `.env.local`

```env
VITE_API_URL=http://127.0.0.1:8000
```

For Vercel, set `VITE_API_URL` in the Vercel dashboard to the public GPU backend URL. Do not hardcode live backend IP addresses, passwords, access keys, or database URLs in Git-tracked files.

## Local Development

### Backend

```powershell
cd PT3-backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

Backend URL:

```text
http://127.0.0.1:8000
```

### Frontend

```powershell
cd PT3-frontend
npm install
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

## GPU Server Deployment

The backend must run on a GPU machine because SDXL and Hunyuan3D need CUDA for usable speed.

Typical CheapCUDA flow:

1. Rent a GPU machine.
2. Add SSH key.
3. SSH into the server.
4. Clone the repository.
5. Install Python dependencies.
6. Install PyTorch, Diffusers, and Hunyuan3D dependencies.
7. Configure `.env`.
8. Start the backend with systemd or another process manager.
9. Point the Vercel frontend to the public backend URL through the `VITE_API_URL` environment variable.

Important:

- Vercel should host the frontend only.
- The GPU backend should run on CheapCUDA or another GPU server.
- Supabase stores metadata.
- R2 stores heavy generated files.
- Model weights should not be committed to GitHub.

## Adding Real Demo Output To This README

It is useful to connect the app to a live CheapCUDA GPU, run a small benchmark, and add sanitized results to the README. Keep this section evidence-based and avoid publishing secrets.

Recommended demo evidence:

- backend health result without exposing private credentials
- GPU type and VRAM, if safe to disclose
- number of prompts tested
- average SDXL image time
- average Hunyuan3D conversion time
- total time per model
- screenshot of the UI with a generated model
- 3-5 example prompts and final screenshots
- success/failure summary

Do not include:

- account passwords
- Supabase connection strings
- R2 access keys
- SSH keys
- private API tokens
- raw server logs containing environment variables

Example sanitized result format:

```text
Demo run:
- GPU: NVIDIA RTX 3090
- Quality preset: fast
- Prompts tested: 20
- Completed: 18
- Failed: 2
- Average SDXL time: 35-60 seconds
- Average Hunyuan3D time: 60-90 seconds
- Average total time: 1.5-2.5 minutes per model
```

## Running Checks

Frontend build:

```powershell
cd PT3-frontend
npm run build
```

Backend tests:

```powershell
cd PT3-backend
python -m unittest discover -s tests
```

Python syntax check:

```powershell
python -m compileall PT3-backend\app PT3-backend\pipeline PT3-backend\scripts
```

## Common Failure Cases

| Problem | Likely Cause | Fix |
| --- | --- | --- |
| Login fails | Wrong credentials, expired session, database not connected | Check `/auth/login`, database URL, and backend logs |
| Generate returns `409` | GPU job already running | Wait for current job |
| Image preview missing | SDXL failed or image upload to R2 failed | Check job error and backend logs |
| 3D viewer empty | GLB not ready, R2 CORS issue, signed URL expired | Poll status again or refresh |
| Slow generation | Model loading, GPU speed, quality preset too high | Use `fast` preset or keep models warm |
| Supabase errors | Pooler/connection mismatch or missing `psycopg` | Check `DATABASE_URL` and backend requirements |
| R2 download fails | Missing bucket credentials or CORS | Check R2 env vars and bucket CORS |

## Security Notes

- Do not commit `.env` files.
- Do not commit R2 keys, Supabase passwords, or GPU SSH keys.
- Keep generated model outputs out of Git.
- Use strong passwords in production.
- Keep authentication enabled in production.
- Restrict backend CORS to trusted frontend URLs.
- Rotate leaked credentials immediately.

## Current Production Shape

The intended hosted setup is:

```text
Vercel frontend
  -> FastAPI backend on CheapCUDA GPU
  -> Supabase Postgres for users/sessions/jobs
  -> Cloudflare R2 for PNG and GLB files
  -> Browser Three.js viewer for interactive preview
```

This keeps the expensive GPU work off Vercel, keeps user/job metadata durable in Supabase, and keeps large generated assets durable in R2.
