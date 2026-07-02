import { useState } from 'react'
import { mediaUrl } from '../api'
import { formatTimestamp } from '../format'
import type { KeyMoment } from '../types'

interface Props {
  moments: KeyMoment[]
  onSeek: (timestamp: number) => void
}

const GROUNDING_BADGE: Record<KeyMoment['grounding'], { label: string; cls: string }> = {
  speech: { label: 'said', cls: 'bg-sky-950 text-sky-300 border-sky-800' },
  visual: { label: 'shown', cls: 'bg-amber-950 text-amber-300 border-amber-800' },
  both: { label: 'said + shown', cls: 'bg-emerald-950 text-emerald-300 border-emerald-800' },
}

export function KeyMoments({ moments, onSeek }: Props) {
  const [playing, setPlaying] = useState<number | null>(null)

  if (moments.length === 0) return null

  return (
    <section>
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-neutral-400">
        Key moments
      </h2>
      <div className="grid gap-4 sm:grid-cols-2">
        {moments.map((moment, i) => {
          const badge = GROUNDING_BADGE[moment.grounding]
          return (
            <article
              key={i}
              className="overflow-hidden rounded-xl border border-edge bg-panel transition hover:border-neutral-600"
            >
              {playing === i && moment.clip_url ? (
                <video
                  src={mediaUrl(moment.clip_url)}
                  controls
                  autoPlay
                  className="aspect-video w-full bg-black"
                  onEnded={() => setPlaying(null)}
                />
              ) : moment.screenshot_url ? (
                <button
                  className="group relative block w-full"
                  onClick={() => (moment.clip_url ? setPlaying(i) : onSeek(moment.timestamp))}
                  title={moment.clip_url ? 'Play clip' : 'Jump to moment'}
                >
                  <img
                    src={mediaUrl(moment.screenshot_url)}
                    alt={moment.title}
                    className="aspect-video w-full object-cover"
                    loading="lazy"
                  />
                  {moment.clip_url && (
                    <span className="absolute inset-0 flex items-center justify-center bg-black/30 opacity-0 transition group-hover:opacity-100">
                      <span className="rounded-full bg-accent/90 px-4 py-2 text-xs font-semibold text-white">
                        ▶ Play clip
                      </span>
                    </span>
                  )}
                </button>
              ) : null}
              <div className="p-4">
                <div className="flex items-center justify-between gap-2">
                  <button
                    onClick={() => onSeek(moment.timestamp)}
                    className="font-mono text-xs text-accent hover:underline"
                  >
                    {formatTimestamp(moment.timestamp)}
                  </button>
                  <span className={`rounded-full border px-2 py-0.5 text-[10px] ${badge.cls}`}>
                    {badge.label}
                  </span>
                </div>
                <h3 className="mt-1.5 text-sm font-semibold">{moment.title}</h3>
                <p className="mt-1 text-xs leading-relaxed text-neutral-400">
                  {moment.description}
                </p>
              </div>
            </article>
          )
        })}
      </div>
    </section>
  )
}
