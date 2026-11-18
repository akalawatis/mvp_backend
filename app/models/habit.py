from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enum import DifficultyEnum, FrequencyEnum

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.checkin import Checkin


class Habit(Base):
    __tablename__ = "habits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id"))
    difficulty: Mapped[DifficultyEnum] = mapped_column(nullable=False)
    frequency: Mapped[FrequencyEnum] = mapped_column(nullable=False)
    weekly_goal: Mapped[int | None] = mapped_column(nullable=True, default=None)
    active: Mapped[bool] = mapped_column(nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    category: Mapped["Category"] = relationship("Category", back_populates="habits")
    checkins: Mapped[list["Checkin"]] = relationship(
        back_populates="habit", cascade="all, delete-orphan", passive_deletes=True
    )
