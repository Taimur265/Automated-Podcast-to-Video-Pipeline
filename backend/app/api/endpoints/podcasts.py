"""
Podcast management endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.podcast import Podcast
from app.schemas.podcast import (
    PodcastCreate,
    PodcastFromRSS,
    PodcastUpdate,
    PodcastResponse,
    PodcastListResponse,
)
from app.api.endpoints.auth import get_current_user
from app.services.rss_parser import RSSParser

router = APIRouter()


@router.post("/", response_model=PodcastResponse)
async def create_podcast(
    podcast_data: PodcastCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new podcast"""
    podcast = Podcast(
        user_id=current_user.id,
        title=podcast_data.title,
        description=podcast_data.description,
        author=podcast_data.author,
        language=podcast_data.language,
        rss_url=podcast_data.rss_url,
        website_url=podcast_data.website_url
    )
    db.add(podcast)
    await db.commit()
    await db.refresh(podcast)
    return podcast


@router.post("/from-rss", response_model=PodcastResponse)
async def create_podcast_from_rss(
    rss_data: PodcastFromRSS,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a podcast by parsing RSS feed"""
    parser = RSSParser()

    try:
        feed_data = await parser.parse_feed(rss_data.rss_url)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse RSS feed: {str(e)}"
        )

    # Create podcast from feed data
    podcast = Podcast(
        user_id=current_user.id,
        title=feed_data["title"],
        description=feed_data.get("description"),
        author=feed_data.get("author"),
        language=feed_data.get("language", "en"),
        rss_url=rss_data.rss_url,
        website_url=feed_data.get("link"),
        artwork_url=feed_data.get("image"),
        total_episodes=len(feed_data.get("episodes", []))
    )
    db.add(podcast)
    await db.commit()
    await db.refresh(podcast)

    # Sync episodes in background
    background_tasks.add_task(
        sync_podcast_episodes,
        podcast.id,
        feed_data.get("episodes", [])
    )

    return podcast


@router.get("/", response_model=PodcastListResponse)
async def list_podcasts(
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List user's podcasts"""
    offset = (page - 1) * page_size

    # Get total count
    count_result = await db.execute(
        select(func.count(Podcast.id)).where(Podcast.user_id == current_user.id)
    )
    total = count_result.scalar()

    # Get podcasts
    result = await db.execute(
        select(Podcast)
        .where(Podcast.user_id == current_user.id)
        .order_by(Podcast.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    podcasts = result.scalars().all()

    return PodcastListResponse(
        items=podcasts,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{podcast_id}", response_model=PodcastResponse)
async def get_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get podcast details"""
    result = await db.execute(
        select(Podcast).where(
            Podcast.id == podcast_id,
            Podcast.user_id == current_user.id
        )
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    return podcast


@router.patch("/{podcast_id}", response_model=PodcastResponse)
async def update_podcast(
    podcast_id: int,
    update_data: PodcastUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update podcast settings"""
    result = await db.execute(
        select(Podcast).where(
            Podcast.id == podcast_id,
            Podcast.user_id == current_user.id
        )
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    # Update fields
    update_dict = update_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(podcast, field, value)

    await db.commit()
    await db.refresh(podcast)
    return podcast


@router.delete("/{podcast_id}")
async def delete_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a podcast"""
    result = await db.execute(
        select(Podcast).where(
            Podcast.id == podcast_id,
            Podcast.user_id == current_user.id
        )
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    await db.delete(podcast)
    await db.commit()
    return {"message": "Podcast deleted"}


@router.post("/{podcast_id}/sync")
async def sync_podcast(
    podcast_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Sync new episodes from RSS feed"""
    result = await db.execute(
        select(Podcast).where(
            Podcast.id == podcast_id,
            Podcast.user_id == current_user.id
        )
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    if not podcast.rss_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Podcast has no RSS feed URL"
        )

    # Parse and sync in background
    background_tasks.add_task(sync_podcast_from_rss, podcast_id)

    return {"message": "Sync started"}


async def sync_podcast_episodes(podcast_id: int, episodes: list):
    """Background task to sync episodes"""
    from app.database import async_session_maker
    from app.models.episode import Episode

    async with async_session_maker() as db:
        for ep_data in episodes:
            # Check if episode exists
            result = await db.execute(
                select(Episode).where(Episode.guid == ep_data.get("guid"))
            )
            if result.scalar_one_or_none():
                continue

            episode = Episode(
                podcast_id=podcast_id,
                title=ep_data["title"],
                description=ep_data.get("description"),
                guid=ep_data.get("guid"),
                audio_url=ep_data.get("audio_url"),
                published_at=ep_data.get("published_at"),
                duration=ep_data.get("duration"),
                episode_artwork_url=ep_data.get("image")
            )
            db.add(episode)

        await db.commit()


async def sync_podcast_from_rss(podcast_id: int):
    """Background task to sync from RSS"""
    from app.database import async_session_maker

    async with async_session_maker() as db:
        result = await db.execute(select(Podcast).where(Podcast.id == podcast_id))
        podcast = result.scalar_one_or_none()

        if podcast and podcast.rss_url:
            parser = RSSParser()
            feed_data = await parser.parse_feed(podcast.rss_url)
            await sync_podcast_episodes(podcast_id, feed_data.get("episodes", []))

            # Update podcast info
            podcast.last_synced_at = str(datetime.utcnow())
            podcast.total_episodes = len(feed_data.get("episodes", []))
            await db.commit()


from datetime import datetime
