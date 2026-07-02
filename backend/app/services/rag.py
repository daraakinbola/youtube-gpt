"""RAG over transcript + visual descriptions in a shared ChromaDB space (PRD 4.2)."""

import json

import chromadb
from openai import OpenAI

from app.config import settings
from app.models import ChatResponse, Citation, FrameAnalysis, TranscriptSegment

_chroma = chromadb.PersistentClient(path=str(settings.chroma_dir))


def _collection(video_id: str):
    return _chroma.get_or_create_collection(f"video_{video_id}")


def _embed(client: OpenAI, texts: list[str]) -> list[list[float]]:
    response = client.embeddings.create(model=settings.embedding_model, input=texts)
    return [item.embedding for item in response.data]


def _chunk_transcript(segments: list[TranscriptSegment]) -> list[dict]:
    """~500-token chunks with ~50-token overlap (PRD 4.2), built from whole
    segments so every chunk keeps a clean start timestamp. Uses the rough
    4-chars-per-token heuristic."""
    max_chars = settings.chunk_size_tokens * 4
    overlap_chars = settings.chunk_overlap_tokens * 4

    chunks = []
    current: list[TranscriptSegment] = []
    size = 0
    for seg in segments:
        current.append(seg)
        size += len(seg.text)
        if size >= max_chars:
            chunks.append(current)
            # Start next chunk with trailing segments as overlap
            tail: list[TranscriptSegment] = []
            tail_size = 0
            for s in reversed(current):
                tail_size += len(s.text)
                tail.insert(0, s)
                if tail_size >= overlap_chars:
                    break
            current = tail
            size = tail_size
    if current and (not chunks or current != chunks[-1]):
        chunks.append(current)

    return [
        {
            "text": " ".join(s.text for s in chunk),
            "timestamp": chunk[0].start,
            "kind": "transcript",
        }
        for chunk in chunks
    ]


def index_video(
    video_id: str,
    segments: list[TranscriptSegment],
    frames: list[FrameAnalysis],
):
    client = OpenAI(api_key=settings.openai_api_key)
    try:
        _chroma.delete_collection(f"video_{video_id}")
    except Exception:
        pass
    collection = _collection(video_id)

    docs = _chunk_transcript(segments)
    for f in frames:
        if f.significant and f.description:
            docs.append(
                {
                    "text": f"[Visual] {f.description} {f.reason}".strip(),
                    "timestamp": f.timestamp,
                    "kind": "visual",
                    "screenshot_url": f.screenshot_url or "",
                }
            )
    if not docs:
        return

    embeddings = _embed(client, [d["text"] for d in docs])
    collection.add(
        ids=[f"{video_id}_{i}" for i in range(len(docs))],
        embeddings=embeddings,
        documents=[d["text"] for d in docs],
        metadatas=[
            {
                "timestamp": d["timestamp"],
                "kind": d["kind"],
                "screenshot_url": d.get("screenshot_url", ""),
            }
            for d in docs
        ],
    )


CHAT_SYSTEM = """You answer questions about a specific video using ONLY the retrieved context chunks (transcript excerpts and visual frame descriptions).
Respond with JSON only:
{
  "answer": "the answer, citing timestamps inline like [at 4:32]",
  "grounding": "speech" | "visuals" | "both" | "none",
  "cited_timestamps": [<seconds of the chunks you actually used>]
}
If the context doesn't contain the answer, say so honestly and use grounding "none"."""


def ask(video_id: str, question: str, custom_prompt: str | None) -> ChatResponse:
    client = OpenAI(api_key=settings.openai_api_key)
    collection = _collection(video_id)

    q_embedding = _embed(client, [question])[0]
    results = collection.query(query_embeddings=[q_embedding], n_results=settings.rag_top_k)

    docs = results["documents"][0] if results["documents"] else []
    metas = results["metadatas"][0] if results["metadatas"] else []

    context_lines = []
    for doc, meta in zip(docs, metas):
        ts = float(meta["timestamp"])
        context_lines.append(f"[{ts:.0f}s | {meta['kind']}] {doc}")

    user_prompt = (
        (f"The user originally asked the system to watch for: {custom_prompt}\n\n" if custom_prompt else "")
        + "RETRIEVED CONTEXT:\n"
        + "\n\n".join(context_lines)
        + f"\n\nQUESTION: {question}"
    )

    response = client.chat.completions.create(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": CHAT_SYSTEM},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    data = json.loads(response.choices[0].message.content or "{}")

    cited = set()
    for t in data.get("cited_timestamps", []):
        try:
            cited.add(round(float(t)))
        except (TypeError, ValueError):
            continue

    citations = []
    for doc, meta in zip(docs, metas):
        ts = float(meta["timestamp"])
        if not cited or round(ts) in cited:
            citations.append(
                Citation(
                    timestamp=ts,
                    kind="visual" if meta["kind"] == "visual" else "transcript",
                    text=doc[:200],
                    screenshot_url=meta.get("screenshot_url") or None,
                )
            )

    grounding = data.get("grounding", "both")
    if grounding not in ("speech", "visuals", "both", "none"):
        grounding = "both"

    return ChatResponse(
        answer=str(data.get("answer", "I couldn't generate an answer.")),
        grounding=grounding,
        citations=citations[:5],
    )
