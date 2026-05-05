import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# PT3-backend/
BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    # ── Optional overrides ─────────────────────────────────────────────────────
    # On cloud: leave unset — defaults to the current Python (sys.executable).
    # On local: set to the conda env python that has torch/diffusers installed.
    sdxl_python: str = sys.executable

    # SDXL model — HF repo ID (default, downloads on first use) or absolute
    # path to a local diffusers directory (set via SDXL_MODEL_PATH in .env).
    sdxl_model_path: str = "stabilityai/stable-diffusion-xl-base-1.0"

    # Hunyuan3D-2 — HF repo ID (default, downloads on first use) or absolute
    # path to a local model directory (set via HUNYUAN_MODEL_PATH in .env).
    # hy3dgen caches downloads under HY3DGEN_MODELS (default ~/.cache/hy3dgen).
    hunyuan_model_path: str = "tencent/Hunyuan3D-2"

    host: str = "127.0.0.1"  # Set to 0.0.0.0 on cloud to accept external traffic
    port: int = 8000
    reload: bool = False  # Enable only for local development
    allowed_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ── Structural constants — derived from BASE_DIR, not configurable ─────────
    images_dir: Path = BASE_DIR / "output" / "images"
    models_dir: Path = BASE_DIR / "output" / "models"
    sdxl_script: Path = BASE_DIR / "pipeline" / "sdxl_generate.py"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
