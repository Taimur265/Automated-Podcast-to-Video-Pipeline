"""
User model for authentication and creator management
"""

from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.podcast import Podcast
    from app.models.brand_kit import BrandKit


class User(Base):
    """User/Creator account"""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)

    # Subscription info
    subscription_tier: Mapped[str] = mapped_column(String(50), default="free")
    episodes_processed: Mapped[int] = mapped_column(default=0)
    monthly_limit: Mapped[int] = mapped_column(default=5)

    # Relationships
    podcasts: Mapped[list["Podcast"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    brand_kits: Mapped[list["BrandKit"]] = relationship(back_populates="user", cascade="all, delete-orphan")
