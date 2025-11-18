"""
Podcast model
"""

from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, Integer, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.episode import Episode
    from app.models.brand_kit import BrandKit


class Podcast(Base):
    """Podcast show information"""

    __tablename__ = "podcasts"

    # Foreign keys
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    brand_kit_id: Mapped[Optional[int]] = mapped_column(ForeignKey("brand_kits.id"))

    # Basic info
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    author: Mapped[Optional[str]] = mapped_column(String(255))
    language: Mapped[str] = mapped_column(String(10), default="en")

    # RSS feed
    rss_url: Mapped[Optional[str]] = mapped_column(String(1000))
    website_url: Mapped[Optional[str]] = mapped_column(String(1000))
    last_synced_at: Mapped[Optional[str]] = mapped_column(String(50))

    # Media
    artwork_url: Mapped[Optional[str]] = mapped_column(String(1000))
    artwork_local_path: Mapped[Optional[str]] = mapped_column(String(500))

    # Settings
    default_settings: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    connected_platforms: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)

    # Stats
    total_episodes: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="podcasts")
    episodes: Mapped[list["Episode"]] = relationship(back_populates="podcast", cascade="all, delete-orphan")
    brand_kit: Mapped[Optional["BrandKit"]] = relationship(back_populates="podcasts")
