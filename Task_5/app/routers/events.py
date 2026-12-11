from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, Response, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.db_models import Event, Participant
from app.dependencies import reject_unknown_params, require_api_key
from app.exceptions import (BusinessValidationError, CancelledEventUpdateError,
                            CapacityBelowRegistrationsError, InvalidEventStateError,
                            InvalidQueryError, format_validation_errors)
from app.logger import get_logger
from app.models import (AppliedFilters, CancelEventRequest, ErrorResponse, EventBase,
                        EventCategory, EventCreate, EventListResponse, EventParticipantsResponse,
                        EventResponse, EventStatus, EventUpdate, ParticipantResponse,
                        ensure_upcoming_not_in_past)
from app.services import count_for, counts_for, event_to_response, get_event_or_404

router = APIRouter(prefix="/events", tags=["Events"])
logger = get_logger("events")

_404 = {404: {"model": ErrorResponse, "description": "Event not found"}}
_LIST_PARAMS = {"category", "status", "date", "min_fee", "max_fee", "search"}


def _query_events(db: Session, category=None, status_filter=None, on_date=None,
                  min_fee=None, max_fee=None, search=None) -> EventListResponse:
    stmt = select(Event).order_by(Event.event_id)
    if category:
        stmt = stmt.where(Event.category == category)
    if status_filter:
        stmt = stmt.where(Event.status == status_filter)
    if on_date:
        stmt = stmt.where(Event.event_date == on_date)
    if min_fee is not None:
        stmt = stmt.where(Event.registration_fee >= min_fee)
    if max_fee is not None:
        stmt = stmt.where(Event.registration_fee <= max_fee)
    if search:
        term = search.lower()
        matching = [c for c in EventCategory if term in c.value.lower()]
        stmt = stmt.where((func.lower(Event.name).contains(term, autoescape=True))
                          | (Event.category.in_(matching)))
    events = db.scalars(stmt).all()
    counts = counts_for(db, [e.event_id for e in events])
    return EventListResponse(
        total=len(events),
        filters=AppliedFilters(category=category, status=status_filter, date=on_date,
                               min_fee=min_fee, max_fee=max_fee, search=search),
        events=[event_to_response(e, counts.get(e.event_id, 0)) for e in events])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED,
             summary="Create an event", dependencies=[Depends(require_api_key)],
             responses={422: {"model": ErrorResponse, "description": "Validation error"},
                        401: {"model": ErrorResponse, "description": "Invalid API key"}})
