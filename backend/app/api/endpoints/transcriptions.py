"""
Transcription endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.transcription import Transcription, TranscriptionWord
from app.schemas.transcription import (
    TranscriptionResponse,
    TranscriptionUpdateSpeakers,
    WordTimestamp,
)
from app.api.endpoints.auth import get_current_user

router = APIRouter()


@router.get("/episode/{episode_id}", response_model=TranscriptionResponse)
async def get_transcription(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get transcription for an episode"""
    result = await db.execute(
        select(Transcription)
        .join(Episode)
        .join(Podcast)
        .where(
            Transcription.episode_id == episode_id,
            Podcast.user_id == current_user.id
        )
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcription not found"
        )

    return transcription


@router.get("/episode/{episode_id}/words", response_model=list[WordTimestamp])
async def get_word_timestamps(
    episode_id: int,
    start_time: float = 0,
    end_time: float = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get word-level timestamps for an episode"""
    # Verify access
    result = await db.execute(
        select(Transcription)
        .join(Episode)
        .join(Podcast)
        .where(
            Transcription.episode_id == episode_id,
            Podcast.user_id == current_user.id
        )
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcription not found"
        )

    # Get words
    query = select(TranscriptionWord).where(
        TranscriptionWord.transcription_id == transcription.id,
        TranscriptionWord.start_time >= start_time
    )

    if end_time:
        query = query.where(TranscriptionWord.end_time <= end_time)

    query = query.order_by(TranscriptionWord.word_index)

    result = await db.execute(query)
    words = result.scalars().all()

    return [
        WordTimestamp(
            word=w.word,
            start_time=w.start_time,
            end_time=w.end_time,
            confidence=w.confidence,
            speaker_id=w.speaker_id
        )
        for w in words
    ]


@router.patch("/episode/{episode_id}/speakers")
async def update_speaker_labels(
    episode_id: int,
    speaker_data: TranscriptionUpdateSpeakers,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update speaker labels for a transcription"""
    result = await db.execute(
        select(Transcription)
        .join(Episode)
        .join(Podcast)
        .where(
            Transcription.episode_id == episode_id,
            Podcast.user_id == current_user.id
        )
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcription not found"
        )

    transcription.speaker_labels = speaker_data.speaker_labels
    await db.commit()

    return {"message": "Speaker labels updated"}


@router.get("/episode/{episode_id}/chapters")
async def get_chapters(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detected chapters for an episode"""
    result = await db.execute(
        select(Transcription)
        .join(Episode)
        .join(Podcast)
        .where(
            Transcription.episode_id == episode_id,
            Podcast.user_id == current_user.id
        )
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcription not found"
        )

    return {
        "episode_id": episode_id,
        "chapters": transcription.chapters or []
    }


@router.get("/episode/{episode_id}/export")
async def export_transcription(
    episode_id: int,
    format: str = "txt",  # txt, srt, vtt, json
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Export transcription in various formats"""
    result = await db.execute(
        select(Transcription)
        .join(Episode)
        .join(Podcast)
        .where(
            Transcription.episode_id == episode_id,
            Podcast.user_id == current_user.id
        )
    )
    transcription = result.scalar_one_or_none()

    if not transcription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcription not found"
        )

    if format == "txt":
        return {"content": transcription.full_text, "format": "txt"}
    elif format == "json":
        # Get words for JSON export
        words_result = await db.execute(
            select(TranscriptionWord)
            .where(TranscriptionWord.transcription_id == transcription.id)
            .order_by(TranscriptionWord.word_index)
        )
        words = words_result.scalars().all()

        return {
            "content": {
                "text": transcription.full_text,
                "words": [
                    {
                        "word": w.word,
                        "start": w.start_time,
                        "end": w.end_time,
                        "speaker": w.speaker_id
                    }
                    for w in words
                ]
            },
            "format": "json"
        }
    elif format in ["srt", "vtt"]:
        # Generate subtitle format
        from app.services.transcription import TranscriptionService
        service = TranscriptionService()
        content = await service.export_subtitles(transcription.id, format)
        return {"content": content, "format": format}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported format: {format}"
        )
