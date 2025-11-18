"""
Generated video model
"""

from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, Float, Integer, ForeignKey, Enum, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.episode import Episode


class VideoType(str, enum.Enum):
    """Types of generated videos"""
    FULL_EPISODE = "full_episode"
    CLIP = "clip"
    TRAILER = "trailer"
    TEASER = "teaser"
    BEST_OF = "best_of"
    AUDIOGRAM = "audiogram"


class VideoFormat(str, enum.Enum):
    """Video aspect ratios"""
    LANDSCAPE = "landscape"  # 16:9 for YouTube
    PORTRAIT = "portrait"    # 9:16 for TikTok/Shorts
    SQUARE = "square"        # 1:1 for Instagram


class RenderStatus(str, enum.Enum):
    """Video rendering status"""
    QUEUED = "queued"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"


class GeneratedVideo(Base):
    """Generated video output"""

    __tablename__ = "generated_videos"

    # Foreign keys
    episode_id: Mapped[int] = mapped_column(ForeignKey("episodes.id"), nullable=False)

    # Type and format
    video_type: Mapped[str] = mapped_column(String(50), nullable=False)
    video_format: Mapped[str] = mapped_column(String(50), nullable=False)

    # Visual style
    visual_style: Mapped[str] = mapped_column(String(100), default="default")
    style_config: Mapped[Optional[dict]] = mapped_column(JSON)

    # Output
    file_path: Mapped[Optional[str]] = mapped_column(String(500))
    file_size: Mapped[Optional[int]] = mapped_column(Integer)
    duration: Mapped[Optional[float]] = mapped_column(Float)

    # Resolution
    width: Mapped[int] = mapped_column(Integer, default=1920)
    height: Mapped[int] = mapped_column(Integer, default=1080)
    fps: Mapped[int] = mapped_column(Integer, default=30)
    bitrate: Mapped[Optional[str]] = mapped_column(String(50))

    # Metadata
    title: Mapped[Optional[str]] = mapped_column(String(500))
    description: Mapped[Optional[str]] = mapped_column(Text)
    tags: Mapped[Optional[list]] = mapped_column(JSON)

    # Render status
    render_status: Mapped[str] = mapped_column(String(50), default=RenderStatus.QUEUED.value)
    render_progress: Mapped[int] = mapped_column(Integer, default=0)
    render_error: Mapped[Optional[str]] = mapped_column(Text)
    render_time: Mapped[Optional[float]] = mapped_column(Float)  # seconds

    # Thumbnail
    thumbnail_path: Mapped[Optional[str]] = mapped_column(String(500))

    # Relationships
    episode: Mapped["Episode"] = relationship(back_populates="videos")
