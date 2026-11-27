import datetime as dt
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.habit import Habit
    from app.models.xp_event import XpEvent


class Checkin(Base):
    __tablename__ = "checkins"
    __table_args__ = (UniqueConstraint("habit_id", "checkin_date", name="uq_habit_checkin_date"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    habit_id: Mapped[str] = mapped_column(ForeignKey("habits.id", ondelete="CASCADE"))
    checkin_date: Mapped[dt.date]
    observation: Mapped[str | None] = mapped_column(String(250), nullable=True, default=None)
    created_at: Mapped[dt.datetime] = mapped_column(server_default=func.now())

    habit: Mapped["Habit"] = relationship(back_populates="checkins")
    xp_events: Mapped[list["XpEvent"]] = relationship(
        back_populates="checkin", cascade="all, delete-orphan", passive_deletes=True
    )
