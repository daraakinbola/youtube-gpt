import type { ChatResponse, JobStatus, VideoResult } from './types'

const BASE = import.meta.env.VITE_API_URL ?? ''

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(body?.detail ?? `Request failed (${response.status})`)
  }
  return response.json()
}

export function analyzeVideo(url: string, customPrompt: string): Promise<JobStatus> {
  return request('/api/videos', {
    method: 'POST',
    body: JSON.stringify({ url, custom_prompt: customPrompt || null }),
  })
}

export function getStatus(videoId: string): Promise<JobStatus> {
  return request(`/api/videos/${videoId}/status`)
}

export function getResult(videoId: string): Promise<VideoResult> {
  return request(`/api/videos/${videoId}`)
}

export function askVideo(videoId: string, question: string): Promise<ChatResponse> {
  return request(`/api/videos/${videoId}/chat`, {
    method: 'POST',
    body: JSON.stringify({ question }),
  })
}

export function mediaUrl(path: string | null): string | undefined {
  if (!path) return undefined
  return `${BASE}${path}`
}
