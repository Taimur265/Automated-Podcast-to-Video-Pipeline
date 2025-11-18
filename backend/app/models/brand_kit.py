"""
Brand kit model for customization
"""

from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.podcast import Podcast


class BrandKit(Base):
    """Brand customization settings"""

    __tablename__ = "brand_kits"

    # Foreign keys
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    # Basic info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_default: Mapped[bool] = mapped_column(default=False)

    # Logo files
    logo_primary_path: Mapped[Optional[str]] = mapped_column(String(500))
    logo_secondary_path: Mapped[Optional[str]] = mapped_column(String(500))
    logo_icon_path: Mapped[Optional[str]] = mapped_column(String(500))
    watermark_path: Mapped[Optional[str]] = mapped_column(String(500))

    # Colors (stored as hex values)
    colors: Mapped[Optional[dict]] = mapped_column(JSON)
    # {
    #   "primary": "#FF5500",
    #   "secondary": "#333333",
    #   "accent": "#00FF00",
    #   "background": "#FFFFFF",
    #   "text": "#000000"
    # }

    # Fonts
    fonts: Mapped[Optional[dict]] = mapped_column(JSON)
    # {
    #   "heading": "Montserrat",
    #   "body": "Open Sans",
    #   "accent": "Roboto Mono"
    # }

    # Templates and assets
    intro_video_path: Mapped[Optional[str]] = mapped_column(String(500))
    outro_video_path: Mapped[Optional[str]] = mapped_column(String(500))
    lower_third_template: Mapped[Optional[dict]] = mapped_column(JSON)
    audiogram_style: Mapped[Optional[dict]] = mapped_column(JSON)

    # Watermark settings
    watermark_settings: Mapped[Optional[dict]] = mapped_column(JSON)
    # {
    #   "position": "bottom_right",
    #   "opacity": 0.5,
    #   "size": 0.1
    # }

    # Default visual settings
    default_visualizer: Mapped[str] = mapped_column(String(100), default="waveform")
    default_background: Mapped[Optional[str]] = mapped_column(String(500))

    # Social media handles
    social_handles: Mapped[Optional[dict]] = mapped_column(JSON)
    # {
    #   "youtube": "@channel",
    #   "tiktok": "@handle",
    #   "twitter": "@handle"
    # }

    # Relationships
    user: Mapped["User"] = relationship(back_populates="brand_kits")
    podcasts: Mapped[list["Podcast"]] = relationship(back_populates="brand_kit")
