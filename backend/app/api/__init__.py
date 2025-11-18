"""
API router aggregation
"""

from fastapi import APIRouter

from app.api.endpoints import podcasts, episodes, transcriptions, highlights, videos, clips, publishing, templates, auth

router = APIRouter()

router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
router.include_router(podcasts.router, prefix="/podcasts", tags=["Podcasts"])
router.include_router(episodes.router, prefix="/episodes", tags=["Episodes"])
router.include_router(transcriptions.router, prefix="/transcriptions", tags=["Transcriptions"])
router.include_router(highlights.router, prefix="/highlights", tags=["Highlights"])
router.include_router(videos.router, prefix="/videos", tags=["Videos"])
router.include_router(clips.router, prefix="/clips", tags=["Clips"])
router.include_router(publishing.router, prefix="/publishing", tags=["Publishing"])
router.include_router(templates.router, prefix="/templates", tags=["Templates"])
