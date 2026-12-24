# Architecture

Prompt-to-3D has two parts: a React interface that can be hosted anywhere, and a FastAPI backend that runs on the machine with the GPU.

```mermaid
flowchart TB
    subgraph Browser
      UI["React interface<br/>PT3-frontend"]
      TV["Three.js viewer"]
    end
    subgraph GPU server
      API["FastAPI routes"]
      PS["Pipeline service<br/>one job at a time"]
      SD["SDXL<br/>separate process"]
      HY["Hunyuan3D<br/>inside the backend"]
    end
    DB[("SQLite or Postgres")]
    ST[("Local disk or Cloudflare R2")]
    UI -->|"bearer token"| API
    API --> PS --> SD --> HY
    API --> DB
    PS --> ST
    ST --> API --> TV
```

## What happens to a request

1. `POST /generate` checks the session and asks the pipeline service for the GPU. If a job is running, the answer is `409`.
2. The job is stored as `queued`, and a worker thread takes over. The request returns at once with a job ID.
3. **SDXL** runs in a separate process. When it exits, the operating system frees all of its GPU memory. The prompt is extended to ask for one centred object on a plain background, at 1024 × 1024 and 60 steps.
4. **Preparation** removes the background, crops to the object, adds padding and scales to 1024 × 1024.
5. **Hunyuan3D** generates the shape and exports a GLB file. The model is unloaded afterwards.
6. The image and mesh go to local disk, and to R2 when it is configured. The job becomes `done`, or `failed` with an error message.
7. The interface polls the job and loads the mesh into the viewer.

An uploaded image starts at step 4.

## Quality presets

| Preset | Steps | Guidance | Octree resolution |
| --- | --- | --- | --- |
| `fast` | 24 | 4.5 | 256 |
| `balanced` | 40 | 5.5 | 384 with at least 20 GB of GPU memory, otherwise 256 |
| `quality` | 56 | 6.0 | 512 with at least 22 GB, otherwise 384 |

A higher octree resolution keeps smaller details and makes a larger file. The values are in `PT3-backend/app/services/hunyuan_client.py`.

## Code map

```text
PT3-backend/
  run.py                    starts the server
  app/main.py               creates the FastAPI app
  app/config.py             all settings
  app/routes/               HTTP endpoints
  app/schemas/              request and response models
  app/core/                 sessions, database, rate limit, job states
  app/services/
    pipeline.py             runs a job from start to finish
    sdxl_runner.py          starts the SDXL process
    hunyuan_client.py       image preparation and shape generation
    job_store.py            job records
    object_storage.py       Cloudflare R2
    auth_service.py         accounts and sessions
    training_store.py       admin review labels
    zero123_runner.py       experimental multi-view step, not connected
  pipeline/sdxl_generate.py SDXL inference script
  scripts/                  database migration, R2 upload, benchmark, LoRA training
  tests/                    API and storage tests, no GPU needed

PT3-frontend/
  src/App.tsx               pages and application state
  src/components/Viewer/    Three.js viewer
  src/lib/api.ts            API client
  src/types/index.ts        shared types

scripts/                    server setup and deployment
```

## Data

The database has four tables: `users`, `sessions`, `jobs` and `training_examples`. SQLite is the default. Setting `DATABASE_URL` switches to Postgres.

Files are named after the job ID. In R2 they are stored as `images/{user_id}/{job_id}.png` and `models/{user_id}/{job_id}.glb`. The bucket stays private: the backend reads each file and sends it on after checking who owns the job.

## Security model

- Passwords are stored as salted PBKDF2-SHA256 hashes with 210,000 rounds.
- Session tokens are random. Only their hashes are stored, and sessions expire after 72 hours by default.
- Login and registration are limited to 5 attempts per 15 minutes for each combination of client address and user ID.
- Jobs, images and models are only returned to the account that created them. Another account gets `404`.
- Admin routes are closed until you list user IDs in `ADMIN_USER_IDS`.

Registration is open to anyone who can reach the backend. If the server is on the public internet, put it behind your own access control.

## Design choices

**Why one job at a time?** Both models need most of a typical GPU. A lock is simple and predictable. Several GPUs or a waiting list would need a real job queue.

**Why load the models again for every job?** It costs time, but keeps peak memory at the size of the larger model instead of the sum of both.

**Why proxy files through the backend?** It keeps one ownership check for every download. The cost is that large files use the server's bandwidth.
