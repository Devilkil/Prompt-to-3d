import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
} from 'react'
import ModelPreview from '@/components/Viewer/ModelPreview'
import ThreeViewer from '@/components/Viewer/ThreeViewer'
import * as api from '@/lib/api'
import type { JobStatus, JobSummary, QualityPreset, User, ViewerHandle } from '@/types'

const TOKEN_KEY = 'pt3_access_token'

const STATUS_LABELS: Record<JobStatus, string> = {
  queued: 'Queued',
  sdxl_running: 'Generating image',
  converting: 'Converting to 3D',
  done: 'Ready',
  failed: 'Failed',
}

const QUALITY_LABELS: Record<QualityPreset, string> = {
  fast: 'Fast',
  balanced: 'Balanced',
  quality: 'Quality',
}

type AppView = 'create' | 'models' | 'profile'
type AuthMode = 'login' | 'signup'

export default function App() {
  const viewerRef = useRef<ViewerHandle>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const viewerObjectUrlRef = useRef<string | null>(null)
  const modelUrlsRef = useRef<Record<string, string>>({})

  const [booting, setBooting] = useState(true)
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY))
  const [user, setUser] = useState<User | null>(null)
  const [authMode, setAuthMode] = useState<AuthMode>('login')
  const [authError, setAuthError] = useState('')
  const [authLoading, setAuthLoading] = useState(false)
  const [authForm, setAuthForm] = useState({
    user_id: '',
    password: '',
    display_name: '',
  })

  const [activeView, setActiveView] = useState<AppView>('create')
  const [prompt, setPrompt] = useState('')
  const [qualityPreset, setQualityPreset] = useState<QualityPreset>('balanced')
  const [status, setStatus] = useState('Ready')
  const [rotationLabel, setRotationLabel] = useState('Auto rotate on')
  const [modelLoaded, setModelLoaded] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [jobs, setJobs] = useState<JobSummary[]>([])
  const [jobsLoading, setJobsLoading] = useState(false)
  const [modelUrls, setModelUrls] = useState<Record<string, string>>({})

  const stats = useMemo(() => {
    const completed = jobs.filter((job) => job.status === 'done').length
    const failed = jobs.filter((job) => job.status === 'failed').length
    return { total: jobs.length, completed, failed }
  }, [jobs])

  const stopPoll = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [])

  const revokeModelPreviews = useCallback(() => {
    Object.values(modelUrlsRef.current).forEach((url) => URL.revokeObjectURL(url))
    modelUrlsRef.current = {}
    setModelUrls({})
  }, [])

  const revokeViewerUrl = useCallback(() => {
    if (viewerObjectUrlRef.current) {
      URL.revokeObjectURL(viewerObjectUrlRef.current)
      viewerObjectUrlRef.current = null
    }
  }, [])

  const clearSession = useCallback(() => {
    stopPoll()
    revokeModelPreviews()
    revokeViewerUrl()
    localStorage.removeItem(TOKEN_KEY)
    setToken(null)
    setUser(null)
    setJobs([])
    setPrompt('')
    setStatus('Ready')
    setModelLoaded(false)
    setActiveView('create')
  }, [revokeModelPreviews, revokeViewerUrl, stopPoll])

  const refreshJobs = useCallback(
    async (activeToken = token) => {
      if (!activeToken) return
      setJobsLoading(true)

      try {
        const nextJobs = await api.jobs(activeToken)
        const nextModelUrls: Record<string, string> = {}

        await Promise.all(
          nextJobs.map(async (job) => {
            if (!job.has_glb) return
            try {
              const blob = await api.glbBlob(job.job_id, activeToken)
              nextModelUrls[job.job_id] = URL.createObjectURL(blob)
            } catch {
              // A job can report a model that disappears during cleanup; omit its preview.
            }
          }),
        )

        revokeModelPreviews()
        modelUrlsRef.current = nextModelUrls
        setModelUrls(nextModelUrls)
        setJobs(nextJobs)
      } catch (error) {
        if (error instanceof api.ApiError && error.status === 401) clearSession()
      } finally {
        setJobsLoading(false)
      }
    },
    [clearSession, revokeModelPreviews, token],
  )

  const loadModelBlob = useCallback(
    async (blob: Blob, successMessage: string) => {
      const objectUrl = URL.createObjectURL(blob)
      const loaded = await viewerRef.current?.loadGLBFromUrl(objectUrl, successMessage)
      if (loaded) {
        revokeViewerUrl()
        viewerObjectUrlRef.current = objectUrl
        setModelLoaded(true)
      } else {
        URL.revokeObjectURL(objectUrl)
      }
      return Boolean(loaded)
    },
    [revokeViewerUrl],
  )

  const loadJobModel = useCallback(
    async (jobId: string, activeToken = token) => {
      if (!activeToken) return false
      setStatus('Loading model')
      try {
        const blob = await api.glbBlob(jobId, activeToken)
        return await loadModelBlob(blob, '3D model loaded')
      } catch (error) {
        setStatus(error instanceof Error ? error.message : 'Model could not load')
        return false
      }
    },
    [loadModelBlob, token],
  )

  const openJobInViewer = async (jobId: string) => {
    setActiveView('create')
    await loadJobModel(jobId)
  }

  const startPolling = useCallback(
    (jobId: string, activeToken: string) => {
      stopPoll()
      pollRef.current = setInterval(async () => {
        try {
          const nextStatus = await api.status(jobId, activeToken)
          setStatus(STATUS_LABELS[nextStatus.status] ?? nextStatus.status)
          await refreshJobs(activeToken)

          if (nextStatus.status === 'done') {
            stopPoll()
            await loadJobModel(jobId, activeToken)
            setGenerating(false)
          } else if (nextStatus.status === 'failed') {
            stopPoll()
            setStatus(`Failed: ${nextStatus.error ?? 'unknown error'}`)
            setGenerating(false)
          }
        } catch (error) {
          if (error instanceof api.ApiError && error.status === 401) {
            stopPoll()
            setGenerating(false)
            clearSession()
          }
        }
      }, 3000)
    },
    [clearSession, loadJobModel, refreshJobs, stopPoll],
  )

  useEffect(() => {
    const savedToken = localStorage.getItem(TOKEN_KEY)
    if (!savedToken) {
      setBooting(false)
      return
    }

    api
      .me(savedToken)
      .then((nextUser) => {
        setToken(savedToken)
        setUser(nextUser)
        return refreshJobs(savedToken)
      })
      .catch(() => {
        clearSession()
      })
      .finally(() => {
        setBooting(false)
      })
  }, [clearSession, refreshJobs])

  useEffect(() => {
    return () => {
      stopPoll()
      revokeModelPreviews()
      revokeViewerUrl()
    }
  }, [revokeModelPreviews, revokeViewerUrl, stopPoll])

  const handleAuthSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setAuthLoading(true)
    setAuthError('')

    try {
      const response =
        authMode === 'signup'
          ? await api.register({
              user_id: authForm.user_id,
              password: authForm.password,
              display_name: authForm.display_name || undefined,
            })
          : await api.login({
              user_id: authForm.user_id,
              password: authForm.password,
            })

      localStorage.setItem(TOKEN_KEY, response.access_token)
      setToken(response.access_token)
      setUser(response.user)
      setAuthForm({ user_id: '', password: '', display_name: '' })
      await refreshJobs(response.access_token)
    } catch (error) {
      setAuthError(error instanceof Error ? error.message : 'Authentication failed')
    } finally {
      setAuthLoading(false)
    }
  }

  const handleLogout = async () => {
    const activeToken = token
    if (activeToken) {
      try {
        await api.logout(activeToken)
      } catch {
        // Local cleanup still matters if the server is unreachable.
      }
    }
    clearSession()
  }

  const handleGenerate = async () => {
    const text = prompt.trim()
    if (!text || !token || generating) return

    stopPoll()
    setGenerating(true)
    setStatus('Sending')

    try {
      const response = await api.generate(text, token, qualityPreset)
      setStatus(`Queued (${QUALITY_LABELS[response.quality_preset]})`)
      await refreshJobs(token)
      startPolling(response.job_id, token)
    } catch (error) {
      setGenerating(false)
      setStatus(error instanceof Error ? error.message : 'Generation failed')
    }
  }

  const handleLoadLatest = async () => {
    if (!token) return
    setStatus('Loading latest model')
    try {
      const blob = await api.latestGlbBlob(token)
      await loadModelBlob(blob, 'Loaded latest model')
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'No model ready')
    }
  }

  const handleDownload = async (job: JobSummary) => {
    if (!token || !job.has_glb) return
    try {
      const blob = await api.glbBlob(job.job_id, token)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `${job.job_id}.glb`
      link.click()
      URL.revokeObjectURL(url)
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'Download failed')
    }
  }

  const handleAdminExport = async () => {
    if (!token) return
    try {
      const blob = await api.adminExportBlob(token)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'prompt-to-3d-export.csv'
      link.click()
      URL.revokeObjectURL(url)
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'Export failed')
    }
  }

  if (booting) {
    return (
      <div className="auth-page">
        <div className="auth-panel auth-loading">
          <span className="loader-dot" />
          <p>Opening studio...</p>
        </div>
      </div>
    )
  }

  if (!token || !user) {
    const isSignup = authMode === 'signup'
    return (
      <div className="auth-page">
        <section className={`auth-panel ${isSignup ? 'signup-panel' : ''}`}>
          <div className="auth-copy">
            <h1>{isSignup ? 'Get Started Now' : 'Welcome back!'}</h1>
            {!isSignup && <p>Enter your Credentials to access your account</p>}
          </div>
          <form className="auth-form" onSubmit={handleAuthSubmit}>
            <label>
              User ID
              <input
                autoComplete="username"
                value={authForm.user_id}
                onChange={(event) => setAuthForm({ ...authForm, user_id: event.target.value })}
                placeholder="Enter your User ID"
              />
            </label>
            {isSignup && (
              <label>
                Display name
                <input
                  value={authForm.display_name}
                  onChange={(event) =>
                    setAuthForm({ ...authForm, display_name: event.target.value })
                  }
                  placeholder="Enter your Display name"
                />
              </label>
            )}
            <label>
              <span className="password-label-row">
                Password
                {!isSignup && (
                  <button className="forgot-link" type="button">
                    forgot password
                  </button>
                )}
              </span>
              <input
                autoComplete={authMode === 'login' ? 'current-password' : 'new-password'}
                type="password"
                value={authForm.password}
                onChange={(event) => setAuthForm({ ...authForm, password: event.target.value })}
                placeholder="8+ characters"
              />
            </label>
            {authError && <p className="form-error">{authError}</p>}
            <button className="auth-submit" disabled={authLoading} type="submit">
              {authLoading ? 'Working...' : isSignup ? 'Create account' : 'Login'}
            </button>
          </form>
          <div className="auth-divider">
            <span />
            <small>Or</small>
            <span />
          </div>
          <p className="auth-switch">
            {isSignup ? 'Have an account?' : "Don’t have an account?"}
            <button
              onClick={() => setAuthMode(isSignup ? 'login' : 'signup')}
              type="button"
            >
              {isSignup ? 'Sign In' : 'Sign Up'}
            </button>
          </p>
        </section>
        <aside className="auth-visual" aria-hidden="true" />
      </div>
    )
  }

  return (
    <div className="studio-root">
      <header className="studio-nav glass-card">
        <div className="brand-lockup compact">
          <div className="brand-mark">P3</div>
          <div>
            <p className="eyebrow">Frosted Studio</p>
            <strong>Prompt to 3D</strong>
          </div>
        </div>

        <nav className="view-tabs">
          {(['create', 'models', 'profile'] as AppView[]).map((view) => (
            <button
              className={activeView === view ? 'active' : ''}
              key={view}
              onClick={() => setActiveView(view)}
              type="button"
            >
              {view === 'create' ? 'Create' : view === 'models' ? 'My Models' : 'Profile'}
            </button>
          ))}
        </nav>

        <button className="profile-pill" onClick={() => setActiveView('profile')} type="button">
          <span>{user.display_name.slice(0, 1).toUpperCase()}</span>
          {user.display_name}
        </button>
      </header>

      {activeView === 'create' && (
        <main className="studio-grid">
          <section className="glass-card viewer-card">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">3D viewport</p>
                <h2>{modelLoaded ? 'Interactive preview' : 'No model loaded'}</h2>
              </div>
              <span className="status-chip">{rotationLabel}</span>
            </div>
            <div className="viewer-shell">
              {!modelLoaded && (
                <div className="empty-viewer">
                  <span />
                  <p>Generate or load a model to inspect it here.</p>
                </div>
              )}
              <ThreeViewer
                ref={viewerRef}
                onStatusChange={(message) => setStatus(message)}
                onRotationChange={(message) => setRotationLabel(message)}
                onModelLoaded={() => setModelLoaded(true)}
              />
            </div>
            <div className="viewer-footer">
              <span>{status}</span>
              <button onClick={handleLoadLatest} type="button">
                Load latest
              </button>
            </div>
          </section>

          <aside className="glass-card composer-card">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Scene prompt</p>
                <h2>Describe the model</h2>
              </div>
              <span className="status-chip">{generating ? 'Busy' : 'Ready'}</span>
            </div>
            <textarea
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              onKeyDown={(event) => {
                if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') handleGenerate()
              }}
              placeholder="A translucent emerald glass humanoid figure, soft studio lighting, centered product render..."
            />
            <div className="quality-picker" aria-label="Generation quality">
              {(['fast', 'balanced', 'quality'] as QualityPreset[]).map((preset) => (
                <button
                  className={qualityPreset === preset ? 'active' : ''}
                  key={preset}
                  onClick={() => setQualityPreset(preset)}
                  type="button"
                >
                  {QUALITY_LABELS[preset]}
                </button>
              ))}
            </div>
            <div className="composer-actions">
              <button
                className="primary-action"
                disabled={generating || !prompt.trim()}
                onClick={handleGenerate}
                type="button"
              >
                {generating ? 'Generating...' : 'Generate 3D'}
              </button>
              <button className="secondary-action" onClick={() => refreshJobs()} type="button">
                Refresh history
              </button>
            </div>
            <div className="mini-history">
              <p className="eyebrow">Recent models</p>
              {jobs.slice(0, 3).map((job) => (
                <button key={job.job_id} onClick={() => setActiveView('models')} type="button">
                  <span>{STATUS_LABELS[job.status]}</span>
                  {job.prompt}
                </button>
              ))}
              {!jobs.length && <p className="muted">Your generated models will appear here.</p>}
            </div>
          </aside>
        </main>
      )}

      {activeView === 'models' && (
        <main className="glass-card models-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Private gallery</p>
              <h2>My generated 3D models</h2>
            </div>
            <button className="secondary-action" onClick={() => refreshJobs()} type="button">
              {jobsLoading ? 'Refreshing...' : 'Refresh'}
            </button>
          </div>

          <div className="model-grid">
            {jobs.map((job) => (
              <article className="model-card" key={job.job_id}>
                <div className="model-thumb">
                  {modelUrls[job.job_id] ? (
                    <ModelPreview url={modelUrls[job.job_id]} />
                  ) : (
                    <span>{job.status === 'done' ? 'Model ready' : STATUS_LABELS[job.status]}</span>
                  )}
                </div>
                <div className="model-card-body">
                  <div className="model-card-top">
                    <span className={`status-chip status-${job.status}`}>
                      {STATUS_LABELS[job.status]}
                    </span>
                    <span className="status-chip">{QUALITY_LABELS[job.quality_preset]}</span>
                    <time>{new Date(job.created_at).toLocaleString()}</time>
                  </div>
                  <p>{job.prompt}</p>
                  {job.error && <small>{job.error}</small>}
                  <div className="model-actions">
                    <button
                      disabled={!job.has_glb}
                      onClick={() => openJobInViewer(job.job_id)}
                      type="button"
                    >
                      View in 3D
                    </button>
                    <button
                      disabled={!job.has_glb}
                      onClick={() => handleDownload(job)}
                      type="button"
                    >
                      Download
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>

          {!jobs.length && <p className="muted empty-list">No models yet. Create your first one.</p>}
        </main>
      )}

      {activeView === 'profile' && (
        <main className="profile-grid">
          <section className="glass-card profile-card">
            <div className="profile-avatar">{user.display_name.slice(0, 1).toUpperCase()}</div>
            <p className="eyebrow">Creator profile</p>
            <h2>{user.display_name}</h2>
            <p className="muted">@{user.user_id}</p>
            {user.user_id === 'admin' && (
              <button className="secondary-action" onClick={handleAdminExport} type="button">
                Export data sheet
              </button>
            )}
            <button className="secondary-action" onClick={handleLogout} type="button">
              Log out
            </button>
          </section>

          <section className="glass-card stats-card">
            <div>
              <span>{stats.total}</span>
              <p>Total generations</p>
            </div>
            <div>
              <span>{stats.completed}</span>
              <p>Completed models</p>
            </div>
            <div>
              <span>{stats.failed}</span>
              <p>Failed jobs</p>
            </div>
          </section>
        </main>
      )}
    </div>
  )
}
