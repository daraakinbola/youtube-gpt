# YouTube GPT — AI Video Intelligence Tool

AI that **watches and listens** to a YouTube video the way a person would. Paste a URL — optionally tell it what to watch for ("focus on the slides", "track tempo changes") — and get a time-aligned breakdown of not just what was *said*, but what was *shown*, backed by extracted screenshots and short clips at every key moment, plus a RAG chat grounded in both.

## Architecture

```
                       ┌──────────────────────────────────────────────┐
                       │              FastAPI backend                 │
 YouTube URL ───────▶  │                                              │
 + custom prompt       │  yt-dlp ──▶ audio ──▶ Whisper (transcript)   │
                       │        └──▶ video ──▶ PySceneDetect ─┐       │
                       │                       fixed sampling ─┼─▶ candidate frames
                       │                       librosa onsets ─┘  (sparse-speech fallback)
                       │                                              │
                       │  candidate frames ──▶ GPT-4o Vision          │
                       │  whole video ───────▶ Gemini holistic pass   │
                       │                                              │
                       │  transcript + visual analysis ──▶ GPT-4o     │
                       │    └▶ summary, key_moments[], topics[]       │
                       │  ffmpeg ──▶ screenshots + 10s clips          │
                       │                                              │
                       │  transcript chunks + visual descriptions     │
                       │    └▶ text-embedding-3-small ──▶ ChromaDB    │
                       │         └▶ "Ask the Video" RAG chat          │
                       └──────────────────────────────────────────────┘
                                        ▲
                          Vite + React + TypeScript frontend
```

**Why two vision models:** GPT-4o Vision analyzes the exact candidate frames the pipeline selects — which is what makes the custom-prompt steering controllable. Gemini's native video understanding runs one independent holistic pass over the whole video, catching motion/transitions that isolated frames miss, and serves as a cost/quality comparison point. The Gemini pass is optional (skipped without an API key).

## Stack

| Layer | Choice |
|---|---|
| Frontend | Vite + React + TypeScript + Tailwind CSS |
| Backend | FastAPI (Python) |
| Transcription | OpenAI Whisper API (`whisper-1`) |
| Scene detection | PySceneDetect (AdaptiveDetector) + fixed-interval sampling |
| Vision | GPT-4o Vision (per-frame, primary) + Gemini video understanding (holistic, secondary) |
| Non-speech fallback | librosa onset/energy detection |
| Summarization / RAG | GPT-4o, structured JSON output |
| Embeddings | `text-embedding-3-small` + ChromaDB (embedded) |
| Media | yt-dlp + ffmpeg (download, frames, clips) |
| Deploy | Vercel (frontend) + Render (backend, Docker) |

## Running locally

Prereqs: Python 3.12+, Node 20+, **ffmpeg on PATH**.

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows  (source .venv/bin/activate on mac/linux)
pip install -r requirements.txt
copy .env.example .env            # then put your OPENAI_API_KEY in .env
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev                       # http://localhost:5173 (proxies /api + /media to :8000)
```

## API

| Endpoint | What it does |
|---|---|
| `POST /api/videos` | `{url, custom_prompt?}` → starts processing, returns `video_id` (cache hit returns `complete` instantly) |
| `GET /api/videos/{id}/status` | Pipeline stage + progress for polling |
| `GET /api/videos/{id}` | Full result: summary, topics, key moments, transcript, significant frames |
| `POST /api/videos/{id}/chat` | `{question}` → RAG answer with timestamp + screenshot citations |
| `GET /media/{id}/frames/…`, `/media/{id}/clips/…` | Extracted screenshots and clips |

## Deployment

- **Backend → Render:** deploy `backend/` as a Docker service; add a persistent disk mounted at `/app/data`; set `OPENAI_API_KEY`, optionally `GEMINI_API_KEY`, and `CORS_ORIGINS=https://<your-frontend>.vercel.app`.
- **Frontend → Vercel:** root directory `frontend/`, framework Vite; set `VITE_API_URL=https://<your-backend>.onrender.com`.

## Cost & safety rails

- Videos capped at 60 min; frame analysis capped at 40 frames/video (scene cuts and audio events prioritized over fixed samples)
- Results cached by hash of `youtube_id + custom_prompt` — re-submitting is free and instant
- Raw downloads deleted after processing; only frames/clips are kept
