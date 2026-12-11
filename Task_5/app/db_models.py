"""SQLAlchemy ORM tables: events and participants (one event -> many participants)."""
from datetime import date, datetime, time, timezone
from typing import List, Optional

from sqlalchemy import (CheckConstraint, Date, DateTime, Enum as SAEnum, ForeignKey, Integer,
                        Numeric, String, Time, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models import EventCategory, EventStatus


def utcnow() -> datetime:
    """Naive UTC timestamp (MySQL DATETIME has no timezone)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _enum(enum_cls):
    # Store the readable value ("Non-Technical") in a VARCHAR column.
    return SAEnum(enum_cls, values_callable=lambda e: [m.value for m in e],
                  native_enum=False, length=20, validate_strings=True)


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("max_participants > 0", name="ck_events_capacity_positive"),
        CheckConstraint("registration_fee >= 0", name="ck_events_fee_non_negative"),
        CheckConstraint("end_time > start_time", name="ck_events_end_after_start"),
    )

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False, default="")
    category: Mapped[EventCategory] = mapped_column(_enum(EventCategory), nullable=False, index=True)
    event_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    venue: Mapped[str] = mapped_column(String(150), nullable=False)
    max_participants: Mapped[int] = mapped_column(Integer, nullable=False)
    registration_fee: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False), nullable=False, default=0)
    status: Mapped[EventStatus] = mapped_column(_enum(EventStatus), nullable=False,
                                                default=EventStatus.UPCOMING, index=True)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    participants: Mapped[List["Participant"]] = relationship(
        back_populates="event", cascade="all, delete-orphan", passive_deletes=True)


class Participant(Base):
    __tablename__ = "participants"
    __table_args__ = (
        # Database-level guard against duplicate registrations for the same event.
        UniqueConstraint("event_id", "email", name="uq_participant_event_email"),
        CheckConstraint("age > 0", name="ck_participants_age_positive"),
    )

    participant_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    organization: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.event_id", ondelete="CASCADE"), nullable=False, index=True)
    registration_date: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="participants")
