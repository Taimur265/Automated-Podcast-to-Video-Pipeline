"""
Pydantic schemas for API validation
"""

from app.schemas.podcast import (
    PodcastCreate,
    PodcastUpdate,
    PodcastResponse,
    PodcastListResponse,
)
from app.schemas.episode import (
    EpisodeCreate,
    EpisodeUpdate,
    EpisodeResponse,
    EpisodeListResponse,
    ProcessingStatusResponse,
)
from app.schemas.transcription import (
    TranscriptionResponse,
    ChapterResponse,
    WordTimestamp,
)
from app.schemas.highlight import (
    HighlightResponse,
    HighlightUpdate,
    HighlightListResponse,
)
from app.schemas.video import (
    VideoGenerateRequest,
    VideoResponse,
    VideoListResponse,
)
from app.schemas.clip import (
    ClipCreate,
    ClipUpdate,
    ClipResponse,
    ClipListResponse,
)
from app.schemas.publishing import (
    PublishingJobCreate,
    PublishingJobResponse,
)
from app.schemas.auth import (
    UserCreate,
    UserResponse,
    Token,
)

__all__ = [
    "PodcastCreate",
    "PodcastUpdate",
    "PodcastResponse",
    "PodcastListResponse",
    "EpisodeCreate",
    "EpisodeUpdate",
    "EpisodeResponse",
    "EpisodeListResponse",
    "ProcessingStatusResponse",
    "TranscriptionResponse",
    "ChapterResponse",
    "WordTimestamp",
    "HighlightResponse",
    "HighlightUpdate",
    "HighlightListResponse",
    "VideoGenerateRequest",
    "VideoResponse",
    "VideoListResponse",
    "ClipCreate",
    "ClipUpdate",
    "ClipResponse",
    "ClipListResponse",
    "PublishingJobCreate",
    "PublishingJobResponse",
    "UserCreate",
    "UserResponse",
    "Token",
]
