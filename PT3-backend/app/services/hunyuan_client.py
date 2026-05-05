"""
Hunyuan3D-2 local client.

Runs the shape-generation pipeline in-process via the official hy3dgen package
(installed from hy3dgen-src/).  No HF Space, no API key.
"""

import time
from pathlib import Path

from app.config import settings


class HunyuanConversionError(Exception):
    """Raised when the local Hunyuan3D-2 pipeline fails."""


class HunyuanClient:
    def __init__(self) -> None:
        self._pipeline = None
        self._rembg = None
        self._vram_gb: float = 0.0

    def connect(self) -> None:
        """Load the pipeline and background remover into VRAM (lazy, first job only)."""
        import torch
        from hy3dgen.rembg import BackgroundRemover
        from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

        device = "cuda" if torch.cuda.is_available() else "cpu"

        if device == "cuda":
            self._vram_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
            print(f"[hunyuan] {torch.cuda.get_device_name(0)} — {self._vram_gb:.1f} GB VRAM")

        print(f"[hunyuan] loading from '{settings.hunyuan_model_path}' ...")
        t0 = time.time()

        self._pipeline = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
            settings.hunyuan_model_path,
            subfolder="hunyuan3d-dit-v2-0",
            variant="fp16",                 # loads model.fp16.safetensors — half VRAM
            use_safetensors=True,
        )
        self._rembg = BackgroundRemover()

        print(f"[hunyuan] ready ({time.time() - t0:.1f}s)")

    def _octree_resolution(self) -> int:
        """384 on ≥20 GB VRAM (smoother mesh), 256 on smaller cards."""
        return 384 if self._vram_gb >= 20 else 256

    def convert(self, image_path: Path, out_glb_path: Path) -> None:
        """
        Convert a PNG image to a GLB 3D model.

        Steps:
            1. Remove background with BackgroundRemover (rembg).
            2. Run the DiT shape-generation pipeline.
            3. Export the trimesh as GLB.

        Raises:
            HunyuanConversionError: on any failure.
        """
        from PIL import Image

        if self._pipeline is None:
            self.connect()

        resolution = self._octree_resolution()
        print(f"[hunyuan] converting {image_path.name}  resolution={resolution}")

        try:
            image = Image.open(str(image_path)).convert("RGBA")

            # Remove background before encoding — cleaner edges = better mesh silhouette
            image = self._rembg(image)

            t0 = time.time()
            meshes = self._pipeline(
                image=image,
                num_inference_steps=30,
                guidance_scale=5.0,
                octree_resolution=resolution,
                num_chunks=8000,
            )
            mesh = meshes[0]

            out_glb_path.parent.mkdir(parents=True, exist_ok=True)
            mesh.export(str(out_glb_path))
            print(f"[hunyuan] saved → {out_glb_path} ({time.time() - t0:.1f}s)")

        except Exception as exc:
            raise HunyuanConversionError(f"Hunyuan3D conversion failed: {exc}") from exc


# Module-level singleton
hunyuan_client = HunyuanClient()
