import warnings
warnings.filterwarnings("ignore")

import os
import sys
import torch
from diffusers import StableDiffusionXLPipeline


def main():
    OUTPUT_DIR = r"C:\p3d\sdxl_outputs"
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # job_id + user object/prompt from args
    job_id = sys.argv[1] if len(sys.argv) > 1 else "testjob"
    user_text = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else "mango"

    pipe = StableDiffusionXLPipeline.from_pretrained(
        "stabilityai/stable-diffusion-xl-base-1.0",
        torch_dtype=torch.float16,
        use_safetensors=True
    )

    # ✅ VRAM optimizations for 6GB GPU
    pipe.enable_attention_slicing()
    pipe.enable_vae_slicing()
    pipe.enable_model_cpu_offload()
   

    # ✅ Single-object prompt
    prompt = (
        f"a photograph of exactly ONE {user_text}, "
        f"single object only, centered in frame, fully visible, "
        f"no duplicates, no second object, no group, no pair, "
        f"isolated product photography on plain white background"
    )

    negative_prompt = (
        "two, pair, multiple, many, group, bunch, set, collection, arrangement, composition, still life, "
        "duplicate objects, extra objects, background objects, props, cut off, cropped object, "
        "text, watermark, logo"
    )

    image = pipe(
        prompt=prompt,
        negative_prompt=negative_prompt,
        num_inference_steps=30,
        guidance_scale=9.5,
        height=768,
        width=768
    ).images[0]

    output_path = os.path.join(OUTPUT_DIR, f"{job_id}.png")
    image.save(output_path)
    print("Saved image to:", output_path)


if __name__ == "__main__":
    main()
