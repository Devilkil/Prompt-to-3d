import { useRef, useState, useCallback, useEffect } from 'react'
import ThreeViewer from '@/components/Viewer/ThreeViewer'
import { GENERATE_URL, JOB_STATUS_URL, GLB_BY_ID_URL } from '@/constant'
import type { ViewerHandle, GenerateResponse, JobStatusResponse } from '@/types'

export default function App() {
  const viewerRef = useRef<ViewerHandle>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const currentJobRef = useRef<string | null>(null)

  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const startTimeRef = useRef<number>(0)

  const [prompt, setPrompt] = useState('')
  const [status, setStatus] = useState('ready')
  const [elapsed, setElapsed] = useState(0)
  const [rotationLabel, setRotationLabel] = useState('rotate — on')
  const [modelLoaded, setModelLoaded] = useState(false)
  const [generating, setGenerating] = useState(false)

  useEffect(() => {
    return () => { if (timerRef.current) clearInterval(timerRef.current) }
  }, [])

  const startTimer = () => {
    setElapsed(0)
    startTimeRef.current = Date.now()
    if (timerRef.current) clearInterval(timerRef.current)
    timerRef.current = setInterval(() => {
      setElapsed(Math.floor((Date.now() - startTimeRef.current) / 1000))
    }, 1000)
  }

  const stopTimer = () => {
    if (timerRef.current) { clearInterval(timerRef.current); timerRef.current = null }
  }

  const stopPoll = () => {
    if (pollRef.current) { clearInterval(pollRef.current); pollRef.current = null }
  }

  const handleGenerate = useCallback(async () => {
    const text = prompt.trim()
    if (!text || generating) return
    stopPoll()
    setGenerating(true)
    setModelLoaded(false)
    setStatus('sending…')
    startTimer()
    try {
      const res = await fetch(GENERATE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: text }),
      })
      if (res.status === 409) { setStatus('busy — try again shortly'); stopTimer(); setGenerating(false); return }
      const data: GenerateResponse = await res.json()
      if (!data.job_id) { setStatus('failed'); setGenerating(false); return }
      currentJobRef.current = data.job_id
      setStatus('queued…')

      const LABELS: Record<string, string> = {
        queued:       'queued…',
        sdxl_running: 'generating image…',
        multiview:    'synthesising 3D views…',
        converting:   'converting to 3D…',
        done:         'loading model…',
        failed:       'failed',
      }

      pollRef.current = setInterval(async () => {
        try {
          const r = await fetch(`${JOB_STATUS_URL}/${currentJobRef.current}`)
          if (!r.ok) return
          const s: JobStatusResponse = await r.json()
          setStatus(LABELS[s.status] ?? s.status)

          if (s.status === 'done') {
            stopPoll()
            stopTimer()
            await viewerRef.current?.loadGLBByJob(currentJobRef.current!)
            setGenerating(false)
          } else if (s.status === 'failed') {
            stopPoll()
            stopTimer()
            setStatus(`failed: ${s.error ?? 'unknown error'}`)
            setGenerating(false)
          }
        } catch { /* network blip */ }
      }, 3000)
    } catch {
      setStatus('unreachable')
      setGenerating(false)
    }
  }, [prompt, generating])

  const handleReload = useCallback(() => {
    if (currentJobRef.current) {
      viewerRef.current?.loadGLBByJob(currentJobRef.current)
    } else {
      viewerRef.current?.loadLatestGLB()
    }
  }, [])

  const handleDownload = useCallback(() => {
    if (!currentJobRef.current) return
    const url = `${GLB_BY_ID_URL}/${currentJobRef.current}.glb`
    const a = document.createElement('a')
    a.href = url
    a.download = `${currentJobRef.current}.glb`
    a.click()
  }, [])

  return (
    <div className="min-h-screen lg:h-screen lg:overflow-hidden flex flex-col">

      {/* Header */}
      <header
        className="flex-none flex items-center justify-between px-5 py-3 sm:px-8 sm:py-4"
        style={{ borderBottom: '1px solid var(--border)' }}
      >
        <span className="text-xs tracking-[0.18em] uppercase" style={{ color: 'var(--ink-2)' }}>
          Prompt → 3D
        </span>
        <span className="text-xs tracking-[0.14em] uppercase" style={{ color: 'var(--ink-3)' }}>
          AI 3D Generator
        </span>
      </header>

      {/* Main grid */}
      <main className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-[1fr_400px] xl:grid-cols-[1fr_440px]">

        {/* Left: viewer */}
        <div className="flex flex-col min-h-0 border-b border-[var(--border)] lg:border-b-0 lg:border-r lg:border-[var(--border)]">
          <div className="flex-none px-5 py-5 sm:px-8 sm:py-6" style={{ borderBottom: '1px solid var(--border)' }}>
            <h1
              className="m-0 font-normal tracking-[-0.03em] leading-[1.05]"
              style={{ fontSize: 'clamp(22px, 3vw, 44px)', color: 'var(--ink)' }}
            >
              Turn text into an interactive 3D model
            </h1>
          </div>

          <div
            className="relative flex-1 min-h-0"
            style={{ background: 'var(--viewer-bg)', minHeight: 'var(--panel-height)' }}
          >
            {/* Top bar */}
            <div
              className="absolute top-0 left-0 right-0 z-10 flex justify-between items-center px-4 py-2.5 sm:px-5 pointer-events-none"
              style={{ borderBottom: '1px solid var(--border)', background: 'var(--surface)' }}
            >
              <Label>3D Viewport</Label>
              <Label>{rotationLabel}</Label>
            </div>

            {/* Empty state */}
            {!modelLoaded && (
              <div className="absolute inset-0 flex items-center justify-center pointer-events-none" style={{ paddingTop: 40 }}>
                <p className="text-center text-[10px] tracking-[0.14em] uppercase leading-[2.4]" style={{ color: 'var(--ink-3)' }}>
                  No model loaded
                  <br />
                  Drag to orbit · Scroll to zoom
                </p>
              </div>
            )}

            <ThreeViewer
              ref={viewerRef}
              onStatusChange={(s) => setStatus(s)}
              onRotationChange={(s) => setRotationLabel(s)}
              onModelLoaded={() => setModelLoaded(true)}
            />

            {/* Bottom bar */}
            <div
              className="absolute bottom-0 left-0 right-0 flex justify-between items-center px-4 py-2 sm:px-5 pointer-events-none"
              style={{ borderTop: '1px solid var(--border)', background: 'var(--surface)' }}
            >
              <Label>SDXL → Hunyuan3D-2 · GLB</Label>
              <Label>{status}</Label>
            </div>
          </div>
        </div>

        {/* Right: prompt panel */}
        <div className="flex flex-col min-h-0 lg:overflow-y-auto" style={{ background: 'var(--surface)' }}>

          <div className="flex-none px-5 py-3 sm:px-6 sm:py-4" style={{ borderBottom: '1px solid var(--border)' }}>
            <Label>Prompt</Label>
          </div>

          <div className="flex-none px-5 pt-4 pb-3 sm:px-6 sm:pt-5 sm:pb-4" style={{ borderBottom: '1px solid var(--border)' }}>
            <p className="m-0 text-[13px] leading-[1.7]" style={{ color: 'var(--ink-2)' }}>
              Describe form, material, and style. Be specific for better output.
            </p>
          </div>

          <div className="flex-1 flex flex-col min-h-0">
            <textarea
              className="flex-1 w-full resize-none border-none outline-none text-[13px] leading-[1.8] px-5 py-4 sm:px-6 sm:py-5 bg-transparent min-h-[160px] lg:min-h-0"
              style={{ color: 'var(--ink)', fontFamily: 'inherit', borderBottom: '1px solid var(--border)' }}
              placeholder={'e.g. low poly dinosaur, stylized game asset,\ngray matte surface, compact body'}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={(e) => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') handleGenerate() }}
            />
          </div>

          {/* Status row */}
          <div
            className="flex-none px-5 py-2.5 sm:px-6 sm:py-3 flex justify-between items-center"
            style={{ borderBottom: '1px solid var(--border)' }}
          >
            <Label style={{ color: 'var(--ink-3)' }}>{generating ? status : 'ready'}</Label>
            <Label style={{ color: 'var(--ink-3)' }}>
              {generating ? formatElapsed(elapsed) : '⌘ + enter'}
            </Label>
          </div>

          {/* Action buttons */}
          <div className="flex-none grid grid-cols-3" style={{ borderBottom: '1px solid var(--border)' }}>
            <button
              onClick={handleGenerate}
              disabled={generating || !prompt.trim()}
              className="col-span-1 h-11 sm:h-12 text-[10px] tracking-[0.14em] uppercase transition-opacity disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
              style={{ background: 'var(--btn-fill)', color: 'var(--btn-text)', border: 'none', borderRight: '1px solid var(--border)', fontFamily: 'inherit' }}
            >
              {generating ? 'Generating…' : 'Generate'}
            </button>

            <button
              onClick={handleReload}
              disabled={generating}
              className="col-span-1 h-11 sm:h-12 text-[10px] tracking-[0.14em] uppercase transition-opacity disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
              style={{ background: 'transparent', color: 'var(--ink)', border: 'none', borderRight: '1px solid var(--border)', fontFamily: 'inherit' }}
            >
              Reload
            </button>

            <button
              onClick={handleDownload}
              disabled={!modelLoaded}
              className="col-span-1 h-11 sm:h-12 text-[10px] tracking-[0.14em] uppercase transition-opacity disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
              style={{ background: 'transparent', color: 'var(--ink)', border: 'none', fontFamily: 'inherit' }}
            >
              Download
            </button>
          </div>

          {/* Footer */}
          <div className="flex-none px-5 py-4 sm:px-6 mt-auto">
            <p className="m-0 text-[11px] leading-[1.8]" style={{ color: 'var(--ink-3)' }}>
              Models generated via cloud GPU.
              <br />
              GLB format · Three.js viewer · Textured PBR
            </p>
          </div>
        </div>
      </main>
    </div>
  )
}

function formatElapsed(s: number) {
  const m = Math.floor(s / 60)
  const sec = s % 60
  return m > 0 ? `${m}m ${sec}s` : `${sec}s`
}

function Label({ children, style }: { children: React.ReactNode; style?: React.CSSProperties }) {
  return (
    <span className="text-[10px] tracking-[0.16em] uppercase" style={{ color: 'var(--ink-2)', ...style }}>
      {children}
    </span>
  )
}
