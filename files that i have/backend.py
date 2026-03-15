from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os, subprocess, glob, threading
from fastapi import HTTPException
import uuid


GLB_DIR = r"C:\p3d\final_output"
SDXL_SCRIPT = r"C:\p3d\sdxl_test.py"
SDXL_PYTHON = r"C:\Users\project\miniconda3\envs\sdxl\python.exe"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SDXL_RUNNING = False  # ✅ lock

@app.post("/generate")
def generate(data: dict):
    global SDXL_RUNNING
    if SDXL_RUNNING:
        return {"status": "busy"}

    prompt = (data.get("prompt") or "").strip()
    if not prompt:
        return {"error": "No prompt"}

    job_id = uuid.uuid4().hex[:10]  # short id like: a1b2c3d4e5

    SDXL_RUNNING = True
    p = subprocess.Popen([SDXL_PYTHON, SDXL_SCRIPT, job_id, prompt], shell=False)

    def unlock_when_done(proc):
        global SDXL_RUNNING
        proc.wait()
        SDXL_RUNNING = False

    threading.Thread(target=unlock_when_done, args=(p,), daemon=True).start()

    return {"status": "started", "job_id": job_id}


@app.get("/latest.glb")
def latest_glb():
    files = glob.glob(os.path.join(GLB_DIR, "*.glb"))
    if not files:
        return {"error": "No GLB yet"}
    latest = max(files, key=os.path.getmtime)
    return FileResponse(latest, media_type="model/gltf-binary")

@app.get("/glb/{filename}")
def get_glb(filename: str):
    # security: only allow .glb files
    if not filename.endswith(".glb"):
        raise HTTPException(status_code=400, detail="Only .glb allowed")

    path = os.path.join(GLB_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="GLB not ready yet")

    return FileResponse(path, media_type="model/gltf-binary")