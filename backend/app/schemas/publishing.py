"""
Publishing schemas
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class PublishingJobCreate(BaseModel):
    """Schema for creating a publishing job"""
    clip_id: Optional[int] = None
    video_id: Optional[int] = None
    platform: str  # youtube, tiktok, instagram, twitter
    scheduled_time: Optional[datetime] = None
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[list[str]] = None


class PublishingJobResponse(BaseModel):
    """Schema for publishing job response"""
    id: int
    clip_id: Optional[int]
    video_id: Optional[int]
    platform: str
    scheduled_time: Optional[datetime]
    published_at: Optional[datetime]
    status: str
    platform_post_id: Optional[str]
    platform_url: Optional[str]
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class PublishingJobListResponse(BaseModel):
    """Schema for publishing job list"""
    items: list[PublishingJobResponse]
    total: int


class PublishNowRequest(BaseModel):
    """Schema for immediate publishing"""
    clip_id: Optional[int] = None
    video_id: Optional[int] = None
    platform: str
    title: str
    description: str
    tags: Optional[list[str]] = None
