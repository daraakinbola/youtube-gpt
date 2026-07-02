from fastapi import APIRouter, BackgroundTasks, HTTPException

from app import store
from app.models import AnalyzeRequest, JobStatus, VideoResult
from app.services import downloader, pipeline

router = APIRouter(prefix="/api/videos", tags=["videos"])


@router.post("", response_model=JobStatus)
def analyze_video(request: AnalyzeRequest, background_tasks: BackgroundTasks):
    try:
        youtube_id = downloader.extract_youtube_id(request.url)
    except downloader.InvalidUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    prompt = request.custom_prompt.strip() if request.custom_prompt else None
    video_id = store.video_id_for(youtube_id, prompt)

    # Cache hit: same URL + prompt already processed (PRD 8.1)
    if store.result_path(video_id).exists():
        return JobStatus(video_id=video_id, status="complete", progress=1.0)

    existing = store.get_status(video_id)
    if existing and existing.status not in ("error",):
        return existing

    store.set_status(video_id, "queued", "Waiting to start")
    background_tasks.add_task(pipeline.process_video, video_id, request.url, prompt)
    return JobStatus(video_id=video_id, status="queued")


@router.get("/{video_id}/status", response_model=JobStatus)
def get_status(video_id: str):
    status = store.get_status(video_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Unknown video id")
    return status


@router.get("/{video_id}", response_model=VideoResult)
def get_result(video_id: str):
    result = store.load_result(video_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Result not ready")
    return result
