"""Shared database helpers used by the routers."""
from typing import Dict, Iterable, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db_models import Event, Participant
from app.exceptions import EventNotFoundError
from app.logger import get_logger
from app.models import EventBase, EventResponse

logger = get_logger("services")


def counts_for(db: Session, event_ids: Optional[Iterable[int]] = None) -> Dict[int, int]:
    """Registrations per event in ONE grouped query (avoids N+1 queries)."""
    stmt = select(Participant.event_id, func.count(Participant.participant_id)).group_by(Participant.event_id)
    if event_ids is not None:
        stmt = stmt.where(Participant.event_id.in_(list(event_ids)))
    return {event_id: n for event_id, n in db.execute(stmt).all()}


def count_for(db: Session, event_id: int) -> int:
    return db.scalar(select(func.count(Participant.participant_id))
                     .where(Participant.event_id == event_id)) or 0


def event_to_response(event: Event, registered: int) -> EventResponse:
    data = {k: getattr(event, k) for k in EventBase.model_fields}
    cap = event.max_participants
    return EventResponse(event_id=event.event_id, **data, registered_count=registered,
                         available_seats=max(cap - registered, 0), is_full=registered >= cap,
                         cancellation_reason=event.cancellation_reason,
                         created_at=event.created_at, updated_at=event.updated_at)


def get_event_or_404(db: Session, event_id: int, for_update: bool = False) -> Event:
    event = db.get(Event, event_id, with_for_update=for_update)
    if event is None:
        logger.warning("Event lookup failed: id=%s not found", event_id)
        raise EventNotFoundError(event_id)
    return event
