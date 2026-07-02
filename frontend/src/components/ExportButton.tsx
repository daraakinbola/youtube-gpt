import { formatTimestamp } from '../format'
import type { VideoResult } from '../types'

/** Export summary + key moments as a structured markdown file (PRD 5.4). */
export function ExportButton({ result }: { result: VideoResult }) {
  const download = () => {
    const lines = [
      `# ${result.title}`,
      '',
      `> ${result.url}`,
      '',
      '## Summary',
      '',
      result.summary,
      '',
    ]
    if (result.topics.length) {
      lines.push(`**Topics:** ${result.topics.join(', ')}`, '')
    }
    lines.push('## Key moments', '')
    for (const moment of result.key_moments) {
      lines.push(
        `### [${formatTimestamp(moment.timestamp)}] ${moment.title}`,
        '',
        `${moment.description} _(grounded in: ${moment.grounding})_`,
        '',
      )
    }
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${result.title.replace(/[^\w\s-]/g, '').slice(0, 60)}-notes.md`
    a.click()
    URL.revokeObjectURL(a.href)
  }

  return (
    <button
      onClick={download}
      className="rounded-md border border-edge px-3 py-1.5 text-xs text-neutral-300 transition hover:border-neutral-500"
    >
      ⬇ Export notes
    </button>
  )
}
