import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routes import chat, videos

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="YouTube GPT",
    description="AI video intelligence: multimodal analysis of YouTube videos",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(videos.router)
app.include_router(chat.router)

# Screenshots and clips: /media/{video_id}/frames|clips/<file>
app.mount("/media", StaticFiles(directory=str(settings.videos_dir)), name="media")


@app.get("/api/health")
def health():
    return {"status": "ok"}
