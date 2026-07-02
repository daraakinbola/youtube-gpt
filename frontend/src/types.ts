export interface TranscriptSegment {
  start: number
  end: number
  text: string
}

export type Grounding = 'speech' | 'visual' | 'both'

export interface KeyMoment {
  timestamp: number
  title: string
  description: string
  grounding: Grounding
  screenshot_url: string | null
  clip_url: string | null
}

export interface FrameAnalysis {
  timestamp: number
  source: 'scene_change' | 'fixed_interval' | 'audio_event'
  significant: boolean
  description: string
  reason: string
  screenshot_url: string | null
}

export interface VideoResult {
  video_id: string
  youtube_id: string
  url: string
  title: string
  duration: number
  custom_prompt: string | null
  summary: string
  topics: string[]
  key_moments: KeyMoment[]
  transcript: TranscriptSegment[]
  frames: FrameAnalysis[]
  gemini_overview: string
}

export type JobStatusName =
  | 'queued'
  | 'downloading'
  | 'transcribing'
  | 'detecting_scenes'
  | 'analyzing_frames'
  | 'extracting_clips'
  | 'holistic_pass'
  | 'summarizing'
  | 'indexing'
  | 'complete'
  | 'error'

export interface JobStatus {
  video_id: string
  status: JobStatusName
  detail: string
  progress: number
}

export interface Citation {
  timestamp: number
  kind: 'transcript' | 'visual'
  text: string
  screenshot_url: string | null
}

export interface ChatResponse {
  answer: string
  grounding: 'speech' | 'visuals' | 'both' | 'none'
  citations: Citation[]
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  text: string
  grounding?: ChatResponse['grounding']
  citations?: Citation[]
}
