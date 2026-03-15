"""
SDXL image generation script.

Called by the backend as a subprocess:
    python sdxl_generate.py <job_id> <output_dir> <prompt words...>

Outputs:
    <output_dir>/<job_id>.png
"""

import os
import sys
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
    prompt = (
        f"a photograph of exactly ONE {user_text}, "
        "single object only, centered in frame, fully visible, "
        "no duplicates, no second object, no group, no pair, "
        "isolated product photography on plain white background"
    )
    negative_prompt = (
        "two, pair, multiple, many, group, bunch, set, collection, "
        "arrangement, composition, still life, duplicate objects, "
        "extra objects, background objects, props, cut off, cropped object, "
        "text, watermark, logo"
    )
    return prompt, negative_prompt


def load_pipeline():
    import torch
    from diffusers import StableDiffusionXLPipeline

    pipe = StableDiffusionXLPipeline.from_pretrained(
        "stabilityai/stable-diffusion-xl-base-1.0",
        torch_dtype=torch.float16,
        use_safetensors=True,
    )
    # VRAM optimizations for 6 GB GPU
    pipe.enable_attention_slicing()
    pipe.enable_vae_slicing()
    pipe.enable_model_cpu_offload()
    return pipe


def main() -> None:
    job_id, output_dir, user_text = parse_args()

    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"{job_id}.png")

    print(f"[sdxl] job={job_id} prompt={user_text!r}")

    pipe = load_pipeline()
    prompt, negative_prompt = build_prompts(user_text)

    image = pipe(
        prompt=prompt,
        negative_prompt=negative_prompt,
        num_inference_steps=30,
        guidance_scale=9.5,
        height=768,
        width=768,
    ).images[0]

    image.save(output_path)
    print(f"[sdxl] saved → {output_path}")


if __name__ == "__main__":
    main()
