"""
Storage service for managing audio and video files
"""

import os
import aiofiles
import httpx
from pathlib import Path
from typing import Optional
from fastapi import UploadFile
import structlog

from app.config import get_settings

settings = get_settings()
logger = structlog.get_logger()


class StorageService:
    """Manage file storage for audio and video content"""

    def __init__(self):
        self.base_path = Path(settings.LOCAL_STORAGE_PATH)
        self._ensure_directories()

    def _ensure_directories(self):
        """Create necessary storage directories"""
        directories = [
            self.base_path / "audio",
            self.base_path / "video",
            self.base_path / "thumbnails",
            self.base_path / "temp",
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    async def save_audio_file(self, file: UploadFile, podcast_id: int) -> str:
        """Save uploaded audio file"""
        # Create podcast directory
        podcast_dir = self.base_path / "audio" / str(podcast_id)
        podcast_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename
        filename = f"{file.filename}"
        file_path = podcast_dir / filename

        # Save file
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            await f.write(content)

        logger.info("Audio file saved", path=str(file_path))
        return str(file_path)

    async def download_audio(
        self,
        url: str,
        podcast_id: int,
        episode_id: int
    ) -> str:
        """Download audio file from URL"""
        podcast_dir = self.base_path / "audio" / str(podcast_id)
        podcast_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename from URL or episode ID
        ext = self._get_extension(url)
        filename = f"episode_{episode_id}{ext}"
        file_path = podcast_dir / filename

        # Download file
        async with httpx.AsyncClient() as client:
            async with client.stream("GET", url, follow_redirects=True) as response:
                response.raise_for_status()

                async with aiofiles.open(file_path, "wb") as f:
                    async for chunk in response.aiter_bytes(chunk_size=8192):
                        await f.write(chunk)

        logger.info("Audio downloaded", url=url, path=str(file_path))
        return str(file_path)

    def _get_extension(self, url: str) -> str:
        """Get file extension from URL"""
        path = url.split("?")[0]  # Remove query params
        ext = Path(path).suffix.lower()
        if ext in [".mp3", ".m4a", ".wav", ".ogg", ".aac"]:
            return ext
        return ".mp3"  # Default

    def get_video_path(self, episode_id: int, video_type: str, format: str) -> str:
        """Get path for video output"""
        video_dir = self.base_path / "video" / str(episode_id)
        video_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{video_type}_{format}.mp4"
        return str(video_dir / filename)

    def get_clip_path(self, episode_id: int, clip_id: int) -> str:
        """Get path for clip output"""
        clip_dir = self.base_path / "video" / str(episode_id) / "clips"
        clip_dir.mkdir(parents=True, exist_ok=True)

        filename = f"clip_{clip_id}.mp4"
        return str(clip_dir / filename)

    def get_thumbnail_path(self, content_type: str, content_id: int) -> str:
        """Get path for thumbnail"""
        thumb_dir = self.base_path / "thumbnails"
        filename = f"{content_type}_{content_id}.jpg"
        return str(thumb_dir / filename)

    def get_temp_path(self, filename: str) -> str:
        """Get path in temp directory"""
        return str(self.base_path / "temp" / filename)

    async def delete_file(self, path: str):
        """Delete a file"""
        if os.path.exists(path):
            os.remove(path)
            logger.info("File deleted", path=path)

    def get_file_size(self, path: str) -> Optional[int]:
        """Get file size in bytes"""
        if os.path.exists(path):
            return os.path.getsize(path)
        return None
