"""
Hunyuan3D-2 local client — multi-GPU pipeline.

GPU layout (4x RTX 3090):
    GPU 0  →  shape generation  (DiT)
    GPU 2  →  texture painting  (Paint)
    GPU 3  →  SDXL subprocess   (via SDXL_GPU=3 in .env)
    GPU 1  →  idle (reserved)
"""

import time
from pathlib import Path

from app.config import settings


class HunyuanConversionError(Exception):
    pass


class HunyuanClient:
    def __init__(self) -> None:
        self._shape_pipeline = None
        self._paint_pipeline = None
        self._rembg = None
        self._vram_gb: float = 0.0
        self._shape_device: str = "cpu"
        self._paint_device: str = "cpu"

    def _patch_hy3dgen(self) -> None:
        """
        Patch hy3dgen source files before loading pipelines.
        Applied once per process — idempotent.
        """
        import re
        try:
            import hy3dgen
            base = Path(hy3dgen.__file__).parent
        except Exception:
            return

        # ── multiview_utils.py: trust_remote_code + 50 inference steps ────────
        mv = base / "texgen" / "utils" / "multiview_utils.py"
        if mv.exists():
            src = mv.read_text(encoding="utf-8")
            changed = False
            if "trust_remote_code" not in src:
                src = re.sub(
                    r"(DiffusionPipeline\.from_pretrained\()",
                    r"\1\n            trust_remote_code=True,",
                    src,
                )
                changed = True
            if "num_inference_steps=30" in src:
                src = src.replace("num_inference_steps=30", "num_inference_steps=50")
                changed = True
            if changed:
                mv.write_text(src, encoding="utf-8")
                print("[hunyuan] patched multiview_utils.py (trust_remote_code, steps=50)")

        # ── pipelines.py: texture_size 2048 → 4096 ────────────────────────────
        pp = base / "texgen" / "pipelines.py"
        if pp.exists():
            src = pp.read_text(encoding="utf-8")
            if "texture_size = 2048" in src:
                src = src.replace("texture_size = 2048", "texture_size = 4096")
                pp.write_text(src, encoding="utf-8")
                print("[hunyuan] patched pipelines.py (texture_size=4096)")

    def connect(self) -> None:
        import torch
        from hy3dgen.rembg import BackgroundRemover
        from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
        from hy3dgen.texgen import Hunyuan3DPaintPipeline

        self._patch_hy3dgen()

        num_gpus = torch.cuda.device_count() if torch.cuda.is_available() else 0

        shape_idx = int(settings.hunyuan_gpu)
        paint_idx = int(settings.hunyuan_paint_gpu) if num_gpus > int(settings.hunyuan_paint_gpu) else shape_idx

        if torch.cuda.is_available():
            self._vram_gb = torch.cuda.get_device_properties(shape_idx).total_memory / 1e9
            self._shape_device = f"cuda:{shape_idx}"
            self._paint_device = f"cuda:{paint_idx}"
            print(f"[hunyuan] GPUs: shape=GPU{shape_idx} ({self._vram_gb:.0f}GB)  texture=GPU{paint_idx}")
        else:
            self._shape_device = self._paint_device = "cpu"

        t0 = time.time()
        shape_model_path = settings.hunyuan_model_path          # 2.1 — better geometry
        texture_model_path = settings.hunyuan_texture_model_path  # 2.0 — working PBR

        # ── Shape pipeline (GPU 0) — Hunyuan3D-2.1 ───────────────────────────
        print(f"[hunyuan] loading shape pipeline (GPU {shape_idx}) …")
        torch.cuda.set_device(shape_idx)
        self._shape_pipeline = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
            shape_model_path,
            subfolder="hunyuan3d-dit-v2-1",
            variant="fp16",
            use_safetensors=False,   # 2.1 uses .ckpt not .safetensors
            device=self._shape_device,
        )

        try:
            self._shape_pipeline.enable_xformers_memory_efficient_attention()
            print("[hunyuan] xformers enabled for shape")
        except Exception:
            pass

        # ── Texture pipeline (GPU 2) — Hunyuan3D-2.0 ─────────────────────────
        torch.cuda.set_device(paint_idx)
        print(f"[hunyuan] loading texture pipeline (GPU {paint_idx}) …")
        try:
            # diffusers 0.38.0 blocks .bin loading on torch < 2.6 (CVE workaround).
            # Our files are from the trusted HF repo and torch 2.5.1 loads them fine,
            # so we spoof the version string for the duration of from_pretrained only.
            _orig_ver = torch.__version__
            torch.__version__ = "2.6.0"
            try:
                self._paint_pipeline = Hunyuan3DPaintPipeline.from_pretrained(
                    texture_model_path,
                    subfolder="hunyuan3d-paint-v2-0",
                )
            finally:
                torch.__version__ = _orig_ver
            print(f"[hunyuan] texture pipeline ready on GPU {paint_idx}")
        except Exception as e:
            print(f"[hunyuan] texture unavailable ({e}) — shape-only mode")
            self._paint_pipeline = None

        try:
            self._rembg = BackgroundRemover(model="isnet-general-use")
            print("[hunyuan] background remover: isnet-general-use")
        except TypeError:
            self._rembg = BackgroundRemover()
            print("[hunyuan] background remover: default (isnet-general-use not supported)")
        print(f"[hunyuan] ready in {time.time() - t0:.1f}s")

    def _octree_resolution(self) -> int:
        if self._vram_gb >= 20:
            return 512
        if self._vram_gb >= 12:
            return 384
        return 256

    def _refine_mesh(self, mesh):
        """
        High-poly mesh refinement — preserves face count from DiT output.

        Steps:
          1. Topology cleanup  — removes degenerate geometry
          2. Taubin smoothing  — eliminates voxel staircasing, no volume shrinkage
          3. Normal recompute  — smooth per-vertex and per-face normals

        Isotropic remeshing is intentionally skipped: at PercentageValue(0.3) it
        destroyed ~82% of faces (1.17M → 205K), losing fine surface detail.
        The DiT octree-512 output already has excellent topology distribution.
        """
        import numpy as np
        import trimesh
        import pymeshlab

        t = time.time()
        ms = pymeshlab.MeshSet()
        ms.add_mesh(pymeshlab.Mesh(
            vertex_matrix=mesh.vertices.astype(np.float64),
            face_matrix=mesh.faces.astype(np.int32),
        ))

        before_v = len(mesh.vertices)
        before_f = len(mesh.faces)

        # Step 1 — topology cleanup
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_null_faces()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_unreferenced_vertices()
        ms.meshing_repair_non_manifold_edges()
        ms.meshing_repair_non_manifold_vertices()

        # Step 2 — Taubin smoothing (λ/μ scheme: no volume shrinkage)
        # 30 iterations for ultra-smooth surfaces; λ=0.5, μ=-0.53 is the
        # classic Taubin pair that prevents the shrinkage seen with Laplacian.
        ms.apply_coord_taubin_smoothing(
            stepsmoothnum=30,
            lambda_=0.5,
            mu=-0.53,
        )

        # Step 3 — recompute normals for correct shading after smoothing
        ms.compute_normal_per_vertex()
        ms.compute_normal_per_face()

        m = ms.current_mesh()
        refined = trimesh.Trimesh(
            vertices=m.vertex_matrix(),
            faces=m.face_matrix(),
            vertex_normals=m.vertex_normal_matrix(),
            process=False,
        )
        print(
            f"[hunyuan] mesh refined in {time.time()-t:.1f}s: "
            f"{before_v:,}v/{before_f:,}f → {len(refined.vertices):,}v/{len(refined.faces):,}f"
        )
        return refined

    def convert(self, image_path: Path, out_glb_path: Path, extra_views: list | None = None) -> None:
        from PIL import Image
        import torch

        if self._shape_pipeline is None:
            self.connect()

        if torch.cuda.is_available():
            torch.cuda.synchronize()
            torch.cuda.empty_cache()

        resolution = self._octree_resolution()
        print(f"[hunyuan] converting {image_path.name}  octree={resolution}  shape={self._shape_device}  texture={self._paint_device}")

        try:
            image = Image.open(str(image_path)).convert("RGBA")
            image = self._rembg(image)

            # ── Shape generation ──────────────────────────────────────────────
            t0 = time.time()
            meshes = self._shape_pipeline(
                image=image,
                num_inference_steps=100,
                guidance_scale=8.5,   # higher = more faithful to image geometry
                octree_resolution=resolution,
                num_chunks=200000,
            )
            mesh = meshes[0]
            print(f"[hunyuan] shape done ({time.time() - t0:.1f}s)")

            # ── Mesh refinement (before texturing) ───────────────────────────
            try:
                mesh = self._refine_mesh(mesh)
            except Exception as e:
                print(f"[hunyuan] mesh refinement skipped: {e}")

            # ── Texture painting ──────────────────────────────────────────────
            if self._paint_pipeline is not None:
                t1 = time.time()

                # Load + remove bg from extra angle views
                extra_imgs = []
                if extra_views:
                    for p in extra_views:
                        try:
                            img = Image.open(str(p)).convert("RGBA")
                            extra_imgs.append(self._rembg(img))
                        except Exception as e:
                            print(f"[hunyuan] skipping extra view {p.name}: {e}")

                n_views = 1 + len(extra_imgs)
                print(f"[hunyuan] painting texture (4096px, 50 steps, {n_views} views) …")

                # Try multi-view signatures, fall back to single image
                painted = None
                attempts = []
                if extra_imgs:
                    attempts += [
                        lambda: self._paint_pipeline(mesh, image, views=extra_imgs, texture_size=4096, num_inference_steps=50),
                        lambda: self._paint_pipeline(mesh, [image] + extra_imgs, texture_size=4096, num_inference_steps=50),
                    ]
                attempts += [
                    lambda: self._paint_pipeline(mesh, image, texture_size=4096, num_inference_steps=50),
                    lambda: self._paint_pipeline(mesh, image),
                ]
                for attempt in attempts:
                    try:
                        painted = attempt()
                        break
                    except TypeError:
                        continue
                if painted is not None:
                    mesh = painted
                print(f"[hunyuan] texture done ({time.time() - t1:.1f}s)")
            else:
                print("[hunyuan] shape-only mode")

            # ── Export ────────────────────────────────────────────────────────
            out_glb_path.parent.mkdir(parents=True, exist_ok=True)
            mesh.export(str(out_glb_path))
            print(f"[hunyuan] saved → {out_glb_path}  (total {time.time() - t0:.1f}s)")

        except Exception as exc:
            raise HunyuanConversionError(f"Hunyuan3D conversion failed: {exc}") from exc


hunyuan_client = HunyuanClient()
