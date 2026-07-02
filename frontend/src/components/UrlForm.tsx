import { useState } from 'react'

interface Props {
  onSubmit: (url: string, customPrompt: string) => void
  busy: boolean
}

export function UrlForm({ onSubmit, busy }: Props) {
  const [url, setUrl] = useState('')
  const [customPrompt, setCustomPrompt] = useState('')

  const valid = /(?:youtube\.com\/(?:watch\?v=|shorts\/|embed\/)|youtu\.be\/)[A-Za-z0-9_-]{11}/.test(url)

  return (
    <form
      className="flex flex-col gap-3"
      onSubmit={(e) => {
        e.preventDefault()
        if (valid && !busy) onSubmit(url.trim(), customPrompt.trim())
      }}
    >
      <div className="flex gap-2">
        <input
          type="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="Paste a YouTube URL…"
          className="flex-1 rounded-lg border border-edge bg-panel px-4 py-3 text-sm outline-none placeholder:text-neutral-500 focus:border-accent"
        />
        <button
          type="submit"
          disabled={!valid || busy}
          className="rounded-lg bg-accent px-6 py-3 text-sm font-semibold text-white transition hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {busy ? 'Analyzing…' : 'Analyze'}
        </button>
      </div>
      <input
        type="text"
        value={customPrompt}
        onChange={(e) => setCustomPrompt(e.target.value)}
        maxLength={500}
        placeholder='Optional: what should the AI watch for? e.g. "focus on the slides", "note audience reactions", "track tempo changes"'
        className="rounded-lg border border-edge bg-panel px-4 py-2.5 text-sm outline-none placeholder:text-neutral-500 focus:border-accent"
      />
      {url && !valid && (
        <p className="text-xs text-red-400">That doesn't look like a YouTube URL.</p>
      )}
    </form>
  )
}
