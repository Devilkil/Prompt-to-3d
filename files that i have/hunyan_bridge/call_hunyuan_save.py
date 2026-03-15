# call_hunyuan_save.py
# Runs: send an image to Hunyuan3D-2 Hugging Face Space (shape-only endpoint)
# and saves the returned GLB to a folder you choose.

from gradio_client import Client, handle_file
import os
import shutil
from datetime import datetime

# ====== CONFIG ======
SPACE = "tencent/Hunyuan3D-2"
INPUT_IMAGE = r"C:\p3d\hunyuan_bridge\car-test.webp"   
OUTPUT_DIR = r"C:\p3d\final_output"                         
OUTPUT_NAME = "car.glb"                               
# ====================

def main():
    # 1) Connect to the Space
    client = Client(SPACE)

    # 2) Call the most stable endpoint (shape-only)
    file_out, output_html, mesh_stats, used_seed = client.predict(
        caption=None,
        image=handle_file(INPUT_IMAGE),
        mv_image_front=None,
        mv_image_back=None,
        mv_image_left=None,
        mv_image_right=None,
        steps=30,
        guidance_scale=5.0,
        seed=1234,
        octree_resolution=256,
        check_box_rembg=True,
        num_chunks=8000,
        randomize_seed=True,
        api_name="/shape_generation",
    )

    # 3) Extract temp file path returned by gradio_client
    if isinstance(file_out, dict) and "value" in file_out:
        temp_path = file_out["value"]
    else:
        # fallback in case Space returns a plain string path
        temp_path = str(file_out)

    # 4) Save to your chosen output location
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    final_path = os.path.join(OUTPUT_DIR, OUTPUT_NAME)

    shutil.copy(temp_path, final_path)

    print("✅ Saved GLB to:", final_path)
    print("Seed:", used_seed)

    # Optional: also save a unique copy per run (timestamped)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    final_path_ts = os.path.join(OUTPUT_DIR, f"{os.path.splitext(OUTPUT_NAME)[0]}_{ts}.glb")
    shutil.copy(temp_path, final_path_ts)
    print("✅ Also saved timestamped:", final_path_ts)

if __name__ == "__main__":
    main()
