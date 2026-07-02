from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str = ""
    gemini_api_key: str = ""

    # Models (PRD section 4.1)
    transcription_model: str = "whisper-1"
    llm_model: str = "gpt-4o"
    vision_model: str = "gpt-4o"
    embedding_model: str = "text-embedding-3-small"
    gemini_model: str = "gemini-2.5-flash"

    # Pipeline limits (PRD section 8.1)
    max_video_minutes: int = 60
    max_frames_analyzed: int = 40
    fixed_sample_interval_seconds: int = 20
    clip_duration_seconds: int = 10
    max_key_moments: int = 12

    # RAG (PRD section 4.2)
    chunk_size_tokens: int = 500
    chunk_overlap_tokens: int = 50
    rag_top_k: int = 5

    # yt-dlp: browser to pull YouTube cookies from ("chrome", "firefox", ...)
    # if the bot check ever blocks the tv/android player clients too
    ytdlp_cookies_from_browser: str = ""

    # Storage
    data_dir: Path = Path("data")
    cors_origins: str = "http://localhost:5173"

    @property
    def videos_dir(self) -> Path:
        return self.data_dir / "videos"

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"


settings = Settings()
settings.videos_dir.mkdir(parents=True, exist_ok=True)
settings.chroma_dir.mkdir(parents=True, exist_ok=True)
