from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.db_models import Participant
from app.dependencies import require_api_key
from app.exceptions import (DuplicateRegistrationError, EventCancelledError, EventClosedError,
                            EventFullError, ParticipantNotFoundError)
from app.logger import get_logger, mask_email
from app.models import ErrorResponse, EventStatus, ParticipantCreate, ParticipantResponse
from app.services import count_for, get_event_or_404

router = APIRouter(prefix="/registrations", tags=["Registrations"])
logger = get_logger("registrations")


@router.post("", response_model=ParticipantResponse, status_code=status.HTTP_201_CREATED,
             summary="Register a participant for an event",
             responses={404: {"model": ErrorResponse, "description": "Event not found"},
                        409: {"model": ErrorResponse,
                              "description": "Duplicate registration, event full, cancelled or completed"},
                        422: {"model": ErrorResponse, "description": "Validation error"}})
def register_participant(payload: ParticipantCreate, db: Session = Depends(get_db)):
    # Lock the event row (SELECT ... FOR UPDATE) so two simultaneous registrations
    # cannot both take the last seat.
    event = get_event_or_404(db, payload.event_id, for_update=True)
    if event.status == EventStatus.CANCELLED:
        logger.warning("Registration failed: event %s is cancelled", payload.event_id)
        raise EventCancelledError(f"Event {payload.event_id} is cancelled; registration is not allowed.")
    if event.status == EventStatus.COMPLETED:
        logger.warning("Registration failed: event %s is completed", payload.event_id)
        raise EventClosedError(f"Event {payload.event_id} is completed; registration is closed.")

    already = db.scalar(select(Participant.participant_id).where(
        Participant.event_id == payload.event_id, Participant.email == payload.email))
    if already is not None:
        logger.warning("Duplicate registration for event %s by %s", payload.event_id, mask_email(payload.email))
        raise DuplicateRegistrationError("This email address is already registered for the event.",
                                         {"event_id": payload.event_id})
    if count_for(db, payload.event_id) >= event.max_participants:
        logger.warning("Registration failed: event %s is full", payload.event_id)
        raise EventFullError(f"Event {payload.event_id} has reached its maximum capacity.",
                             {"max_participants": event.max_participants})

    participant = Participant(**payload.model_dump())
    db.add(participant)
    try:
        db.commit()
    except IntegrityError:  # unique constraint hit by a concurrent request
        db.rollback()
        raise DuplicateRegistrationError("This email address is already registered for the event.",
                                         {"event_id": payload.event_id})
    db.refresh(participant)
    logger.info("Participant registered: participant_id=%s event_id=%s email=%s",
                participant.participant_id, participant.event_id, mask_email(participant.email))
    return ParticipantResponse.model_validate(participant)


@router.get("/{participant_id}", response_model=ParticipantResponse, summary="Get a registration",
            responses={404: {"model": ErrorResponse}})
def get_registration(participant_id: int, db: Session = Depends(get_db)):
    participant = db.get(Participant, participant_id)
    if participant is None:
        raise ParticipantNotFoundError(participant_id)
    return ParticipantResponse.model_validate(participant)


@router.delete("/{participant_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Cancel a registration", dependencies=[Depends(require_api_key)],
               responses={404: {"model": ErrorResponse}})
def delete_registration(participant_id: int, db: Session = Depends(get_db)):
    participant = db.get(Participant, participant_id)
    if participant is None:
        logger.warning("Delete registration failed: participant %s not found", participant_id)
        raise ParticipantNotFoundError(participant_id)
    event_id = participant.event_id
    db.delete(participant)
    db.commit()
    logger.info("Registration removed: participant_id=%s event_id=%s", participant_id, event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
