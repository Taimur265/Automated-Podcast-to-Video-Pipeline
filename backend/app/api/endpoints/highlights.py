"""
Highlight detection endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.highlight import Highlight
from app.schemas.highlight import (
    HighlightResponse,
    HighlightUpdate,
    HighlightListResponse,
    HighlightBatchApprove,
)
from app.api.endpoints.auth import get_current_user

router = APIRouter()


@router.get("/episode/{episode_id}", response_model=HighlightListResponse)
async def get_highlights(
    episode_id: int,
    highlight_type: str = None,
    min_score: float = 0,
    approved_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detected highlights for an episode"""
    # Verify access
    ep_result = await db.execute(
        select(Episode)
        .join(Podcast)
        .where(Episode.id == episode_id, Podcast.user_id == current_user.id)
    )
    if not ep_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    # Build query
    query = select(Highlight).where(
        Highlight.episode_id == episode_id,
        Highlight.viral_score >= min_score,
        Highlight.is_rejected == False
    )

    if highlight_type:
        query = query.where(Highlight.highlight_type == highlight_type)

    if approved_only:
        query = query.where(Highlight.is_approved == True)

    query = query.order_by(Highlight.viral_score.desc())

    result = await db.execute(query)
    highlights = result.scalars().all()

    return HighlightListResponse(
        items=highlights,
        total=len(highlights),
        episode_id=episode_id
    )


@router.get("/{highlight_id}", response_model=HighlightResponse)
async def get_highlight(
    highlight_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific highlight"""
    result = await db.execute(
        select(Highlight)
        .join(Episode)
        .join(Podcast)
        .where(Highlight.id == highlight_id, Podcast.user_id == current_user.id)
    )
    highlight = result.scalar_one_or_none()

    if not highlight:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Highlight not found"
        )

    return highlight


@router.patch("/{highlight_id}", response_model=HighlightResponse)
async def update_highlight(
    highlight_id: int,
    update_data: HighlightUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update highlight (approve/reject/adjust boundaries)"""
    result = await db.execute(
        select(Highlight)
        .join(Episode)
        .join(Podcast)
        .where(Highlight.id == highlight_id, Podcast.user_id == current_user.id)
    )
    highlight = result.scalar_one_or_none()

    if not highlight:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Highlight not found"
        )

    update_dict = update_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(highlight, field, value)

    await db.commit()
    await db.refresh(highlight)
    return highlight


@router.post("/batch-approve")
async def batch_approve_highlights(
    batch_data: HighlightBatchApprove,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Approve or reject multiple highlights at once"""
    result = await db.execute(
        select(Highlight)
        .join(Episode)
        .join(Podcast)
        .where(
            Highlight.id.in_(batch_data.highlight_ids),
            Podcast.user_id == current_user.id
        )
    )
    highlights = result.scalars().all()

    for highlight in highlights:
        if batch_data.approved:
            highlight.is_approved = True
            highlight.is_rejected = False
        else:
            highlight.is_rejected = True
            highlight.is_approved = False

    await db.commit()

    return {
        "message": f"Updated {len(highlights)} highlights",
        "approved": batch_data.approved
    }


@router.post("/{highlight_id}/generate-clip")
async def generate_clip_from_highlight(
    highlight_id: int,
    video_format: str = "portrait",
    background_tasks: BackgroundTasks = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate a clip from a highlight"""
    result = await db.execute(
        select(Highlight)
        .join(Episode)
        .join(Podcast)
        .where(Highlight.id == highlight_id, Podcast.user_id == current_user.id)
    )
    highlight = result.scalar_one_or_none()

    if not highlight:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Highlight not found"
        )

    # Create clip
    from app.models.clip import Clip
    clip = Clip(
        episode_id=highlight.episode_id,
        highlight_id=highlight.id,
        start_time=highlight.adjusted_start or highlight.start_time,
        end_time=highlight.adjusted_end or highlight.end_time,
        title=highlight.quote_text[:100] if highlight.quote_text else f"Clip from {highlight.highlight_type}",
        video_format=video_format
    )
    db.add(clip)
    highlight.clip_generated = True
    await db.commit()
    await db.refresh(clip)

    # Generate video in background
    if background_tasks:
        background_tasks.add_task(generate_clip_video, clip.id)

    return {"message": "Clip created", "clip_id": clip.id}


async def generate_clip_video(clip_id: int):
    """Background task to generate clip video"""
    from app.services.video_generator import VideoGenerator
    generator = VideoGenerator()
    await generator.generate_clip(clip_id)
