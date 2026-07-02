"""Whisper transcription with segment-level timestamps."""

import subprocess
from pathlib import Path

from openai import OpenAI

from app.config import settings
from app.models import TranscriptSegment

# Whisper API caps uploads at 25 MB. YouTube m4a is ~1 MB/min, so anything
# past ~25 min blows the cap — always recompress to mono 16 kHz Opus first
# (~0.24 MB/min: a full 60-min video is ~14 MB, and Whisper only needs voice
# quality anyway).
MAX_UPLOAD_BYTES = 25 * 1024 * 1024


def _compress_for_whisper(audio_path: Path) -> Path:
    out_path = audio_path.with_name("audio_whisper.ogg")
    result = subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(audio_path),
            "-ac", "1", "-ar", "16000", "-c:a", "libopus", "-b:a", "32k",
            str(out_path),
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Audio compression failed: {result.stderr[-500:]}")
    return out_path


def transcribe(audio_path: Path) -> list[TranscriptSegment]:
    client = OpenAI(api_key=settings.openai_api_key)

    upload_path = _compress_for_whisper(audio_path)
    if upload_path.stat().st_size > MAX_UPLOAD_BYTES:
        raise RuntimeError(
            "Audio exceeds Whisper's 25 MB upload limit even after compression"
        )

    with open(upload_path, "rb") as f:
        response = client.audio.transcriptions.create(
            model=settings.transcription_model,
            file=f,
            response_format="verbose_json",
            timestamp_granularities=["segment"],
            language="en",  # English-only in v1 (PRD 8.3)
        )

    segments = []
    for seg in response.segments or []:
        text = seg.text.strip()
        if text:
            segments.append(TranscriptSegment(start=seg.start, end=seg.end, text=text))
    return segments


def is_sparse(segments: list[TranscriptSegment], duration: float) -> bool:
    """True when transcription is empty/sparse (e.g. instrumental music),
    which triggers the librosa audio-event fallback (PRD 4.2)."""
    if not segments:
        return True
    spoken = sum(s.end - s.start for s in segments)
    return duration > 0 and (spoken / duration) < 0.15
