"""SQLAlchemy engine, session factory and declarative base."""
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.logger import get_logger

logger = get_logger("db")


class Base(DeclarativeBase):
    pass


def _make_engine():
    url = settings.sqlalchemy_url
    kwargs = {"echo": settings.db_echo, "pool_pre_ping": True}
    if url.get_backend_name() == "sqlite":          # used only by the automated tests
        kwargs["connect_args"] = {"check_same_thread": False}
        if url.database in (None, "", ":memory:"):
            kwargs["poolclass"] = StaticPool
    else:
        kwargs["pool_recycle"] = 3600                # avoid MySQL "gone away" on idle connections
    return create_engine(url, **kwargs)


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Verify the connection and (optionally) create missing tables."""
    safe_url = engine.url.render_as_string(hide_password=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.error("Cannot connect to database %s: %s", safe_url, type(exc).__name__)
        raise
    logger.info("Connected to database %s", safe_url)
    if settings.auto_create_tables:
        from app import db_models  # noqa: F401  (registers the tables on Base.metadata)
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables are ready")


def reset_database() -> None:
    """Drop and recreate every table (used by the tests)."""
    from app import db_models  # noqa: F401
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
