from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enum import XpSourceEnum

if TYPE_CHECKING:
    from app.models.checkin import Checkin


class XpEvent(Base):
    __tablename__ = "xp_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    source: Mapped[XpSourceEnum]
    points: Mapped[int]
    description: Mapped[str] = mapped_column(String(100))
    checkin_id: Mapped[str | None] = mapped_column(
        ForeignKey("checkins.id", ondelete="CASCADE"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    checkin: Mapped["Checkin | None"] = relationship("Checkin", back_populates="xp_events")
