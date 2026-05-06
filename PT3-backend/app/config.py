import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    # ── SDXL ──────────────────────────────────────────────────────────────────
    sdxl_python: str = sys.executable
    sdxl_model_path: str = "stabilityai/stable-diffusion-xl-base-1.0"
    sdxl_refiner_path: str = "stabilityai/stable-diffusion-xl-refiner-1.0"
    # GPU index for SDXL subprocess.
    # Single GPU (H100): set to "0"
    # Multi-GPU (4x RTX 3090): set to "3" to keep GPU 0 free for shape gen
    sdxl_gpu: str = "0"

    # ── Hunyuan3D ─────────────────────────────────────────────────────────────
    # ── Zero123++ ─────────────────────────────────────────────────────────────
    # Multi-view synthesis — sits between SDXL and Hunyuan3D.
    # Generates 6 geometrically consistent orbital views from the front image.
    # GPU 1 on 4x RTX 3090 (was idle); GPU 0 on H100 (80GB handles all).
    zero123_gpu: str = "1"

    # ── Hunyuan3D ─────────────────────────────────────────────────────────────
    hunyuan_model_path: str = "tencent/Hunyuan3D-2.1"
    hunyuan_texture_model_path: str = "tencent/Hunyuan3D-2"
    # GPU indices for shape and texture pipelines.
    # Single GPU (H100 80GB): both on GPU 0 — 80GB handles shape + texture
    # Multi-GPU (4x RTX 3090): shape=0, texture=2 to avoid VRAM conflict
    hunyuan_gpu: str = "0"
    hunyuan_paint_gpu: str = "0"

    # HuggingFace token — enables parallel downloads on first run
    hf_token: str = ""

    # ── Server ────────────────────────────────────────────────────────────────
    host: str = "127.0.0.1"
    port: int = 8000
    reload: bool = False
    allowed_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ── Paths (derived, not configurable) ────────────────────────────────────
    images_dir: Path = BASE_DIR / "output" / "images"
    models_dir: Path = BASE_DIR / "output" / "models"
    sdxl_script: Path = BASE_DIR / "pipeline" / "sdxl_generate.py"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
