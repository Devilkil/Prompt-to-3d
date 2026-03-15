from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root: PT3-backend/
BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    # ── Required: set in .env ──────────────────────────────────────────────────
    sdxl_python: str  # Full path to python.exe inside the SDXL conda env

    # ── Optional overrides ─────────────────────────────────────────────────────
    hf_space_id: str = "tencent/Hunyuan3D-2"
    host: str = "127.0.0.1"
    port: int = 8000
    allowed_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ── Structural constants — derived from project root, not configurable ─────
    images_dir: Path = BASE_DIR / "output" / "images"
    models_dir: Path = BASE_DIR / "output" / "models"
    sdxl_script: Path = BASE_DIR / "pipeline" / "sdxl_generate.py"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
