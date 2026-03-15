from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes import generate, images, models, status
from app.services.hunyuan_client import hunyuan_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────────
    # Create output directories so generation never fails on a fresh clone
    settings.images_dir.mkdir(parents=True, exist_ok=True)
    settings.models_dir.mkdir(parents=True, exist_ok=True)

    # Pre-warm the HF Space connection so the first job doesn't pay cold-start
    hunyuan_client.connect()

    yield
    # ── Shutdown (nothing to tear down) ───────────────────────────────────────


app = FastAPI(
    title="Prompt-to-3D API",
    description="Generate 3D GLB models from text prompts via SDXL → Hunyuan3D pipeline.",
    version="2.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

# ── Routes ────────────────────────────────────────────────────────────────────
app.include_router(generate.router)
app.include_router(status.router)
app.include_router(models.router)
app.include_router(images.router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok", "busy": False}
