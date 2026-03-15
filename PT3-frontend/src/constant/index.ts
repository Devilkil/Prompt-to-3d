export const API_BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

export const GENERATE_URL     = `${API_BASE}/generate`
export const JOB_STATUS_URL   = `${API_BASE}/status`      // GET /status/{job_id}
export const GLB_BY_ID_URL    = `${API_BASE}/glb`         // GET /glb/{job_id}.glb
export const LATEST_GLB_URL   = `${API_BASE}/latest.glb`  // GET /latest.glb
export const IMAGE_BY_ID_URL  = `${API_BASE}/image`       // GET /image/{job_id}
export const LATEST_IMAGE_URL = `${API_BASE}/latest-image`
