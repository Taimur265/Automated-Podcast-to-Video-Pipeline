"""
Podcast schemas
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, HttpUrl


class PodcastBase(BaseModel):
    """Base podcast schema"""
    title: str
    description: Optional[str] = None
    author: Optional[str] = None
    language: str = "en"


class PodcastCreate(PodcastBase):
    """Schema for creating a podcast"""
    rss_url: Optional[str] = None
    website_url: Optional[str] = None


class PodcastFromRSS(BaseModel):
    """Schema for creating podcast from RSS feed"""
    rss_url: str


class PodcastUpdate(BaseModel):
    """Schema for updating a podcast"""
    title: Optional[str] = None
    description: Optional[str] = None
    author: Optional[str] = None
    language: Optional[str] = None
    brand_kit_id: Optional[int] = None
    default_settings: Optional[dict] = None


class PodcastResponse(PodcastBase):
    """Schema for podcast response"""
    id: int
    user_id: int
    brand_kit_id: Optional[int]
    rss_url: Optional[str]
    website_url: Optional[str]
    artwork_url: Optional[str]
    last_synced_at: Optional[str]
    total_episodes: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PodcastListResponse(BaseModel):
    """Schema for paginated podcast list"""
    items: list[PodcastResponse]
    total: int
    page: int
    page_size: int
