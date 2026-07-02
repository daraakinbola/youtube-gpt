import { useCallback, useEffect, useRef, useState } from 'react'
import { analyzeVideo, getResult, getStatus } from './api'
import { ChatPanel } from './components/ChatPanel'
import { ExportButton } from './components/ExportButton'
import { KeyMoments } from './components/KeyMoments'
import { Player, type PlayerHandle } from './components/Player'
import { ProcessingStatus } from './components/ProcessingStatus'
import { SummaryCard } from './components/SummaryCard'
import { TranscriptViewer } from './components/TranscriptViewer'
import { UrlForm } from './components/UrlForm'
import type { JobStatus, VideoResult } from './types'

type Phase =
  | { name: 'idle' }
  | { name: 'processing'; status: JobStatus }
  | { name: 'done'; result: VideoResult }
  | { name: 'error'; message: string }

const POLL_MS = 2500

export default function App() {
  const [phase, setPhase] = useState<Phase>({ name: 'idle' })
  const [currentTime, setCurrentTime] = useState(0)
  const playerRef = useRef<PlayerHandle>(null)
  const pollRef = useRef<number | null>(null)

  const stopPolling = () => {
    if (pollRef.current !== null) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }
  useEffect(() => stopPolling, [])

  const finish = useCallback(async (videoId: string) => {
    stopPolling()
    try {
      const result = await getResult(videoId)
      setPhase({ name: 'done', result })
    } catch (err) {
      setPhase({ name: 'error', message: err instanceof Error ? err.message : 'Failed to load result' })
    }
  }, [])

  const startPolling = useCallback(
    (videoId: string) => {
      stopPolling()
      pollRef.current = window.setInterval(async () => {
        try {
          const status = await getStatus(videoId)
          if (status.status === 'complete') {
            await finish(videoId)
          } else if (status.status === 'error') {
            stopPolling()
            setPhase({ name: 'error', message: status.detail || 'Processing failed' })
          } else {
            setPhase({ name: 'processing', status })
          }
        } catch {
          // transient network error — keep polling
        }
      }, POLL_MS)
    },
    [finish],
  )

  const submit = useCallback(
    async (url: string, customPrompt: string) => {
      setPhase({ name: 'processing', status: { video_id: '', status: 'queued', detail: '', progress: 0 } })
      try {
        const job = await analyzeVideo(url, customPrompt)
        if (job.status === 'complete') {
          await finish(job.video_id)
        } else {
          setPhase({ name: 'processing', status: job })
          startPolling(job.video_id)
        }
      } catch (err) {
        setPhase({ name: 'error', message: err instanceof Error ? err.message : 'Request failed' })
      }
    },
    [finish, startPolling],
  )

  const seek = useCallback((timestamp: number) => {
    playerRef.current?.seekTo(timestamp)
    setCurrentTime(timestamp)
  }, [])

  const busy = phase.name === 'processing'

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <header className="mb-8">
        <button
          className="text-left"
          onClick={() => {
            stopPolling()
            setPhase({ name: 'idle' })
          }}
        >
          <h1 className="text-2xl font-bold tracking-tight">
            YouTube<span className="text-accent">GPT</span>
          </h1>
        </button>
        <p className="mt-1 text-sm text-neutral-400">
          AI that watches and listens — summaries, key moments, and Q&A grounded in what
          was said <em>and</em> what was shown.
        </p>
      </header>

      {phase.name !== 'done' && <UrlForm onSubmit={submit} busy={busy} />}

      {phase.name === 'processing' && <ProcessingStatus status={phase.status} />}

      {phase.name === 'error' && (
        <div className="mt-6 rounded-xl border border-red-900 bg-red-950/40 p-4 text-sm text-red-300">
          {phase.message}
        </div>
      )}

      {phase.name === 'done' && (
        <main className="space-y-6">
          <div className="flex items-start justify-between gap-4">
            <h2 className="text-lg font-semibold">{phase.result.title}</h2>
            <div className="flex shrink-0 gap-2">
              <ExportButton result={phase.result} />
              <button
                onClick={() => setPhase({ name: 'idle' })}
                className="rounded-md border border-edge px-3 py-1.5 text-xs text-neutral-300 transition hover:border-neutral-500"
              >
                Analyze another
              </button>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-5">
            <div className="space-y-6 lg:col-span-3">
              <Player ref={playerRef} youtubeId={phase.result.youtube_id} />
              <SummaryCard result={phase.result} />
              <KeyMoments moments={phase.result.key_moments} onSeek={seek} />
            </div>
            <div className="space-y-6 lg:col-span-2">
              <TranscriptViewer
                transcript={phase.result.transcript}
                currentTime={currentTime}
                onSeek={seek}
              />
              <div className="h-[26rem]">
                <ChatPanel videoId={phase.result.video_id} onSeek={seek} />
              </div>
            </div>
          </div>
        </main>
      )}
    </div>
  )
}
