"""
Episode schemas
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class EpisodeBase(BaseModel):
    """Base episode schema"""
    title: str
    description: Optional[str] = None
    episode_number: Optional[int] = None
    season_number: Optional[int] = None


class EpisodeCreate(EpisodeBase):
    """Schema for creating an episode"""
    podcast_id: int
    audio_url: Optional[str] = None


class EpisodeUpdate(BaseModel):
    """Schema for updating an episode"""
    title: Optional[str] = None
    description: Optional[str] = None
    episode_number: Optional[int] = None
    season_number: Optional[int] = None


class EpisodeResponse(EpisodeBase):
    """Schema for episode response"""
    id: int
    podcast_id: int
    guid: Optional[str]
    audio_url: Optional[str]
    published_at: Optional[datetime]
    duration: Optional[float]
    file_size: Optional[int]
    processing_status: str
    processing_progress: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EpisodeListResponse(BaseModel):
    """Schema for paginated episode list"""
    items: list[EpisodeResponse]
    total: int
    page: int
    page_size: int


class ProcessingStatusResponse(BaseModel):
    """Schema for processing status"""
    episode_id: int
    status: str
    progress: int
    error: Optional[str] = None
    current_step: Optional[str] = None


class EpisodeProcessRequest(BaseModel):
    """Schema for starting episode processing"""
    transcribe: bool = True
    detect_highlights: bool = True
    generate_chapters: bool = True
