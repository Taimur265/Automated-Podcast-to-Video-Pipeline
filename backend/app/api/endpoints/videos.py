"""
Video generation endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.video import GeneratedVideo, RenderStatus
from app.schemas.video import (
    VideoGenerateRequest,
    VideoResponse,
    VideoListResponse,
)
from app.api.endpoints.auth import get_current_user

router = APIRouter()


@router.post("/generate", response_model=VideoResponse)
async def generate_video(
    request: VideoGenerateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate a video from an episode"""
    # Verify episode access
    result = await db.execute(
        select(Episode)
        .join(Podcast)
        .where(Episode.id == request.episode_id, Podcast.user_id == current_user.id)
    )
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    # Determine dimensions based on format
    dimensions = {
        "landscape": (1920, 1080),
        "portrait": (1080, 1920),
        "square": (1080, 1080)
    }
    width, height = dimensions.get(request.video_format, (1920, 1080))

    # Create video record
    video = GeneratedVideo(
        episode_id=request.episode_id,
        video_type=request.video_type,
        video_format=request.video_format,
        visual_style=request.visual_style,
        style_config=request.style_config,
        width=width,
        height=height,
        title=request.title or episode.title,
        description=request.description or episode.description,
        render_status=RenderStatus.QUEUED.value
    )
    db.add(video)
    await db.commit()
    await db.refresh(video)

    # Start rendering in background
    background_tasks.add_task(render_video, video.id)

    return video


@router.get("/", response_model=VideoListResponse)
async def list_videos(
    episode_id: int = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List generated videos"""
    query = (
        select(GeneratedVideo)
        .join(Episode)
        .join(Podcast)
        .where(Podcast.user_id == current_user.id)
    )

    if episode_id:
        query = query.where(GeneratedVideo.episode_id == episode_id)

    query = query.order_by(GeneratedVideo.created_at.desc())

    result = await db.execute(query)
    videos = result.scalars().all()

    return VideoListResponse(items=videos, total=len(videos))


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(
    video_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get video details"""
    result = await db.execute(
        select(GeneratedVideo)
        .join(Episode)
        .join(Podcast)
        .where(GeneratedVideo.id == video_id, Podcast.user_id == current_user.id)
    )
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    return video


@router.get("/{video_id}/download")
async def download_video(
    video_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Download generated video"""
    result = await db.execute(
        select(GeneratedVideo)
        .join(Episode)
        .join(Podcast)
        .where(GeneratedVideo.id == video_id, Podcast.user_id == current_user.id)
    )
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    if not video.file_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Video not yet rendered"
        )

    return FileResponse(
        video.file_path,
        media_type="video/mp4",
        filename=f"{video.title or 'video'}.mp4"
    )


@router.get("/{video_id}/status")
async def get_render_status(
    video_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get video render status"""
    result = await db.execute(
        select(GeneratedVideo)
        .join(Episode)
        .join(Podcast)
        .where(GeneratedVideo.id == video_id, Podcast.user_id == current_user.id)
    )
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    return {
        "video_id": video.id,
        "status": video.render_status,
        "progress": video.render_progress,
        "error": video.render_error
    }


@router.delete("/{video_id}")
async def delete_video(
    video_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a generated video"""
    result = await db.execute(
        select(GeneratedVideo)
        .join(Episode)
        .join(Podcast)
        .where(GeneratedVideo.id == video_id, Podcast.user_id == current_user.id)
    )
    video = result.scalar_one_or_none()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )

    # Delete file if exists
    if video.file_path:
        import os
        if os.path.exists(video.file_path):
            os.remove(video.file_path)

    await db.delete(video)
    await db.commit()
    return {"message": "Video deleted"}


async def render_video(video_id: int):
    """Background task to render video"""
    from app.services.video_generator import VideoGenerator
    generator = VideoGenerator()
    await generator.render_full_video(video_id)
