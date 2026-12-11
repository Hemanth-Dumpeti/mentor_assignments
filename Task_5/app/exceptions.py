"""Custom exceptions and helpers that build structured error responses."""
from datetime import datetime, timezone
from typing import Any, List, Optional

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.models import ErrorDetail, ErrorResponse


class AppError(Exception):
    status_code = 400
    code = "APP_ERROR"
    default_message = "Application error"

    def __init__(self, message: Optional[str] = None, details: Any = None):
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)


class EventNotFoundError(AppError):
    status_code, code = 404, "EVENT_NOT_FOUND"

    def __init__(self, event_id: int):
        super().__init__(f"Event with ID {event_id} was not found.", {"event_id": event_id})


class ParticipantNotFoundError(AppError):
    status_code, code = 404, "PARTICIPANT_NOT_FOUND"

    def __init__(self, participant_id: int):
        super().__init__(f"Participant with ID {participant_id} was not found.",
                         {"participant_id": participant_id})


class DuplicateRegistrationError(AppError):
    status_code, code = 409, "DUPLICATE_REGISTRATION"


class EventFullError(AppError):
    status_code, code = 409, "EVENT_CAPACITY_REACHED"


class EventCancelledError(AppError):
    status_code, code = 409, "EVENT_CANCELLED"


class EventClosedError(AppError):
    status_code, code = 409, "EVENT_CLOSED"


class CancelledEventUpdateError(AppError):
    status_code, code = 409, "CANCELLED_EVENT_UPDATE"


class CapacityBelowRegistrationsError(AppError):
    status_code, code = 409, "CAPACITY_BELOW_REGISTRATIONS"


class InvalidEventStateError(AppError):
    status_code, code = 409, "INVALID_EVENT_STATE"


class InvalidQueryError(AppError):
    status_code, code = 400, "INVALID_QUERY_PARAMETERS"


class BusinessValidationError(AppError):
    status_code, code = 422, "VALIDATION_ERROR"
    default_message = "Request validation failed."


class AuthenticationError(AppError):
    status_code, code = 401, "UNAUTHORIZED"
    default_message = "Missing or invalid API key."


# ------------------------------------------------------------------------ helpers
def format_validation_errors(errors: List[dict]) -> List[dict]:
    """Turn Pydantic/FastAPI error dicts into a clean, JSON-safe list."""
    out = []
    for err in errors:
        loc = err.get("loc", ())
        msg = str(err.get("msg", "Invalid value"))
        if msg.startswith("Value error, "):
            msg = msg[len("Value error, "):]
        out.append({
            "location": str(loc[0]) if loc else "body",
            "field": ".".join(str(p) for p in loc[1:]) or "(whole request)",
            "message": msg,
            "type": err.get("type"),
        })
    return out


def error_response(request: Request, status_code: int, code: str, message: str,
                   details: Any = None) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorDetail(code=code, message=message, details=details),
        path=request.url.path,
        timestamp=datetime.now(timezone.utc),
    )
    return JSONResponse(status_code=status_code, content=jsonable_encoder(body))
