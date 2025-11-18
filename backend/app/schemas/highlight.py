"""
Highlight schemas
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class HighlightBase(BaseModel):
    """Base highlight schema"""
    start_time: float
    end_time: float
    highlight_type: str
    quote_text: Optional[str] = None


class HighlightResponse(HighlightBase):
    """Schema for highlight response"""
    id: int
    episode_id: int
    context: Optional[str]
    speaker_id: Optional[str]
    viral_score: float
    energy_level: float
    engagement_score: float
    confidence: float
    emotion_detected: Optional[str]
    laughter_detected: bool
    applause_detected: bool
    is_approved: bool
    is_rejected: bool
    clip_generated: bool
    adjusted_start: Optional[float]
    adjusted_end: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True


class HighlightUpdate(BaseModel):
    """Schema for updating highlight"""
    is_approved: Optional[bool] = None
    is_rejected: Optional[bool] = None
    adjusted_start: Optional[float] = None
    adjusted_end: Optional[float] = None
    quote_text: Optional[str] = None


class HighlightListResponse(BaseModel):
    """Schema for highlight list"""
    items: list[HighlightResponse]
    total: int
    episode_id: int


class HighlightBatchApprove(BaseModel):
    """Schema for batch approving highlights"""
    highlight_ids: list[int]
    approved: bool
