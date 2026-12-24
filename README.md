# Prompt-to-3D

**A self-hosted web app that turns a text prompt or a single image into a downloadable 3D model (GLB), with user accounts, a private model library and a 3D viewer in the browser.**

[![CI](https://github.com/Devilkil/Prompt-to-3d/actions/workflows/ci.yml/badge.svg)](https://github.com/Devilkil/Prompt-to-3d/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Devilkil/Prompt-to-3d)](https://github.com/Devilkil/Prompt-to-3d/releases)
[![License: MIT](https://img.shields.io/github/license/Devilkil/Prompt-to-3d)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](docs/deployment.md)
[![React 19](https://img.shields.io/badge/react-19-61DAFB?logo=react&logoColor=black)](PT3-frontend)

![A side-view concept image of a white car, next to the 3D mesh generated from it, slowly rotating](docs/images/demo.gif)

<sub>A concept image and the mesh the app made from it. Nothing was edited by hand; the mesh is lit for this page.</sub>

Most open image-to-3D projects are research code or single-user demos. Prompt-to-3D is the application around the model: several people can sign in to one GPU server, generate models, and find their own work again later.

- **Text to 3D:** Stable Diffusion XL draws a concept image, then Hunyuan3D-2.1 builds the mesh.
- **Image to 3D:** upload a PNG, JPEG or WebP and skip the drawing step.
- **Your hardware, your files:** no paid generation API. Prompts, images and models stay on servers you choose.

[Quick start](#quick-start) · [Generate models](#generate-models) · [How it works](#how-it-works) · [Limits](#limits) · [Documentation](#documentation)

## What you get

![The Create page: a generated car mesh in the 3D viewer, its concept image, the progress steps and the prompt box](docs/images/app-create.png)

| | |
| --- | --- |
| **3D viewer** | Orbit, zoom and inspect each mesh in the browser, then download the GLB or the concept image |
| **Private library** | Every account sees only its own jobs, images and models |
| **Three quality presets** | `fast`, `balanced` and `quality` trade speed for mesh detail |
| **Accounts** | Registration, login, password change, expiring sessions and login rate limits |
| **Storage options** | SQLite and local disk by default; Postgres and Cloudflare R2 when the GPU server is temporary |
| **REST API** | Everything the interface does is available over HTTP, with interactive docs at `/docs` |
| **Admin review** | Label good and bad results and export them as CSV, for example to prepare training data |
| **LoRA support** | Load your own SDXL LoRA to steer the concept images |

![Three generated meshes: an armoured figure with a sword, a character bust with braided hair, and a car](docs/images/gallery.png)

<sub>Unedited meshes made with this project in May 2026, when Hunyuan3D-2.0 was the default model. The current default is 2.1.</sub>

## Quick start

This runs the web app on your computer. It needs no GPU, so you can look around first. You need Python 3.10 or newer, and Node.js 20.19+ or 22.12+.

**1. Get the code**

```bash
git clone https://github.com/Devilkil/Prompt-to-3d.git
cd Prompt-to-3d
```

**2. Start the backend**

```bash
cd PT3-backend
python -m venv venv
source venv/bin/activate        # Windows PowerShell: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

The API is now at `http://127.0.0.1:8000`, with interactive docs at `http://127.0.0.1:8000/docs`.

**3. Start the web interface** in a second terminal

```bash
cd PT3-frontend
npm ci
npm run dev
```

Open `http://localhost:5173` and create an account. On Windows, `start.bat` starts both parts after this first setup.

Until the AI models are installed, a generation request ends as a failed job with the reason shown. Everything else works.

## Generate models

Generation needs an NVIDIA GPU.

| | |
| --- | --- |
| **GPU memory** | 10 GB for Hunyuan3D-2.1 shape generation, according to its authors. The `quality` preset uses its highest resolution from 22 GB |
| **Disk** | About 15 GB for model weights, downloaded on the first run |
| **Python** | 3.10 or 3.11, because Hunyuan3D-2.1 pins packages that have no builds for newer versions |

On a fresh Ubuntu GPU server, one script installs the backend and Hunyuan3D-2.1:

```bash
curl -fsSLO https://raw.githubusercontent.com/Devilkil/Prompt-to-3d/main/scripts/cloud_setup.sh
bash cloud_setup.sh
```

The [deployment guide](docs/deployment.md) covers manual installation, Docker, hosting the interface on Vercel, and keeping your data when a rented GPU goes away.

### Use it from code

```bash
API=http://127.0.0.1:8000

TOKEN=$(curl -s -X POST $API/auth/login -H 'Content-Type: application/json' \
  -d '{"user_id":"ada","password":"<your password>"}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')

curl -X POST $API/generate -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"prompt":"a ceramic teapot with a curved spout","quality_preset":"balanced"}'
# {"status":"started","job_id":"8a5d4f180e","quality_preset":"balanced"}

curl $API/status/8a5d4f180e -H "Authorization: Bearer $TOKEN"                          # poll until "done"
curl -o teapot.glb $API/glb/8a5d4f180e.glb -H "Authorization: Bearer $TOKEN"           # download
```

See the [API guide](docs/api.md) for every route.

## How it works

```mermaid
flowchart LR
    T["Text prompt"] --> S["SDXL<br/>concept image"]
    U["Uploaded image"] --> P
    S --> P["Remove background,<br/>crop and centre"]
    P --> H["Hunyuan3D-2.1<br/>shape generation"]
    H --> G["GLB mesh"]
    G --> V["Browser viewer<br/>and download"]
```

A FastAPI backend runs one job at a time and frees GPU memory between the two models, so they never have to fit together. A React and Three.js interface follows the progress and shows the result. More in the [architecture guide](docs/architecture.md).

## Limits

- **Meshes have no colour or texture.** Only the shape stage of Hunyuan3D runs; the viewer shows a plain grey material.
- **One job at a time.** A second request gets a "busy" answer until the first one finishes.
- **The hidden side is a guess.** One image cannot show the back of an object. Thin parts, hands and lettering often come out wrong.
- **Meshes are dense and unoptimised.** The examples above have 420,000 to 826,000 faces. Expect cleanup before games or 3D printing.

## Documentation

| Guide | Covers |
| --- | --- |
| [Deployment](docs/deployment.md) | GPU server, Docker, Vercel, storage, troubleshooting |
| [Configuration](docs/configuration.md) | Every setting and its default |
| [API](docs/api.md) | Routes, examples, job states, error codes |
| [Architecture](docs/architecture.md) | Request flow, code map, data and security model |
| [GPU server runbook](docs/gpu-server-runbook.md) | Rebuilding a rented GPU server quickly |
| [LoRA training](docs/lora-training.md) | Training an SDXL adapter and checking that it helps |
| [Changelog](CHANGELOG.md) | What changed in each version |

## Contributing

Bug reports, ideas and pull requests are welcome. Most of the project can be worked on without a GPU. Start with the [contributing guide](CONTRIBUTING.md). For security problems, follow the [security policy](SECURITY.md) instead of opening a detailed public issue.

If the project is useful to you, a star helps other people find it.

## Licences

The code in this repository is released under the [MIT License](LICENSE). The AI models are separate works with their own terms, which also apply to you:

- **Hunyuan3D-2.1 and 2.0:** Tencent Hunyuan community licence. The [2.1 licence](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/LICENSE) does not cover use in the European Union, the United Kingdom or South Korea, and sets further conditions. Read it before you use or host the app.
- **Stable Diffusion XL:** [CreativeML Open RAIL++-M licence](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/blob/main/LICENSE.md), which restricts some uses.

## Credits

Built by [Atharv Hajare](https://github.com/Devilkil), with contributions from [nikkvijay](https://github.com/nikkvijay) and [Jignesh G Randhe](https://github.com/jgr-03).

It stands on [Hunyuan3D](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1), [Stable Diffusion XL](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0), [Diffusers](https://github.com/huggingface/diffusers), [FastAPI](https://fastapi.tiangolo.com/), [React](https://react.dev/) and [Three.js](https://threejs.org/). This project is not affiliated with Tencent or Stability AI.
