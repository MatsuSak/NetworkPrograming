from datetime import UTC, datetime

from sqlalchemy import DateTime, Double, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class CO2Reading(Base):
    __tablename__ = "co2_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    co2: Mapped[float] = mapped_column(Double, nullable=False)
    temperature: Mapped[float | None] = mapped_column(Double, nullable=True)
    humidity: Mapped[float | None] = mapped_column(Double, nullable=True)
