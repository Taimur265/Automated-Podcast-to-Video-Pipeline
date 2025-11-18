"""
Clip management endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.clip import Clip
from app.schemas.clip import (
    ClipCreate,
    ClipUpdate,
    ClipResponse,
    ClipListResponse,
    ClipBatchGenerate,
)
from app.api.endpoints.auth import get_current_user

router = APIRouter()


@router.post("/", response_model=ClipResponse)
async def create_clip(
    clip_data: ClipCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new clip"""
    # Verify episode access
    result = await db.execute(
        select(Episode)
        .join(Podcast)
        .where(Episode.id == clip_data.episode_id, Podcast.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    clip = Clip(
        episode_id=clip_data.episode_id,
        highlight_id=clip_data.highlight_id,
        start_time=clip_data.start_time,
        end_time=clip_data.end_time,
        title=clip_data.title,
        caption_text=clip_data.caption_text,
        video_format=clip_data.video_format,
        visual_style=clip_data.visual_style
    )
    db.add(clip)
    await db.commit()
    await db.refresh(clip)

    # Generate video in background
    background_tasks.add_task(generate_clip_video, clip.id)

    return clip


@router.post("/batch", response_model=list[ClipResponse])
async def batch_generate_clips(
    batch_data: ClipBatchGenerate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate multiple clips from highlights"""
    from app.models.highlight import Highlight

    # Verify episode access
    result = await db.execute(
        select(Episode)
        .join(Podcast)
        .where(Episode.id == batch_data.episode_id, Podcast.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    # Get highlights
    result = await db.execute(
        select(Highlight).where(Highlight.id.in_(batch_data.highlight_ids))
    )
    highlights = result.scalars().all()

    clips = []
    for highlight in highlights:
        clip = Clip(
            episode_id=batch_data.episode_id,
            highlight_id=highlight.id,
            start_time=highlight.adjusted_start or highlight.start_time,
            end_time=highlight.adjusted_end or highlight.end_time,
            title=highlight.quote_text[:100] if highlight.quote_text else f"Clip {highlight.id}",
            video_format=batch_data.video_format,
            visual_style=batch_data.visual_style
        )
        db.add(clip)
        clips.append(clip)
        highlight.clip_generated = True

    await db.commit()

    # Generate videos in background
    for clip in clips:
        await db.refresh(clip)
        background_tasks.add_task(generate_clip_video, clip.id)

    return clips


@router.get("/", response_model=ClipListResponse)
async def list_clips(
    episode_id: int = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List clips"""
    query = (
        select(Clip)
        .join(Episode)
        .join(Podcast)
        .where(Podcast.user_id == current_user.id)
    )

    if episode_id:
        query = query.where(Clip.episode_id == episode_id)

    query = query.order_by(Clip.created_at.desc())

    result = await db.execute(query)
    clips = result.scalars().all()

    return ClipListResponse(items=clips, total=len(clips))


@router.get("/{clip_id}", response_model=ClipResponse)
async def get_clip(
    clip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get clip details"""
    result = await db.execute(
        select(Clip)
        .join(Episode)
        .join(Podcast)
        .where(Clip.id == clip_id, Podcast.user_id == current_user.id)
    )
    clip = result.scalar_one_or_none()

    if not clip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clip not found"
        )

    return clip


@router.patch("/{clip_id}", response_model=ClipResponse)
async def update_clip(
    clip_id: int,
    update_data: ClipUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update clip details"""
    result = await db.execute(
        select(Clip)
        .join(Episode)
        .join(Podcast)
        .where(Clip.id == clip_id, Podcast.user_id == current_user.id)
    )
    clip = result.scalar_one_or_none()

    if not clip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clip not found"
        )

    update_dict = update_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(clip, field, value)

    await db.commit()
    await db.refresh(clip)
    return clip


@router.get("/{clip_id}/download")
async def download_clip(
    clip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Download clip video"""
    result = await db.execute(
        select(Clip)
        .join(Episode)
        .join(Podcast)
        .where(Clip.id == clip_id, Podcast.user_id == current_user.id)
    )
    clip = result.scalar_one_or_none()

    if not clip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clip not found"
        )

    if not clip.video_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Clip video not yet generated"
        )

    return FileResponse(
        clip.video_path,
        media_type="video/mp4",
        filename=f"{clip.title}.mp4"
    )


@router.delete("/{clip_id}")
async def delete_clip(
    clip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a clip"""
    result = await db.execute(
        select(Clip)
        .join(Episode)
        .join(Podcast)
        .where(Clip.id == clip_id, Podcast.user_id == current_user.id)
    )
    clip = result.scalar_one_or_none()

    if not clip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clip not found"
        )

    # Delete video file if exists
    if clip.video_path:
        import os
        if os.path.exists(clip.video_path):
            os.remove(clip.video_path)

    await db.delete(clip)
    await db.commit()
    return {"message": "Clip deleted"}


async def generate_clip_video(clip_id: int):
    """Background task to generate clip video"""
    from app.services.video_generator import VideoGenerator
    generator = VideoGenerator()
    await generator.generate_clip(clip_id)
