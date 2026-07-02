"""Candidate frame timestamp selection: PySceneDetect scene changes +
fixed-interval sampling running together (PRD 8.3 — not one or the other)."""

from pathlib import Path

from scenedetect import AdaptiveDetector, detect

from app.config import settings


def detect_scene_changes(video_path: Path) -> list[float]:
    scene_list = detect(str(video_path), AdaptiveDetector())
    # Each scene's start timecode is a cut point; skip the 0.0 opener.
    return [scene[0].get_seconds() for scene in scene_list if scene[0].get_seconds() > 0.5]


def fixed_interval_timestamps(duration: float) -> list[float]:
    interval = settings.fixed_sample_interval_seconds
    return [float(t) for t in range(interval, int(duration), interval)]


def merge_candidates(
    scene_cuts: list[float],
    fixed: list[float],
    audio_events: list[float],
    duration: float,
) -> list[tuple[float, str]]:
    """Merge candidate timestamps from all three signals, de-duplicating
    anything within 3s of a higher-priority candidate, capped at
    max_frames_analyzed (PRD 8.1). Scene cuts win ties, then audio events,
    then fixed-interval samples."""
    candidates: list[tuple[float, str]] = []

    def add(ts: float, source: str):
        if ts <= 0 or ts >= duration:
            return
        if any(abs(ts - existing) < 3.0 for existing, _ in candidates):
            return
        candidates.append((ts, source))

    for ts in scene_cuts:
        add(ts, "scene_change")
    for ts in audio_events:
        add(ts, "audio_event")
    for ts in fixed:
        add(ts, "fixed_interval")

    candidates.sort(key=lambda c: c[0])

    if len(candidates) > settings.max_frames_analyzed:
        # Keep all scene cuts and audio events first, then thin the
        # fixed-interval samples evenly to fit the cap.
        priority = [c for c in candidates if c[1] != "fixed_interval"]
        filler = [c for c in candidates if c[1] == "fixed_interval"]
        room = max(settings.max_frames_analyzed - len(priority), 0)
        if room and filler:
            step = max(len(filler) // room, 1)
            filler = filler[::step][:room]
        else:
            filler = []
        priority = priority[: settings.max_frames_analyzed]
        candidates = sorted(priority + filler, key=lambda c: c[0])

    return candidates
