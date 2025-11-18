"""
Video generation schemas
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class VideoGenerateRequest(BaseModel):
    """Schema for video generation request"""
    episode_id: int
    video_type: str = "full_episode"  # full_episode, clip, trailer, audiogram
    video_format: str = "landscape"  # landscape, portrait, square
    visual_style: str = "default"
    style_config: Optional[dict] = None

    # Optional customizations
    title: Optional[str] = None
    description: Optional[str] = None
    include_captions: bool = True
    include_chapters: bool = True


class VideoResponse(BaseModel):
    """Schema for video response"""
    id: int
    episode_id: int
    video_type: str
    video_format: str
    visual_style: str
    file_path: Optional[str]
    file_size: Optional[int]
    duration: Optional[float]
    width: int
    height: int
    fps: int
    title: Optional[str]
    description: Optional[str]
    render_status: str
    render_progress: int
    render_error: Optional[str]
    thumbnail_path: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class VideoListResponse(BaseModel):
    """Schema for video list"""
    items: list[VideoResponse]
    total: int


class VideoStyleConfig(BaseModel):
    """Schema for video style configuration"""
    background_color: str = "#1a1a1a"
    waveform_color: str = "#00ff00"
    text_color: str = "#ffffff"
    font_family: str = "Arial"
    show_progress_bar: bool = True
    show_timer: bool = True
    visualizer_type: str = "waveform"  # waveform, bars, circle
