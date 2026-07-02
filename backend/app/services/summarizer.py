"""GPT-4o structured summarization: summary, key_moments[], topics[] (PRD 4.2)."""

import json

from openai import OpenAI

from app.config import settings
from app.models import FrameAnalysis, KeyMoment, TranscriptSegment

SYSTEM_PROMPT = """You are a video intelligence engine that has both a transcript (what was said) and frame-by-frame visual analysis (what was shown) of a video.
Produce JSON only, with this exact shape:
{
  "summary": "3-5 sentence summary that references specific visual moments, not just spoken content",
  "topics": ["3-8 short topic tags"],
  "key_moments": [
    {
      "timestamp": <seconds, float — MUST be a timestamp that appears in the visual analysis when the moment is visual>,
      "title": "short title",
      "description": "1-2 sentences on what was said and/or shown and why it matters",
      "grounding": "speech" | "visual" | "both"
    }
  ]
}
Rules:
- Pick the most important moments only, ordered by timestamp.
- When a moment is grounded in something shown, use the exact timestamp of that frame from the visual analysis so it can be matched to its screenshot.
- Never invent visual details not present in the visual analysis."""


def summarize(
    transcript: list[TranscriptSegment],
    frames: list[FrameAnalysis],
    gemini_overview: str,
    custom_prompt: str | None,
    title: str,
    duration: float,
) -> tuple[str, list[str], list[KeyMoment]]:
    client = OpenAI(api_key=settings.openai_api_key)

    transcript_text = "\n".join(f"[{s.start:.0f}s] {s.text}" for s in transcript) or "(no speech)"
    visual_text = "\n".join(
        f"[{f.timestamp:.0f}s] ({f.source}) {f.description} — {f.reason}"
        for f in frames
        if f.significant
    ) or "(no significant visual moments detected)"

    user_prompt = (
        f"Video: \"{title}\" ({duration / 60:.0f} min)\n\n"
        + (f"The user asked you to watch for: {custom_prompt}\n"
           "Weight key moment selection toward that request.\n\n" if custom_prompt else "")
        + (f"HOLISTIC VIDEO OVERVIEW (independent second pass):\n{gemini_overview}\n\n" if gemini_overview else "")
        + f"TRANSCRIPT:\n{transcript_text[:60000]}\n\n"
        + f"VISUAL ANALYSIS (significant frames):\n{visual_text[:12000]}\n\n"
        + f"Return at most {settings.max_key_moments} key moments."
    )

    response = client.chat.completions.create(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    data = json.loads(response.choices[0].message.content or "{}")

    moments = []
    for m in data.get("key_moments", [])[: settings.max_key_moments]:
        try:
            grounding = m.get("grounding", "both")
            if grounding not in ("speech", "visual", "both"):
                grounding = "both"
            moments.append(
                KeyMoment(
                    timestamp=float(m["timestamp"]),
                    title=str(m.get("title", "Key moment")),
                    description=str(m.get("description", "")),
                    grounding=grounding,
                )
            )
        except (KeyError, TypeError, ValueError):
            continue

    return (
        str(data.get("summary", "")),
        [str(t) for t in data.get("topics", [])][:8],
        moments,
    )
