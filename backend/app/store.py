"""Job status tracking (in-memory) + result persistence (disk JSON).

Results are cached by hash of youtube_id + custom_prompt (PRD 8.1), so
re-submitting the same URL+prompt returns instantly and share links work."""

import hashlib
import json
import threading
from pathlib import Path
from typing import Optional

from app.config import settings
from app.models import JobStatus, VideoResult

_lock = threading.Lock()
_jobs: dict[str, JobStatus] = {}


def video_id_for(youtube_id: str, custom_prompt: Optional[str]) -> str:
    key = f"{youtube_id}::{(custom_prompt or '').strip().lower()}"
    return hashlib.sha1(key.encode()).hexdigest()[:12]


def video_dir(video_id: str) -> Path:
    return settings.videos_dir / video_id


def set_status(video_id: str, status: str, detail: str = "", progress: float = 0.0):
    with _lock:
        _jobs[video_id] = JobStatus(
            video_id=video_id, status=status, detail=detail, progress=progress
        )


def get_status(video_id: str) -> Optional[JobStatus]:
    with _lock:
        job = _jobs.get(video_id)
    if job:
        return job
    if result_path(video_id).exists():
        return JobStatus(video_id=video_id, status="complete", progress=1.0)
    return None


def result_path(video_id: str) -> Path:
    return video_dir(video_id) / "result.json"


def save_result(result: VideoResult):
    path = result_path(result.video_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")


def load_result(video_id: str) -> Optional[VideoResult]:
    path = result_path(video_id)
    if not path.exists():
        return None
    return VideoResult.model_validate(json.loads(path.read_text(encoding="utf-8")))
