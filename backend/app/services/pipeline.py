"""End-to-end processing pipeline orchestrator (PRD 4.2 Request Flow)."""

import logging
import shutil
from concurrent.futures import ThreadPoolExecutor

from openai import OpenAI

from app import store
from app.config import settings
from app.models import FrameAnalysis, TranscriptSegment, VideoResult
from app.services import (
    audio_events,
    downloader,
    frames,
    gemini_pass,
    rag,
    scenes,
    summarizer,
    transcription,
    vision,
)

logger = logging.getLogger(__name__)


def _transcript_around(segments: list[TranscriptSegment], ts: float, window: float = 15.0) -> str:
    nearby = [s.text for s in segments if s.start <= ts + window and s.end >= ts - window]
    return " ".join(nearby)[:400]


def process_video(video_id: str, url: str, custom_prompt: str | None):
    # frames/ and clips/ live directly under work_dir so the /media static
    # mount (rooted at videos_dir) serves them at /media/{video_id}/frames/...
    work_dir = store.video_dir(video_id)
    try:
        # 1-2. Download audio + video
        store.set_status(video_id, "downloading", "Fetching audio and video streams", 0.05)
        dl = downloader.download(url, work_dir / "raw")

        # 3. Whisper transcription
        store.set_status(video_id, "transcribing", "Transcribing audio with Whisper", 0.2)
        segments = transcription.transcribe(dl.audio_path)

        # 4-5. Scene detection + fixed-interval sampling (parallel signals)
        store.set_status(video_id, "detecting_scenes", "Detecting scene changes", 0.35)
        scene_cuts = scenes.detect_scene_changes(dl.video_path)
        fixed = scenes.fixed_interval_timestamps(dl.duration)

        # Non-speech fallback: librosa onsets only when transcript is sparse
        events: list[float] = []
        if transcription.is_sparse(segments, dl.duration):
            store.set_status(video_id, "detecting_scenes", "Sparse speech — analyzing audio energy", 0.4)
            try:
                events = audio_events.detect_audio_events(dl.audio_path)
            except Exception as exc:
                logger.warning("Audio event detection failed: %s", exc)

        candidates = scenes.merge_candidates(scene_cuts, fixed, events, dl.duration)

        # 6-7. Extract frames and analyze each with GPT-4o Vision
        store.set_status(
            video_id, "analyzing_frames", f"Analyzing {len(candidates)} candidate frames", 0.45
        )
        client = OpenAI(api_key=settings.openai_api_key)
        frames_dir = work_dir / "frames"

        def analyze(item: tuple[int, tuple[float, str]]) -> FrameAnalysis | None:
            i, (ts, source) = item
            try:
                frame_path = frames.extract_frame(
                    dl.video_path, ts, frames_dir / f"frame_{int(ts):06d}.jpg"
                )
                verdict = vision.analyze_frame(
                    client, frame_path, ts, custom_prompt, _transcript_around(segments, ts)
                )
                return FrameAnalysis(
                    timestamp=ts,
                    source=source,
                    significant=verdict["significant"],
                    description=verdict["description"],
                    reason=verdict["reason"],
                    screenshot_url=f"/media/{video_id}/frames/{frame_path.name}",
                )
            except Exception as exc:
                logger.warning("Frame analysis failed at %.0fs: %s", ts, exc)
                return None

        with ThreadPoolExecutor(max_workers=4) as pool:
            analyzed = [f for f in pool.map(analyze, enumerate(candidates)) if f]

        # 8. Gemini holistic pass (supplementary; skipped without API key)
        store.set_status(video_id, "holistic_pass", "Running holistic video pass", 0.65)
        overview = gemini_pass.holistic_pass(url)

        # 10. Structured summary + key moments + topics
        store.set_status(video_id, "summarizing", "Generating summary and key moments", 0.75)
        summary, topics, moments = summarizer.summarize(
            segments, analyzed, overview, custom_prompt, dl.title, dl.duration
        )

        # 9. Screenshots + clips for each key moment
        store.set_status(video_id, "extracting_clips", "Extracting key moment clips", 0.85)
        clips_dir = work_dir / "clips"
        by_ts = {round(f.timestamp): f for f in analyzed}
        for moment in moments:
            matched = by_ts.get(round(moment.timestamp))
            if matched is None and analyzed:
                matched = min(analyzed, key=lambda f: abs(f.timestamp - moment.timestamp))
                if abs(matched.timestamp - moment.timestamp) > 10:
                    matched = None
            if matched:
                moment.screenshot_url = matched.screenshot_url
            else:
                try:
                    ts = moment.timestamp
                    path = frames.extract_frame(
                        dl.video_path, ts, frames_dir / f"frame_{int(ts):06d}.jpg"
                    )
                    moment.screenshot_url = f"/media/{video_id}/frames/{path.name}"
                except Exception as exc:
                    logger.warning("Screenshot for moment %.0fs failed: %s", moment.timestamp, exc)
            try:
                clip_path = frames.extract_clip(
                    dl.video_path,
                    moment.timestamp,
                    clips_dir / f"clip_{int(moment.timestamp):06d}.mp4",
                )
                moment.clip_url = f"/media/{video_id}/clips/{clip_path.name}"
            except Exception as exc:
                logger.warning("Clip for moment %.0fs failed: %s", moment.timestamp, exc)

        # 11. Index transcript + visual descriptions for RAG
        store.set_status(video_id, "indexing", "Building semantic index", 0.95)
        rag.index_video(video_id, segments, analyzed)

        result = VideoResult(
            video_id=video_id,
            youtube_id=dl.youtube_id,
            url=url,
            title=dl.title,
            duration=dl.duration,
            custom_prompt=custom_prompt,
            summary=summary,
            topics=topics,
            key_moments=moments,
            transcript=segments,
            frames=[f for f in analyzed if f.significant],
            gemini_overview=overview,
        )
        store.save_result(result)

        # Raw downloads are large; keep only extracted media
        shutil.rmtree(work_dir / "raw", ignore_errors=True)

        store.set_status(video_id, "complete", "Done", 1.0)
    except downloader.VideoTooLongError as exc:
        store.set_status(video_id, "error", str(exc))
    except downloader.InvalidUrlError as exc:
        store.set_status(video_id, "error", str(exc))
    except Exception as exc:
        logger.exception("Pipeline failed for %s", video_id)
        store.set_status(video_id, "error", f"Processing failed: {exc}")
