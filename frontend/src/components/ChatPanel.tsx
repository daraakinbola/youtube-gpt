import { useRef, useState } from 'react'
import { askVideo, mediaUrl } from '../api'
import { formatTimestamp } from '../format'
import type { ChatMessage } from '../types'

interface Props {
  videoId: string
  onSeek: (timestamp: number) => void
}

export function ChatPanel({ videoId, onSeek }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [question, setQuestion] = useState('')
  const [pending, setPending] = useState(false)
  const scrollRef = useRef<HTMLDivElement>(null)

  const send = async () => {
    const q = question.trim()
    if (!q || pending) return
    setQuestion('')
    setMessages((prev) => [...prev, { role: 'user', text: q }])
    setPending(true)
    try {
      const response = await askVideo(videoId, q)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: response.answer,
          grounding: response.grounding,
          citations: response.citations,
        },
      ])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: err instanceof Error ? err.message : 'Something went wrong.' },
      ])
    } finally {
      setPending(false)
      setTimeout(() => scrollRef.current?.scrollTo({ top: 99999, behavior: 'smooth' }), 50)
    }
  }

  return (
    <section className="flex h-full flex-col rounded-xl border border-edge bg-panel">
      <div className="border-b border-edge px-5 py-3">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400">
          Ask the video
        </h2>
      </div>
      <div ref={scrollRef} className="flex-1 space-y-4 overflow-y-auto p-4">
        {messages.length === 0 && (
          <p className="text-sm text-neutral-500">
            Ask anything about what was said or shown — answers cite timestamps and
            screenshots from the video.
          </p>
        )}
        {messages.map((message, i) => (
          <div key={i} className={message.role === 'user' ? 'text-right' : ''}>
            <div
              className={`inline-block max-w-[90%] rounded-xl px-4 py-2.5 text-sm leading-relaxed ${
                message.role === 'user'
                  ? 'bg-accent/15 text-neutral-100'
                  : 'bg-surface text-neutral-200'
              }`}
            >
              {message.text}
              {message.grounding && message.grounding !== 'none' && (
                <span className="mt-1.5 block text-[10px] uppercase tracking-wide text-neutral-500">
                  grounded in {message.grounding}
                </span>
              )}
            </div>
            {message.citations && message.citations.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-2">
                {message.citations.map((citation, j) => (
                  <button
                    key={j}
                    onClick={() => onSeek(citation.timestamp)}
                    className="flex items-center gap-2 rounded-lg border border-edge bg-surface px-2.5 py-1.5 text-left text-xs text-neutral-300 transition hover:border-accent"
                    title={citation.text}
                  >
                    {citation.screenshot_url && (
                      <img
                        src={mediaUrl(citation.screenshot_url)}
                        alt=""
                        className="h-8 w-14 rounded object-cover"
                      />
                    )}
                    <span className="font-mono text-accent">
                      {formatTimestamp(citation.timestamp)}
                    </span>
                    <span className="text-neutral-500">{citation.kind}</span>
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
        {pending && <p className="animate-pulse text-sm text-neutral-500">Thinking…</p>}
      </div>
      <div className="flex gap-2 border-t border-edge p-3">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && send()}
          placeholder="Where did they explain the architecture?"
          className="flex-1 rounded-lg border border-edge bg-surface px-3 py-2 text-sm outline-none placeholder:text-neutral-600 focus:border-accent"
        />
        <button
          onClick={send}
          disabled={pending || !question.trim()}
          className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-500 disabled:opacity-40"
        >
          Ask
        </button>
      </div>
    </section>
  )
}
