"""FastAPI entry point: app creation, middleware and exception handlers."""
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.db import SessionLocal, get_db, init_db
from app.exceptions import AppError, error_response, format_validation_errors
from app.logger import get_logger, setup_logging
from app.routers import events, registrations, reports
from app.seed import seed_if_empty

setup_logging()
logger = get_logger("main")

TAGS = [
    {"name": "Events", "description": "Create, search, update and cancel events and workshops."},
    {"name": "Registrations", "description": "Register participants and manage registrations."},
    {"name": "Reports", "description": "Event management summary reports."},
    {"name": "System", "description": "Health and service information."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if settings.seed_sample_data:
        with SessionLocal() as db:
            seed_if_empty(db)
    logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.environment)
    yield
    logger.info("Shutting down")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="REST API to manage events, workshops and participant registrations.",
    openapi_tags=TAGS,
    lifespan=lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error while processing %s %s", request.method, request.url.path)
        raise
    ms = (time.perf_counter() - start) * 1000
    logger.info("%s %s -> %s (%.1f ms)", request.method, request.url.path, response.status_code, ms)
    return response


@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError):
    logger.warning("%s: %s", exc.code, exc.message)
    return error_response(request, exc.status_code, exc.code, exc.message, exc.details)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    details = format_validation_errors(exc.errors())
    logger.warning("Invalid request on %s %s: %d error(s)", request.method, request.url.path, len(details))
    return error_response(request, 422, "VALIDATION_ERROR", "Request validation failed.", details)


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(request: Request, exc: StarletteHTTPException):
    codes = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return error_response(request, exc.status_code, codes.get(exc.status_code, "HTTP_ERROR"), str(exc.detail))


@app.exception_handler(OperationalError)
async def handle_db_unavailable(request: Request, exc: OperationalError):
    logger.error("Database unavailable on %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return error_response(request, 503, "DATABASE_UNAVAILABLE", "The database is currently unavailable.")


@app.exception_handler(SQLAlchemyError)
async def handle_db_error(request: Request, exc: SQLAlchemyError):
    logger.error("Database error on %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return error_response(request, 500, "DATABASE_ERROR", "A database error occurred.")


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, exc: Exception):
    # Details go to the log only; the client gets a generic message (no internals leaked).
    logger.error("Unexpected error on %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return error_response(request, 500, "INTERNAL_SERVER_ERROR", "An unexpected error occurred.")


app.include_router(events.router)
app.include_router(registrations.router)
app.include_router(reports.router)


@app.get("/", tags=["System"], summary="Service info")
def root():
    return {"service": settings.app_name, "version": settings.app_version, "docs": "/docs"}


@app.get("/health", tags=["System"], summary="Health check")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))  # raises -> 503 if MySQL is unreachable
    return {"status": "ok", "database": "connected"}
