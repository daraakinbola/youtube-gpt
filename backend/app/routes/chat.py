from fastapi import APIRouter, HTTPException

from app import store
from app.models import ChatRequest, ChatResponse
from app.services import rag

router = APIRouter(prefix="/api/videos", tags=["chat"])


@router.post("/{video_id}/chat", response_model=ChatResponse)
def chat(video_id: str, request: ChatRequest):
    result = store.load_result(video_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Video not processed yet")
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question is empty")
    return rag.ask(video_id, question, result.custom_prompt)
