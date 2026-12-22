"""Marine AI Assistant API route."""

from __future__ import annotations

from fastapi import APIRouter

from backend.schemas.chat import ChatMessageRequest, ChatMessageResponse
from backend.services.container import get_container

router = APIRouter(prefix="/api", tags=["assistant"])


@router.post("/chat", response_model=ChatMessageResponse)
def chat_with_marine_assistant(payload: ChatMessageRequest) -> ChatMessageResponse:
    """Answer questions grounded in local analysis outputs and scientific records."""
    c = get_container()
    return c.assistant_service.answer_question(payload)