def create_event(payload: EventCreate, response: Response, db: Session = Depends(get_db)):
    """Create a new event. Validates name length, fee, capacity, times, category and status."""
    event = Event(**payload.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    response.headers["Location"] = f"/events/{event.event_id}"
    logger.info("Event created: id=%s name='%s' category=%s", event.event_id, event.name,
                event.category.value)
    return event_to_response(event, 0)


@router.get("", response_model=EventListResponse, summary="List / filter events",
            responses={400: {"model": ErrorResponse, "description": "Invalid query parameters"}})
def list_events(
    request: Request,
    category: Optional[EventCategory] = Query(None, description="Filter by category"),
    status_filter: Optional[EventStatus] = Query(None, alias="status", description="Filter by status"),
    event_date: Optional[date] = Query(None, alias="date", description="Exact date (YYYY-MM-DD)"),
    min_fee: Optional[float] = Query(None, ge=0, description="Minimum registration fee"),
    max_fee: Optional[float] = Query(None, ge=0, description="Maximum registration fee"),
    search: Optional[str] = Query(None, min_length=1, max_length=100,
                                  description="Text in event name or category"),
    db: Session = Depends(get_db),
):
    reject_unknown_params(request, _LIST_PARAMS)
    if min_fee is not None and max_fee is not None and min_fee > max_fee:
        raise InvalidQueryError("min_fee cannot be greater than max_fee",
                                {"min_fee": min_fee, "max_fee": max_fee})
    result = _query_events(db, category, status_filter, event_date, min_fee, max_fee, search)
    logger.info("Listed events: %d result(s)", result.total)
    return result


@router.get("/search", response_model=EventListResponse, summary="Search events by name or category")
def search_events(q: str = Query(..., min_length=1, max_length=100,
                                 description="Text to look for in the event name or category"),
                  db: Session = Depends(get_db)):
    result = _query_events(db, search=q)
    logger.info("Event search q='%s': %d result(s)", q, result.total)
    return result


@router.get("/{event_id}", response_model=EventResponse, summary="Get event by ID", responses=_404)
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = get_event_or_404(db, event_id)
    return event_to_response(event, count_for(db, event_id))


@router.get("/{event_id}/participants", response_model=EventParticipantsResponse,
            summary="List participants registered for an event", responses=_404)
def get_event_participants(event_id: int, db: Session = Depends(get_db)):
    event = get_event_or_404(db, event_id)
    people = db.scalars(select(Participant).where(Participant.event_id == event_id)
                        .order_by(Participant.participant_id)).all()
    return EventParticipantsResponse(
        event_id=event_id, event_name=event.name, max_participants=event.max_participants,
        total_registered=len(people),
        participants=[ParticipantResponse.model_validate(p) for p in people])


@router.patch("/{event_id}", response_model=EventResponse, summary="Partially update an event",
              dependencies=[Depends(require_api_key)],
              responses={**_404, 409: {"model": ErrorResponse, "description": "Invalid operation"},
                         422: {"model": ErrorResponse, "description": "Validation error"}})
def update_event(event_id: int, payload: EventUpdate, db: Session = Depends(get_db)):
    """Send only the fields you want to change (including `status`)."""
    event = get_event_or_404(db, event_id, for_update=True)
    if event.status == EventStatus.CANCELLED:
        logger.warning("Update rejected: event %s is cancelled", event_id)
        raise CancelledEventUpdateError(f"Event {event_id} is cancelled and can no longer be updated.")

    changes = payload.model_dump(exclude_unset=True)
    current_count = count_for(db, event_id)
    new_cap = changes.get("max_participants")
    if new_cap is not None and new_cap < current_count:
        logger.warning("Update rejected: capacity %s < registrations %s for event %s",
                       new_cap, current_count, event_id)
        raise CapacityBelowRegistrationsError(
            f"Cannot reduce capacity to {new_cap}: {current_count} participants are already registered.",
            {"requested_capacity": new_cap, "current_registrations": current_count})

    # Re-validate the merged result so cross-field rules (e.g. times) still hold.
    merged = {**{k: getattr(event, k) for k in EventBase.model_fields}, **changes}
    try:
        validated = EventBase.model_validate(merged)
        if "event_date" in changes or "status" in changes:
            ensure_upcoming_not_in_past(validated.status, validated.event_date)
    except ValidationError as exc:
        errs = [{**e, "loc": ("body", *e["loc"])} for e in exc.errors(include_context=False, include_url=False)]
        logger.warning("Update rejected for event %s: validation failed", event_id)
        raise BusinessValidationError(details=format_validation_errors(errs))
    except ValueError as exc:
        logger.warning("Update rejected for event %s: %s", event_id, exc)
        raise BusinessValidationError(details=format_validation_errors(
            [{"loc": ("body", "event_date"), "msg": str(exc), "type": "value_error"}]))

    old_status = event.status
    for key, value in validated.model_dump().items():
        setattr(event, key, value)
    db.commit()
    db.refresh(event)
    logger.info("Event updated: id=%s fields=%s", event_id, sorted(changes))
    if old_status != event.status:
        logger.info("Event %s status changed %s -> %s", event_id, old_status.value, event.status.value)
    return event_to_response(event, current_count)


@router.post("/{event_id}/cancel", response_model=EventResponse, summary="Cancel an event",
             dependencies=[Depends(require_api_key)],
             responses={**_404, 409: {"model": ErrorResponse, "description": "Cannot cancel"}})
def cancel_event(event_id: int, payload: Optional[CancelEventRequest] = None,
                 db: Session = Depends(get_db)):
    event = get_event_or_404(db, event_id, for_update=True)
    if event.status == EventStatus.CANCELLED:
        raise InvalidEventStateError(f"Event {event_id} is already cancelled.")
    if event.status == EventStatus.COMPLETED:
        raise InvalidEventStateError(f"Event {event_id} is completed and cannot be cancelled.")
    event.status = EventStatus.CANCELLED
    event.cancellation_reason = payload.reason if payload else None
    db.commit()
    db.refresh(event)
    logger.info("Event cancelled: id=%s reason=%s", event_id, event.cancellation_reason)
    return event_to_response(event, count_for(db, event_id))
