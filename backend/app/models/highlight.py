"""
Highlight detection model
"""

from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, Float, Integer, ForeignKey, Boolean, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.episode import Episode
    from app.models.clip import Clip


class HighlightType(str, enum.Enum):
    """Types of detected highlights"""
    FUNNY = "funny"
    INSIGHTFUL = "insightful"
    CONTROVERSIAL = "controversial"
    EMOTIONAL = "emotional"
    QUOTABLE = "quotable"
    INTRO = "intro"
    CLIMAX = "climax"
    KEY_POINT = "key_point"


class Highlight(Base):
    """Detected highlight/interesting moment in episode"""

    __tablename__ = "highlights"

    # Foreign keys
    episode_id: Mapped[int] = mapped_column(ForeignKey("episodes.id"), nullable=False)

    # Timing
    start_time: Mapped[float] = mapped_column(Float, nullable=False)
    end_time: Mapped[float] = mapped_column(Float, nullable=False)

    # Classification
    highlight_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # Content
    quote_text: Mapped[Optional[str]] = mapped_column(Text)
    context: Mapped[Optional[str]] = mapped_column(Text)
    speaker_id: Mapped[Optional[str]] = mapped_column(String(50))

    # Scores
    viral_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-1
    energy_level: Mapped[float] = mapped_column(Float, default=0.5)  # 0-1
    engagement_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-1
    confidence: Mapped[float] = mapped_column(Float, default=0.0)  # 0-1

    # Analysis details
    emotion_detected: Mapped[Optional[str]] = mapped_column(String(50))
    laughter_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    applause_detected: Mapped[bool] = mapped_column(Boolean, default=False)

    # Status
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    is_rejected: Mapped[bool] = mapped_column(Boolean, default=False)
    clip_generated: Mapped[bool] = mapped_column(Boolean, default=False)

    # User adjustments
    adjusted_start: Mapped[Optional[float]] = mapped_column(Float)
    adjusted_end: Mapped[Optional[float]] = mapped_column(Float)

    # Relationships
    episode: Mapped["Episode"] = relationship(back_populates="highlights")
    clips: Mapped[list["Clip"]] = relationship(back_populates="highlight")
