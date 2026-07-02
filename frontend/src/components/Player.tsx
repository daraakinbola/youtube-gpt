import { forwardRef, useImperativeHandle, useRef } from 'react'

export interface PlayerHandle {
  seekTo: (seconds: number) => void
}

interface Props {
  youtubeId: string
  onTimeUpdate?: (seconds: number) => void
}

/** YouTube embed controlled via the IFrame postMessage API — no SDK script needed
 * for the seek/play commands this app uses. */
export const Player = forwardRef<PlayerHandle, Props>(function Player(
  { youtubeId },
  ref,
) {
  const iframeRef = useRef<HTMLIFrameElement>(null)

  useImperativeHandle(ref, () => ({
    seekTo(seconds: number) {
      const target = iframeRef.current?.contentWindow
      if (!target) return
      const command = (func: string, args: unknown[] = []) =>
        target.postMessage(JSON.stringify({ event: 'command', func, args }), '*')
      command('seekTo', [seconds, true])
      command('playVideo')
    },
  }))

  return (
    <div className="overflow-hidden rounded-xl border border-edge">
      <iframe
        ref={iframeRef}
        src={`https://www.youtube.com/embed/${youtubeId}?enablejsapi=1`}
        title="YouTube player"
        className="aspect-video w-full"
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
        allowFullScreen
      />
    </div>
  )
})
