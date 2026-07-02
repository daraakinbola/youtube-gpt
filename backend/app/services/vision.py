"""GPT-4o Vision per-frame analysis, custom-prompt-aware (PRD 4.2)."""

import base64
import json
from pathlib import Path

from openai import OpenAI

from app.config import settings

DEFAULT_CRITERIA = (
    "slide or on-screen text changes, speaker changes, visible emphasis "
    "(pointing, large gestures), diagrams or demos being shown, and any "
    "moment a human note-taker would screenshot"
)

SYSTEM_PROMPT = """You are analyzing a single frame from a video to decide if it captures a significant moment.
Respond with JSON only: {"significant": bool, "description": "what is visibly happening, 1-2 sentences", "reason": "why this is or isn't significant, 1 sentence"}
Describe only what you can actually see. Never invent slide text or details."""


def analyze_frame(
    client: OpenAI,
    frame_path: Path,
    timestamp: float,
    custom_prompt: str | None,
    transcript_context: str,
) -> dict:
    criteria = custom_prompt or DEFAULT_CRITERIA
    with open(frame_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()

    user_content = [
        {
            "type": "text",
            "text": (
                f"Frame at {timestamp:.0f}s.\n"
                f"What the user is watching for: {criteria}\n"
                f"Transcript around this moment: \"{transcript_context or '(no speech)'}\"\n"
                "Is this frame a significant moment by those criteria?"
            ),
        },
        {
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "low"},
        },
    ]

    response = client.chat.completions.create(
        model=settings.vision_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        response_format={"type": "json_object"},
        max_tokens=200,
        temperature=0.2,
    )
    try:
        data = json.loads(response.choices[0].message.content or "{}")
    except json.JSONDecodeError:
        data = {}
    return {
        "significant": bool(data.get("significant", False)),
        "description": str(data.get("description", "")),
        "reason": str(data.get("reason", "")),
    }
