"""
Transcription schemas
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class WordTimestamp(BaseModel):
    """Schema for word with timestamp"""
    word: str
    start_time: float
    end_time: float
    confidence: float
    speaker_id: Optional[str] = None


class ChapterResponse(BaseModel):
    """Schema for chapter"""
    title: str
    start_time: float
    end_time: float
    summary: Optional[str] = None


class TranscriptionResponse(BaseModel):
    """Schema for transcription response"""
    id: int
    episode_id: int
    full_text: str
    detected_language: str
    num_speakers: int
    speaker_labels: Optional[dict]
    chapters: Optional[list[ChapterResponse]]
    keywords: Optional[list[str]]
    topics: Optional[list[str]]
    generated_show_notes: Optional[str]
    generated_summary: Optional[str]
    overall_confidence: float
    word_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class TranscriptionUpdateSpeakers(BaseModel):
    """Schema for updating speaker labels"""
    speaker_labels: dict[str, str]  # {"speaker_0": "Host Name", ...}
