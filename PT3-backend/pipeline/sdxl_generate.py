"""
SDXL multi-view image generation script.

Generates 4 angle views of the same object in one pipeline load:
  front (primary), left-45°, right-45°, back

Outputs:
    <output_dir>/<job_id>.png          ← front  (used for shape gen)
    <output_dir>/<job_id>_left.png
    <output_dir>/<job_id>_right.png
    <output_dir>/<job_id>_back.png

Called by the backend as a subprocess:
    python sdxl_generate.py <job_id> <output_dir> <prompt words...>
"""

import os
import sys
import time
import warnings

warnings.filterwarnings("ignore")

# (file_suffix, view description for prompt, extra negatives)
ANGLES = [
    ("",       "front-facing view, seen directly from the front, centered",
               "side view, rear view, back view, angled view"),
    ("_left",  "three-quarter front-left view, 45 degrees to the left of centre",
               "front view, rear view, right view"),
    ("_right", "three-quarter front-right view, 45 degrees to the right of centre",
               "front view, rear view, left view"),
    ("_back",  "rear view, seen directly from behind, back side of object",
               "front view, side view"),
]


def parse_args() -> tuple[str, str, str]:
    if len(sys.argv) < 4:
        print("Usage: sdxl_generate.py <job_id> <output_dir> <prompt...>")
        sys.exit(1)
    job_id = sys.argv[1]
    output_dir = sys.argv[2]
    prompt_text = " ".join(sys.argv[3:]).strip() or "object"
    return job_id, output_dir, prompt_text


def build_prompts(user_text: str, view_desc: str, extra_neg: str) -> tuple[str, str]:
    prompt = (
        f"studio product photograph of a single {user_text}, "
        f"{view_desc}, "
        "object fully visible and uncut, "
        "floating isolated in air, no base, no stand, no pedestal, no surface, "
        "pure white background, "
        "professional studio lighting, even diffuse illumination, "
        "no shadows below object, no ground plane, no floor reflection, "
        "all surface materials clearly visible, visible texture and surface detail, "
        "every material layer distinct, sharp material edges, "
        "photorealistic, hyper detailed, sharp focus, "
        "physically based rendering quality, 8k uhd"
    )
    negative_prompt = (
        f"{extra_neg}, "
        "multiple objects, duplicate, pair, group, collection, "
        "stand, pedestal, base, platform, display stand, mount, holder, "
        "surface, table, floor, ground, shelf, "
        "shadow underneath, ground shadow, floor reflection, cast shadow, "
        "cropped, cut off, partial, out of frame, "
        "harsh shadows, dramatic shadows, specular glare, overexposed, "
        "background clutter, props, scene, environment, "
        "blurry, out of focus, motion blur, depth of field, "
        "fisheye, wide angle distortion, "
        "text, watermark, logo, signature, "
        "painting, illustration, cartoon, anime, sketch, "
        "low quality, worst quality, jpeg artifacts, noise, grain"
    )
    return prompt, negative_prompt


def get_vram_gb() -> float:
    try:
        import torch
        if torch.cuda.is_available():
            return torch.cuda.get_device_properties(0).total_memory / 1e9
    except Exception:
        pass
    return 0.0


def load_pipeline():
    import torch
    from diffusers import AutoencoderKL, DPMSolverMultistepScheduler, StableDiffusionXLPipeline

    model_source = os.environ.get("SDXL_MODEL_PATH", "stabilityai/stable-diffusion-xl-base-1.0")
    vram_gb = get_vram_gb()
    device = "cuda" if vram_gb > 0 else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32

    if device == "cuda":
        print(f"[sdxl] GPU: {torch.cuda.get_device_name(0)} ({vram_gb:.1f} GB VRAM)")

    try:
        vae = AutoencoderKL.from_pretrained(model_source, subfolder="vae_1_0", torch_dtype=dtype)
        print("[sdxl] using improved vae_1_0")
    except Exception:
        vae = None

    pipe = StableDiffusionXLPipeline.from_pretrained(
        model_source,
        vae=vae,
        torch_dtype=dtype,
        use_safetensors=True,
    )
    pipe.scheduler = DPMSolverMultistepScheduler.from_config(
        pipe.scheduler.config,
        use_karras_sigmas=True,
        algorithm_type="dpmsolver++",
    )

    if device == "cuda":
        if vram_gb < 12:
            pipe.enable_attention_slicing()
            pipe.enable_vae_slicing()
            pipe.enable_model_cpu_offload()
            print("[sdxl] low-VRAM mode: CPU offload enabled")
        else:
            pipe = pipe.to(device)
            try:
                pipe.enable_xformers_memory_efficient_attention()
                print("[sdxl] xformers enabled")
            except Exception:
                pass
    else:
        print("[sdxl] no CUDA — running on CPU (slow)")
        pipe = pipe.to(device)

    return pipe, vram_gb


def load_refiner(vram_gb: float):
    refiner_source = os.environ.get("SDXL_REFINER_PATH", "")
    if not refiner_source:
        return None
    if vram_gb < 16:
        print(f"[sdxl] refiner skipped — need 16+ GB VRAM, have {vram_gb:.1f} GB")
        return None

    import torch
    from diffusers import DPMSolverMultistepScheduler, StableDiffusionXLImg2ImgPipeline

    print(f"[sdxl] loading refiner from '{refiner_source}' …")
    refiner = StableDiffusionXLImg2ImgPipeline.from_pretrained(
        refiner_source, torch_dtype=torch.float16, use_safetensors=True,
    )
    refiner.scheduler = DPMSolverMultistepScheduler.from_config(
        refiner.scheduler.config, use_karras_sigmas=True, algorithm_type="dpmsolver++",
    )
    refiner = refiner.to("cuda")
    print("[sdxl] refiner ready")
    return refiner


def generate_one(pipe, refiner, prompt: str, negative_prompt: str):
    if refiner is not None:
        latents = pipe(
            prompt=prompt, negative_prompt=negative_prompt,
            num_inference_steps=60, guidance_scale=9.0,
            height=1024, width=1024,
            denoising_end=0.8, output_type="latent",
        ).images
        return refiner(
            prompt=prompt, negative_prompt=negative_prompt,
            num_inference_steps=60, guidance_scale=9.0,
            denoising_start=0.8, image=latents,
        ).images[0]
    else:
        return pipe(
            prompt=prompt, negative_prompt=negative_prompt,
            num_inference_steps=60, guidance_scale=9.0,
            height=1024, width=1024,
        ).images[0]


def main() -> None:
    job_id, output_dir, user_text = parse_args()
    os.makedirs(output_dir, exist_ok=True)
    print(f"[sdxl] job={job_id}  prompt={user_text!r}  — generating 4 angle views")

    pipe, vram_gb = load_pipeline()
    refiner = load_refiner(vram_gb)

    for suffix, view_desc, extra_neg in ANGLES:
        angle_name = suffix.lstrip("_") or "front"
        output_path = os.path.join(output_dir, f"{job_id}{suffix}.png")
        prompt, negative_prompt = build_prompts(user_text, view_desc, extra_neg)

        t0 = time.time()
        print(f"[sdxl] rendering {angle_name} view …")
        image = generate_one(pipe, refiner, prompt, negative_prompt)
        image.save(output_path, format="PNG", optimize=False)
        print(f"[sdxl] {angle_name} → {output_path}  ({time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
