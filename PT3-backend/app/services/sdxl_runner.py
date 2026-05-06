"""
SDXL subprocess runner.

Encapsulates launching the SDXL generation script as a blocking subprocess.
Raises SDXLFailedError on non-zero exit so the pipeline orchestrator can
update job state cleanly.
"""

import os
import subprocess
from pathlib import Path

from app.config import settings


class SDXLFailedError(Exception):
    """Raised when the SDXL subprocess exits with a non-zero return code."""


class SDXLRunner:
    def run(self, job_id: str, prompt: str, output_dir: Path) -> None:
        """
        Synchronously run the SDXL generation script.

        Blocks until the subprocess exits. Raises SDXLFailedError if it
        exits with a non-zero return code.

        Args:
            job_id:     10-char hex job identifier.
            prompt:     Raw user prompt string.
            output_dir: Directory where the script will write {job_id}.png.
        """
        cmd = [
            settings.sdxl_python,
            str(settings.sdxl_script),
            job_id,
            str(output_dir),
            *prompt.split(),
        ]

        env = {
            **os.environ,
            "SDXL_MODEL_PATH": settings.sdxl_model_path,
            "SDXL_REFINER_PATH": settings.sdxl_refiner_path,
            "CUDA_VISIBLE_DEVICES": settings.sdxl_gpu,
        }
        if settings.hf_token:
            env["HF_TOKEN"] = settings.hf_token
            env["HUGGING_FACE_HUB_TOKEN"] = settings.hf_token
        result = subprocess.run(cmd, shell=False, env=env)

        if result.returncode != 0:
            raise SDXLFailedError(
                f"SDXL subprocess exited with code {result.returncode} "
                f"(job_id={job_id})"
            )


# Module-level singleton
sdxl_runner = SDXLRunner()
