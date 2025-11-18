"""
Template model for reusable configurations
"""

from typing import Optional
from sqlalchemy import String, Text, ForeignKey, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Template(Base):
    """Reusable visual templates"""

    __tablename__ = "templates"

    # Foreign keys (optional - system templates have no user)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))

    # Basic info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    template_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # Types: visualizer, audiogram, thumbnail, lower_third, background

    # Configuration
    config: Mapped[dict] = mapped_column(JSON, nullable=False)
    # Structure depends on template_type

    # Preview
    preview_image_path: Mapped[Optional[str]] = mapped_column(String(500))

    # Settings
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)  # Built-in templates
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)  # Shareable

    # Metadata
    tags: Mapped[Optional[list]] = mapped_column(JSON)
    category: Mapped[Optional[str]] = mapped_column(String(100))
