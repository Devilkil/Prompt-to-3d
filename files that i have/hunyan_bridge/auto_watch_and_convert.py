

import os
import time
import shutil
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from gradio_client import Client, handle_file

# ================== CONFIG ==================
WATCH_DIR = r"C:\p3d\sdxl_outputs"      # SDXL saves <job_id>.png here
OUT_DIR   = r"C:\p3d\final_output"     # save <job_id>.glb here
SPACE     = "tencent/Hunyuan3D-2"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

# Hunyuan params (shape-only endpoint is most stable)
STEPS = 30
GUIDANCE = 5.0
SEED = 1234
OCTREE_RES = 256
REMBG = True
NUM_CHUNKS = 8000
RANDOMIZE_SEED = True

# Wait until SDXL finished writing the image
SETTLE_SECONDS = 10.0
FILE_TIMEOUT = 120.0

# Retry when HF Space is slow / cold-start
PREDICT_RETRIES = 5
RETRY_SLEEP_SECONDS = 20
# ===========================================


def wait_until_file_is_stable(path: str, settle_seconds: float = SETTLE_SECONDS, timeout: float = FILE_TIMEOUT) -> bool:
    """Wait until file size stops changing (SDXL finished writing)."""
    start = time.time()
    last_size = -1
    stable_for = 0.0

    while time.time() - start < timeout:
        try:
            size = os.path.getsize(path)
        except OSError:
            time.sleep(0.2)
            continue

        if size == last_size and size > 0:
            stable_for += 0.2
            if stable_for >= settle_seconds:
                return True
        else:
            stable_for = 0.0
            last_size = size

        time.sleep(0.2)

    return False


class SDXLHandler(FileSystemEventHandler):
    def __init__(self, client: Client):
        self.client = client
        self.processing = set()  # prevent double-processing

    def on_created(self, event):
        if event.is_directory:
            return
        self._maybe_process(event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return
        self._maybe_process(event.dest_path)

    def _maybe_process(self, path: str):
        p = Path(path)
        if p.suffix.lower() not in IMAGE_EXTS:
            return

        key = str(p.resolve())
        if key in self.processing:
            return
        self.processing.add(key)

        try:
            print(f"\n New image detected: {p.name}")

            if not wait_until_file_is_stable(str(p)):
                print(" File not stable yet (timeout). Skipping.")
                return

            os.makedirs(OUT_DIR, exist_ok=True)

            job_id = p.stem
            out_glb = os.path.join(OUT_DIR, f"{job_id}.glb")

            # --- Call Hunyuan with retries (handles ZeroGPU cold start / slow runs) ---
            result = None
            last_err = None

            for attempt in range(1, PREDICT_RETRIES + 1):
                try:
                    # shape_generation returns: (file, output_html, mesh_stats, seed)
                    file_out, output_html, mesh_stats, used_seed = self.client.predict(
                        caption=None,
                        image=handle_file(str(p)),
                        mv_image_front=None,
                        mv_image_back=None,
                        mv_image_left=None,
                        mv_image_right=None,
                        steps=STEPS,
                        guidance_scale=GUIDANCE,
                        seed=SEED,
                        octree_resolution=OCTREE_RES,
                        check_box_rembg=REMBG,
                        num_chunks=NUM_CHUNKS,
                        randomize_seed=RANDOMIZE_SEED,
                        api_name="/shape_generation",
                    )
                    result = (file_out, used_seed)
                    break
                except Exception as e:
                    last_err = e
                    wait = 20 * attempt   # 20s, 40s, 60s, 80s, 100s
                    print(f" Hunyuan failed (attempt {attempt}/{PREDICT_RETRIES}). Retrying in {RETRY_SLEEP_SECONDS}s...")
                    time.sleep(wait)

            if result is None:
                print("❌ Failed after retries:", last_err)
                return

            file_out, used_seed = result

            # --- Save returned GLB to OUT_DIR ---
            temp_path = file_out["value"] if isinstance(file_out, dict) and "value" in file_out else str(file_out)
            shutil.copy(temp_path, out_glb)

            print(f" Saved GLB: {out_glb}")
            print(f"Seed used: {used_seed}")

        except Exception as e:
            print("❌ Error:", e)
        finally:
            self.processing.discard(key)


def main():
    watch_dir = Path(WATCH_DIR)
    if not watch_dir.exists():
        raise SystemExit(f"WATCH_DIR does not exist: {WATCH_DIR}")

    print(" Connecting to Hunyuan Space...")
    client = Client(SPACE)
    print(" Connected.")
    print(f" Watching: {WATCH_DIR}")
    print(f" Output GLBs: {OUT_DIR}")

    handler = SDXLHandler(client)
    observer = Observer()
    observer.schedule(handler, WATCH_DIR, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n Stopping watcher...")
        observer.stop()

    observer.join()


if __name__ == "__main__":
    main()
