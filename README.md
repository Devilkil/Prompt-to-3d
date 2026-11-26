# Prompt-to-3D: Turn Ideas Into Interactive 3D Assets

[![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![SDXL](https://img.shields.io/badge/Image-SDXL-FF9D00?style=flat-square)](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0)
[![Hunyuan3D](https://img.shields.io/badge/3D-Hunyuan3D--2.1-6C63FF?style=flat-square)](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1)
[![Three.js](https://img.shields.io/badge/Viewer-Three.js-black?style=flat-square&logo=threedotjs)](https://threejs.org/)
[![Vercel](https://img.shields.io/badge/Frontend-Vercel-black?style=flat-square&logo=vercel)](https://vercel.com/)

---

## Overview

**Prompt-to-3D** is a full-stack AI application that transforms a text prompt or uploaded reference image into a downloadable `.glb` 3D model.

The application combines two pretrained generative models into one authenticated workflow:

```text
Text prompt -> Stable Diffusion XL -> concept image -> Hunyuan3D-2.1 -> GLB model
Uploaded image ---------------------------------------> Hunyuan3D-2.1 -> GLB model
```

It is designed for rapid creation of products, props, game assets, prototypes, and visual concepts. The project is an **applied AI engineering system**: it integrates existing models with authentication, job management, persistent storage, progress tracking, and an interactive browser viewer.

[Open the frontend](https://prompt-to-3d-frontend.vercel.app)

> The hosted frontend requires the separate GPU backend to be online before generation can run.

---

## Features

- **Text-to-3D generation** using SDXL followed by Hunyuan3D-2.1.
- **Image-to-3D generation** that skips SDXL when a user uploads a reference image.
- **Authenticated profiles** with registration, login, password changes, and logout.
- **Private model history** so each user sees only their own jobs and assets.
- **Interactive 3D viewer** with orbit controls, auto-rotation, framing, and loading progress.
- **Image and GLB downloads** from the Create, My Models, and full-viewer pages.
- **Quality presets** for fast, balanced, and higher-quality generation.
- **Persistent metadata** through SQLite or Supabase Postgres.
- **Persistent assets** through local storage or Cloudflare R2.
- **SDXL LoRA support** for loading an optional trained adapter during inference.
- **Admin training workflow** for labeling failures and exporting curated examples.
- **Responsive React interface** for desktop and mobile use.

---

## Architecture

```mermaid
flowchart LR
    U["User"] --> F["React + Vite frontend"]
    F -->|"Bearer-authenticated API"| B["FastAPI backend"]
    B --> D["SQLite or Supabase Postgres"]
    B --> S["SDXL text-to-image"]
    S --> I["PNG concept image"]
    I --> H["Hunyuan3D-2.1 image-to-3D"]
    H --> G["GLB model"]
    I --> R["Local disk or Cloudflare R2"]
    G --> R
    R --> V["Three.js viewer and downloads"]
```

### Production layout

| Layer | Service |
| --- | --- |
| Web interface | React application deployed on Vercel |
| API and AI inference | FastAPI on a CUDA GPU server such as CheapCUDA |
| User and job metadata | Supabase Postgres, with SQLite available locally |
| Images and 3D files | Cloudflare R2, with local disk available for development |
| 3D visualization | Three.js and `GLTFLoader` in the browser |

Vercel hosts only the frontend. SDXL and Hunyuan3D require a CUDA-capable server and are not executed inside Vercel functions.

---

## How It Works

### Text to 3D

1. The user signs in and enters a prompt.
2. The frontend creates an authenticated generation job.
3. SDXL expands the prompt into a clean, centered product-style concept image.
4. The image is normalized, cropped, padded, and prepared for reconstruction.
5. Hunyuan3D-2.1 reconstructs the object and exports a GLB model.
6. The image and model are saved locally or uploaded to Cloudflare R2.
7. The frontend polls the job status and displays the image and interactive model.

### Uploaded image to 3D

1. The user uploads a PNG, JPEG, or WebP image up to 12 MB.
2. The backend validates and normalizes the file.
3. SDXL is skipped.
4. Hunyuan3D converts the reference image directly into a GLB.
5. The result appears in the same viewer and private history.

### Job states

```text
queued -> sdxl_running -> converting -> done
                                      -> failed
```

The current GPU pipeline accepts one active generation at a time. A request made while the pipeline is busy returns HTTP `409`, allowing the UI to ask the user to retry after the active job finishes.

---

## Technology Stack

| Area | Technology |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS |
| 3D rendering | Three.js, GLTFLoader, OrbitControls |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Text-to-image | Stable Diffusion XL with Hugging Face Diffusers |
| Image-to-3D | Tencent Hunyuan3D-2.1 |
| Authentication | PBKDF2-SHA256 password hashes and hashed bearer sessions |
| Database | SQLite or Supabase Postgres |
| Object storage | Local disk or Cloudflare R2 through its S3-compatible API |
| Deployment | Vercel frontend and a separate CUDA GPU backend |

---

## Project Structure

```text
Prompt-to-3d/
|-- PT3-frontend/
|   |-- public/                         # Static UI assets
|   |-- src/
|   |   |-- App.tsx                    # Auth and application pages
|   |   |-- components/Viewer/
|   |   |   `-- ThreeViewer.tsx        # Interactive GLB viewer
|   |   |-- constant/index.ts          # API endpoint configuration
|   |   |-- lib/api.ts                 # Authenticated API client
|   |   `-- types/index.ts             # Shared frontend types
|   |-- package.json
|   `-- vercel.json
|-- PT3-backend/
|   |-- app/
|   |   |-- core/                      # Auth, database, limits, job state
|   |   |-- routes/                    # FastAPI endpoints
|   |   |-- services/                  # Pipeline, storage, jobs, training data
|   |   |-- config.py
|   |   `-- main.py
|   |-- pipeline/
|   |   `-- sdxl_generate.py           # SDXL inference process
|   |-- scripts/                       # Migration, R2, benchmark and LoRA tools
|   |-- tests/
|   |-- requirements.txt
|   `-- run.py
|-- .gitignore
`-- README.md
```

Model weights, generated files, databases, training datasets, logs, and environment files are intentionally excluded from Git.

---

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/nikkvijay/Prompt-to-3d.git
cd Prompt-to-3d
```

### 2. Start the backend

```powershell
cd PT3-backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

The API will be available at `http://127.0.0.1:8000`.

The AI pipeline additionally needs a CUDA-compatible PyTorch installation and the dependencies listed in `PT3-backend/pipeline/requirements.txt`. Hunyuan3D must be installed according to its upstream repository instructions.

### 3. Start the frontend

```powershell
cd PT3-frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:5173`.

---

## Environment Configuration

Create `PT3-backend/.env`:

```env
HOST=127.0.0.1
PORT=8000
ALLOWED_ORIGINS=["http://localhost:5173"]

# Leave empty to use local SQLite.
DATABASE_URL=

SDXL_MODEL_PATH=stabilityai/stable-diffusion-xl-base-1.0
SDXL_LORA_PATH=
SDXL_LORA_SCALE=1.0

HUNYUAN_MODEL_PATH=tencent/Hunyuan3D-2.1
HUNYUAN_SUBFOLDER=hunyuan3d-dit-v2-1
HUNYUAN_FINETUNED_MODEL_PATH=

# Leave all four empty to use local output storage.
R2_ACCOUNT_ID=
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET_NAME=
```

Create `PT3-frontend/.env.local`:

```env
VITE_API_URL=http://127.0.0.1:8000
VITE_AUTH_DISABLED=false
```

Never commit real database URLs, passwords, access keys, tokens, SSH keys, or live GPU addresses. Configure production values in the Vercel and GPU-server dashboards.

---

## Main API Routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Backend and pipeline health |
| `POST` | `/auth/register` | Create an account |
| `POST` | `/auth/login` | Start an authenticated session |
| `GET` | `/auth/me` | Load the current profile |
| `POST` | `/auth/change-password` | Change the current password |
| `POST` | `/auth/logout` | Revoke the current session |
| `POST` | `/generate` | Start text-to-3D generation |
| `POST` | `/generate/image` | Start image-to-3D generation |
| `GET` | `/status/{job_id}` | Read generation progress |
| `GET` | `/jobs` | List the current user's jobs |
| `GET` | `/image/{job_id}` | Download the job image |
| `GET` | `/glb/{job_id}.glb` | Download the job model |
| `GET` | `/glb-url/{job_id}` | Request a temporary direct R2 URL |

Protected routes require:

```http
Authorization: Bearer <access_token>
```

The backend checks job ownership before serving status, images, or models.

---

## Storage

### Database records

- users and password hashes
- sessions and token hashes
- generation jobs and statuses
- prompts, timestamps, errors, and asset references
- reviewed training examples and quality labels

### Generated assets

```text
images/{user_id}/{job_id}.png
models/{user_id}/{job_id}.glb
```

Cloudflare R2 is recommended for hosted use because GPU rentals can be deleted or restarted. Signed URLs allow completed GLBs to load directly from R2 instead of passing large model files through the GPU backend.

---

## LoRA and Output Improvement

The repository supports an optional SDXL LoRA during inference:

```env
SDXL_LORA_PATH=/absolute/path/to/lora-weights
SDXL_LORA_SCALE=1.0
```

It also contains scripts for collecting examples, starting background SDXL LoRA training, checking training status, and exporting reviewed examples. This means the project is **LoRA-ready**, but the existence of the scripts alone does not prove that a trained adapter improves output.

The recommended evaluation process is:

1. Run a fixed product-and-prop benchmark with the base pipeline.
2. Record image suitability, model completeness, mesh failures, preview success, and time.
3. Train the SDXL LoRA using only curated images and captions.
4. Repeat the same benchmark with the adapter enabled.
5. Keep the adapter only when the measurements show a real improvement.

Hunyuan3D fine-tuning should be treated as a later experiment after collecting enough high-quality image/3D pairs. Prompt conditioning, image validation, multi-view reconstruction, and mesh optimization are usually better first investments.

---

## Testing

Frontend checks:

```powershell
cd PT3-frontend
npm run lint
npm run build
```

Backend checks:

```powershell
cd PT3-backend
python -m unittest discover -s tests
python -m compileall app pipeline scripts tests
```

For a complete smoke test, verify registration, login, prompt generation, image upload, progress polling, My Models, full 3D viewing, image download, GLB download, profile loading, password change, and logout on desktop and mobile widths.

---

## Use Cases

- Game developers prototyping props and environment objects.
- Product designers exploring early three-dimensional concepts.
- Advertisers preparing interactive product mockups.
- 3D artists creating a starting mesh for refinement.
- Students studying end-to-end generative AI integration.
- 3D-printing users creating rough concepts before cleanup.

---

## Current Limitations

- A single reference image cannot reveal every hidden side of an object.
- Complex geometry, thin parts, hands, text, and reflective objects can fail.
- Output quality depends strongly on the SDXL image and object silhouette.
- Generated GLBs may need cleanup before production or 3D printing.
- Model cold starts and high-quality presets can take significant time.
- The current service runs one GPU generation at a time.
- The GPU backend must remain online for new generation jobs.

---

## Research Position

This repository does not train a new foundation model or introduce a new neural architecture. Its contribution is the engineering and evaluation of a usable end-to-end system built from pretrained components.

The project can become a stronger experimental contribution by publishing reproducible comparisons for:

- base prompts versus 3D-aware prompt conditioning
- single-view versus multi-view reconstruction
- base SDXL versus SDXL with LoRA
- raw versus optimized GLB files
- fast, balanced, and quality inference presets

---

## Security

- Passwords are stored as salted PBKDF2-SHA256 hashes.
- Bearer tokens are hashed before session storage.
- Login attempts are rate-limited.
- Sessions expire and can be revoked.
- Job ownership is checked before private assets are returned.
- CORS should be restricted to trusted frontend origins in production.
- Exposed credentials must be rotated immediately.

See a security issue? Do not publish credentials or exploit details in a public issue. Contact the repository owner privately.

---

## License

No open-source license file is currently included. Add a `LICENSE` file before distributing or reusing this project under a specific license.

---
 
Built as an end-to-end applied AI project: **prompt or image -> concept image -> 3D model -> interactive browser experience**.
