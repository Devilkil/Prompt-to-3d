export interface GenerateResponse {
  status: string
  job_id: string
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
  prompt: string
  created_at: string
  error: string | null
}

export interface ViewerHandle {
  loadGLBByJob: (jobId: string) => Promise<boolean>
  loadLatestGLB: () => Promise<void>
}
