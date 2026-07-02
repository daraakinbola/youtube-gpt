import type { VideoResult } from '../types'

export function SummaryCard({ result }: { result: VideoResult }) {
  return (
    <section className="rounded-xl border border-edge bg-panel p-5">
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wider text-neutral-400">
        Summary
      </h2>
      <p className="text-sm leading-relaxed">{result.summary}</p>
      {result.custom_prompt && (
        <p className="mt-3 text-xs text-neutral-500">
          Watched for: <span className="italic">"{result.custom_prompt}"</span>
        </p>
      )}
      {result.topics.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {result.topics.map((topic) => (
            <span
              key={topic}
              className="rounded-full border border-edge bg-surface px-3 py-1 text-xs text-neutral-300"
            >
              {topic}
            </span>
          ))}
        </div>
      )}
    </section>
  )
}
