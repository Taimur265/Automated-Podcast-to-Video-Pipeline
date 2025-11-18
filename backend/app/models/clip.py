"""
Clip model for short-form content
"""

from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, Float, Integer, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.episode import Episode
    from app.models.highlight import Highlight
    from app.models.publishing import PublishingJob


class Clip(Base):
    """Short-form clip generated from episode"""

    __tablename__ = "clips"

    # Foreign keys
    episode_id: Mapped[int] = mapped_column(ForeignKey("episodes.id"), nullable=False)
    highlight_id: Mapped[Optional[int]] = mapped_column(ForeignKey("highlights.id"))

    # Timing
    start_time: Mapped[float] = mapped_column(Float, nullable=False)
    end_time: Mapped[float] = mapped_column(Float, nullable=False)

    # Content
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    caption_text: Mapped[Optional[str]] = mapped_column(Text)
    hook_text: Mapped[Optional[str]] = mapped_column(String(500))  # Opening hook for engagement

    # Generated files
    video_path: Mapped[Optional[str]] = mapped_column(String(500))
    thumbnail_path: Mapped[Optional[str]] = mapped_column(String(500))

    # Video specs
    video_format: Mapped[str] = mapped_column(String(50), default="portrait")
    duration: Mapped[Optional[float]] = mapped_column(Float)
    file_size: Mapped[Optional[int]] = mapped_column(Integer)

    # Style
    visual_style: Mapped[str] = mapped_column(String(100), default="default")
    style_config: Mapped[Optional[dict]] = mapped_column(JSON)

    # Status
    render_status: Mapped[str] = mapped_column(String(50), default="pending")
    is_published: Mapped[bool] = mapped_column(default=False)

    # Performance (updated after publishing)
    views: Mapped[int] = mapped_column(Integer, default=0)
    likes: Mapped[int] = mapped_column(Integer, default=0)
    shares: Mapped[int] = mapped_column(Integer, default=0)
    comments: Mapped[int] = mapped_column(Integer, default=0)

    # Platform IDs
    youtube_id: Mapped[Optional[str]] = mapped_column(String(100))
    tiktok_id: Mapped[Optional[str]] = mapped_column(String(100))
    instagram_id: Mapped[Optional[str]] = mapped_column(String(100))

    # Relationships
    episode: Mapped["Episode"] = relationship(back_populates="clips")
    highlight: Mapped[Optional["Highlight"]] = relationship(back_populates="clips")
    publishing_jobs: Mapped[list["PublishingJob"]] = relationship(back_populates="clip")
