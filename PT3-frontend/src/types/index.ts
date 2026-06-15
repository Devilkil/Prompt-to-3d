export interface GenerateResponse {
  status: string
  job_id: string
  quality_preset: QualityPreset
}

export type QualityPreset = 'fast' | 'balanced' | 'quality'

export interface User {
  user_id: string
  display_name: string
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: 'bearer'
  user: User
}

export type JobStatus =
  | 'queued'
  | 'sdxl_running'
  | 'converting'
  | 'done'
  | 'failed'

export interface JobStatusResponse {
  job_id: string
  status: JobStatus
  quality_preset: QualityPreset
  prompt: string
  created_at: string
  error: string | null
}

export interface JobSummary {
  job_id: string
  prompt: string
  quality_preset: QualityPreset
  status: JobStatus
  created_at: string
  updated_at: string
  error: string | null
  has_image: boolean
  has_glb: boolean
}

export interface ViewerHandle {
  loadGLBFromUrl: (url: string, successMessage?: string) => Promise<boolean>
}
