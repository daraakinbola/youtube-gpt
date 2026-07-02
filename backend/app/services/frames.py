"""Frame screenshots and short clips via ffmpeg."""

import subprocess
from pathlib import Path

from app.config import settings


def _run(cmd: list[str]):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr[-500:]}")


def extract_frame(video_path: Path, timestamp: float, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    _run([
        "ffmpeg", "-y", "-ss", f"{timestamp:.2f}", "-i", str(video_path),
        "-frames:v", "1", "-q:v", "3",
        "-vf", "scale='min(1280,iw)':-2",
        str(out_path),
    ])
    return out_path


def extract_clip(video_path: Path, timestamp: float, out_path: Path) -> Path:
    """Short clip centered on the timestamp (PRD: default 8-12s)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    half = settings.clip_duration_seconds / 2
    start = max(timestamp - half, 0)
    _run([
        "ffmpeg", "-y", "-ss", f"{start:.2f}", "-i", str(video_path),
        "-t", f"{settings.clip_duration_seconds:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
        "-c:a", "aac", "-movflags", "+faststart",
        str(out_path),
    ])
    return out_path
