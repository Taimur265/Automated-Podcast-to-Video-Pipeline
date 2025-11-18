"""
Transcription service using Whisper
"""

import os
from typing import Optional
import structlog
import numpy as np

from app.config import get_settings
from app.database import async_session_maker
from app.models.transcription import Transcription, TranscriptionWord
from app.models.episode import Episode

settings = get_settings()
logger = structlog.get_logger()


class TranscriptionService:
    """Transcribe audio using Whisper with speaker diarization"""

    def __init__(self):
        self.model = None
        self.model_name = settings.WHISPER_MODEL

    async def transcribe(self, episode_id: int) -> int:
        """Transcribe an episode and return transcription ID"""
        logger.info("Starting transcription", episode_id=episode_id)

        async with async_session_maker() as db:
            # Get episode
            from sqlalchemy import select
            result = await db.execute(
                select(Episode).where(Episode.id == episode_id)
            )
            episode = result.scalar_one_or_none()

            if not episode or not episode.audio_local_path:
                raise ValueError(f"Episode {episode_id} not found or has no audio")

            # Load audio
            audio_path = episode.audio_local_path

            # Transcribe
            if settings.USE_FASTER_WHISPER:
                segments, info = await self._transcribe_faster_whisper(audio_path)
            else:
                segments, info = await self._transcribe_whisper(audio_path)

            # Create transcription record
            full_text = " ".join([seg["text"] for seg in segments])

            transcription = Transcription(
                episode_id=episode_id,
                full_text=full_text,
                detected_language=info.get("language", "en"),
                language_confidence=info.get("language_probability", 1.0),
                num_speakers=1,  # Will be updated with diarization
                word_count=len(full_text.split()),
                overall_confidence=info.get("avg_confidence", 0.9)
            )
            db.add(transcription)
            await db.commit()
            await db.refresh(transcription)

            # Store word-level timestamps
            word_index = 0
            for seg in segments:
                for word_data in seg.get("words", []):
                    word = TranscriptionWord(
                        transcription_id=transcription.id,
                        word=word_data["word"],
                        start_time=word_data["start"],
                        end_time=word_data["end"],
                        confidence=word_data.get("probability", 1.0),
                        word_index=word_index
                    )
                    db.add(word)
                    word_index += 1

            await db.commit()

            # Generate chapters and keywords
            await self._generate_metadata(transcription.id)

            logger.info(
                "Transcription completed",
                episode_id=episode_id,
                transcription_id=transcription.id,
                word_count=transcription.word_count
            )

            return transcription.id

    async def _transcribe_faster_whisper(self, audio_path: str) -> tuple[list, dict]:
        """Transcribe using faster-whisper"""
        from faster_whisper import WhisperModel

        if not self.model:
            self.model = WhisperModel(
                self.model_name,
                device="cpu",
                compute_type="int8"
            )

        segments_generator, info = self.model.transcribe(
            audio_path,
            word_timestamps=True,
            vad_filter=True
        )

        segments = []
        total_confidence = 0
        count = 0

        for segment in segments_generator:
            seg_data = {
                "start": segment.start,
                "end": segment.end,
                "text": segment.text.strip(),
                "words": []
            }

            if segment.words:
                for word in segment.words:
                    seg_data["words"].append({
                        "word": word.word,
                        "start": word.start,
                        "end": word.end,
                        "probability": word.probability
                    })
                    total_confidence += word.probability
                    count += 1

            segments.append(seg_data)

        info_dict = {
            "language": info.language,
            "language_probability": info.language_probability,
            "avg_confidence": total_confidence / count if count > 0 else 0.9
        }

        return segments, info_dict

    async def _transcribe_whisper(self, audio_path: str) -> tuple[list, dict]:
        """Transcribe using openai-whisper"""
        import whisper

        if not self.model:
            self.model = whisper.load_model(self.model_name)

        result = self.model.transcribe(
            audio_path,
            word_timestamps=True
        )

        segments = []
        for seg in result["segments"]:
            seg_data = {
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"].strip(),
                "words": seg.get("words", [])
            }
            segments.append(seg_data)

        info_dict = {
            "language": result.get("language", "en"),
            "language_probability": 1.0,
            "avg_confidence": 0.9
        }

        return segments, info_dict

    async def _generate_metadata(self, transcription_id: int):
        """Generate chapters, keywords, and summary"""
        async with async_session_maker() as db:
            from sqlalchemy import select
            result = await db.execute(
                select(Transcription).where(Transcription.id == transcription_id)
            )
            transcription = result.scalar_one_or_none()

            if not transcription:
                return

            # Extract keywords using simple frequency analysis
            text = transcription.full_text.lower()
            words = text.split()

            # Filter common words and count
            stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'that', 'this', 'it', 'i', 'you', 'we', 'they', 'he', 'she'}
            word_freq = {}
            for word in words:
                clean_word = ''.join(c for c in word if c.isalnum())
                if len(clean_word) > 3 and clean_word not in stop_words:
                    word_freq[clean_word] = word_freq.get(clean_word, 0) + 1

            # Get top keywords
            sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
            keywords = [word for word, _ in sorted_words[:20]]
            transcription.keywords = keywords

            # Generate simple summary (first 500 chars)
            transcription.generated_summary = transcription.full_text[:500] + "..."

            await db.commit()

    async def export_subtitles(self, transcription_id: int, format: str) -> str:
        """Export transcription as subtitles"""
        async with async_session_maker() as db:
            from sqlalchemy import select
            result = await db.execute(
                select(TranscriptionWord)
                .where(TranscriptionWord.transcription_id == transcription_id)
                .order_by(TranscriptionWord.word_index)
            )
            words = result.scalars().all()

            if format == "srt":
                return self._generate_srt(words)
            elif format == "vtt":
                return self._generate_vtt(words)

        return ""

    def _generate_srt(self, words: list) -> str:
        """Generate SRT subtitle format"""
        lines = []
        index = 1
        current_text = []
        start_time = 0

        for i, word in enumerate(words):
            if not current_text:
                start_time = word.start_time

            current_text.append(word.word)

            # Create subtitle every ~5 words or at sentence end
            if len(current_text) >= 5 or word.word.endswith(('.', '?', '!')):
                end_time = word.end_time
                text = ' '.join(current_text)

                lines.append(f"{index}")
                lines.append(f"{self._format_time_srt(start_time)} --> {self._format_time_srt(end_time)}")
                lines.append(text)
                lines.append("")

                current_text = []
                index += 1

        return "\n".join(lines)

    def _generate_vtt(self, words: list) -> str:
        """Generate WebVTT subtitle format"""
        lines = ["WEBVTT", ""]

        current_text = []
        start_time = 0

        for word in words:
            if not current_text:
                start_time = word.start_time

            current_text.append(word.word)

            if len(current_text) >= 5 or word.word.endswith(('.', '?', '!')):
                end_time = word.end_time
                text = ' '.join(current_text)

                lines.append(f"{self._format_time_vtt(start_time)} --> {self._format_time_vtt(end_time)}")
                lines.append(text)
                lines.append("")

                current_text = []

        return "\n".join(lines)

    def _format_time_srt(self, seconds: float) -> str:
        """Format time for SRT"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def _format_time_vtt(self, seconds: float) -> str:
        """Format time for WebVTT"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"
