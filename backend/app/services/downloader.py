"""Download audio + video streams from a YouTube URL via yt-dlp."""

import re
from dataclasses import dataclass
from pathlib import Path

import yt_dlp

from app.config import settings

YOUTUBE_ID_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([A-Za-z0-9_-]{11})"
)


def _base_opts() -> dict:
    # tv/android player clients dodge YouTube's "confirm you're not a bot"
    # check that blocks the default web client on non-browser IPs.
    opts = {
        "quiet": True,
        "no_warnings": True,
        "extractor_args": {"youtube": {"player_client": ["tv", "android"]}},
    }
    if settings.ytdlp_cookies_from_browser:
        opts["cookiesfrombrowser"] = (settings.ytdlp_cookies_from_browser,)
    return opts


class VideoTooLongError(Exception):
    pass


class InvalidUrlError(Exception):
    pass


@dataclass
class DownloadedVideo:
    youtube_id: str
    title: str
    duration: float
    audio_path: Path
    video_path: Path


def extract_youtube_id(url: str) -> str:
    match = YOUTUBE_ID_RE.search(url)
    if not match:
        raise InvalidUrlError("Not a valid YouTube URL")
    return match.group(1)


def probe(url: str) -> dict:
    """Fetch metadata without downloading, to validate duration up front."""
    with yt_dlp.YoutubeDL(_base_opts()) as ydl:
        info = ydl.extract_info(url, download=False)
    duration = info.get("duration") or 0
    if duration > settings.max_video_minutes * 60:
        raise VideoTooLongError(
            f"Video is {duration / 60:.0f} min; max supported is {settings.max_video_minutes} min"
        )
    return info


def download(url: str, work_dir: Path) -> DownloadedVideo:
    youtube_id = extract_youtube_id(url)
    info = probe(url)

    work_dir.mkdir(parents=True, exist_ok=True)
    audio_path = work_dir / "audio.m4a"
    video_path = work_dir / "video.mp4"

    audio_opts = {
        **_base_opts(),
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": str(work_dir / "audio.%(ext)s"),
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "m4a"}],
    }
    with yt_dlp.YoutubeDL(audio_opts) as ydl:
        ydl.download([url])

    # Cap resolution at 720p: frames are downscaled for vision analysis anyway,
    # and smaller files keep scene detection fast.
    video_opts = {
        **_base_opts(),
        "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best",
        "outtmpl": str(video_path),
        "merge_output_format": "mp4",
    }
    with yt_dlp.YoutubeDL(video_opts) as ydl:
        ydl.download([url])

    if not audio_path.exists():
        candidates = list(work_dir.glob("audio.*"))
        if not candidates:
            raise RuntimeError("Audio download failed")
        audio_path = candidates[0]

    return DownloadedVideo(
        youtube_id=youtube_id,
        title=info.get("title", "Untitled"),
        duration=float(info.get("duration") or 0),
        audio_path=audio_path,
        video_path=video_path,
    )
