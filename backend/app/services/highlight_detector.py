"""
Highlight detection service for identifying viral moments
"""

import numpy as np
from typing import Optional
import structlog

from app.config import get_settings
from app.database import async_session_maker
from app.models.episode import Episode
from app.models.transcription import Transcription, TranscriptionWord
from app.models.highlight import Highlight

settings = get_settings()
logger = structlog.get_logger()


class HighlightDetector:
    """Detect interesting moments and potential viral clips in podcast episodes"""

    def __init__(self):
        self.min_clip_duration = 15  # seconds
        self.max_clip_duration = 90  # seconds
        self.energy_threshold = 0.6

    async def detect_highlights(self, episode_id: int) -> list[int]:
        """Detect highlights in an episode and return highlight IDs"""
        logger.info("Detecting highlights", episode_id=episode_id)

        async with async_session_maker() as db:
            from sqlalchemy import select

            # Get transcription
            result = await db.execute(
                select(Transcription).where(Transcription.episode_id == episode_id)
            )
            transcription = result.scalar_one_or_none()

            if not transcription:
                logger.warning("No transcription found", episode_id=episode_id)
                return []

            # Get words for analysis
            result = await db.execute(
                select(TranscriptionWord)
                .where(TranscriptionWord.transcription_id == transcription.id)
                .order_by(TranscriptionWord.word_index)
            )
            words = result.scalars().all()

            if not words:
                return []

            # Detect different types of highlights
            highlights = []

            # 1. Detect quotable moments (based on sentence structure)
            quotable = await self._detect_quotable_moments(words)
            highlights.extend(quotable)

            # 2. Detect energy peaks (based on word density and punctuation)
            energy_peaks = await self._detect_energy_peaks(words)
            highlights.extend(energy_peaks)

            # 3. Detect topic shifts
            topic_shifts = await self._detect_topic_shifts(words)
            highlights.extend(topic_shifts)

            # 4. Detect key points (question-answer patterns)
            key_points = await self._detect_key_points(words)
            highlights.extend(key_points)

            # Score and filter highlights
            scored_highlights = self._score_highlights(highlights)

            # Remove overlapping highlights
            filtered_highlights = self._remove_overlaps(scored_highlights)

            # Save to database
            highlight_ids = []
            for h in filtered_highlights:
                highlight = Highlight(
                    episode_id=episode_id,
                    start_time=h["start_time"],
                    end_time=h["end_time"],
                    highlight_type=h["type"],
                    quote_text=h.get("quote_text"),
                    viral_score=h["viral_score"],
                    energy_level=h.get("energy_level", 0.5),
                    engagement_score=h.get("engagement_score", 0.5),
                    confidence=h.get("confidence", 0.7)
                )
                db.add(highlight)
                await db.commit()
                await db.refresh(highlight)
                highlight_ids.append(highlight.id)

            logger.info(
                "Highlights detected",
                episode_id=episode_id,
                count=len(highlight_ids)
            )

            return highlight_ids

    async def _detect_quotable_moments(self, words: list) -> list[dict]:
        """Detect sentences that make good quotes"""
        highlights = []

        # Group words into sentences
        sentences = []
        current_sentence = []
        start_time = 0

        for word in words:
            if not current_sentence:
                start_time = word.start_time

            current_sentence.append(word)

            if word.word.rstrip().endswith(('.', '!', '?')):
                sentences.append({
                    "words": current_sentence,
                    "start_time": start_time,
                    "end_time": word.end_time,
                    "text": ' '.join(w.word for w in current_sentence)
                })
                current_sentence = []

        # Analyze sentences for quotability
        for sentence in sentences:
            score = self._score_quotability(sentence["text"])
            if score > 0.6:
                # Extend to include context
                duration = sentence["end_time"] - sentence["start_time"]
                if duration < self.min_clip_duration:
                    # Find surrounding sentences
                    extension = (self.min_clip_duration - duration) / 2
                    start = max(0, sentence["start_time"] - extension)
                    end = sentence["end_time"] + extension
                else:
                    start = sentence["start_time"]
                    end = sentence["end_time"]

                highlights.append({
                    "type": "quotable",
                    "start_time": start,
                    "end_time": min(end, start + self.max_clip_duration),
                    "quote_text": sentence["text"],
                    "viral_score": score,
                    "confidence": 0.8
                })

        return highlights

    async def _detect_energy_peaks(self, words: list) -> list[dict]:
        """Detect high-energy moments based on speech patterns"""
        highlights = []

        # Calculate word density in sliding windows
        window_size = 30  # seconds
        step_size = 10  # seconds

        if not words:
            return highlights

        total_duration = words[-1].end_time
        current_time = 0

        while current_time < total_duration - window_size:
            # Count words in window
            window_words = [
                w for w in words
                if current_time <= w.start_time < current_time + window_size
            ]

            if len(window_words) > 0:
                # Calculate metrics
                word_density = len(window_words) / window_size
                exclamation_count = sum(1 for w in window_words if '!' in w.word)

                # Normalize and score
                energy_score = min(1.0, word_density / 3.0)  # Assume 3 words/sec is high
                if exclamation_count > 0:
                    energy_score = min(1.0, energy_score * 1.3)

                if energy_score > self.energy_threshold:
                    highlights.append({
                        "type": "emotional",
                        "start_time": current_time,
                        "end_time": current_time + window_size,
                        "energy_level": energy_score,
                        "viral_score": energy_score * 0.8,
                        "confidence": 0.6
                    })

            current_time += step_size

        return highlights

    async def _detect_topic_shifts(self, words: list) -> list[dict]:
        """Detect topic transitions that might be good clip boundaries"""
        highlights = []

        # Look for transition phrases
        transition_phrases = [
            "but actually", "here's the thing", "the key is",
            "what's interesting", "the truth is", "in fact",
            "the point is", "what I learned", "the secret is"
        ]

        text = ' '.join(w.word.lower() for w in words)

        for phrase in transition_phrases:
            if phrase in text:
                # Find the word position
                phrase_words = phrase.split()
                for i in range(len(words) - len(phrase_words)):
                    window = ' '.join(w.word.lower() for w in words[i:i+len(phrase_words)])
                    if phrase in window:
                        start_time = max(0, words[i].start_time - 5)
                        end_time = min(
                            words[-1].end_time if words else start_time + 30,
                            start_time + self.max_clip_duration
                        )

                        highlights.append({
                            "type": "key_point",
                            "start_time": start_time,
                            "end_time": end_time,
                            "quote_text": phrase,
                            "viral_score": 0.65,
                            "confidence": 0.7
                        })
                        break

        return highlights

    async def _detect_key_points(self, words: list) -> list[dict]:
        """Detect question-answer patterns and key insights"""
        highlights = []

        # Find questions followed by substantial answers
        question_end = None

        for i, word in enumerate(words):
            if '?' in word.word:
                question_end = i
            elif question_end and i > question_end + 5:
                # Check if answer is substantial (at least 10 words)
                answer_words = words[question_end:i]
                if len(answer_words) >= 10:
                    duration = answer_words[-1].end_time - words[question_end].start_time
                    if self.min_clip_duration <= duration <= self.max_clip_duration:
                        highlights.append({
                            "type": "insightful",
                            "start_time": words[question_end].start_time,
                            "end_time": answer_words[-1].end_time,
                            "quote_text": ' '.join(w.word for w in answer_words[:20]),
                            "viral_score": 0.7,
                            "confidence": 0.65
                        })
                question_end = None

        return highlights

    def _score_quotability(self, text: str) -> float:
        """Score how quotable a sentence is"""
        score = 0.5

        # Longer sentences tend to be more quotable
        word_count = len(text.split())
        if 8 <= word_count <= 20:
            score += 0.1

        # Contains strong statements
        strong_words = ['always', 'never', 'must', 'best', 'worst', 'only', 'key', 'secret']
        if any(word in text.lower() for word in strong_words):
            score += 0.15

        # Contains numbers (specific claims)
        if any(char.isdigit() for char in text):
            score += 0.1

        # Ends with exclamation
        if text.strip().endswith('!'):
            score += 0.1

        # Contains "I" (personal story)
        if ' i ' in f' {text.lower()} ':
            score += 0.05

        return min(1.0, score)

    def _score_highlights(self, highlights: list[dict]) -> list[dict]:
        """Apply final scoring to all highlights"""
        for h in highlights:
            # Adjust score based on duration
            duration = h["end_time"] - h["start_time"]
            if 30 <= duration <= 60:
                h["viral_score"] *= 1.1  # Optimal duration
            elif duration < 20 or duration > 90:
                h["viral_score"] *= 0.8  # Too short or too long

            h["viral_score"] = min(1.0, h["viral_score"])

        # Sort by viral score
        return sorted(highlights, key=lambda x: x["viral_score"], reverse=True)

    def _remove_overlaps(self, highlights: list[dict]) -> list[dict]:
        """Remove overlapping highlights, keeping higher scored ones"""
        if not highlights:
            return []

        filtered = [highlights[0]]

        for h in highlights[1:]:
            overlaps = False
            for existing in filtered:
                # Check for overlap
                if not (h["end_time"] <= existing["start_time"] or
                        h["start_time"] >= existing["end_time"]):
                    overlaps = True
                    break

            if not overlaps:
                filtered.append(h)

        return filtered[:20]  # Limit to top 20 highlights
