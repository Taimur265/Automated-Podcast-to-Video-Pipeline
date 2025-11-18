"""
Publishing endpoints
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.clip import Clip
from app.models.video import GeneratedVideo
from app.models.publishing import PublishingJob
from app.schemas.publishing import (
    PublishingJobCreate,
    PublishingJobResponse,
    PublishingJobListResponse,
    PublishNowRequest,
)
from app.api.endpoints.auth import get_current_user

router = APIRouter()


@router.post("/schedule", response_model=PublishingJobResponse)
async def schedule_publishing(
    job_data: PublishingJobCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Schedule content for publishing"""
    # Verify content ownership
    if job_data.clip_id:
        result = await db.execute(
            select(Clip)
            .join(Episode)
            .join(Podcast)
            .where(Clip.id == job_data.clip_id, Podcast.user_id == current_user.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clip not found"
            )
    elif job_data.video_id:
        result = await db.execute(
            select(GeneratedVideo)
            .join(Episode)
            .join(Podcast)
            .where(GeneratedVideo.id == job_data.video_id, Podcast.user_id == current_user.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Video not found"
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must specify clip_id or video_id"
        )

    job = PublishingJob(
        clip_id=job_data.clip_id,
        video_id=job_data.video_id,
        platform=job_data.platform,
        scheduled_time=job_data.scheduled_time,
        title=job_data.title,
        description=job_data.description,
        tags=job_data.tags,
        status="scheduled" if job_data.scheduled_time else "pending"
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    return job


@router.post("/publish-now", response_model=PublishingJobResponse)
async def publish_now(
    request: PublishNowRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Publish content immediately"""
    # Verify content ownership (same as schedule)
    if request.clip_id:
        result = await db.execute(
            select(Clip)
            .join(Episode)
            .join(Podcast)
            .where(Clip.id == request.clip_id, Podcast.user_id == current_user.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clip not found"
            )
    elif request.video_id:
        result = await db.execute(
            select(GeneratedVideo)
            .join(Episode)
            .join(Podcast)
            .where(GeneratedVideo.id == request.video_id, Podcast.user_id == current_user.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Video not found"
            )

    job = PublishingJob(
        clip_id=request.clip_id,
        video_id=request.video_id,
        platform=request.platform,
        title=request.title,
        description=request.description,
        tags=request.tags,
        status="publishing"
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Start publishing in background
    background_tasks.add_task(execute_publishing, job.id)

    return job


@router.get("/", response_model=PublishingJobListResponse)
async def list_publishing_jobs(
    status: str = None,
    platform: str = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List publishing jobs"""
    # Complex query to filter by user ownership
    query = select(PublishingJob)

    if status:
        query = query.where(PublishingJob.status == status)

    if platform:
        query = query.where(PublishingJob.platform == platform)

    query = query.order_by(PublishingJob.created_at.desc())

    result = await db.execute(query)
    jobs = result.scalars().all()

    # Filter by user ownership
    user_jobs = []
    for job in jobs:
        if job.clip_id:
            clip_result = await db.execute(
                select(Clip)
                .join(Episode)
                .join(Podcast)
                .where(Clip.id == job.clip_id, Podcast.user_id == current_user.id)
            )
            if clip_result.scalar_one_or_none():
                user_jobs.append(job)
        elif job.video_id:
            video_result = await db.execute(
                select(GeneratedVideo)
                .join(Episode)
                .join(Podcast)
                .where(GeneratedVideo.id == job.video_id, Podcast.user_id == current_user.id)
            )
            if video_result.scalar_one_or_none():
                user_jobs.append(job)

    return PublishingJobListResponse(items=user_jobs, total=len(user_jobs))


@router.get("/{job_id}", response_model=PublishingJobResponse)
async def get_publishing_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get publishing job details"""
    result = await db.execute(
        select(PublishingJob).where(PublishingJob.id == job_id)
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Publishing job not found"
        )

    return job


@router.delete("/{job_id}")
async def cancel_publishing_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Cancel a scheduled publishing job"""
    result = await db.execute(
        select(PublishingJob).where(PublishingJob.id == job_id)
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Publishing job not found"
        )

    if job.status not in ["pending", "scheduled"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel job with status: {job.status}"
        )

    await db.delete(job)
    await db.commit()
    return {"message": "Publishing job cancelled"}


async def execute_publishing(job_id: int):
    """Background task to execute publishing"""
    from app.services.publisher import PublishingService
    service = PublishingService()
    await service.publish(job_id)
