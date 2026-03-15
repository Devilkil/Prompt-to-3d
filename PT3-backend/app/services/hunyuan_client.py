"""
Hunyuan3D-2 client.

Wraps the gradio_client calls to the tencent/Hunyuan3D-2 HF Space.
Logic extracted and cleaned up from hunyan_bridge/auto_watch_and_convert.py.

The watchdog file-watcher pattern is intentionally removed: we know the
PNG is ready because sdxl_runner.run() returned with exit code 0.
"""

import shutil
import time
from pathlib import Path

from gradio_client import Client, handle_file

from app.config import settings

# Hunyuan shape-generation parameters (tuned for quality vs. speed)
_STEPS = 30
_GUIDANCE_SCALE = 5.0
_SEED = 1234
_OCTREE_RESOLUTION = 256
_REMBG = True
_NUM_CHUNKS = 8000

_MAX_RETRIES = 5
_RETRY_BASE_SLEEP = 20  # seconds; multiplied by attempt number


class HunyuanConversionError(Exception):
    """Raised when all retry attempts to convert PNG → GLB have failed."""


class HunyuanClient:
    def __init__(self) -> None:
        self._client: Client | None = None

    def connect(self) -> None:
        """
        Initialise the gradio_client connection to the HF Space.

        Called once at app startup so the first job doesn't pay the
        cold-start cost at generation time.
        """
        self._client = Client(settings.hf_space_id)

    def convert(self, image_path: Path, out_glb_path: Path) -> None:
        """
        Convert a PNG image to a GLB 3D model via Hunyuan3D-2.

        Retries up to _MAX_RETRIES times with exponential backoff to
        handle HF Space ZeroGPU cold-starts and transient failures.

        Args:
            image_path:   Path to the source PNG produced by SDXL.
            out_glb_path: Destination path for the output GLB file.

        Raises:
            HunyuanConversionError: If all retry attempts are exhausted.
        """
        if self._client is None:
            self.connect()

        last_error: Exception | None = None

        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                result = self._client.predict(  # type: ignore[union-attr]
                    image=handle_file(str(image_path)),
                    steps=_STEPS,
                    guidance_scale=_GUIDANCE_SCALE,
                    seed=_SEED,
                    octree_resolution=_OCTREE_RESOLUTION,
                    check_box_rembg=_REMBG,
                    num_chunks=_NUM_CHUNKS,
                    api_name="/shape_generation",
                )

                # gradio_client returns either a dict with "value" or a plain path string
                tmp_path = (
                    result["value"]
                    if isinstance(result, dict)
                    else result[0]
                    if isinstance(result, (list, tuple))
                    else result
                )

                out_glb_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(str(tmp_path), str(out_glb_path))
                return

            except Exception as exc:
                last_error = exc
                sleep_secs = _RETRY_BASE_SLEEP * attempt
                print(
                    f"[hunyuan] attempt {attempt}/{_MAX_RETRIES} failed: {exc}. "
                    f"Retrying in {sleep_secs}s…"
                )
                time.sleep(sleep_secs)

        raise HunyuanConversionError(
            f"Hunyuan3D conversion failed after {_MAX_RETRIES} attempts. "
            f"Last error: {last_error}"
        )


# Module-level singleton — connect() is called at app startup
hunyuan_client = HunyuanClient()
