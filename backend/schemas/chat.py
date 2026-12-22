"""Pydantic schemas for the Marine AI Assistant."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ChatHistoryTurn(BaseModel):
    """Previous conversation turn supplied by the client."""

    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1, max_length=4000)


class ChatMessageRequest(BaseModel):
    """Request payload for POST /api/chat."""

    question: str = Field(..., min_length=1, max_length=2000)
    analysis_id: Optional[str] = None
    journal_entry_id: Optional[str] = None
    allow_external_media_upload: bool = False
    prefer_local_mode: bool = False
    history: List[ChatHistoryTurn] = Field(default_factory=list)


class CitationItem(BaseModel):
    """Evidence citation supporting an assistant response."""

    kind: str  # "observation" | "timestamp" | "scientific_source"
    label: str
    detail: Optional[str] = None
    url: Optional[str] = None


class ChatMessageResponse(BaseModel):
    """Response payload for POST /api/chat."""

    answer: str
    mode: str  # "gemini_generative" | "local_deterministic_non_generative"
    mode_label: str
    model_used: Optional[str] = None
    external_media_shared: bool = False
    requires_media_consent: bool = False
    citations: List[CitationItem] = Field(default_factory=list)
    retrieved_species: List[str] = Field(default_factory=list)
    context_summary: Dict[str, Any] = Field(default_factory=dict)
    disclaimer: str
