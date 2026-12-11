from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.db_models import Event
from app.logger import get_logger
from app.models import EventRegistrationStat, EventStatus, EventSummaryReport, StatusBreakdown
from app.services import counts_for

router = APIRouter(prefix="/reports", tags=["Reports"])
logger = get_logger("reports")


@router.get("/summary", response_model=EventSummaryReport, summary="Event management summary report")
def event_summary(db: Session = Depends(get_db)):
    """Totals by status, registrations per event, full events and revenue
    (revenue excludes cancelled events)."""
    events = db.scalars(select(Event).order_by(Event.event_id)).all()
    counts = counts_for(db)
    stats, breakdown, revenue = [], StatusBreakdown(), 0.0
    for ev in events:
        count = counts.get(ev.event_id, 0)
        ev_revenue = 0.0 if ev.status == EventStatus.CANCELLED else round(count * float(ev.registration_fee), 2)
        revenue += ev_revenue
        key = ev.status.value.lower()
        setattr(breakdown, key, getattr(breakdown, key) + 1)
        stats.append(EventRegistrationStat(
            event_id=ev.event_id, event_name=ev.name, status=ev.status, registered_count=count,
            max_participants=ev.max_participants, is_full=count >= ev.max_participants, revenue=ev_revenue))
    logger.info("Summary report generated")
    return EventSummaryReport(
        generated_at=datetime.now(timezone.utc), total_events=len(stats), events_by_status=breakdown,
        total_registered_participants=sum(counts.values()), participants_per_event=stats,
        events_at_full_capacity=[s for s in stats if s.is_full],
        total_registration_revenue=round(revenue, 2))
