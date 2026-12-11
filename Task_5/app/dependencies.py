"""Reusable dependencies: optional API-key protection and query-parameter checking."""
import secrets
from typing import Iterable, Optional

from fastapi import Request, Security
from fastapi.security import APIKeyHeader

from app.config import settings
from app.exceptions import AuthenticationError, InvalidQueryError

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False,
                               description="Only enforced when API_KEY is set in the environment.")


def require_api_key(key: Optional[str] = Security(_api_key_header)) -> None:
    secret = settings.api_key.get_secret_value() if settings.api_key else ""
    if not secret:  # protection disabled
        return
    if not key or not secrets.compare_digest(key, secret):
        raise AuthenticationError()


def reject_unknown_params(request: Request, allowed: Iterable[str]) -> None:
    unknown = sorted(set(request.query_params.keys()) - set(allowed))
    if unknown:
        raise InvalidQueryError(
            f"Unknown query parameter(s): {', '.join(unknown)}",
            {"unknown": unknown, "allowed": sorted(allowed)},
        )
