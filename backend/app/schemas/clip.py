"""
Clip schemas
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ClipBase(BaseModel):
    """Base clip schema"""
    start_time: float
    end_time: float
    title: str
    caption_text: Optional[str] = None


class ClipCreate(ClipBase):
    """Schema for creating a clip"""
    episode_id: int
    highlight_id: Optional[int] = None
    video_format: str = "portrait"
    visual_style: str = "default"


class ClipUpdate(BaseModel):
    """Schema for updating a clip"""
    title: Optional[str] = None
    caption_text: Optional[str] = None
    hook_text: Optional[str] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None


class ClipResponse(ClipBase):
    """Schema for clip response"""
    id: int
    episode_id: int
    highlight_id: Optional[int]
    video_path: Optional[str]
    thumbnail_path: Optional[str]
    video_format: str
    duration: Optional[float]
    file_size: Optional[int]
    render_status: str
    is_published: bool
    views: int
    likes: int
    shares: int
    comments: int
    youtube_id: Optional[str]
    tiktok_id: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ClipListResponse(BaseModel):
    """Schema for clip list"""
    items: list[ClipResponse]
    total: int


class ClipBatchGenerate(BaseModel):
    """Schema for batch generating clips"""
    episode_id: int
    highlight_ids: list[int]
    video_format: str = "portrait"
    visual_style: str = "default"
