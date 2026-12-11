"""All Pydantic models: enums, request models, response models, error models."""
import re
import datetime as dt
from datetime import date, datetime, time
from enum import Enum
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.config import settings


# --------------------------------------------------------------------------- Enums
class EventCategory(str, Enum):
    TECHNICAL = "Technical"
    NON_TECHNICAL = "Non-Technical"
    WORKSHOP = "Workshop"
    SEMINAR = "Seminar"


class EventStatus(str, Enum):
    UPCOMING = "Upcoming"
    ONGOING = "Ongoing"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


# ------------------------------------------------------------------ Shared helpers
def _check_name_text(v: str) -> str:
    if not re.search(r"[A-Za-z0-9]", v):
        raise ValueError("Event name must contain at least one letter or digit")
    return v


def _check_date_range(v: date) -> date:
    if not (2000 <= v.year <= 2100):
        raise ValueError("Event date must be a valid date between years 2000 and 2100")
    return v


def ensure_upcoming_not_in_past(status: EventStatus, event_date: date) -> None:
    if status == EventStatus.UPCOMING and event_date < date.today():
        raise ValueError("An 'Upcoming' event cannot have a date in the past")


# ------------------------------------------------------------------- Event models
class EventBase(BaseModel):
    """Fields shared by every event model, plus the validation rules."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=3, max_length=100, description="Event name (3-100 characters)",
                      examples=["Python for Beginners"])
    description: str = Field(default="", max_length=1000, description="Short description of the event")
    category: EventCategory = Field(..., description="Technical, Non-Technical, Workshop or Seminar")
    event_date: date = Field(..., description="Date of the event (YYYY-MM-DD)", examples=["2030-01-15"])
    start_time: time = Field(..., description="Start time (HH:MM[:SS])", examples=["10:00:00"])
    end_time: time = Field(..., description="End time, must be later than start time", examples=["13:00:00"])
    venue: str = Field(..., min_length=2, max_length=150, description="Where the event takes place")
    max_participants: int = Field(..., gt=0, le=100_000, description="Maximum participants (> 0)")
    registration_fee: float = Field(default=0.0, ge=0, le=1_000_000, description="Fee per participant (>= 0)")
    status: EventStatus = Field(default=EventStatus.UPCOMING, description="Current event status")

    _name_text = field_validator("name")(_check_name_text)
    _date_range = field_validator("event_date")(_check_date_range)

    @field_validator("registration_fee")
    @classmethod
    def round_fee(cls, v: float) -> float:
        return round(v, 2)

    @model_validator(mode="after")
    def check_times(self):
        if self.end_time <= self.start_time:
            raise ValueError("End time must be later than start time")
        return self


class EventCreate(EventBase):
    """Request body for creating an event."""

    @model_validator(mode="after")
    def check_upcoming_date(self):
        ensure_upcoming_not_in_past(self.status, self.event_date)
        return self


class EventUpdate(BaseModel):
    """Request body for partial updates: every field is optional."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: Optional[str] = Field(default=None, min_length=3, max_length=100)
    description: Optional[str] = Field(default=None, max_length=1000)
    category: Optional[EventCategory] = None
    event_date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    venue: Optional[str] = Field(default=None, min_length=2, max_length=150)
    max_participants: Optional[int] = Field(default=None, gt=0, le=100_000)
    registration_fee: Optional[float] = Field(default=None, ge=0, le=1_000_000)
    status: Optional[EventStatus] = None

    @field_validator("name")
    @classmethod
    def name_text(cls, v):
        return v if v is None else _check_name_text(v)

    @field_validator("event_date")
    @classmethod
    def date_range(cls, v):
        return v if v is None else _check_date_range(v)

    @model_validator(mode="after")
    def check_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided for an update")
        for field in self.model_fields_set:
            if getattr(self, field) is None and field != "description":
                raise ValueError(f"Field '{field}' cannot be null")
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValueError("End time must be later than start time")
        return self


class CancelEventRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=255, description="Why the event is cancelled")


class EventResponse(EventBase):
    """Event as returned by the API (adds computed registration info)."""

    event_id: int
    registered_count: int = Field(..., description="Current number of registrations")
    available_seats: int = Field(..., description="Seats still available")
    is_full: bool
    cancellation_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class AppliedFilters(BaseModel):
    category: Optional[EventCategory] = None
    status: Optional[EventStatus] = None
    date: Optional[dt.date] = None
    min_fee: Optional[float] = None
    max_fee: Optional[float] = None
    search: Optional[str] = None


class EventListResponse(BaseModel):
    total: int
    filters: AppliedFilters
    events: List[EventResponse]


# ------------------------------------------------------------ Participant models
_NAME_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ .'\-]*$")
_PHONE_RE = re.compile(r"^\+?[0-9]{10,15}$")


class ParticipantCreate(BaseModel):
    """Request body for registering a participant for an event."""

    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(..., min_length=2, max_length=100, examples=["Asha Reddy"])
    email: EmailStr = Field(..., examples=["asha@example.com"])
    phone_number: str = Field(..., description="10-15 digits, optional leading +", examples=["+919876543210"])
    age: int = Field(..., ge=settings.min_participant_age, le=settings.max_participant_age)
    organization: Optional[str] = Field(default=None, max_length=100, examples=["Acme Corp"])
    event_id: int = Field(..., gt=0, description="ID of the event to register for")

    @field_validator("full_name")
    @classmethod
    def valid_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not _NAME_RE.match(v):
            raise ValueError("Name may only contain letters, spaces, apostrophes, hyphens and dots")
        return v

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("phone_number")
    @classmethod
    def valid_phone(cls, v: str) -> str:
        cleaned = re.sub(r"[\s\-()]", "", v)
        if not _PHONE_RE.match(cleaned):
            raise ValueError("Phone number must contain 10-15 digits with an optional leading '+'")
        return cleaned


class ParticipantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    participant_id: int
    full_name: str
    email: EmailStr
    phone_number: str
    age: int
    organization: Optional[str] = None
    event_id: int
    registration_date: datetime


class EventParticipantsResponse(BaseModel):
    event_id: int
    event_name: str
    max_participants: int
    total_registered: int
    participants: List[ParticipantResponse]


# ------------------------------------------------------------------ Report models
class StatusBreakdown(BaseModel):
    upcoming: int = 0
    ongoing: int = 0
    completed: int = 0
    cancelled: int = 0


class EventRegistrationStat(BaseModel):
    event_id: int
    event_name: str
    status: EventStatus
    registered_count: int
    max_participants: int
    is_full: bool
    revenue: float


class EventSummaryReport(BaseModel):
    generated_at: datetime
    total_events: int
    events_by_status: StatusBreakdown
    total_registered_participants: int
    participants_per_event: List[EventRegistrationStat]
    events_at_full_capacity: List[EventRegistrationStat]
    total_registration_revenue: float = Field(..., description="Fees collected from non-cancelled events")


# ------------------------------------------------------------------ Error models
class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[Any] = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail
    path: str
    timestamp: datetime
