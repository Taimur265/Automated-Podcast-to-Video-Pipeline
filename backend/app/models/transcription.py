"""
Transcription models
"""

from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, Float, Integer, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.episode import Episode


class Transcription(Base):
    """Episode transcription with metadata"""

    __tablename__ = "transcriptions"

    # Foreign keys
    episode_id: Mapped[int] = mapped_column(ForeignKey("episodes.id"), unique=True, nullable=False)

    # Full text
    full_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Language detection
    detected_language: Mapped[str] = mapped_column(String(10), default="en")
    language_confidence: Mapped[float] = mapped_column(Float, default=1.0)

    # Speaker info
    num_speakers: Mapped[int] = mapped_column(Integer, default=1)
    speaker_labels: Mapped[Optional[dict]] = mapped_column(JSON)  # {"speaker_0": "Host Name", ...}

    # Chapters
    chapters: Mapped[Optional[list]] = mapped_column(JSON)  # [{start, end, title}, ...]

    # Keywords and topics
    keywords: Mapped[Optional[list]] = mapped_column(JSON)  # ["keyword1", "keyword2", ...]
    topics: Mapped[Optional[list]] = mapped_column(JSON)  # ["topic1", "topic2", ...]

    # Show notes
    generated_show_notes: Mapped[Optional[str]] = mapped_column(Text)
    generated_summary: Mapped[Optional[str]] = mapped_column(Text)

    # Quality metrics
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    word_count: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    episode: Mapped["Episode"] = relationship(back_populates="transcription")
    words: Mapped[list["TranscriptionWord"]] = relationship(
        back_populates="transcription", cascade="all, delete-orphan"
    )


class TranscriptionWord(Base):
    """Individual word with timing and metadata"""

    __tablename__ = "transcription_words"

    # Foreign keys
    transcription_id: Mapped[int] = mapped_column(ForeignKey("transcriptions.id"), nullable=False)

    # Word data
    word: Mapped[str] = mapped_column(String(255), nullable=False)
    start_time: Mapped[float] = mapped_column(Float, nullable=False)
    end_time: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)

    # Speaker
    speaker_id: Mapped[Optional[str]] = mapped_column(String(50))

    # Position
    word_index: Mapped[int] = mapped_column(Integer, nullable=False)
    sentence_index: Mapped[Optional[int]] = mapped_column(Integer)
    paragraph_index: Mapped[Optional[int]] = mapped_column(Integer)

    # Relationships
    transcription: Mapped["Transcription"] = relationship(back_populates="words")
