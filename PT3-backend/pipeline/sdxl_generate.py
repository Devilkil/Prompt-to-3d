"""
SDXL image generation script.

Called by the backend as a subprocess:
    python sdxl_generate.py <job_id> <output_dir> <prompt words...>

Outputs:
    <output_dir>/<job_id>.png
"""

import os
import sys
import time
import warnings

warnings.filterwarnings("ignore")


def parse_args() -> tuple[str, str, str]:
    if len(sys.argv) < 4:
        print("Usage: sdxl_generate.py <job_id> <output_dir> <prompt...>")
        sys.exit(1)

    job_id = sys.argv[1]
    output_dir = sys.argv[2]
    prompt_text = " ".join(sys.argv[3:]).strip() or "object"
    return job_id, output_dir, prompt_text


def build_prompts(user_text: str) -> tuple[str, str]:
    # Front-facing, even lighting, clean white BG — ideal input for Hunyuan3D-2.
    # Hunyuan's ImageProcessorV2 runs rembg internally, so clean edges matter more
    # than absolute white purity, but a white BG still keeps rembg accurate.
    prompt = (
        f"studio product photograph of a single {user_text}, "
        "front-facing view, object fully visible and uncut, "
        "centered in frame, pure white background, "
        "soft even studio lighting, no shadows, no reflections, "
        "photorealistic, sharp focus, high detail"
    )
    negative_prompt = (
        "multiple objects, duplicate, pair, group, collection, "
        "cropped, cut off, partial, out of frame, "
        "harsh shadows, dramatic lighting, specular highlights, "
        "background clutter, props, scene, environment, "
        "blurry, out of focus, motion blur, "
        "fisheye lens, wide angle distortion, "
        "text, watermark, logo, signature"
    )
    return prompt, negative_prompt


def load_pipeline():
    import torch
    from diffusers import AutoencoderKL, StableDiffusionXLPipeline

    model_source = os.environ.get(
        "SDXL_MODEL_PATH", "stabilityai/stable-diffusion-xl-base-1.0"
    )

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32

    if device == "cuda":
        vram_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
        print(f"[sdxl] GPU: {torch.cuda.get_device_name(0)} ({vram_gb:.1f} GB VRAM)")

    # Load the improved VAE (vae_1_0) — better color accuracy and fine detail
    # than the default VAE that ships with the base checkpoint.
    try:
        vae = AutoencoderKL.from_pretrained(
            model_source,
            subfolder="vae_1_0",
            torch_dtype=dtype,
        )
        print("[sdxl] using improved vae_1_0")
    except Exception:
        vae = None  # fall back to the bundled VAE silently

    pipe = StableDiffusionXLPipeline.from_pretrained(
        model_source,
        vae=vae,
        torch_dtype=dtype,
        use_safetensors=True,
    )

    if device == "cuda":
        if vram_gb < 10:
            # Low-VRAM: offload weights to CPU between steps
            pipe.enable_attention_slicing()
            pipe.enable_vae_slicing()
            pipe.enable_model_cpu_offload()
        else:
            pipe = pipe.to(device)
            # Try memory-efficient attention (xformers) for ~15% speedup
            try:
                pipe.enable_xformers_memory_efficient_attention()
                print("[sdxl] xformers enabled")
            except Exception:
                pass
    else:
        print("[sdxl] no CUDA device — running on CPU (slow)")
        pipe = pipe.to(device)

    return pipe


def main() -> None:
    job_id, output_dir, user_text = parse_args()

    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"{job_id}.png")

    print(f"[sdxl] job={job_id} prompt={user_text!r}")

    pipe = load_pipeline()
    prompt, negative_prompt = build_prompts(user_text)

    t0 = time.time()
    image = pipe(
        prompt=prompt,
        negative_prompt=negative_prompt,
        num_inference_steps=30,
        guidance_scale=7.5,   # 9.5 over-saturates; 7.5 gives natural product-photo look
        height=768,
        width=768,
    ).images[0]

    image.save(output_path, format="PNG", optimize=False)
    print(f"[sdxl] saved → {output_path} ({time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
