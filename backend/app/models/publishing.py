"""
Publishing job model
"""

from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.clip import Clip


class PublishingJob(Base):
    """Publishing queue job"""

    __tablename__ = "publishing_jobs"

    # Content reference
    clip_id: Mapped[Optional[int]] = mapped_column(ForeignKey("clips.id"))
    video_id: Mapped[Optional[int]] = mapped_column(ForeignKey("generated_videos.id"))

    # Platform
    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    # youtube, tiktok, instagram, twitter

    # Scheduling
    scheduled_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Status
    status: Mapped[str] = mapped_column(String(50), default="pending")
    # pending, scheduled, publishing, published, failed

    # Platform response
    platform_post_id: Mapped[Optional[str]] = mapped_column(String(255))
    platform_url: Mapped[Optional[str]] = mapped_column(String(1000))

    # Metadata
    title: Mapped[Optional[str]] = mapped_column(String(500))
    description: Mapped[Optional[str]] = mapped_column(Text)
    tags: Mapped[Optional[list]] = mapped_column(JSON)
    custom_metadata: Mapped[Optional[dict]] = mapped_column(JSON)

    # Error handling
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(default=0)

    # Relationships
    clip: Mapped[Optional["Clip"]] = relationship(back_populates="publishing_jobs")
