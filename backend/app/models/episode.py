"""
Episode model
"""

from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, Integer, Float, ForeignKey, DateTime, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.podcast import Podcast
    from app.models.transcription import Transcription
    from app.models.highlight import Highlight
    from app.models.video import GeneratedVideo
    from app.models.clip import Clip


class ProcessingStatus(str, enum.Enum):
    """Episode processing status"""
    PENDING = "pending"
    DOWNLOADING = "downloading"
    TRANSCRIBING = "transcribing"
    ANALYZING = "analyzing"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class Episode(Base):
    """Podcast episode"""

    __tablename__ = "episodes"

    # Foreign keys
    podcast_id: Mapped[int] = mapped_column(ForeignKey("podcasts.id"), nullable=False)

    # Basic info
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    episode_number: Mapped[Optional[int]] = mapped_column(Integer)
    season_number: Mapped[Optional[int]] = mapped_column(Integer)

    # Source
    guid: Mapped[Optional[str]] = mapped_column(String(500), unique=True)
    audio_url: Mapped[Optional[str]] = mapped_column(String(1000))
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Local storage
    audio_local_path: Mapped[Optional[str]] = mapped_column(String(500))
    audio_format: Mapped[Optional[str]] = mapped_column(String(20))
    file_size: Mapped[Optional[int]] = mapped_column(Integer)

    # Duration and analysis
    duration: Mapped[Optional[float]] = mapped_column(Float)  # in seconds
    sample_rate: Mapped[Optional[int]] = mapped_column(Integer)
    channels: Mapped[Optional[int]] = mapped_column(Integer)

    # Processing
    processing_status: Mapped[str] = mapped_column(
        String(50), default=ProcessingStatus.PENDING.value
    )
    processing_error: Mapped[Optional[str]] = mapped_column(Text)
    processing_progress: Mapped[int] = mapped_column(Integer, default=0)

    # Artwork
    episode_artwork_url: Mapped[Optional[str]] = mapped_column(String(1000))

    # Relationships
    podcast: Mapped["Podcast"] = relationship(back_populates="episodes")
    transcription: Mapped[Optional["Transcription"]] = relationship(
        back_populates="episode", uselist=False, cascade="all, delete-orphan"
    )
    highlights: Mapped[list["Highlight"]] = relationship(
        back_populates="episode", cascade="all, delete-orphan"
    )
    videos: Mapped[list["GeneratedVideo"]] = relationship(
        back_populates="episode", cascade="all, delete-orphan"
    )
    clips: Mapped[list["Clip"]] = relationship(
        back_populates="episode", cascade="all, delete-orphan"
    )
