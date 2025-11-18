"""
RSS feed parser for podcast episodes
"""

import feedparser
import httpx
from datetime import datetime
from typing import Optional
import structlog

logger = structlog.get_logger()


class RSSParser:
    """Parse podcast RSS feeds and extract episode information"""

    async def parse_feed(self, url: str) -> dict:
        """Parse RSS feed and return podcast and episode data"""
        logger.info("Parsing RSS feed", url=url)

        # Fetch feed content
        async with httpx.AsyncClient() as client:
            response = await client.get(url, follow_redirects=True, timeout=30)
            response.raise_for_status()

        # Parse feed
        feed = feedparser.parse(response.text)

        if feed.bozo and feed.bozo_exception:
            logger.warning("Feed parsing warning", error=str(feed.bozo_exception))

        # Extract podcast info
        podcast_data = {
            "title": feed.feed.get("title", "Unknown Podcast"),
            "description": feed.feed.get("description") or feed.feed.get("subtitle"),
            "author": feed.feed.get("author") or feed.feed.get("itunes_author"),
            "link": feed.feed.get("link"),
            "language": feed.feed.get("language", "en"),
            "image": self._get_image(feed.feed),
            "categories": self._get_categories(feed.feed),
        }

        # Extract episodes
        episodes = []
        for entry in feed.entries:
            episode = self._parse_entry(entry)
            if episode:
                episodes.append(episode)

        podcast_data["episodes"] = episodes

        logger.info(
            "Feed parsed successfully",
            title=podcast_data["title"],
            episode_count=len(episodes)
        )

        return podcast_data

    def _parse_entry(self, entry: dict) -> Optional[dict]:
        """Parse a single feed entry into episode data"""
        # Find audio enclosure
        audio_url = None
        for enclosure in entry.get("enclosures", []):
            if enclosure.get("type", "").startswith("audio/"):
                audio_url = enclosure.get("href")
                break

        # Also check links for audio
        if not audio_url:
            for link in entry.get("links", []):
                if link.get("type", "").startswith("audio/"):
                    audio_url = link.get("href")
                    break

        if not audio_url:
            return None

        # Parse published date
        published_at = None
        if entry.get("published_parsed"):
            published_at = datetime(*entry.published_parsed[:6])
        elif entry.get("updated_parsed"):
            published_at = datetime(*entry.updated_parsed[:6])

        # Get duration
        duration = None
        if entry.get("itunes_duration"):
            duration = self._parse_duration(entry.itunes_duration)

        return {
            "title": entry.get("title", "Untitled Episode"),
            "description": entry.get("description") or entry.get("summary"),
            "guid": entry.get("id") or entry.get("guid") or audio_url,
            "audio_url": audio_url,
            "published_at": published_at,
            "duration": duration,
            "image": entry.get("image", {}).get("href") or entry.get("itunes_image", {}).get("href"),
            "episode_number": entry.get("itunes_episode"),
            "season_number": entry.get("itunes_season"),
        }

    def _get_image(self, feed: dict) -> Optional[str]:
        """Extract podcast artwork URL"""
        if feed.get("image"):
            return feed.image.get("href")
        if feed.get("itunes_image"):
            return feed.itunes_image.get("href")
        return None

    def _get_categories(self, feed: dict) -> list[str]:
        """Extract podcast categories"""
        categories = []
        for tag in feed.get("tags", []):
            if tag.get("term"):
                categories.append(tag["term"])
        return categories

    def _parse_duration(self, duration_str: str) -> Optional[float]:
        """Parse duration string to seconds"""
        if not duration_str:
            return None

        try:
            # Handle HH:MM:SS or MM:SS format
            parts = duration_str.split(":")
            if len(parts) == 3:
                hours, minutes, seconds = parts
                return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
            elif len(parts) == 2:
                minutes, seconds = parts
                return int(minutes) * 60 + float(seconds)
            else:
                # Assume seconds
                return float(duration_str)
        except (ValueError, TypeError):
            return None
