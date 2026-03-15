# Prompt → 3D

Generate interactive 3D models from a text prompt. Type a description, hit **Generate**, and inspect the result in a real-time Three.js viewer.

---

## Overview

| Layer | Stack |
|---|---|
| Frontend | React 19 · TypeScript · Vite · Tailwind CSS · Three.js |
| Backend | FastAPI · Pydantic v2 · Uvicorn |
| Pipeline | SDXL (text → PNG) → Hunyuan3D-2 (PNG → GLB) |
| Output | GLB (binary glTF) served over HTTP |

---

## Project Structure

```
prompt-to-3d/
├── PT3-frontend/
│   ├── src/
│   │   ├── components/Viewer/ThreeViewer.tsx   # Three.js canvas
│   │   ├── constant/index.ts                   # API URL constants
│   │   ├── types/index.ts                      # Shared TypeScript types
│   │   └── App.tsx                             # Main UI + polling logic
│   └── .env.example
│
└── PT3-backend/
    ├── app/
    │   ├── config.py                   # Settings — all paths auto-derived from project root
    │   ├── main.py                     # App factory, CORS, startup hooks
    │   ├── core/job_registry.py        # Thread-safe in-memory job state
    │   ├── routes/
    │   │   ├── generate.py             # POST /generate
    │   │   ├── status.py               # GET /status/{job_id}
    │   │   ├── models.py               # GET /glb/{id}.glb, HEAD+GET /latest.glb
    │   │   └── images.py               # GET /image/{job_id}
    │   ├── schemas/
    │   │   ├── generate.py             # GenerateRequest / GenerateResponse
    │   │   └── job.py                  # JobStatusResponse
    │   └── services/
    │       ├── pipeline.py             # Orchestrator — runs both steps in background thread
    │       ├── sdxl_runner.py          # Blocking SDXL subprocess wrapper
    │       └── hunyuan_client.py       # Hunyuan3D-2 HF Space client + retry logic
    ├── pipeline/
    │   ├── sdxl_generate.py            # SDXL script (runs inside prompto3d conda env)
    │   └── requirements.txt            # Deps for the SDXL conda env
    ├── output/                         # Auto-created at startup — never commit this
    │   ├── images/                     # SDXL PNG outputs
    │   └── models/                     # Hunyuan GLB outputs
    ├── run.py
    ├── requirements.txt                # FastAPI server deps only
    ├── .env                            # Your local config (gitignored)
    └── .env.example
```

---

## Getting Started

### Prerequisites

- Node.js 18+
- Python 3.11+ (for the FastAPI server)
- Anaconda / Miniconda with a `prompto3d` env that has `torch` + `diffusers`
- A Hugging Face account (Hunyuan3D-2 Space is public, no token needed)

---

### 1 — SDXL conda environment

```bash
conda activate prompto3d

# PyTorch — match your CUDA version (check with: nvidia-smi)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu130

# SDXL deps
pip install -r PT3-backend/pipeline/requirements.txt
```

---

### 2 — Backend

```bash
cd PT3-backend

# Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# Install FastAPI server deps
pip install -r requirements.txt

# Configure — only one value needs to change
cp .env.example .env
```

Open `.env` and set `SDXL_PYTHON` to the `python.exe` inside your conda env:

```ini
SDXL_PYTHON=C:\Users\YourName\anaconda3\envs\prompto3d\python.exe
```

Everything else (output directories, script path) is **automatically derived from the project folder** — no other paths to configure.

```bash
# Start the server
python run.py
# → http://127.0.0.1:8000
```

---

### 3 — Frontend

```bash
cd PT3-frontend
npm install
npm run dev
# → http://localhost:5173
```

---

## Environment Variables

### `PT3-backend/.env`

| Variable | Required | Description | Default |
|---|---|---|---|
| `SDXL_PYTHON` | **Yes** | `python.exe` inside your SDXL conda env | — |
| `HF_SPACE_ID` | No | Hugging Face Space for 3D conversion | `tencent/Hunyuan3D-2` |
| `HOST` | No | Bind address | `127.0.0.1` |
| `PORT` | No | Bind port | `8000` |
| `ALLOWED_ORIGINS` | No | CORS origins (JSON array) | `["http://localhost:5173"]` |

> **All output paths are relative to the project.**
> `output/images/` and `output/models/` are created automatically on startup.
> `GLB_DIR` and `SDXL_SCRIPT` are no longer configurable — they point to
> `PT3-backend/output/models/` and `PT3-backend/pipeline/sdxl_generate.py` automatically.

### `PT3-frontend/.env`

| Variable | Required | Description | Default |
|---|---|---|---|
| `VITE_API_URL` | No | Backend base URL | `http://127.0.0.1:8000` |

---

## How It Works

```
User types prompt
      │
      ▼
POST /generate  →  202 Accepted + job_id
      │
      ▼  [background daemon thread]
      │
      ├─ SDXL runs locally on GPU  (~2-3 min)
      │  → output/images/{job_id}.png
      │
      ├─ Hunyuan3D-2 called via HF Space API  (~1-2 min, 5 retries)
      │  → output/models/{job_id}.glb
      │
      └─ status → DONE

Frontend polls GET /status/{job_id} every 3s:
  queued → sdxl_running → converting → done
      │
      ▼  (done)
GET /glb/{job_id}.glb  →  Three.js renders the model
```

Only one job runs at a time (single GPU). Concurrent requests receive `409 Conflict`.

---

## API Reference

### `POST /generate`
```json
// Request
{ "prompt": "low poly dinosaur, gray matte surface, game asset" }

// 202 Accepted
{ "status": "started", "job_id": "a1b2c3d4e5" }

// 409 Conflict — pipeline busy
{ "detail": "Pipeline is busy. Wait for the current job to finish." }
```

### `GET /status/{job_id}`
```json
{
  "job_id": "a1b2c3d4e5",
  "status": "converting",       // queued | sdxl_running | converting | done | failed
  "prompt": "low poly dinosaur",
  "created_at": "2025-01-15T10:30:00Z",
  "error": null
}
```

### `GET /glb/{job_id}.glb`
Returns the `.glb` file (`model/gltf-binary`) when ready, `404` while still running.

### `HEAD /latest.glb` / `GET /latest.glb`
HEAD returns `200`/`404` for pre-check. GET streams the most recent GLB.

### `GET /health`
```json
{ "status": "ok", "busy": false }
```

---

## Development

```bash
# Backend — auto-reload
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Frontend — HMR via Vite
npm run dev

# Frontend — production build
npm run build
```

---

## Notes

- `.env` and `output/` are gitignored. Never commit them.
- The viewer normalises all GLB materials to a flat gray `MeshStandardMaterial` for a consistent look.
- The Hunyuan3D-2 HF Space connection is pre-warmed at backend startup to avoid cold-start delay on the first job.
