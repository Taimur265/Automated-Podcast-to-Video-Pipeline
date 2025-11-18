"""
Episode management endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, UploadFile, File
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode, ProcessingStatus
from app.schemas.episode import (
    EpisodeCreate,
    EpisodeUpdate,
    EpisodeResponse,
    EpisodeListResponse,
    ProcessingStatusResponse,
    EpisodeProcessRequest,
)
from app.api.endpoints.auth import get_current_user
from app.services.processing_pipeline import ProcessingPipeline

router = APIRouter()


@router.post("/", response_model=EpisodeResponse)
async def create_episode(
    episode_data: EpisodeCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new episode manually"""
    # Verify podcast ownership
    result = await db.execute(
        select(Podcast).where(
            Podcast.id == episode_data.podcast_id,
            Podcast.user_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    episode = Episode(
        podcast_id=episode_data.podcast_id,
        title=episode_data.title,
        description=episode_data.description,
        episode_number=episode_data.episode_number,
        season_number=episode_data.season_number,
        audio_url=episode_data.audio_url
    )
    db.add(episode)
    await db.commit()
    await db.refresh(episode)
    return episode


@router.post("/upload", response_model=EpisodeResponse)
async def upload_episode(
    podcast_id: int,
    title: str,
    file: UploadFile = File(...),
    description: str = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload an episode audio file"""
    # Verify podcast ownership
    result = await db.execute(
        select(Podcast).where(
            Podcast.id == podcast_id,
            Podcast.user_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    # Save file
    from app.services.storage import StorageService
    storage = StorageService()
    file_path = await storage.save_audio_file(file, podcast_id)

    episode = Episode(
        podcast_id=podcast_id,
        title=title,
        description=description,
        audio_local_path=file_path,
        audio_format=file.content_type,
        file_size=file.size
    )
    db.add(episode)
    await db.commit()
    await db.refresh(episode)
    return episode


@router.get("/", response_model=EpisodeListResponse)
async def list_episodes(
    podcast_id: int = None,
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List episodes, optionally filtered by podcast"""
    offset = (page - 1) * page_size

    # Build query
    query = select(Episode).join(Podcast).where(Podcast.user_id == current_user.id)

    if podcast_id:
        query = query.where(Episode.podcast_id == podcast_id)

    # Get total count
    count_query = select(func.count(Episode.id)).join(Podcast).where(
        Podcast.user_id == current_user.id
    )
    if podcast_id:
        count_query = count_query.where(Episode.podcast_id == podcast_id)

    count_result = await db.execute(count_query)
    total = count_result.scalar()

    # Get episodes
    result = await db.execute(
        query.order_by(Episode.published_at.desc().nullsfirst())
        .offset(offset)
        .limit(page_size)
    )
    episodes = result.scalars().all()

    return EpisodeListResponse(
        items=episodes,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{episode_id}", response_model=EpisodeResponse)
async def get_episode(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get episode details"""
    result = await db.execute(
        select(Episode)
        .join(Podcast)
        .where(Episode.id == episode_id, Podcast.user_id == current_user.id)
    )
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    return episode


@router.patch("/{episode_id}", response_model=EpisodeResponse)
async def update_episode(
    episode_id: int,
    update_data: EpisodeUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update episode information"""
    result = await db.execute(
        select(Episode)
        .join(Podcast)
        .where(Episode.id == episode_id, Podcast.user_id == current_user.id)
    )
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    update_dict = update_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(episode, field, value)

    await db.commit()
    await db.refresh(episode)
    return episode


@router.delete("/{episode_id}")
async def delete_episode(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete an episode"""
    result = await db.execute(
        select(Episode)
        .join(Podcast)
        .where(Episode.id == episode_id, Podcast.user_id == current_user.id)
    )
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    await db.delete(episode)
    await db.commit()
    return {"message": "Episode deleted"}


@router.post("/{episode_id}/process")
async def start_processing(
    episode_id: int,
    process_config: EpisodeProcessRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Start processing an episode"""
    result = await db.execute(
        select(Episode)
        .join(Podcast)
        .where(Episode.id == episode_id, Podcast.user_id == current_user.id)
    )
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    if episode.processing_status not in [ProcessingStatus.PENDING.value, ProcessingStatus.FAILED.value]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Episode is already {episode.processing_status}"
        )

    # Start processing in background
    background_tasks.add_task(
        process_episode,
        episode_id,
        process_config.transcribe,
        process_config.detect_highlights,
        process_config.generate_chapters
    )

    episode.processing_status = ProcessingStatus.DOWNLOADING.value
    await db.commit()

    return {"message": "Processing started", "episode_id": episode_id}


@router.get("/{episode_id}/status", response_model=ProcessingStatusResponse)
async def get_processing_status(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get episode processing status"""
    result = await db.execute(
        select(Episode)
        .join(Podcast)
        .where(Episode.id == episode_id, Podcast.user_id == current_user.id)
    )
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    return ProcessingStatusResponse(
        episode_id=episode.id,
        status=episode.processing_status,
        progress=episode.processing_progress,
        error=episode.processing_error,
        current_step=episode.processing_status
    )


async def process_episode(
    episode_id: int,
    transcribe: bool,
    detect_highlights: bool,
    generate_chapters: bool
):
    """Background task to process episode"""
    pipeline = ProcessingPipeline()
    await pipeline.process(
        episode_id,
        transcribe=transcribe,
        detect_highlights=detect_highlights,
        generate_chapters=generate_chapters
    )
