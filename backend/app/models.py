from typing import Literal, Optional

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    url: str
    custom_prompt: Optional[str] = Field(default=None, max_length=500)


class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str


class KeyMoment(BaseModel):
    timestamp: float
    title: str
    description: str
    grounding: Literal["speech", "visual", "both"] = "both"
    screenshot_url: Optional[str] = None
    clip_url: Optional[str] = None


class FrameAnalysis(BaseModel):
    timestamp: float
    source: Literal["scene_change", "fixed_interval", "audio_event"]
    significant: bool
    description: str
    reason: str = ""
    screenshot_url: Optional[str] = None


class VideoResult(BaseModel):
    video_id: str
    youtube_id: str
    url: str
    title: str
    duration: float
    custom_prompt: Optional[str] = None
    summary: str = ""
    topics: list[str] = []
    key_moments: list[KeyMoment] = []
    transcript: list[TranscriptSegment] = []
    frames: list[FrameAnalysis] = []
    gemini_overview: str = ""


class JobStatus(BaseModel):
    video_id: str
    status: Literal[
        "queued",
        "downloading",
        "transcribing",
        "detecting_scenes",
        "analyzing_frames",
        "extracting_clips",
        "holistic_pass",
        "summarizing",
        "indexing",
        "complete",
        "error",
    ]
    detail: str = ""
    progress: float = 0.0


class ChatRequest(BaseModel):
    question: str


class Citation(BaseModel):
    timestamp: float
    kind: Literal["transcript", "visual"]
    text: str
    screenshot_url: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    grounding: Literal["speech", "visuals", "both", "none"]
    citations: list[Citation] = []
