"""
Pipeline orchestrator.

Owns the full job lifecycle: SDXL image generation → Hunyuan3D conversion.
Only one job can run at a time (single GPU constraint).

This module contains no generation logic — it delegates entirely to
sdxl_runner and hunyuan_client, and updates the job registry at each stage.
"""

import glob
import threading
import uuid

from app.config import settings
from app.core.job_registry import JobStatus, registry
from app.services.hunyuan_client import HunyuanConversionError, hunyuan_client
from app.services.sdxl_runner import SDXLFailedError, sdxl_runner
from app.services.zero123_runner import zero123_runner


class PipelineService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._busy = False

    # ── public ────────────────────────────────────────────────────────────────

    @property
    def is_busy(self) -> bool:
        return self._busy

    def start_job(self, prompt: str) -> str | None:
        """
        Attempt to start a generation job.

        Returns:
            job_id (str) if the job was queued successfully.
            None if the pipeline is already busy.
        """
        with self._lock:
            if self._busy:
                return None
            self._busy = True

        job_id = uuid.uuid4().hex[:10]
        registry.create(job_id, prompt)

        threading.Thread(
            target=self._run_pipeline,
            args=(job_id, prompt),
            daemon=True,
        ).start()

        return job_id

    def glb_path(self, filename: str) -> str:
        """Return the full path for a GLB filename inside models_dir."""
        return str(settings.models_dir / filename)

    def latest_glb(self) -> str | None:
        """Return path of the most-recently modified .glb, or None."""
        files = glob.glob(str(settings.models_dir / "*.glb"))
        return max(files, key=lambda f: __import__("os").path.getmtime(f)) if files else None

    def image_path(self, job_id: str) -> str:
        """Return the full path for a PNG file given a job_id."""
        return str(settings.images_dir / f"{job_id}.png")

    def latest_image(self) -> str | None:
        """Return path of the most-recently modified .png, or None."""
        files = glob.glob(str(settings.images_dir / "*.png"))
        return max(files, key=lambda f: __import__("os").path.getmtime(f)) if files else None

    # ── private ───────────────────────────────────────────────────────────────

    def _run_pipeline(self, job_id: str, prompt: str) -> None:
        """
        Full two-step pipeline running in a daemon thread.

        Steps:
            1. SDXL: text → PNG  (~60-120s on a 6GB GPU)
            2. Hunyuan3D: PNG → GLB  (~30-90s via HF Space API + retries)

        The `finally` block guarantees _busy is always released, even on
        unexpected exceptions, so the pipeline never gets permanently locked.
        """
        try:
            # ── Step 1: SDXL ──────────────────────────────────────────────────
            registry.update_status(job_id, JobStatus.SDXL_RUNNING)
            sdxl_runner.run(job_id, prompt, settings.images_dir)

            # ── Step 2: Zero123++ multi-view synthesis ────────────────────────
            # Generates 6 geometrically consistent orbital views from the
            # single SDXL front image. Degrades gracefully if unavailable.
            registry.update_status(job_id, JobStatus.MULTIVIEW)
            image_path = settings.images_dir / f"{job_id}.png"
            extra_views = zero123_runner.generate_views(image_path)

            # ── Step 3: Hunyuan3D shape + texture ─────────────────────────────
            registry.update_status(job_id, JobStatus.CONVERTING)
            glb_path = settings.models_dir / f"{job_id}.glb"
            hunyuan_client.convert(image_path, glb_path, extra_views=extra_views or None)

            registry.update_status(job_id, JobStatus.DONE)

        except (SDXLFailedError, HunyuanConversionError) as exc:
            registry.set_error(job_id, str(exc))
            registry.update_status(job_id, JobStatus.FAILED)

        except Exception as exc:
            # Catch-all: unexpected errors should not silently lock the pipeline
            registry.set_error(job_id, f"Unexpected error: {exc}")
            registry.update_status(job_id, JobStatus.FAILED)

        finally:
            with self._lock:
                self._busy = False


# Module-level singleton
pipeline = PipelineService()
