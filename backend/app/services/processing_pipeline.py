"""
Main processing pipeline for episodes
"""

import structlog

from app.database import async_session_maker
from app.models.episode import Episode, ProcessingStatus
from app.services.storage import StorageService
from app.services.transcription import TranscriptionService
from app.services.highlight_detector import HighlightDetector

logger = structlog.get_logger()


class ProcessingPipeline:
    """Orchestrate the full episode processing pipeline"""

    def __init__(self):
        self.storage = StorageService()
        self.transcription_service = TranscriptionService()
        self.highlight_detector = HighlightDetector()

    async def process(
        self,
        episode_id: int,
        transcribe: bool = True,
        detect_highlights: bool = True,
        generate_chapters: bool = True
    ):
        """Run the full processing pipeline for an episode"""
        logger.info("Starting processing pipeline", episode_id=episode_id)

        async with async_session_maker() as db:
            from sqlalchemy import select

            # Get episode
            result = await db.execute(
                select(Episode).where(Episode.id == episode_id)
            )
            episode = result.scalar_one_or_none()

            if not episode:
                logger.error("Episode not found", episode_id=episode_id)
                return

            try:
                # Step 1: Download audio if needed
                await self._update_status(
                    episode_id,
                    ProcessingStatus.DOWNLOADING,
                    0
                )

                if not episode.audio_local_path and episode.audio_url:
                    audio_path = await self.storage.download_audio(
                        episode.audio_url,
                        episode.podcast_id,
                        episode.id
                    )
                    episode.audio_local_path = audio_path

                    # Get audio metadata
                    await self._analyze_audio(episode)
                    await db.commit()

                elif not episode.audio_local_path:
                    raise ValueError("No audio source available")

                # Step 2: Transcribe
                if transcribe:
                    await self._update_status(
                        episode_id,
                        ProcessingStatus.TRANSCRIBING,
                        25
                    )

                    transcription_id = await self.transcription_service.transcribe(
                        episode_id
                    )
                    logger.info(
                        "Transcription completed",
                        episode_id=episode_id,
                        transcription_id=transcription_id
                    )

                # Step 3: Analyze and detect highlights
                if detect_highlights:
                    await self._update_status(
                        episode_id,
                        ProcessingStatus.ANALYZING,
                        60
                    )

                    highlight_ids = await self.highlight_detector.detect_highlights(
                        episode_id
                    )
                    logger.info(
                        "Highlights detected",
                        episode_id=episode_id,
                        count=len(highlight_ids)
                    )

                # Step 4: Complete
                await self._update_status(
                    episode_id,
                    ProcessingStatus.COMPLETED,
                    100
                )

                logger.info("Processing pipeline completed", episode_id=episode_id)

            except Exception as e:
                logger.exception("Processing pipeline failed", episode_id=episode_id)
                await self._update_status(
                    episode_id,
                    ProcessingStatus.FAILED,
                    0,
                    str(e)
                )

    async def _update_status(
        self,
        episode_id: int,
        status: ProcessingStatus,
        progress: int,
        error: str = None
    ):
        """Update episode processing status"""
        async with async_session_maker() as db:
            from sqlalchemy import select

            result = await db.execute(
                select(Episode).where(Episode.id == episode_id)
            )
            episode = result.scalar_one_or_none()

            if episode:
                episode.processing_status = status.value
                episode.processing_progress = progress
                if error:
                    episode.processing_error = error
                await db.commit()

    async def _analyze_audio(self, episode: Episode):
        """Analyze audio file and update metadata"""
        try:
            from pydub import AudioSegment

            audio = AudioSegment.from_file(episode.audio_local_path)

            episode.duration = len(audio) / 1000.0  # Convert ms to seconds
            episode.sample_rate = audio.frame_rate
            episode.channels = audio.channels

            import os
            episode.file_size = os.path.getsize(episode.audio_local_path)

            # Determine format
            ext = os.path.splitext(episode.audio_local_path)[1].lower()
            episode.audio_format = ext.lstrip('.')

        except Exception as e:
            logger.warning(
                "Could not analyze audio",
                episode_id=episode.id,
                error=str(e)
            )
