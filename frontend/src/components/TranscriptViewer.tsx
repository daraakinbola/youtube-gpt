import { useState } from 'react'
import { formatTimestamp } from '../format'
import type { TranscriptSegment } from '../types'

interface Props {
  transcript: TranscriptSegment[]
  currentTime: number
  onSeek: (timestamp: number) => void
}

export function TranscriptViewer({ transcript, currentTime, onSeek }: Props) {
  const [copied, setCopied] = useState(false)

  if (transcript.length === 0) {
    return (
      <p className="rounded-xl border border-edge bg-panel p-5 text-sm text-neutral-400">
        No speech detected in this video — analysis is based on visual and audio-energy
        signals instead.
      </p>
    )
  }

  const copyMarkdown = async () => {
    const md = transcript
      .map((s) => `**[${formatTimestamp(s.start)}]** ${s.text}`)
      .join('\n\n')
    await navigator.clipboard.writeText(md)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <section className="rounded-xl border border-edge bg-panel">
      <div className="flex items-center justify-between border-b border-edge px-5 py-3">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400">
          Transcript
        </h2>
        <button
          onClick={copyMarkdown}
          className="rounded-md border border-edge px-3 py-1 text-xs text-neutral-300 transition hover:border-neutral-500"
        >
          {copied ? 'Copied ✓' : 'Copy as markdown'}
        </button>
      </div>
      <div className="max-h-[28rem] overflow-y-auto p-3">
        {transcript.map((segment, i) => {
          const active = currentTime >= segment.start && currentTime < segment.end
          return (
            <button
              key={i}
              onClick={() => onSeek(segment.start)}
              className={`flex w-full gap-3 rounded-lg px-2 py-1.5 text-left text-sm transition hover:bg-surface ${
                active ? 'bg-surface' : ''
              }`}
            >
              <span className="shrink-0 font-mono text-xs leading-6 text-accent">
                {formatTimestamp(segment.start)}
              </span>
              <span className={`leading-6 ${active ? 'text-white' : 'text-neutral-300'}`}>
                {segment.text}
              </span>
            </button>
          )
        })}
      </div>
    </section>
  )
}
