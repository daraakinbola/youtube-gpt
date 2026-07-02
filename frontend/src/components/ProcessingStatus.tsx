import type { JobStatus } from '../types'

const STAGE_LABELS: Record<string, string> = {
  queued: 'Queued',
  downloading: 'Downloading video',
  transcribing: 'Transcribing audio (Whisper)',
  detecting_scenes: 'Detecting scene changes',
  analyzing_frames: 'Analyzing frames (GPT-4o Vision)',
  holistic_pass: 'Holistic video pass (Gemini)',
  summarizing: 'Generating summary and key moments',
  extracting_clips: 'Extracting screenshots and clips',
  indexing: 'Building semantic index',
}

export function ProcessingStatus({ status }: { status: JobStatus }) {
  const label = STAGE_LABELS[status.status] ?? status.status
  return (
    <div className="mx-auto mt-16 flex max-w-md flex-col items-center gap-4 text-center">
      <div className="h-10 w-10 animate-spin rounded-full border-2 border-edge border-t-accent" />
      <div>
        <p className="font-medium">{label}</p>
        {status.detail && <p className="mt-1 text-sm text-neutral-400">{status.detail}</p>}
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-panel">
        <div
          className="h-full rounded-full bg-accent transition-all duration-700"
          style={{ width: `${Math.max(status.progress * 100, 3)}%` }}
        />
      </div>
      <p className="text-xs text-neutral-500">
        Processing can take a few minutes depending on video length.
      </p>
    </div>
  )
}
