"""Gemini holistic video pass (PRD 4.2 — 'Why Two Vision Models').

Gemini ingests the YouTube URL directly and returns a broad timestamped
narrative used as extra context for the summary. Optional: skipped cleanly
when no GEMINI_API_KEY is configured (PRD 8.1 lists it as first cut)."""

import logging

from app.config import settings

logger = logging.getLogger(__name__)

PROMPT = (
    "Watch this video and produce a broad timestamped narrative of what happens "
    "visually and audibly. Cover: what the video is about, major sections with "
    "MM:SS timestamps, notable visual elements (slides, diagrams, scene changes, "
    "gestures), and overall tone. Plain text, max 400 words."
)


def holistic_pass(youtube_url: str) -> str:
    if not settings.gemini_api_key:
        return ""
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.gemini_api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=types.Content(
                parts=[
                    types.Part(file_data=types.FileData(file_uri=youtube_url)),
                    types.Part(text=PROMPT),
                ]
            ),
        )
        return response.text or ""
    except Exception as exc:  # non-fatal by design: this pass is supplementary
        logger.warning("Gemini holistic pass failed, continuing without it: %s", exc)
        return ""
